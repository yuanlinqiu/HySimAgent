"""Bind evaluation choices to explicit configuration and observation files."""
from __future__ import annotations

from datetime import date, timedelta
import hashlib
from pathlib import Path
import re
import sys

PROJECT = Path(__file__).resolve().parent.parent
MAX_CONFIG_BYTES = 1024**2
MAX_OBSERVATION_BYTES = 64 * 1024**2


def _api():
    workflow = str(PROJECT/'scripts/workflow')
    if workflow not in sys.path:
        sys.path.insert(0, workflow)
    import flow_evaluation
    return flow_evaluation


def _path(value):
    if not isinstance(value, dict) or set(value) != {'config'}:
        raise ValueError('The evaluation configuration must contain only the config path.')
    raw = value['config']
    if not isinstance(raw, str) or not raw.strip() or any(c in raw for c in '\r\n\0'):
        raise ValueError('Provide the absolute path to the evaluation configuration JSON.')
    raw = raw.strip()
    if re.match(r'^[A-Za-z]:[\\/]', raw):
        raw = '/mnt/' + raw[0].lower() + '/' + raw[3:].replace('\\', '/')
    path = Path(raw)
    if not path.is_absolute():
        raise ValueError('The evaluation configuration must use an absolute WSL path or a Windows drive-letter path.')
    path = path.resolve()
    if path.suffix.lower() != '.json' or not path.is_file() or path.stat().st_size > MAX_CONFIG_BYTES:
        raise ValueError('The evaluation configuration must be a readable JSON file no larger than 1 MiB.')
    return str(path)


def time_policy(config, period):
    first = min(value['start'] for value in config['periods'])
    last = max(value['end'] for value in config['periods'])
    if first <= period['start']:
        raise ValueError('The first evaluation day must be after the simulation start date, with at least one calendar year of warm-up.')
    policy = dict(purpose='evaluation', evaluation=dict(start=first, end=last),
                  warmup=dict(start=period['start'], end=str(date.fromisoformat(first)-timedelta(days=1))))
    orchestration = str(PROJECT/'scripts/orchestration')
    if orchestration not in sys.path:
        sys.path.insert(0, orchestration)
    from contracts import temporal_contract
    temporal_contract(period, policy, 'simulate')
    if config.get('warmup') is not None and config['warmup'] != policy['warmup']:
        raise ValueError('The warmup period in the evaluation JSON must run from the simulation start through the day before evaluation begins.')
    return policy


def configuration(value, period, comid, station=None):
    config = _api().load_config(_path(value))
    target = config['station']
    if station:
        identity = station.get('id')
        if not isinstance(identity, str) or not identity:
            raise ValueError('The extraction record is missing an accepted station identity.')
        expected = identity + '_OUTLET'
        bound = station.get('grdc_station_id')
        if bound:
            if target['source'] != 'grdc' or target['id'] != str(bound):
                raise ValueError('Evaluation observations must correspond to the GRDC station bound to the extraction record.')
        elif target['source'] != 'custom' or target['id'] != identity:
            raise ValueError('Evaluation observations must correspond to the current independent station identity.')
    else:
        expected = 'merit' + str(comid) + '_OUTLET'
    if target['outlet'] != expected:
        raise ValueError('The evaluation outlet must exactly match the current routing location: ' + expected)
    time_policy(config, period)
    return config


def normalize_evaluation(value, period, comid, station=None):
    config = configuration(value, period, comid, station)
    return {'config': config['config_path']}


def preview_evaluation(value):
    """Read the scoring contract and exact configuration hash for confirmation."""
    return _api().load_config(_path(value))


def _sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            digest.update(block)
    return digest.hexdigest()


def require_evaluation(target):
    """Validate source format and seal the files before creating a run plan."""
    config = configuration(target['evaluation'], target['period'], target['comid'], target.get('station'))
    api = _api()
    source = Path(config['station']['observations'])
    if source.stat().st_size > MAX_OBSERVATION_BYTES:
        raise ValueError('The evaluation observation file exceeds 64 MiB.')
    inputs = {str(path): _sha(path) for path in api.input_paths(config)}
    records, _ = api.read_observations(config)
    if inputs != {str(path): _sha(path) for path in inputs}:
        raise ValueError('Evaluation inputs changed during the check. Check them again.')
    coverage = {}
    for period in config['periods']:
        start, end = date.fromisoformat(period['start']), date.fromisoformat(period['end'])
        total = (end-start).days+1
        valid = sum(start <= day <= end and row['value'] is not None for day, row in records.items())
        coverage[period['name']] = dict(valid=valid, total=total, fraction=valid/total)
    return dict(config=config['config_path'], inputs=inputs,
                time_policy=time_policy(config, target['period']), coverage=coverage,
                spatial_support='registered_point_identity' if target.get('station') else
                                'explicit_parent_outlet_binding_not_spatially_verified')


def verify_evaluation(info):
    for path, expected in info['inputs'].items():
        if not Path(path).is_file() or _sha(path) != expected:
            raise ValueError('The evaluation configuration or observation file changed. Check again and create a new plan.')


def check_evaluation(value, period, comid, station=None):
    result = dict(status='blocked', items=[], coverage={})
    try:
        target = dict(evaluation=value, period=period, comid=comid, station=station)
        info = require_evaluation(target)
        result.update(status='ready', coverage=info['coverage'])
        for name, coverage in info['coverage'].items():
            result['items'].append(dict(label='Evaluation observations: '+name, status='ready',
                detail=f"{coverage['valid']}/{coverage['total']} valid days ({coverage['fraction']:.1%}); metrics with insufficient coverage will be marked as not computable."))
        if not station:
            result['items'].append(dict(label='Observation location', status='ready',
                detail='Explicitly bound to the reach outlet; spatial consistency between the observation station and this outlet has not been separately verified.'))
    except (ValueError, RuntimeError, OSError, KeyError, TypeError) as error:
        result['items'].append(dict(label='Evaluation configuration', status='blocked', detail=str(error)))
    return result
