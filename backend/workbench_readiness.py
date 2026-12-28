"""Read-only readiness checks for registered modeling sources and spatial evidence."""
from datetime import date, datetime, time, timedelta
from functools import lru_cache
import math
import os
import sys
from pathlib import Path

from .vicglobal import NETCDF_LOCK as _NETCDF_LOCK, select_source

# Independent read-only queries use the orchestration module's existing meteorological input rules.
_orchestration = str(Path(__file__).resolve().parents[1]/'scripts/orchestration')
if _orchestration not in sys.path:
    sys.path.append(_orchestration)
from request import annual_meteorology_files, meteorology_source_patterns, meteorology_version_keys


class ReadinessBlocked(ValueError):
    def __init__(self, readiness):
        self.readiness = readiness
        super().__init__('Cannot run yet: ' + '; '.join(item['detail'] for item in readiness['items']
                                                 if item['status'] == 'blocked'))


def require_readiness(settings, target, bounds, spatial=None):
    report = dict(bounds, station=target.get('station'))
    result = readiness_items(settings, target['comid'], target['period'], target['purpose'], report, spatial)
    if any(item['status'] == 'blocked' for item in result['items']):
        raise ReadinessBlocked(result)
    return result


@lru_cache(maxsize=128)
def _time_values(path, size, mtime, hourly):
    # Read only the coordinate axis, never the meteorological grids.
    from netCDF4 import Dataset, num2date
    with _NETCDF_LOCK, Dataset(path) as ds:
        name = next((x for x in ('time', 'valid_time') if x in ds.variables), None)
        if name is None:
            raise ValueError('The file has no time coordinate.')
        axis = ds[name]
        if axis.size > 100000:
            raise ValueError('The time coordinate is too large for the quick check.')
        dates = num2date(axis[:], axis.units, calendar=getattr(axis, 'calendar', 'standard'))
        fmt = '%Y-%m-%dT%H' if hourly else '%Y-%m-%d'
        return frozenset(value.strftime(fmt) for value in dates)


class _WeatherMetadataError(ValueError):
    pass


@lru_cache(maxsize=128)
def _native_daily_header(path, size, mtime, role, year=None):
    """Check a native header without reading any global meteorological values."""
    from netCDF4 import Dataset, num2date
    from met_forcing_prep.annual_layout import STATISTICS, UNITS, VARIABLES
    statistic = STATISTICS[role]
    with _NETCDF_LOCK, Dataset(path) as dataset:
        if VARIABLES[role] not in dataset.variables or 'time' not in dataset.variables:
            raise _WeatherMetadataError('The source variable or time coordinate is missing.')
        variable, axis = dataset[VARIABLES[role]], dataset['time']
        actual = ' '.join(str(getattr(variable, 'units', '')).lower().replace('_', ' ').split())
        if actual not in UNITS[role]:
            raise _WeatherMetadataError('The source variable units do not match the MSWEP/MSWX product.')
        count = (date(year + 1, 1, 1) - date(year, 1, 1)).days if year is not None else 1
        if set(variable.dimensions) != {'time', 'lat', 'lon'} or axis.dimensions != ('time',) or axis.size != count:
            raise _WeatherMetadataError(f'The meteorological file must contain {count} daily records and lat/lon dimensions')
        calendar = getattr(axis, 'calendar', 'standard')
        if calendar not in ('standard', 'gregorian', 'proleptic_gregorian'):
            raise _WeatherMetadataError('Daily records must use the Gregorian calendar.')
        dates = num2date(axis[:], axis.units, calendar=calendar)
        if any((day.hour, day.minute, day.second, day.microsecond) != (0, 0, 0, 0) for day in dates):
            raise _WeatherMetadataError('Daily source records must be timestamped at 00:00 UTC.')
        labels = [day.strftime('%Y-%m-%d') for day in dates]
        if year is not None and labels != [(date(year, 1, 1) + timedelta(days=i)).isoformat() for i in range(count)]:
            raise _WeatherMetadataError('Annual files must cover a complete calendar year in order.')
        bounds_name = getattr(axis, 'bounds', None)
        if bounds_name:
            bounds = dataset.variables.get(bounds_name)
            if bounds is None or bounds.shape != (count, 2) or bounds.dimensions[0] != 'time':
                raise _WeatherMetadataError('Each day on the time axis must have matching time bounds.')
            intervals = num2date(bounds[:], getattr(bounds, 'units', axis.units),
                                 calendar=getattr(bounds, 'calendar', calendar))
            if any(begin != day or end != day + timedelta(days=1)
                   for day, (begin, end) in zip(dates, intervals)):
                raise _WeatherMetadataError('Daily time bounds must run from one UTC midnight to the next.')
        for obj in (dataset, variable, axis):
            for key in ('source_time_zone', 'time_zone', 'timezone', 'time_reference', 'time_basis'):
                value = str(getattr(obj, key, '')).strip().lower()
                if value and value not in ('utc', 'utc+00:00', 'utc+0', 'z'):
                    raise _WeatherMetadataError('The source time zone is inconsistent with UTC day boundaries.')
            if getattr(obj, 'day_boundary_hour', 0) != 0:
                raise _WeatherMetadataError('The source day boundary differs from midnight UTC.')
            if 'cell_methods' in obj.ncattrs() and ' '.join(obj.cell_methods.split()) != 'time: '+statistic:
                raise _WeatherMetadataError('The source daily statistic does not match the intended product variable.')
            if role == 'wind' and getattr(obj, 'wind_reference_height_m', 10) != 10:
                raise _WeatherMetadataError('MSWX wind speed must be referenced to a height of 10 m.')
        return frozenset(labels)


def _weather(source, start, end):
    native = source.get('dataset') == 'mswep_mswx'
    mode = source.get('temporal_mode', 'daily' if native else 'hourly')
    if mode not in ('daily', 'hourly') or not source.get('root'):
        return 'unknown', 'The meteorological source registration is incomplete', {}
    if not isinstance(source['root'], str) or not Path(source['root']).is_absolute():
        return 'blocked', 'Use the registered absolute path for the meteorological data root.', {}
    source = dict(source, temporal_mode=mode)
    source.setdefault('precipitation_mode', 'daily_total' if mode == 'daily' else 'forecast_accumulated')
    try:
        patterns = meteorology_source_patterns(source)
    except ValueError as error:
        return 'blocked', 'Invalid meteorological source registration: '+str(error), {}
    hourly = mode == 'hourly'
    first = datetime.combine(date(start.year, 1, 1) - timedelta(days=90), time())
    last = datetime.combine(date(end.year, 12, 31), time(23) if hourly else time())
    required, roles, root = {}, {}, Path(source['root'])
    yearly = native and source.get('file_layout') == 'yearly'
    years = {}
    if yearly:
        try:
            for year, variable, path in annual_meteorology_files(source, first.year, last.year):
                required[path] = {max(first.date(), date(year, 1, 1)).isoformat(),
                                  min(last.date(), date(year, 12, 31)).isoformat()}
                roles[path], years[path] = variable, year
        except ValueError as error:
            return 'blocked', str(error), {}
    else:
        for variable, pattern in patterns.items():
            shift = timedelta(hours=1) if hourly and variable == 'tp' else timedelta()
            current, final = first + shift, last + shift
            while current <= final:
                relative = Path(pattern.format(variable=variable, year=current.year, month=current.month,
                                               day=current.day, doy=current.timetuple().tm_yday))
                if relative.is_absolute() or '..' in relative.parts:
                    return 'blocked', 'Meteorological file patterns must resolve within the registered directory.', {}
                path = root / relative
                if native and path in required:
                    return 'blocked', 'Register a separate MSWEP/MSWX source file for each variable and day.', {}
                required.setdefault(path, set()).add(current.strftime('%Y-%m-%dT%H' if hourly else '%Y-%m-%d'))
                roles[path] = variable
                current += timedelta(hours=1) if hourly else timedelta(days=1)
    period = dict(start=first.date().isoformat(), end=(last + (timedelta(hours=1) if hourly else timedelta())).date().isoformat())
    if native and not yearly:
        # Four exact native Daily directories, no recursive/global source scan
        # and no independent stat for every daily file on a network data disk.
        names = {}
        for parent in {path.parent for path in required}:
            try:
                with os.scandir(parent) as entries:
                    names[parent] = {entry.name for entry in entries}
            except FileNotFoundError:
                names[parent] = set()
        missing = [path.name for path in required if path.name not in names[path.parent]]
    else:
        missing = [path.name for path in required if not path.is_file()]
    if missing:
        return 'blocked', f'Missing {len(missing)} meteorological files: ' + ', '.join(missing[:3]), period
    unknown = []
    checked = required
    if native and not yearly:
        checked = {}
        for variable in patterns:
            paths = sorted((path for path in required if roles[path] == variable), key=lambda path: min(required[path]))
            for path in (paths[0], paths[-1]):
                checked[path] = required[path]
    for path, expected in checked.items():
        try:
            stat = path.stat()
            if yearly:
                observed = _native_daily_header(str(path), stat.st_size, stat.st_mtime_ns, roles[path], years[path])
            elif native:
                observed = _native_daily_header(str(path), stat.st_size, stat.st_mtime_ns, roles[path])
            else:
                observed = _time_values(str(path), stat.st_size, stat.st_mtime_ns, hourly)
            if not expected <= observed:
                return 'blocked', f'{path.name} is missing required time records: {min(expected - observed)}', period
        except _WeatherMetadataError as error:
            return 'blocked', f'{path.name}: {error}', period
        except (OSError, ValueError, AttributeError, KeyError, ImportError, RuntimeError, TypeError):
            unknown.append(path.name)
    if unknown:
        return 'unknown', 'Files were found; time coordinates will be confirmed during input preparation: ' + ', '.join(unknown[:2]), period
    if yearly:
        return 'ready', (f"{period['start']}–{period['end']} (including MetSim history). Daily dates and units checked in {len(required)} annual files. UTC days are assumed where source intervals are missing."), period
    if native:
        return 'ready', (f"{period['start']}–{period['end']} (including MetSim history). Found {len(required)} daily filenames. Checked the first and last files for each variable. UTC days are assumed where source intervals are missing. All files are checked during preparation."), period
    return 'ready', f"{period['start']}–{period['end']} (including MetSim history)", period


def readiness_items(settings, comid, period, purpose, report, spatial=None):
    """Check registries, file metadata, and known outlet constraints for both entrypoints."""
    result = {'items': []}

    def item(label, status, detail):
        result['items'].append(dict(label=label, status=status, detail=detail))

    if settings.get('enabled') is not True:
        item('Execution environment', 'blocked', 'The fixed modelling entry point is not enabled')
    if purpose == 'calibration':
        interpreter = settings.get('calibration_python') or settings.get('input_preparation', {}).get('runtime', {}).get('calibration_python')
        if not isinstance(interpreter, str) or not Path(interpreter).is_absolute() or not Path(interpreter).is_file() or not os.access(interpreter, os.X_OK):
            item('Calibration environment', 'blocked', 'Register an executable standalone Conda calibration interpreter in calibration_python')
        else:
            item('Calibration environment', 'ready', 'The standalone serial calibration environment is registered')
    preparation = settings.get('input_preparation', {})
    sources = preparation.get('sources', {})
    hydro = sources.get('hydro', {})
    upa_path = hydro.get('upstream_area')
    if hydro.get('area_provenance') != 'official' or not isinstance(upa_path, str) or not upa_path.strip():
        item('MERIT Hydro upa', 'blocked', 'Register the official MERIT Hydro upstream drainage area (upa) raster.')
    try:
        evidence = select_source(settings, comid, report)
    except (ValueError, ImportError) as error:
        item('Regional parameters', 'blocked', str(error))
    else:
        result['vicglobal_selection'] = evidence
        item('Regional parameters', 'ready', f"{evidence['region']} passed modelling extent and local active-cell mask checks")
    if period:
        start, end = (date.fromisoformat(period[key]) for key in ('start', 'end'))
        try:
            weather_keys = set(sources) & {'era5land', 'mswep_mswx'}
            if len(weather_keys) > 1:
                status, detail, span = 'blocked', 'Explicitly select one meteorological source: ERA5-Land or MSWEP/MSWX', {}
            elif not weather_keys:
                status, detail, span = 'unknown', 'The meteorological source registration is incomplete', {}
            else:
                key = weather_keys.pop()
                source = dict(sources[key])
                if source.get('dataset', key) != key:
                    raise ValueError('The meteorological source does not match the product identifier')
                source['dataset'] = key
                missing = []
                if key == 'mswep_mswx':
                    versions = preparation.get('data_versions', {})
                    missing = [name for name in meteorology_version_keys(source) if not isinstance(versions.get(name), str)
                               or versions[name].strip().lower() in ('', 'unknown', 'latest', 'unspecified')
                               or versions[name].startswith('REPLACE_')]
                    item('Meteorological versions', 'blocked' if missing else 'ready',
                         'Register explicit version snapshots: '+ ', '.join(missing) if missing else
                         'MSWEP: '+versions['mswep']+'; MSWX: '+versions['mswx'])
                if missing:
                    status, detail, span = 'blocked', 'Complete the meteorological data version registration first', {}
                else:
                    status, detail, span = _weather(source, start, end)
            item('Meteorological period', status, detail)
            result['meteorology_period'] = span
        except (OSError, ValueError, KeyError) as error:
            item('Meteorological period', 'unknown', 'The meteorological registration format requires confirmation')
    # Station kernels are built before alignment with a larger MERIT domain;
    # their existing minimum-width requirement still applies to the footprint.
    # Only the verified Case inventory establishes the exact parent grid before preparation.
    parent = (report.get('station') or {}).get('model_domain') or {}
    grid = (spatial or {}).get('example_single_axis_grids', {}).get(str(parent.get('comid', comid)))
    if (isinstance(grid, list) and len(grid) == 2 and 1 in grid
            and all(type(n) is int and n > 0 for n in grid)):
        item('Model grid', 'blocked', 'Snow bands and weather inputs require at least two rows and two columns. Choose an outlet farther downstream. You can still export the basin boundary.')
        return result
    bounds = report.get('station_geographic_bounds', report.get('geographic_bounds'))
    if report.get('station') and isinstance(bounds, list) and len(bounds) == 4 and all(isinstance(x, (int, float)) and math.isfinite(x) for x in bounds):
        # Same edge-aligned longitude envelope as the registered 0.1-degree builder.
        columns = math.ceil(bounds[2] / .1) - math.floor(bounds[0] / .1)
        if columns < 2:
            item('Model grid', 'blocked', f'The station routing extent has only {columns} columns on the 0.1° grid; current RVIC parameter generation requires at least 2 columns')
        else:
            item('Model grid', 'unknown', f'The 0.1° extent has {columns} columns; valid cells will be confirmed during routing preparation')
    else:
        item('Model grid', 'unknown', 'Valid 0.1° cells will be confirmed during routing preparation')
    return result
