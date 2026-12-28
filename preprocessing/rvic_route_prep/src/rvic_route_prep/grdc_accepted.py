"""Bind GRDC checks to an already accepted, fingerprinted native D8 outlet."""
import json
import math
from pathlib import Path

from .custom_routing import _accepted_manifest, _verify_records
from .grdc_spatial import GEOD
from .utils import BuildError, _sha256


def accepted_outlet(path, catalog, row, config, network, policy):
    """Verify the existing selection; the caller still checks parent suitability."""
    from .grdc_workflow import fingerprint

    path = Path(path).resolve()
    binding = json.loads(path.read_text())
    if (binding.get('schema_version') != 1 or binding.get('kind') != 'grdc_accepted_outlet'
            or binding.get('grdc_station_id') != row['grdc_no']):
        raise BuildError('Accepted outlet belongs to a different GRDC station')
    _verify_records(binding.get('catalog', {}))
    if Path(binding['catalog']['path']).resolve() != catalog.resolve():
        raise BuildError('Accepted outlet uses a different GRDC catalogue')
    station = binding['station']
    if station.get('grdc_station_id', row['grdc_no']) != row['grdc_no']:
        raise BuildError('Accepted outlet belongs to a different GRDC station')
    manifest_path = Path(station['manifest']).resolve()
    if _sha256(manifest_path) != station['manifest_sha256']:
        raise BuildError('Accepted outlet delineation changed; extract a new station')
    _, manifest, artifacts = _accepted_manifest(manifest_path)
    selected = manifest['handoff']['snapped_outlet']
    if (manifest['handoff']['station_id'] != station['id']
            or any(selected.get(key) != value for key, value in station['outlet'].items())):
        raise BuildError('Accepted outlet differs from its station delineation')
    source = manifest['request']['source']
    if config.source_version != source['version'] or config.encoding != source['encoding']:
        raise BuildError('Accepted outlet native source version or encoding differs from parent')
    direct = all(Path(source[key]).resolve() == getattr(config, key).resolve()
                 and source.get(key+'_pattern', '**/*.tif') == getattr(config, key+'_pattern')
                 for key in ('direction', 'upstream_area')) and config.area_units == source['area_units']
    prepared = (config.direction.resolve() == artifacts['native_direction.tif']
                and config.upstream_area.resolve() == artifacts['native_upstream_area.tif']
                and config.area_units == 'km2')
    if not (direct or prepared):
        raise BuildError('Parent native sources differ from the accepted outlet sources or verified snapshots')

    records = [fingerprint(path, True), fingerprint(manifest_path, True)]
    def remember(value):
        if isinstance(value, dict):
            if 'path' in value and 'sha256' in value:
                records.append(fingerprint(Path(value['path']), True))
            elif {'path', 'size_bytes', 'mtime_ns'} <= value.keys():
                current = fingerprint(Path(value['path']))
                if any(current[key] != value[key] for key in ('size_bytes', 'mtime_ns')):
                    raise BuildError('Accepted outlet source changed: ' + value['path'])
                records.append(current)
            for child in value.values():
                remember(child)
        elif isinstance(value, list):
            for child in value:
                remember(child)
    remember([manifest['inputs'], manifest['artifacts']])
    model = station.get('model_domain')
    if model:
        if model.get('kind') != 'merit_unit_upstream' or str(model['comid']) != config.boundary_id:
            raise BuildError('Accepted outlet MERIT parent identity changed')
        for name, configured in [('geometry', config.boundary), ('reach', config.outlet_reach)]:
            evidence = dict(path=model[name], sha256=model[name+'_sha256'])
            _verify_records(evidence)
            if Path(model[name]).resolve() != configured.resolve():
                raise BuildError('Accepted outlet MERIT parent geometry or selected reach changed')
            records.append(fingerprint(configured, True))

    lon, lat = float(row['longitude']), float(row['latitude'])
    if station.get('grdc_station_id'):
        requested = station.get('requested', [])
        if len(requested) != 2 or any(abs(float(a)-b) > 1e-6 for a, b in zip(requested, (lon, lat))):
            raise BuildError('Accepted GRDC station catalogue coordinates changed')
    radius = float(manifest['request']['delineation']['snap_radius_m'])
    if not math.isfinite(radius) or radius <= 0:
        raise BuildError('Accepted outlet has an invalid original snap radius')
    pixel = network.pixel(selected['longitude'], selected['latitude'])
    if (not network.inside(pixel) or not network.valid[pixel] or not network.area_valid[pixel]
            or not math.isfinite(float(network.area[pixel])) or network.area[pixel] <= 0):
        raise BuildError('Accepted outlet is outside valid parent native data')
    x, y = network.coordinates(pixel)
    if (abs(x-selected['longitude']) > 1e-10 or abs(y-selected['latitude']) > 1e-10
            or int(network.direction[pixel]) != selected['original_d8_code']
            or not math.isclose(float(network.area[pixel]), selected['upstream_area_km2'], rel_tol=1e-6, abs_tol=1e-8)):
        raise BuildError('Accepted outlet native pixel or source values differ from parent')
    distance = float(GEOD.inv(lon, lat, x, y)[2])
    # A catalogue-bound web point used this radius around its catalogue
    # coordinate. Other accepted points (including a reach outlet locked with
    # a technical 1 m radius) use the ordinary GRDC radius for this comparison.
    limit = min(radius, policy.snap_radius_m) if station.get('grdc_station_id') else policy.snap_radius_m
    if distance > limit + .01:
        raise BuildError('Accepted outlet exceeds the GRDC or original station snap radius')
    error = abs(float(network.area[pixel])/float(row['catchment_area_km2'])-1)
    if error > policy.maximum_snap_area_relative_error:
        raise BuildError('Accepted outlet does not satisfy the GRDC reported-area tolerance')
    candidate = dict(pixel=list(pixel), longitude=x, latitude=y, distance_m=distance,
        upstream_area_km2=float(network.area[pixel]), area_relative_error=error)
    return dict(status='snapped', selected=candidate, candidates=[candidate], candidate_groups=1,
        selection='accepted_native_outlet', accepted_outlet=str(path)), records
