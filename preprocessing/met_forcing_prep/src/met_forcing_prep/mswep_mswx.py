"""Read native MSWEP V2.8 / MSWX V1.0 Past daily files without source copies.

The product contract supplies UTC daily statistics absent from native headers.
Tmin/Tmax both use air_temperature, so their native role directories are required.
Only selected target cells are loaded; source files are always opened read-only.
"""
from datetime import date
from pathlib import Path
import logging
import hashlib
import stat

import numpy as np
import pandas as pd
import xarray as xr

from .config import DAILY_VARIABLES
from . import annual_layout
from .annual_layout import STATISTICS, UNITS, VARIABLES
from .sources import SourceError, _check_units, _common_daily_dataset, _match_coordinates


LOG = logging.getLogger(__name__)
CONTRACT = {
    'products': 'MSWEP V2.8 Past Daily precipitation; MSWX V1.0 Past Daily Tmin/Tmax/Wind',
    'time': 'represented UTC calendar day, midnight label; no shift or next-day endpoint',
    'metadata_basis': 'native variable/units/date and role directory; daily statistics from product documentation',
    'precipitation_documentation': 'https://www.gloh2o.org/data/GloH2O_MSWEP_Documentation.pdf',
    'meteorology_documentation': 'https://doi.org/10.1175/BAMS-D-21-0145.1',
    'wind_height_m': 10,
    'temperature_height_m': 2,
}


def source_path(config, variable: str, day: date) -> Path:
    if config.source.file_layout == 'yearly':
        return annual_layout.paths(config.source.root, config.source.mswx_root, day.year)[variable]
    pattern = config.source.daily_file_patterns[variable]
    relative = pattern.format(variable=variable, year=day.year, month=day.month,
                              day=day.day, doy=day.timetuple().tm_yday)
    path = config.source.root / relative
    if '..' in path.parts or not path.is_relative_to(config.source.root):
        raise SourceError(f"Source file escapes source.root: {path}")
    role = {'tmin': 'Tmin', 'tmax': 'Tmax', 'wind': 'Wind'}.get(variable)
    suffix = ('MSWX', 'V100', 'Past', role, 'Daily') if role else ('MSWEP', 'V280', 'Past', 'Daily')
    if path.parent.parts[-len(suffix):] != suffix:
        raise SourceError(f"Source must preserve native product identity {'/'.join(suffix)}: {path}")
    return path


def required_files(config, start: date, end: date) -> tuple[Path, ...]:
    if config.source.file_layout == 'yearly':
        paths = []
        for year in range(start.year, end.year + 1) if start <= end else ():
            for role, path in annual_layout.paths(config.source.root, config.source.mswx_root, year).items():
                root = config.source.root if role == 'tp' else config.source.mswx_root
                if not path.resolve().is_relative_to(root):
                    raise SourceError(f'Annual source file escapes its registered root: {path}')
                paths.append(path)
        return tuple(paths)
    paths = [source_path(config, variable, day.date())
             for day in pd.date_range(start, end) for variable in DAILY_VARIABLES]
    if len(set(paths)) != len(paths):
        raise SourceError('MSWEP/MSWX requires a distinct native file for each variable and day')
    for parent in {path.parent for path in paths}:
        if not parent.resolve().is_relative_to(config.source.root):
            raise SourceError(f'Source directory escapes source.root: {parent}')
    return tuple(sorted(paths))


def _indices(config, source, target, name, path):
    values = np.asarray(source, dtype=float)
    tolerance = config.validation.coordinate_tolerance_deg
    delta = np.diff(values)
    if (values.ndim != 1 or not len(values) or not np.isfinite(values).all()
            or (len(values) > 1 and not (np.all(delta > 0) or np.all(delta < 0)))
            or np.any(np.abs(values) > (90 if name == 'lat' else 180))):
        raise SourceError(f'{path}: invalid native {name} centers')
    if len(values) > 1 and not np.allclose(np.abs(delta), .1, rtol=0, atol=3e-5):
        raise SourceError(f'{path}: expected native 0.1 degree {name} spacing')
    if config.source.spatial_method == 'exact':
        return _match_coordinates(values, target, name, tolerance)
    if np.any(target < values.min() - tolerance) or np.any(target > values.max() + tolerance):
        raise SourceError(f'{path}: target {name} outside source centers; extrapolation refused')
    # Sort just the coordinate, never materialize a global meteorological array.
    order = np.argsort(values)
    distance = np.abs(values[order, None] - target[None, :])
    tied = np.isclose(distance, distance.min(axis=0), atol=3e-5, rtol=0)
    indices = order[np.argmax(tied, axis=0)]
    if np.any(np.abs(values[indices] - target) > .05 + tolerance):
        raise SourceError(f'{path}: target {name} is more than half a native cell away')
    return indices


def _read_file(config, grid, variable, days, *, reference_axes, checked_directories, output=None, used=None):
    day = days[0]
    yearly = config.source.file_layout == 'yearly'
    path = source_path(config, variable, day.date())
    root = config.source.mswx_root if yearly and variable != 'tp' else config.source.root
    if path.parent not in checked_directories:
        resolved = path.parent.resolve()
        if not resolved.is_relative_to(root) or resolved != path.parent:
            raise SourceError(f'{path}: native source directories must not be symlink aliases')
        checked_directories.add(path.parent)
    try:
        before = path.lstat()
    except FileNotFoundError as exc:
        raise SourceError(f'Missing MSWEP/MSWX input: {path}') from exc
    if not stat.S_ISREG(before.st_mode):
        raise SourceError(f'{path}: native daily source must be a regular file, not a symlink alias')
    if before.st_size == 0:
        raise SourceError(f'Missing MSWEP/MSWX input: {path}')
    with xr.open_dataset(path) as dataset:
        name = VARIABLES[variable]
        if name not in dataset:
            raise SourceError(f'{path}: missing native variable {name}')
        data = dataset[name]
        if set(data.dims) != {'time', 'lat', 'lon'}:
            raise SourceError(f'{path}: {name} requires only time/lat/lon dimensions')
        for coord in ('time', 'lat', 'lon'):
            if coord not in data.coords or data[coord].dims != (coord,):
                raise SourceError(f'{path}: {coord} must be a one-dimensional coordinate')
        if data.time.encoding.get('calendar', 'standard') not in ('standard', 'gregorian', 'proleptic_gregorian'):
            raise SourceError(f'{path}: Gregorian daily timestamps required')
        times = pd.DatetimeIndex(data.time.values)
        if yearly:
            expected = pd.date_range(date(day.year, 1, 1), date(day.year, 12, 31))
            if not times.equals(expected):
                raise SourceError(f'{path}: annual timestamps must cover every UTC day of {day.year} in order at 00:00')
        elif len(times) != 1 or times.hasnans or times[0] != day:
            raise SourceError(f'{path}: timestamp must be the represented UTC day {day} at 00:00')
        _check_units(config, path, data, UNITS[variable])
        expected_method = 'time: ' + STATISTICS[variable]
        for attrs in (dataset.attrs, data.attrs, data.time.attrs):
            for key in ('source_time_zone', 'time_zone', 'timezone', 'time_reference', 'time_basis'):
                value = str(attrs.get(key, '')).strip().lower()
                if value and value not in {'utc', 'utc+00:00', 'utc+0', 'z'}:
                    raise SourceError(f'{path}: conflicting {key}')
            if 'day_boundary_hour' in attrs and attrs['day_boundary_hour'] != 0:
                raise SourceError(f'{path}: conflicting day_boundary_hour')
            if 'cell_methods' in attrs and ' '.join(attrs['cell_methods'].split()) != expected_method:
                raise SourceError(f'{path}: conflicting cell_methods; expected {expected_method}')
            if variable == 'wind' and attrs.get('wind_reference_height_m', 10) != 10:
                raise SourceError(f'{path}: MSWX wind must be at 10 m')
        bounds_name = dataset.time.attrs.get('bounds')
        if bounds_name:
            expected_bounds = np.column_stack((times.values, (times + pd.Timedelta(days=1)).values))
            if bounds_name not in dataset or not np.array_equal(dataset[bounds_name].values, expected_bounds):
                raise SourceError(f'{path}: conflicting UTC daily time bounds')
        axes = tuple(np.asarray(data[c].values, dtype=float) for c in ('lat', 'lon'))
        if reference_axes is not None and any(not np.array_equal(a, b)
                                             for a, b in zip(axes, reference_axes)):
            raise SourceError(f'{path}: source grid changed between days or variables')
        lat, lon = (_indices(config, axes[i], getattr(grid, coord), coord, path)
                    for i, coord in enumerate(('lat', 'lon')))
        if output is not None:
            data = data.transpose('time', 'lat', 'lon')
            first = day.dayofyear - 1 if yearly else 0
            for index, stamp in enumerate(days):
                values = np.asarray(data.isel(time=first + index, lat=lat, lon=lon).values, dtype=np.float32)
                _check_values(config, variable, stamp.date(), values[used])
                output[index] = values
        record = {'variable': variable, 'native_variable': name, 'path': str(path),
                  'units': data.attrs.get('units'), 'day': day.date().isoformat(),
                  'source_lat': axes[0][lat].tolist(), 'source_lon': axes[1][lon].tolist(),
                  'max_lat_offset_deg': float(np.max(np.abs(axes[0][lat] - grid.lat))),
                  'max_lon_offset_deg': float(np.max(np.abs(axes[1][lon] - grid.lon)))}
        if yearly:
            header = {}
            for label, attrs in [('dataset', dataset.attrs), ('variable', data.attrs), ('time', data.time.attrs)]:
                header[label] = {k: str(attrs[k]) for k in ('source_time_zone', 'time_zone', 'timezone',
                    'time_reference', 'time_basis', 'day_boundary_hour', 'cell_methods', 'wind_reference_height_m')
                    if k in attrs}
            record.update(time_count=len(times), requested_end=days[-1].date().isoformat(),
                          header=header, calendar_attribute=data.time.encoding.get('calendar'),
                          time_bounds_variable=bounds_name)
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise SourceError(f'{path}: source changed while reading')
    return record, axes


def _check_values(config, variable, day, active):
    if not np.isfinite(active).all():
        raise SourceError(f'MSWEP/MSWX {variable} {day}: non-finite values on used cells')
    if variable in {'tp', 'wind'} and np.any(active < 0):
        raise SourceError(f'MSWEP/MSWX {variable} {day}: negative precipitation or wind')
    if variable in {'tmin', 'tmax'} and np.any(
            (active < config.validation.temperature_min_c) | (active > config.validation.temperature_max_c)):
        raise SourceError(f'MSWX {variable} {day}: temperature outside configured range')
    if variable == 'wind' and np.any(active > config.validation.wind_max_ms):
        raise SourceError(f'MSWX {day}: wind outside configured range')


def _file_dates(start, end, yearly):
    if yearly:
        for year in range(start.year, end.year + 1):
            yield pd.date_range(max(start, date(year, 1, 1)), min(end, date(year, 12, 31)))
    else:
        days = pd.date_range(start, end)
        for i in range(len(days)):
            yield days[i:i + 1]


def _grid_identity(axes):
    return {coord: {'size': len(axis), 'sha256': hashlib.sha256(
        np.asarray(axis, dtype='<f8').tobytes()).hexdigest()}
        for coord, axis in zip(('lat', 'lon'), axes)}


def inspect(config, grid, start: date, end: date):
    """Read every annual header, or sample the first native day of each role."""
    mapping = []
    axes = None
    checked_directories = set()
    yearly = config.source.file_layout == 'yearly'
    for days in _file_dates(start, end if yearly else start, yearly):
        for variable in DAILY_VARIABLES:
            record, axes = _read_file(config, grid, variable, days, reference_axes=axes,
                                      checked_directories=checked_directories)
            mapping.append(record)
    return {'contract': CONTRACT, 'mapping': mapping, 'source_grid': _grid_identity(axes),
            'file_layout': config.source.file_layout,
            'gap_filling': {'method': 'error', 'affected_cells': 0,
                            'scope': 'No target cells are filled. Missing values on used cells stop the build.'},
            'metadata_scope': ('every required annual header and its full daily time axis' if yearly else
                               'first required day per variable; every date and used value checked during build'),
            **({'mswx_root': str(config.source.mswx_root),
                'time_reference_source': config.source.time_reference_source} if yearly else {}),
            'start': start.isoformat(), 'end': end.isoformat()}


def prepare_daily(config, grid, start: date, end: date, *, source_reference=None):
    days = pd.date_range(start, end)
    arrays = {key: np.empty((len(days), *grid.shape), dtype=np.float32) for key in DAILY_VARIABLES}
    used = grid.mask > 0 if config.domain.mask_mode == 'domain' else np.ones(grid.shape, dtype=bool)
    axes = None
    checked_directories = set()
    offset = 0
    for group in _file_dates(start, end, config.source.file_layout == 'yearly'):
        span = slice(offset, offset + len(group))
        if not offset or group[0].day == 1:
            LOG.info('Reading MSWEP/MSWX %s files: %s', config.source.file_layout, group[0].date())
        for variable in DAILY_VARIABLES:
            _, axes = _read_file(config, grid, variable, group, reference_axes=axes,
                                 checked_directories=checked_directories, output=arrays[variable][span], used=used)
            if offset == 0 and variable == DAILY_VARIABLES[0] and source_reference is not None:
                if _grid_identity(axes) != source_reference:
                    raise SourceError('MSWEP/MSWX source grid differs from inventory across forcing years or State history')
        for index, day in enumerate(group, offset):
            if np.any(arrays['tmin'][index][used] > arrays['tmax'][index][used]):
                raise SourceError(f'MSWX {day.date()}: daily minimum temperature exceeds maximum')
        offset = span.stop
    result = _common_daily_dataset(config, grid, days, arrays['tp'], arrays['tmin'],
                                   arrays['tmax'], arrays['wind'])
    result.attrs.update(precipitation_mode='daily_total', temporal_mode='daily', gap_fill='error',
                        spatial_method=config.source.spatial_method, wind_height_m=10,
                        temperature_height_m=2, wind_sampling='precomputed UTC daily mean speed',
                        source_contract=CONTRACT['products'], metadata_basis=CONTRACT['metadata_basis'])
    if config.source.file_layout == 'yearly':
        result.attrs.update(source_file_layout='yearly', time_reference='UTC',
                            time_reference_source=config.source.time_reference_source)
    for name, role in [('prec', 'tp'), ('t_min', 'tmin'), ('t_max', 'tmax'), ('wind', 'wind')]:
        result[name].attrs.update(cell_methods='time: ' + STATISTICS[role],
                                  source_dataset='MSWEP V2.8' if role == 'tp' else 'MSWX V1.0',
                                  native_variable=VARIABLES[role])
    return result
