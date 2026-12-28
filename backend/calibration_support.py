"""Validated observation choices and configuration for shared calibration."""
from __future__ import annotations

import configparser
import csv
from datetime import date, timedelta
import hashlib
from pathlib import Path
import re
import sys

from scripts.calibration.observation_gate import MINIMUM_VALID_FRACTION, minimum_valid_fraction
from scripts.calibration.settings import ALGORITHMS, Parameter, candidate_parallelism, initial_population_size, minimum_evaluations, optimizer_options

PROJECT = Path(__file__).resolve().parent.parent
ROUTE_SOURCE = PROJECT / 'preprocessing/rvic_route_prep/src'
MAX_OBSERVATION_BYTES = 64 * 1024**2
MAX_EVALUATIONS = 100000
MIN_RESOURCE_COUNT = 1
CALIBRATION_RESOURCE_FIELDS = ('candidate_workers', 'model_threads', 'max_total_cores')


def calibration_resource_overrides(value):
    return {key: value[key] for key in CALIBRATION_RESOURCE_FIELDS if value.get(key) is not None}


def workbench_candidate_parallelism(value, settings):
    from request import DEFAULTS

    request = settings.get('input_preparation', {}).get('request', {})
    registered_threads = request.get('resources', {}).get('threads', DEFAULTS['threads'])
    return candidate_parallelism(value, value.get('model_threads', registered_threads))


def normalize_path(raw):
    if not isinstance(raw, str) or not raw.strip() or any(c in raw for c in '\r\n\0'):
        raise ValueError('Select a readable daily discharge CSV file.')
    raw = raw.strip()
    if re.match(r'^[A-Za-z]:[\\/]', raw):
        raw = '/mnt/' + raw[0].lower() + '/' + raw[3:].replace('\\', '/')
    if not Path(raw).is_absolute():
        raise ValueError('Enter an absolute WSL path or a Windows drive path for the discharge file.')
    return str(Path(raw).resolve())


def time_policy(value, period):
    cal = dict(start=value['calibration_start'], end=value['calibration_end'])
    val = (dict(start=value['validation_start'], end=value['validation_end'])
           if value['validation_start'] else None)
    ranges = [cal] + ([val] if val else [])
    first, last = min(x['start'] for x in ranges), max(x['end'] for x in ranges)
    return dict(purpose='calibration', calibration=cal, validation=val,
                evaluation=dict(start=first, end=last),
                warmup=dict(start=period['start'], end=str(date.fromisoformat(first)-timedelta(days=1))))


def normalize_calibration(value, period):
    keys = {'observation_source', 'observation_path', 'grdc_station_id',
            'calibration_start', 'calibration_end', 'validation_start', 'validation_end',
            'minimum_valid_fraction', 'algorithm', 'max_evaluations'}
    # Some saved requests include a source day convention. A CSV date alone
    # cannot establish that the observation day starts at midnight UTC.
    if not isinstance(value, dict) or set(value)-keys-{'day_timezone', 'parameter_overrides', *CALIBRATION_RESOURCE_FIELDS}:
        raise ValueError('The calibration configuration contains unsupported fields.')
    result = {key: value.get(key, '') for key in keys}
    if result['observation_source'] not in ('custom', 'grdc'):
        raise ValueError('Select custom discharge data or GRDC observations.')
    if result['observation_source'] == 'custom':
        zone = value.get('day_timezone')
        if isinstance(zone, str) and zone.strip() and zone.strip().lower() != 'unknown':
            result['day_timezone'] = zone.strip()
        result['observation_path'] = normalize_path(result['observation_path'])
        if Path(result['observation_path']).suffix.lower() != '.csv':
            raise ValueError('Custom daily discharge data must be a CSV file.')
        if result['grdc_station_id']:
            raise ValueError('A custom station must not use a GRDC station ID.')
    else:
        if not isinstance(result['grdc_station_id'], str) or not re.fullmatch(r'[0-9]{1,12}', result['grdc_station_id']):
            raise ValueError('Enter the GRDC station ID.')
        if result['observation_path']:
            raise ValueError('The local station catalogue determines the GRDC observation path.')
    for key in ('calibration_start', 'calibration_end', 'validation_start', 'validation_end'):
        raw = result[key]
        if key.startswith('validation_') and raw in ('', None):
            result[key] = ''
            continue
        if not isinstance(raw, str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', raw):
            raise ValueError('Enter both calibration dates. Both validation dates may be left blank.')
        date.fromisoformat(raw)
    if bool(result['validation_start']) != bool(result['validation_end']):
        raise ValueError('Enter both validation dates or leave both blank.')
    try:
        if 'minimum_valid_fraction' in value and type(value['minimum_valid_fraction']) not in (float, int):
            raise ValueError
        result['minimum_valid_fraction'] = minimum_valid_fraction(value)
    except (ValueError, OverflowError):
        raise ValueError('The minimum valid observation fraction must be greater than {exclusiveMinimum} and no greater than {maximum}.'.format(
            **MINIMUM_VALID_FRACTION)) from None
    overrides = value.get('parameter_overrides', {})
    if not isinstance(overrides, dict):
        raise ValueError('Group calibration parameter changes by parameter name in an object.')
    if 'algorithm' in value and not isinstance(value['algorithm'], str):
        raise ValueError('Select CMA-ES or SCE-UA.')
    scheme = calibration_scheme(overrides, algorithm=value.get('algorithm'))
    count = value.get('max_evaluations', scheme['max_evaluations'])
    minimum = scheme['minimum_evaluations']
    if type(count) is not int or not minimum <= count <= MAX_EVALUATIONS:
        raise ValueError(f'The maximum evaluation count must be an integer from {minimum} to {MAX_EVALUATIONS}.')
    result.update(algorithm=scheme['algorithm'], max_evaluations=count)
    resources = dict(candidate_workers=value.get('candidate_workers', scheme.get('candidate_workers', 1)),
                     model_threads=value.get('model_threads'), max_total_cores=value.get('max_total_cores'))
    for key, amount in resources.items():
        if amount is None and key != 'candidate_workers':
            continue
        if type(amount) is not int or amount < MIN_RESOURCE_COUNT:
            raise ValueError(f'{key} must be a positive integer.')
        result[key] = amount
    if 'model_threads' in result:
        candidate_parallelism(result, result['model_threads'])
    if overrides:
        result['parameter_overrides'] = {key: dict(fields) for key, fields in overrides.items()}
    if str(PROJECT/'scripts/orchestration') not in sys.path:
        sys.path.insert(0, str(PROJECT/'scripts/orchestration'))
    from contracts import temporal_contract
    temporal_contract(period, time_policy(result, period), 'calibrate')
    return result


def _sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            digest.update(block)
    return digest.hexdigest()


def _regular_source(path):
    path = Path(path)
    if not path.is_file() or path.stat().st_size > MAX_OBSERVATION_BYTES:
        raise ValueError('The discharge file is missing, is not a regular file, or exceeds 64 MiB.')
    return path


def grdc_source(value, settings):
    catalog = Path((settings or {}).get('grdc_stations', ''))
    if not catalog.is_file():
        raise ValueError('The local GRDC station catalogue has not been registered.')
    with catalog.open(encoding='utf-8-sig', newline='') as stream:
        matches = [row for row in csv.DictReader(stream) if row.get('grdc_no') == value['grdc_station_id']]
    if len(matches) != 1:
        raise ValueError('The GRDC station ID must match exactly one local catalogue entry.')
    row = matches[0]
    if row.get('metadata_conflict', '0') not in ('', '0'):
        raise ValueError('Resolve the conflicting metadata in the GRDC station catalogue first.')
    root = Path((settings or {}).get('grdc_data_root') or catalog.parent.parent).resolve()
    raw = row.get('daily_path', '').strip()
    if not raw:
        raise ValueError('No daily discharge file is registered for this GRDC station.')
    source = (root/raw).resolve()
    if root not in source.parents:
        raise ValueError('The GRDC observation file is outside the registered data directory.')
    return source, row, catalog.resolve(), root


def check_observations(value, period, settings=None, station=None):
    """Read observations first and return a bounded summary, never file contents."""
    result = dict(status='blocked', items=[], coverage={})
    try:
        calibration = normalize_calibration(value, period)
        check_station_binding(calibration, station)
        result['calibration'] = calibration
        if str(ROUTE_SOURCE) not in sys.path:
            sys.path.insert(0, str(ROUTE_SOURCE))
        if calibration['observation_source'] == 'custom':
            if not station:
                raise ValueError('Custom discharge data must be bound to an extracted custom station. Delineate the basin at the station coordinates first.')
            source = _regular_source(calibration['observation_path'])
            from rvic_route_prep.station_csv import read_station_csv
            before = _sha(source)
            records, metadata = read_station_csv(source)
            zone = calibration.get('day_timezone', 'unknown')
            utc_day = zone in ('UTC', 'Etc/UTC', 'Etc/GMT', 'GMT')
            info = dict(path=str(source), sha256=before, source='custom',
                        day_timezone='UTC' if utc_day else 'unknown', source_day_timezone=zone)
            metadata.update(day_boundary_status='declared_utc' if utc_day else 'unverified',
                            source_day_timezone=zone)
        else:
            from rvic_route_prep.grdc_temporal import read_daily
            source, row, catalog, root = grdc_source(calibration, settings)
            source = _regular_source(source)
            before = _sha(source)
            records, metadata = read_daily(source, calibration['grdc_station_id'])
            info = dict(path=str(source), sha256=before, source='grdc', station_id=calibration['grdc_station_id'],
                        catalog=str(catalog), catalog_sha256=_sha(catalog), data_root=str(root),
                        name=row.get('station_name', ''))
        if before != _sha(source):
            raise ValueError('The discharge file changed during the check. Check it again.')
        for name in ('calibration', 'validation'):
            start, end = calibration[name+'_start'], calibration[name+'_end']
            if not start:
                result['coverage'][name] = dict(status='not_configured', valid=0, total=0, fraction=None)
                continue
            a, b = date.fromisoformat(start), date.fromisoformat(end)
            total = (b-a).days+1
            sample = [row['value'] for day, row in records.items() if a <= day <= b and row['value'] is not None]
            fraction = len(sample)/total
            result['coverage'][name] = dict(valid=len(sample), total=total, fraction=fraction,
                                          valid_days=len(sample), total_days=total, valid_fraction=fraction)
            if name == 'calibration':
                if fraction < calibration['minimum_valid_fraction']:
                    raise ValueError(f"Calibration period: {len(sample)}/{total} valid days; coverage is below the configured fraction {calibration['minimum_valid_fraction']}.")
                if len(sample) < 2 or sum(sample) <= 0 or min(sample) == max(sample):
                    raise ValueError('KGE requires at least two days of valid discharge with nonzero variation and a positive mean.')
        result.update(status='ready', observation=info, metadata=metadata)
        coverage = result['coverage']['calibration']
        result['items'].append(dict(id='observations', label='Discharge data', status='ready',
            detail=f"Calibration period: {coverage['valid']}/{coverage['total']} valid days ({coverage['fraction']:.1%}); missing observations are not filled with zeros."))
    except (ValueError, RuntimeError, OSError, KeyError, TypeError) as error:
        result['items'].append(dict(id='observations', label='Discharge data', status='blocked', detail=str(error)))
    return result


def check_station_binding(value, station):
    bound = (station or {}).get('grdc_station_id')
    if bound and (value['observation_source'] != 'grdc' or value['grdc_station_id'] != str(bound)):
        raise ValueError('This record is linked to a GRDC station. Use its daily discharge series.')


def require_observations(target, settings):
    result = check_observations(target['calibration'], target['period'], settings, target.get('station'))
    if result['status'] != 'ready':
        raise ValueError('; '.join(item['detail'] for item in result['items']))
    return result['observation']


def verify_observation(info):
    if _sha(_regular_source(info['path'])) != info['sha256']:
        raise ValueError('The discharge file changed. Check it again and create a new plan.')
    if info.get('catalog') and _sha(info['catalog']) != info['catalog_sha256']:
        raise ValueError('The GRDC station catalogue changed. Create a new plan.')


def _calibration_template(overrides=None):
    cp = configparser.ConfigParser(interpolation=None)
    cp.read(PROJECT/'config/calibration/managed-point.defaults.ini')
    if not overrides:
        return cp
    alternatives = configparser.ConfigParser(interpolation=None)
    alternatives.read(PROJECT/'config/calibration/spotpy.example.ini')
    for name, changes in overrides.items():
        if not isinstance(name, str):
            raise ValueError('Calibration parameter names must be text.')
        section = 'parameter:' + name
        if not isinstance(changes, dict) or not changes or set(changes) - {'lower', 'upper', 'enabled'}:
            raise ValueError(f'{name} only accepts changes to lower, upper, and enabled.')
        if section not in cp:
            if section not in alternatives:
                raise ValueError(f'No calibratable parameter is registered: {name}')
            cp[section] = alternatives[section]
        for field, value in changes.items():
            if field == 'enabled':
                if type(value) is not bool:
                    raise ValueError(f'{name}.enabled must be a boolean.')
            elif type(value) not in (int, float):
                raise ValueError(f'{name}.{field} must be a finite number.')
            cp[section][field] = str(value)
        parameter = cp[section]
        Parameter(name, parameter['variable'], parameter.getfloat('lower'), parameter.getfloat('upper'),
                  parameter.getint('layer', fallback=None), parameter.get('mode', 'value'),
                  parameter.getint('root_zone', fallback=None)).validate()
    if not any(cp[section].getboolean('enabled', fallback=True)
               for section in cp.sections() if section.startswith('parameter:')):
        raise ValueError('Enable at least one calibration parameter.')
    return cp


def calibration_scheme(overrides=None, *, algorithm=None):
    cp = _calibration_template(overrides)
    parameters = {}
    for section in cp.sections():
        if section.startswith('parameter:'):
            parameter = cp[section]
            if parameter.getboolean('enabled', fallback=True):
                parameters[section.removeprefix('parameter:')] = dict(lower=parameter.getfloat('lower'),
                                                                       upper=parameter.getfloat('upper'))
    if algorithm is not None:
        cp['optimizer']['algorithm'] = algorithm
    optimizer = optimizer_options(cp['optimizer'], len(parameters))
    return dict(parameters=parameters, **optimizer, objective='1-KGE_2009',
                initial_population_size=initial_population_size(optimizer, len(parameters)),
                minimum_evaluations=minimum_evaluations(optimizer, len(parameters)))


def calibration_capabilities():
    scheme = calibration_scheme()
    scheme['algorithms'] = {}
    for name, label in ALGORITHMS.items():
        bounds = calibration_scheme(algorithm=name)
        scheme['algorithms'][name] = dict(label=label, initial_population_size=bounds['initial_population_size'],
                                          minimum_evaluations=bounds['minimum_evaluations'])
    scheme['max_evaluations_limit'] = MAX_EVALUATIONS
    scheme['candidate_parallelism'] = dict(default_workers=scheme['candidate_workers'], model_threads=None,
                                          minimum=MIN_RESOURCE_COUNT)
    scheme['minimum_valid_fraction'] = dict(MINIMUM_VALID_FRACTION)
    return scheme


def calibration_profile(value, output):
    cp = _calibration_template(value.get('parameter_overrides'))
    # The input here is a saved plan, where an absent algorithm denotes legacy SCE-UA.
    cp['optimizer'].update(algorithm=value.get('algorithm', 'sceua'), max_evaluations=str(value['max_evaluations']))
    cp['optimizer']['candidate_workers'] = str(value.get('candidate_workers', 1))
    if value.get('max_total_cores') is not None:
        cp['optimizer']['max_total_cores'] = str(value['max_total_cores'])
    else:
        cp['optimizer'].pop('max_total_cores', None)
    cp['storage']['archive_dir'] = str(Path(output)/'archive')
    return cp


def grdc_profile(value, info, *, station=None, accepted_outlet_path=None):
    cp = configparser.ConfigParser(interpolation=None)
    cp.read(PROJECT/'preprocessing/rvic_route_prep/configs/grdc_spatial.ini')
    cp['grdc'].update(stations=info['catalog'], station_ids=value['grdc_station_id'])
    cp['temporal'] = dict(data_root=info['data_root'], **{key: str(value[key]) for key in
        ('calibration_start', 'calibration_end', 'validation_start', 'validation_end', 'minimum_valid_fraction')})
    if station is not None:
        from backend.codex_bridge import write_private
        if accepted_outlet_path is None:
            raise ValueError('A GRDC check for a delineated station requires a separate outlet binding file.')
        path = Path(accepted_outlet_path).resolve()
        write_private(path, dict(schema_version=1, kind='grdc_accepted_outlet',
            grdc_station_id=value['grdc_station_id'],
            catalog=dict(path=info['catalog'], sha256=info['catalog_sha256']), station=station))
        cp['grdc']['accepted_outlet'] = str(path)
    return cp


def prepare_grdc_request(record, request_path):
    """Extend newly prepared local profiles, leaving the source registry untouched."""
    import json
    from backend.codex_bridge import write_private
    from request import write_ini
    raw = json.loads(Path(request_path).read_text())
    source_registry = Path(raw['registry'])
    registry = json.loads(source_registry.read_text())
    registry['runtime']['calibration_python'] = record['calibration_python']
    folder = Path(record['config']).parent
    value, info = record['contract']['calibration'], record['observation']
    grdc = grdc_profile(value, info)
    cp = calibration_profile(value, record['output_dir'])
    cp.remove_section('observations')
    cp['calibration'] = dict(output_dir='', simulation_config='', station_id=value['grdc_station_id'],
                             grdc_check='', station_parameters='')
    for name, profile in (('grdc', grdc), ('calibration', cp)):
        dest = folder/(name+'.ini')
        write_ini(dest, profile)
        registry['basins'][str(record['contract']['comid'])][name] = str(dest)
    registry['data_versions']['grdc'] = 'local_catalog_'+info['catalog_sha256']
    registry_path = folder/'calibration-registry.json'
    write_private(registry_path, registry)
    raw.update(task='calibrate', registry=str(registry_path),
               time_policy=time_policy(value, record['contract']['period']), execution_policy={'checks': 'full'},
               calibration=dict(station_id=value['grdc_station_id'], missing_observations='block',
                                algorithm=cp['optimizer']['algorithm'],
                                archive_root=str(Path(record['output_dir'])/'archive'),
                                **calibration_resource_overrides(value)))
    path = folder/'calibration-request.json'
    write_private(path, raw)
    return str(path)
