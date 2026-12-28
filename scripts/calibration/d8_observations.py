"""Bind independent daily observations to an already accepted native D8 basin.

This adapter consumes the producer's real delineation and routing manifests;
it never manufactures a MERIT selection or moves the accepted outlet.
"""
from pathlib import Path
import hashlib
import json
import re

from observations import sha256

ROOT = Path(__file__).resolve().parents[2]
ROUTE = ROOT/'preprocessing/rvic_route_prep/src/rvic_route_prep'


def verify_records(value, paths):
    if isinstance(value, dict):
        if 'path' in value and 'sha256' in value:
            path = Path(value['path'])
            if not path.is_absolute() or sha256(path) != value['sha256']:
                raise ValueError('D8 station input or artifact changed: ' + str(path))
            paths.append(path)
        for child in value.values():
            verify_records(child, paths)
    elif isinstance(value, list):
        for child in value:
            verify_records(child, paths)


def implementation(manifest, paths):
    if not manifest.get('implementation'):
        raise ValueError('D8 product requires implementation fingerprints')
    for name, checksum in manifest['implementation'].items():
        if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9_]+\.py', name):
            raise ValueError('Invalid D8 implementation fingerprint')
        path = ROUTE/name
        if sha256(path) != checksum:
            raise ValueError('D8 producer changed; prepare a new station attempt')
        paths.append(path)


def select_d8_station(binding_path, station_id):
    path = Path(binding_path).resolve()
    binding = json.loads(path.read_text())
    if (binding.get('schema_version') != 1 or binding.get('kind') != 'custom_d8_observations'
            or binding.get('station_id') != station_id or binding.get('station_source') != 'custom'):
        raise ValueError('D8 observations belong to a different station or source')
    paths = [path, Path(__file__)]
    verify_records(binding, paths)
    delineation = json.loads(Path(binding['delineation']['path']).read_text())
    if (delineation.get('status') != 'delineated' or delineation.get('handoff', {}).get('station_id') != station_id
            or delineation['handoff'].get('basin_source') != 'custom_station_d8'):
        raise ValueError('An accepted native D8 delineation is required')
    if hashlib.sha256(json.dumps(delineation['request'], sort_keys=True).encode()).hexdigest() != delineation.get('request_digest'):
        raise ValueError('D8 delineation request changed')
    for key in ('inputs', 'artifacts'):
        if not delineation.get(key):
            raise ValueError('D8 delineation lacks input/product fingerprints')
        verify_records(delineation[key], paths)
    implementation(delineation, paths)
    info = binding['observations']
    calendar_pairing = (info.get('source') == 'custom' and info.get('day_timezone') == 'unknown'
                        and info.get('model_day_timezone') == 'UTC'
                        and info.get('day_alignment') == 'source_calendar_date_no_timezone_shift')
    if info.get('day_timezone') != 'UTC' and not calendar_pairing:
        raise ValueError('D8 custom observations require explicit UTC daily means')
    station = dict(station_id=station_id, station_source='custom',
                   snap={'selected': delineation['handoff']['snapped_outlet']}, observations=info)
    return binding, station, paths


def configure_d8_routing(settings, station, rvic):
    """Check the producer's native outlet and complete upstream domain before reuse."""
    binding, historical, paths = select_d8_station(settings.custom_station, settings.station_id)
    wrapper_path = Path(binding['routing']['path']).resolve()
    if settings.station_parameters is None or settings.station_parameters.resolve() != wrapper_path.parent:
        raise ValueError('D8 station_parameters differs from its observation binding')
    wrapper = json.loads(wrapper_path.read_text())
    handoff = wrapper.get('handoff', {})
    if (wrapper.get('status') != 'parameters_validated' or wrapper.get('basin_source') != 'custom_station_d8'
            or handoff.get('station_id') != settings.station_id
            or handoff.get('snapped_outlet') != station['snap']['selected']
            or historical['snap']['selected'] != station['snap']['selected']):
        raise ValueError('D8 routing differs from the accepted station outlet')
    if wrapper.get('inputs', {}).get('delineation_manifest') != binding['delineation']:
        raise ValueError('D8 routing used a different delineation manifest')
    verify_records(wrapper.get('inputs', {}), paths)
    verify_records(wrapper.get('artifacts', {}), paths)
    verify_records(wrapper.get('parent_provenance', {}), paths)
    implementation(wrapper, paths)
    parent = Path(handoff['routing_manifest']).parent
    product = json.loads(Path(handoff['routing_manifest']).read_text())
    if product.get('status') != 'parameters_validated' or product.get('rvic', {}).get('status') != 'passed':
        raise ValueError('D8 station routing parameters were not validated')
    for group in ('artifacts',):
        for name, checksum in product[group].items():
            artifact = (parent/name).resolve()
            if parent.resolve() not in artifact.parents or checksum is None or sha256(artifact) != checksum:
                raise ValueError('D8 routing artifact changed: ' + name)
            paths.append(artifact)
    for name, checksum in product['rvic']['artifacts'].items():
        artifact = (parent/name).resolve()
        if parent.resolve() not in artifact.parents or checksum is None or sha256(artifact) != checksum:
            raise ValueError('D8 RVIC product changed: ' + name)
        paths.append(artifact)
    stations = parent/'inputs/Station.csv'
    import checks
    if checks.stations(stations) != [settings.station_id+'_OUTLET']:
        raise ValueError('D8 calibration requires exactly its accepted station outlet')
    for key in ('domain', 'rvic_parameters'):
        if Path(handoff[key]).resolve() not in {p.resolve() for p in paths}:
            raise ValueError('D8 routing handoff lies outside verified artifacts')
    rvic.update(domain=handoff['domain'], parameter_file=handoff['rvic_parameters'],
                stations=str(stations))
    required = ('model_routing_manifest', 'model_routing_config', 'model_domain')
    if any(key in handoff for key in required):
        # The selected pixel keeps its own validated kernel, while VIC covers
        # the complete MERIT parent. Never substitute the parent outlet kernel.
        verified = {p.resolve() for p in paths}
        if (wrapper.get('domain_scope') != 'subset'
                or wrapper.get('rvic_validation', {}).get('status') != 'passed'
                or any(not handoff.get(key) or Path(handoff[key]).resolve() not in verified for key in required)):
            raise ValueError('D8 MERIT parent requires verified domain, configuration and aligned station parameters')
        model = Path(handoff['model_routing_manifest']).resolve().parent
        if Path(handoff['model_domain']).resolve() != (model/'outputs/domain.nc').resolve():
            raise ValueError('D8 MERIT model domain differs from its accepted parent')
        rvic['domain_scope'] = 'subset'
        return model, paths
    return parent, paths
