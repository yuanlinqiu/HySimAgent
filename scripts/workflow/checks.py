"""Input and product contracts for the 0.1 degree daily simulation workflow."""
from pathlib import Path
import csv
import numpy as np
import pandas as pd
from netCDF4 import Dataset, num2date, chartostring

FORCING_UNITS = {'AIR_TEMP': {'C', 'degC'}, 'PREC': {'mm'},
                 'SWDOWN': {'W m-2'}, 'LWDOWN': {'W m-2'},
                 'VP': {'kPa'}, 'PRESSURE': {'kPa'}, 'WIND': {'m s-1'}}
RUNOFF_UNITS = {'OUT_RUNOFF': {'mm', 'mm/day'}, 'OUT_BASEFLOW': {'mm', 'mm/day'}}


def finite(values, label):
    a = np.ma.asarray(values, dtype=float)
    if np.any(np.ma.getmask(a)) or not np.isfinite(a.data).all():
        raise ValueError(f'{label}: missing or non-finite values in active cells')


def coordinates(ds, reference=None):
    coords = []
    for name in ('lat', 'lon'):
        a = np.asarray(ds.variables[name][:], dtype=float)
        if a.ndim != 1 or a.size < 1 or not np.isfinite(a).all():
            raise ValueError(f'{ds.filepath()}: invalid {name}')
        if a.size > 1 and not (np.allclose(np.diff(a), .1, rtol=0, atol=1e-5)
                               or np.allclose(np.diff(a), -.1, rtol=0, atol=1e-5)):
            raise ValueError(f'{ds.filepath()}: {name} must have regular 0.1 degree spacing')
        coords.append(a)
    if reference is not None:
        for a, b in zip(coords, reference[:2]):
            if a.shape != b.shape or not np.allclose(a, b, rtol=0, atol=1e-5):
                raise ValueError(f'{ds.filepath()}: coordinates differ from VIC domain')
    return coords


def domain(path):
    with Dataset(path) as ds:
        lat, lon = coordinates(ds)
        mask = np.asarray(ds.variables['mask'][:]) > 0
        if mask.shape != (len(lat), len(lon)) or not mask.any():
            raise ValueError(f'{path}: invalid or empty domain mask')
        for name in ('area', 'frac'):
            values = ds.variables[name][:]
            finite(values[mask], f'{path}:{name}')
            if name == 'area' and np.any(values[mask] <= 0):
                raise ValueError(f'{path}: nonpositive cell area')
            if name == 'frac' and np.any((values[mask] < 0) | (values[mask] > 1)):
                raise ValueError(f'{path}: fraction outside [0, 1]')
        return lat, lon, mask


def timestamps(ds):
    tv = ds.variables['time']
    cal = getattr(tv, 'calendar', 'standard')
    if cal not in ('standard', 'gregorian', 'proleptic_gregorian'):
        raise ValueError(f'{ds.filepath()}: unsupported calendar {cal}')
    return pd.DatetimeIndex([str(x) for x in num2date(tv[:], tv.units, calendar=cal)])


def routing_domain(vic_path, rvic_path, scope='full'):
    """Allow an explicit station catchment on the unchanged full VIC grid."""
    if scope not in ('full', 'subset'):
        raise ValueError('rvic.domain_scope must be full or subset')
    grid, routed = domain(vic_path), domain(rvic_path)
    with Dataset(vic_path) as vic, Dataset(rvic_path) as rvic:
        coordinates(rvic, grid)
        if scope == 'full':
            if not np.array_equal(grid[2], routed[2]):
                raise ValueError('VIC and RVIC active masks differ')
        else:
            if np.any(routed[2] & ~grid[2]):
                raise ValueError('RVIC subset includes inactive VIC cells')
            mask = routed[2]
            vf, rf = vic['frac'][:][mask], rvic['frac'][:][mask]
            if np.any(rf <= 0) or np.any(rf > vf+1e-10):
                raise ValueError('RVIC subset fraction exceeds VIC basin fraction or is nonpositive')
            if not np.allclose(vic['area'][:][mask], rvic['area'][:][mask], rtol=1e-6, atol=0):
                raise ValueError('RVIC subset cell areas differ from VIC domain')
    return grid, routed


def series(paths, grid, variables, start, end, hours=24, exact=True, midpoint=False, date_only=False,
           *, consume=None, cell_methods=None):
    """Validate every time and active-cell value, streaming in monthly chunks."""
    all_times = []
    for path in paths:
        with Dataset(path) as ds:
            coordinates(ds, grid)
            ts = timestamps(ds)
            if date_only:
                if len(ts) > 1 and not np.all(np.diff(ts.values) == np.timedelta64(24, 'h')):
                    raise ValueError(f'{path}: daily source timestamps are not 24 hours apart')
                ts = ts.normalize()
            if midpoint:
                ts = ts - pd.Timedelta(hours=12)
            if not ts.is_monotonic_increasing or ts.has_duplicates:
                raise ValueError(f'{path}: non-monotonic or duplicate time')
            all_times.extend(ts)
            for name, units in variables.items():
                v = ds.variables[name]
                if v.dimensions != ('time', 'lat', 'lon'):
                    raise ValueError(f'{path}:{name}: expected (time,lat,lon)')
                if units and getattr(v, 'units', '') not in units:
                    raise ValueError(f'{path}:{name}: unexpected units {getattr(v, "units", "")}')
                if cell_methods and getattr(v, 'cell_methods', '') != cell_methods[name]:
                    raise ValueError(f'{path}:{name}: expected {cell_methods[name]}')
                for i in range(0, len(ts), 124):
                    values = np.ma.asarray(v[i:i+124, :, :][:, grid[2]], dtype=float)
                    finite(values, f'{path}:{name}')
                    if consume is not None:
                        consume(name, values)
    actual = pd.DatetimeIndex(all_times)
    expected = pd.date_range(start, pd.Timestamp(end) + pd.Timedelta(days=1)
                             - pd.Timedelta(hours=hours), freq=f'{hours}h')
    if not actual.is_monotonic_increasing or actual.has_duplicates:
        raise ValueError('Time overlap or disorder across input files')
    selected = actual if exact else actual[(actual >= expected[0]) & (actual <= expected[-1])]
    if not selected.equals(expected):
        raise ValueError(f'Time coverage mismatch: expected {expected[0]}..{expected[-1]} '
                         f'({len(expected)} records), got {len(selected)}')
    return {'files': len(paths), 'records': len(selected), 'start': str(expected[0]), 'end': str(expected[-1])}


def stations(path):
    with open(path, newline='') as f:
        rows = list(csv.DictReader(f))
    names = [r['names'].strip() for r in rows]
    if not names or len(names) != len(set(names)) or not all(names):
        raise ValueError('Station names must be nonempty and unique')
    return names


def names(variable):
    a = variable[:]
    if a.dtype.kind == 'S' and a.ndim == 2:
        a = chartostring(a)
    return [str(x.decode() if isinstance(x, bytes) else x).strip('\x00 ') for x in a]


def parameters(path, grid, station_names, station_file=None, domain_file=None, *, require_active_sources=False):
    with Dataset(path) as ds:
        outlet_names = names(ds.variables['outlet_name'])
        if len(outlet_names) != len(station_names) or set(outlet_names) != set(station_names):
            raise ValueError('RVIC parameter outlets differ from Station.csv')
        if domain_file and getattr(ds, 'RvicDomainFile', '') != Path(domain_file).name:
            raise ValueError('RVIC parameter domain filename differs from configured domain')
        if station_file:
            with open(station_file, newline='') as f:
                rows = {row['names'].strip(): row for row in csv.DictReader(f)}
            for axis, column in [('lat', 'lats'), ('lon', 'lons')]:
                expected = [float(rows[name][column]) for name in outlet_names]
                if not np.allclose(ds.variables['outlet_'+axis][:], expected, rtol=0, atol=1e-5):
                    raise ValueError('RVIC parameter station locations differ from Station.csv')
        if float(ds.variables['unit_hydrograph_dt'][:]) != 86400:
            raise ValueError('RVIC unit hydrograph interval must be 86400 seconds')
        for prefix in ('source', 'outlet'):
            y = np.asarray(ds.variables[prefix+'_y_ind'][:], dtype=int)
            x = np.asarray(ds.variables[prefix+'_x_ind'][:], dtype=int)
            if np.any((y < 0) | (y >= len(grid[0]))) or np.any((x < 0) | (x >= len(grid[1]))):
                raise ValueError('RVIC parameter grid indices outside domain')
            if prefix == 'source' and require_active_sources:
                rows = np.argsort(grid[0])[::-1][y]
                if not np.all(grid[2][rows, x]):
                    raise ValueError('RVIC station parameter source lies outside its subset domain')
            for axis, expected in [('lat', np.sort(grid[0])[::-1][y]), ('lon', grid[1][x])]:
                # RVIC retains the original pour-point location for outlets;
                # source coordinates are cell centres in north-to-south order.
                tolerance = .05001 if prefix == 'outlet' else 1e-5
                if not np.allclose(ds.variables[prefix+'_'+axis][:], expected, rtol=0, atol=tolerance):
                    raise ValueError('RVIC parameter coordinates differ from domain')
        uh = ds.variables.get('unit_hydrograph_LIQ')
        if uh is None:
            uh = ds.variables.get('unit_hydrograph')
        if uh is None:
            raise ValueError('Missing RVIC unit hydrograph')
        finite(uh[:], str(path))


def streamflow(paths, station_names, start, end, *, consume=None):
    """Validate daily history, optionally consuming each already-read file."""
    times = []
    order = None
    minimum, maximum = float('inf'), float('-inf')
    for path in paths:
        with Dataset(path) as ds:
            current = names(ds.variables['outlet_name'])
            if set(current) != set(station_names) or len(current) != len(station_names):
                raise ValueError('Streamflow outlets differ from Station.csv')
            if order is not None and order != current:
                raise ValueError('Outlet order changes between history files')
            order = current
            ts = timestamps(ds)
            # RVIC history timestamps are interval midpoints; use actual bounds.
            bounds = ds.variables['time_bnds'][:]
            tv = ds.variables['time']
            starts = pd.DatetimeIndex([str(x) for x in num2date(bounds[:, 0], tv.units,
                                                        getattr(tv, 'calendar', 'standard'))])
            ends = pd.DatetimeIndex([str(x) for x in num2date(bounds[:, 1], tv.units,
                                                      getattr(tv, 'calendar', 'standard'))])
            if not np.all(ends - starts == pd.Timedelta(days=1)) or not np.all(ts == starts + pd.Timedelta(hours=12)):
                raise ValueError('Streamflow must have daily interval bounds')
            times.extend(starts)
            v = ds.variables['streamflow']
            if getattr(v, 'units', '') not in {'m3/s', 'm^3/s', 'm3 s-1'}:
                raise ValueError('Streamflow units must be m3/s')
            a = v[:]
            finite(a, str(path))
            minimum, maximum = min(minimum, float(a.min())), max(maximum, float(a.max()))
            if consume is not None:
                consume(starts, current, a)
    expected = pd.date_range(start, end, freq='D')
    if not pd.DatetimeIndex(times).equals(expected):
        raise ValueError(f'Streamflow date coverage mismatch: {len(times)} vs {len(expected)} days')
    return {'days': len(times), 'stations': order, 'units': 'm3/s', 'min': minimum, 'max': maximum}
