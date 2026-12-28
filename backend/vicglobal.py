"""Select a registered VICGlobal pair from the actual model domain."""
from functools import lru_cache
from math import isfinite
from pathlib import Path
import re
from threading import Lock

NETCDF_LOCK = Lock()


def model_report(result):
    """Reuse a point inside the extracted model polygon, including saved web jobs."""
    report = result.get('report', {})
    if 'model_interior_point' in report:
        return report
    boundary = result.get('exact') or result.get('boundary') or {}
    features = boundary.get('features', [])
    if not features or not features[0].get('geometry'):
        return report
    from shapely.geometry import shape
    geometry = shape(features[0]['geometry'])
    if geometry.is_empty or geometry.geom_type not in ('Polygon', 'MultiPolygon'):
        return report
    point = geometry.representative_point()
    return dict(report, model_interior_point=[point.x, point.y])


def _partition_hints(settings):
    hints = settings.get('vicglobal_regions', {})
    if not isinstance(hints, dict) or any(not isinstance(region, str) for region in hints.values()):
        raise ValueError('Map each VICGlobal partition hint to a region name.')
    return hints


def validate_source_settings(settings):
    """Return the nested source placeholder after validating its object structure."""
    preparation = settings.get('input_preparation', {})
    if not isinstance(preparation, dict):
        raise ValueError('The workflow input_preparation must be a JSON object.')
    sources = preparation.get('sources', {})
    if not isinstance(sources, dict):
        raise ValueError('The workflow input_preparation.sources must be a JSON object.')
    source = sources.get('vicglobal', {})
    if not isinstance(source, dict):
        raise ValueError('The workflow input_preparation.sources.vicglobal must be a JSON object.')
    return source


def registered_sources(settings):
    """Map regional names to original directories; partition hints never decide coverage."""
    source = validate_source_settings(settings)
    if source.get('root') or source.get('region'):
        raise ValueError('Register the regional VICGlobal source directories in vicglobal_sources.')
    registry = settings.get('vicglobal_sources')
    if not isinstance(registry, dict) or not registry:
        raise ValueError('Register the regional VICGlobal source directories.')
    for region, folder in registry.items():
        if (not isinstance(region, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*', region)
                or not isinstance(folder, str) or not Path(folder).is_absolute()):
            raise ValueError('Register the region name and an absolute directory for each VICGlobal source.')
    return registry


def _metadata(path):
    stat = path.stat()
    return dict(name=path.name, size=stat.st_size, mtime_ns=stat.st_mtime_ns)


@lru_cache(maxsize=32)
def _axes(path, size, mtime_ns):
    import numpy as np
    from netCDF4 import Dataset
    with NETCDF_LOCK, Dataset(path) as ds:
        axes = []
        for name in ('lat', 'lon'):
            var = ds[name]
            if var.dimensions != (name,):
                raise ValueError(f'{path.name} has an invalid {name} axis dimension.')
            axis = np.ma.filled(var[:].astype(float), np.nan)
            if len(axis) < 2 or not np.all(np.isfinite(axis)) or not np.all(np.diff(axis) > 0):
                raise ValueError(f'{path.name} requires verification of its {name} axis.')
            axes.append(axis)
        return tuple(axes)


@lru_cache(maxsize=512)
def _support(path, size, mtime_ns, points):
    import numpy as np
    from netCDF4 import Dataset
    lat, lon = _axes(path, size, mtime_ns)
    result = []
    with NETCDF_LOCK, Dataset(path) as ds:
        mask = ds['mask']
        if mask.dimensions != ('lat', 'lon'):
            raise ValueError(f'{path.name} has active-cell mask dimensions that require verification.')
        for _, x, y in points:
            i, j = int(np.argmin(abs(lat-y))), int(np.argmin(abs(lon-x)))
            cells = np.ma.filled(mask[max(0,i-1):i+2, max(0,j-1):j+2], 0)
            result.append(int(np.count_nonzero(cells > 0)))
    return tuple(result)


def _model_domain(report):
    bounds = report.get('geographic_bounds')
    if (not isinstance(bounds, (tuple, list)) or len(bounds) != 4 or
            not all(type(x) in (float, int) and isfinite(x) for x in bounds)):
        raise ValueError('The modelling extent is missing. Check the spatial evidence for the basin.')
    west, south, east, north = bounds
    if west >= east or east-west > 180 or west < -180 or east > 180:
        raise ValueError('The basin crosses 180°, exceeds the longitude range or has a gap. Check the boundary. Parameter preparation requires a continuous longitude grid.')
    if not -90 <= south < north <= 90:
        raise ValueError('The latitude range for this basin is invalid.')
    outlet = (report.get('station') or {}).get('outlet') or {}
    candidates = [('model_interior', report.get('model_interior_point')),
                  ('outlet', [outlet.get('longitude'), outlet.get('latitude')] if outlet else None)]
    points = []
    for kind, xy in candidates:
        if xy is None:
            continue
        if (not isinstance(xy, (tuple, list)) or len(xy) != 2 or
                not all(type(x) in (float, int) and isfinite(x) for x in xy)
                or not west <= xy[0] <= east or not south <= xy[1] <= north):
            raise ValueError('Check the reference point or confirmed outlet against the modelling extent.')
        points.append((kind, *xy))
    if not points:
        raise ValueError('An interior basin reference point or confirmed outlet is required to check the local active-cell mask.')
    return list(bounds), tuple(points)


def verify_files(source, evidence):
    root = Path(source['root'])
    for kind in ('domain', 'params'):
        path = root/f"{source['region']}_{kind}.nc"
        try:
            current = _metadata(path)
        except OSError as error:
            raise ValueError(f'The VICGlobal file used in the plan, {path.name}, is unreadable. Verify it again.') from error
        if source['region'] != evidence['region'] or current != evidence['files'][kind]:
            raise ValueError(f'The VICGlobal file used in the plan, {path.name}, changed. Verify it again and regenerate the plan.')


def select_source(settings, comid, report):
    import numpy as np
    registry = registered_sources(settings)
    bounds, points = _model_domain(report)
    west, south, east, north = bounds
    partition = str(comid)[:2]
    hints = _partition_hints(settings)
    hint = hints.get(partition, hints.get(partition[0]))
    matches, covered = [], []
    # Check the hinted region first, but inspect other covering sources to detect genuine ambiguity.
    for region in sorted(registry, key=lambda name: (name != hint, name)):
        root = Path(registry[region])
        domain = root/f'{region}_domain.nc'
        params = root/f'{region}_params.nc'
        try:
            d = _metadata(domain)
            lat, lon = _axes(domain, d['size'], d['mtime_ns'])
            if (west < lon[0]-(lon[1]-lon[0])/2 or east > lon[-1]+(lon[-1]-lon[-2])/2 or
                    south < lat[0]-(lat[1]-lat[0])/2 or north > lat[-1]+(lat[-1]-lat[-2])/2):
                continue
            covered.append(region)
            positive = _support(domain, d['size'], d['mtime_ns'], points)
            if not all(positive):
                continue
            p = _metadata(params)
            a, b = _axes(params, p['size'], p['mtime_ns'])
            if not np.array_equal(lat, a) or not np.array_equal(lon, b):
                raise ValueError(f'{region} has inconsistent grid coordinates between the parameter file and domain.')
            evidence = dict(region=region, partition=partition, method='model_bounds_and_local_mask',
                            model_bounds=bounds, probes=[dict(kind=k, longitude=x, latitude=y, active_cells=n)
                                for (k,x,y),n in zip(points, positive)], files=dict(domain=d, params=p))
            verify_files(dict(region=region, root=root), evidence)
            matches.append(evidence)
        except (OSError, IndexError, KeyError, RuntimeError) as error:
            filename = Path(getattr(error, 'filename', '') or domain).name
            raise ValueError(f'VICGlobal {region} is missing or cannot verify {filename}. Check the regional files and coordinates/mask.') from error
    if len(matches) == 1:
        return matches[0]
    if matches:
        raise ValueError('Multiple VICGlobal regions support this basin ('+', '.join(v['region'] for v in matches)+'). Please review.')
    if covered:
        raise ValueError('Regions covering the basin extent ('+', '.join(covered)+') failed the local active-cell mask check. Please review.')
    raise ValueError('No single VICGlobal region covers the complete modelling extent. Check the basin boundary.')
