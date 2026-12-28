"""Resolve a portable task and registered input profiles without model imports."""
from __future__ import annotations

import configparser
from copy import deepcopy
from datetime import date, timedelta
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shlex
import sys
import csv
import tarfile
import xml.etree.ElementTree as ET

from contracts import temporal_contract
from engine_json import ensure_writable_output, read_config_json
from storage_registration import STORAGE_CONFIG, load_storage, storage_subdirectory

ROOT = Path(__file__).resolve().parents[2]
PROJECT_SOURCE = str(ROOT)
sys.path.insert(0, str(ROOT / 'preprocessing/met_forcing_prep/src'))
from met_forcing_prep import annual_layout

STAGES = ('routing', 'parameters', 'meteorology', 'forcing', 'simulation', 'evaluation')
DEPENDENCIES = {'routing': [], 'parameters': ['routing'], 'meteorology': ['routing'],
                'forcing': ['routing', 'parameters', 'meteorology'],
                'grdc': ['routing'], 'station_routing': ['routing', 'grdc'],
                'simulation': ['routing', 'parameters', 'forcing'],
                'calibration': ['routing', 'parameters', 'forcing', 'grdc', 'station_routing'],
                'evaluation': ['simulation']}


def stage_graph(request):
    names = ['routing']
    if request.get('station') or request['task'] == 'calibrate':
        names += ['grdc', 'station_routing']
    names.append('parameters')
    if request['forcing']['mode'] == 'run':
        names.append('meteorology')
    names.append('forcing')
    names += ['calibration', 'evaluation'] if request['task'] == 'calibrate' else ['simulation', 'evaluation']
    graph = {k: [d for d in DEPENDENCIES[k] if d in names] for k in names}
    if request.get('station') and request['task'] == 'simulate':
        graph['simulation'].append('station_routing')
    if request.get('station') and request['task'] == 'simulate':
        graph['evaluation'].append('station_routing')
    if request['task'] == 'calibrate':
        graph['evaluation'] = ['calibration']
    return graph


def execution_batches(request):
    """Overlap only the independent preprocessing pair in normal simulations."""
    graph = stage_graph(request)
    parallel = request['task'] == 'simulate' and 'meteorology' in graph
    batches = []
    for stage in graph:
        if parallel and stage == 'parameters':
            batches.append(['parameters', 'meteorology'])
        elif not (parallel and stage == 'meteorology'):
            batches.append([stage])
    return batches

MODULES = {'routing': 'rvic_route_prep', 'parameters': 'vic_parameter_prep',
           'meteorology': 'met_forcing_prep'}
PROFILE_PATHS = {
    'routing': {'basin': ['path'], 'source': ['direction', 'upstream_area'],
                'outlet': ['reach'], 'rvic': ['uh_box']},
    'parameters': {'paths': ['source_parameters', 'source_domain'], 'snow_bands': ['dem_root']},
    'meteorology': {'source': ['root'], 'paths': ['elevation_root']},
}
PROFILE_MANAGED_FIELDS = {'case': ['id', 'run_id', 'output_root', 'grid_id'],
                          'paths': ['output_root', 'target_grid', 'domain', 'promote_root'],
                          'period': ['start', 'end']}
DEFAULTS = {'threads': 1, 'min_free_gb': 5, 'command_timeout_seconds': 86400,
            'max_task_gb': 20, 'max_file_gb': 5, 'max_log_mb': 64,
            'max_task_seconds': 604800, 'max_memory_gb': 4, 'check_interval_seconds': 1,
            'max_archive_gb': 100}


class RequestError(ValueError):
    pass


class TaskBlocked(RequestError):
    pass


def validate_station_target(station):
    require(isinstance(station, dict) and set(station) == {'source', 'station_id'},
            'station requires exactly source and station_id')
    require(station['source'] == 'grdc', 'station.source must be grdc')
    require(isinstance(station['station_id'], str) and bool(re.fullmatch(r'[0-9]+', station['station_id'])),
            'station.station_id must be an explicit numeric GRDC string')


def grdc_station_id(request):
    return (request['station'] if request.get('station') else request['calibration'])['station_id']


def routing_target(request):
    """Describe the VIC extent separately from the discharge sampling target."""
    # Historical task receipts can still identify an independent station.
    station = request.get('custom_station') or request.get('station')
    if station is None and request['task'] == 'calibrate':
        station = request['calibration']
    target = dict(vic_parent_comid=request['comid'], vic_extent='complete_parent_basin',
                  rvic_extent='station_upstream_on_parent_grid' if station else 'complete_parent_basin',
                  sampling='snapped_station' if station else 'merit_reach_outlet')
    if station:
        target.update(station_source='custom' if request.get('custom_station') else 'grdc',
                      station_id=station['station_id'])
    return target


def meteorology_source_patterns(source):
    """Resolve registered source layouts without importing model environments."""
    dataset = source.get('dataset', 'era5land')
    mode = source.get('temporal_mode', 'hourly')
    require(dataset in ('era5land', 'mswep_mswx') and mode in ('hourly', 'daily'),
            'Meteorology requires ERA5-Land or daily MSWEP/MSWX')
    if dataset == 'mswep_mswx':
        require(mode == 'daily', 'MSWEP/MSWX requires temporal_mode=daily')
        require(source.get('time_basis', 'utc') == 'utc' and str(source.get('day_boundary_hour', 0)) == '0',
                'MSWEP/MSWX requires time_basis=utc and day_boundary_hour=0')
        require(str(source.get('allow_metadata_override', 'false')).lower() in ('false', 'no', '0'),
                'MSWEP/MSWX requires allow_metadata_override=false')
        require(source.get('gap_fill', 'error') == 'error', 'MSWEP/MSWX requires gap_fill=error')
        require(source.get('spatial_method', 'nearest') in ('exact', 'nearest'),
                'MSWEP/MSWX spatial_method must be exact or nearest')
    precipitation = 'daily_total' if mode == 'daily' else 'forecast_accumulated'
    require(source.get('precipitation_mode') == precipitation,
            f'Meteorology {mode} requires precipitation_mode={precipitation}')
    if dataset == 'mswep_mswx':
        require(source.get('file_layout') in ('yearly','daily'), 'MSWEP/MSWX requires explicit file_layout; project default is yearly')
    layout = source.get('file_layout', 'daily')
    if dataset == 'mswep_mswx' and layout == 'yearly':
        try:
            annual_layout.validate(source)
        except ValueError as error:
            raise RequestError(str(error)) from error
        return dict(annual_layout.PATTERNS)
    require(layout == 'daily' and not source.get('mswx_root'),
            'Use file_layout=yearly with two roots for annual MSWEP/MSWX files')
    variables = ('tp', 'tmin', 'tmax', 'wind') if mode == 'daily' else ('tp', 't2m', 'u10', 'v10')
    patterns = {}
    for variable in variables:
        if dataset == 'mswep_mswx':
            require(variable + '_file_pattern' in source, 'MSWEP/MSWX requires ' + variable + '_file_pattern')
        pattern = source.get(variable + '_file_pattern', source.get('file_pattern')) if mode == 'daily' else source.get('file_pattern')
        require(isinstance(pattern, str) and bool(pattern.strip()), 'Meteorology requires a source file_pattern')
        try:
            fields = dict(variable=variable, year=2000, month=1)
            if dataset == 'mswep_mswx':
                fields.update(day=1, doy=1)
            sample = Path(pattern.format(**fields))
        except (KeyError, ValueError, IndexError) as exc:
            raise RequestError('Invalid meteorology file_pattern placeholders') from exc
        require(not sample.is_absolute() and '..' not in sample.parts,
                'Meteorology file_pattern must remain below source.root')
        if dataset == 'mswep_mswx':
            role = {'tmin': 'Tmin', 'tmax': 'Tmax', 'wind': 'Wind'}.get(variable)
            suffix = ('MSWX', 'V100', 'Past', role, 'Daily') if role else ('MSWEP', 'V280', 'Past', 'Daily')
            require((Path(source.get('root', '.'))/sample).parent.parts[-len(suffix):] == suffix,
                    f'MSWEP/MSWX {variable} must preserve its native {"/".join(suffix)} directory')
        patterns[variable] = pattern
    if mode != 'daily':
        require(not any(name + '_file_pattern' in source for name in ('tp', 'tmin', 'tmax', 'wind')),
                'Per-variable file patterns require temporal_mode=daily')
    return patterns


def check_meteorology_versions(source, versions):
    if source.get('dataset') != 'mswep_mswx':
        return
    aliases={'mswep': {'v280','280','v2.8','2.8','v2.8.0','2.8.0'},
             'mswx': {'v100','100','v1.0','1.0','v1.0.0','1.0.0'}}
    for product, accepted in aliases.items():
        # Registration labels may include notes but must explicitly contain the release required by the product contract.
        for value in (source.get(product+'_version'), versions.get(product)):
            if value is None:
                continue
            tokens=set(re.sub(r'[^a-z0-9.]+',' ',str(value).lower()).split())
            require(bool(tokens & accepted), 'Meteorology version does not match product contract: '+product)

def meteorology_version_keys(source):
    return ('mswep', 'mswx') if source.get('dataset') == 'mswep_mswx' else ('era5land',)


def annual_meteorology_files(source, first_year, last_year):
    precip_root = Path(source['root']).resolve()
    mswx_root = Path(source['mswx_root']).resolve()
    for year in range(first_year, last_year + 1):
        for role, path in annual_layout.paths(precip_root, mswx_root, year).items():
            require(path.resolve() == path, 'Annual MSWEP/MSWX file must not be a symlink alias: ' + str(path))
            yield year, role, path


def check_meteorology_output_paths(source, *paths):
    """Keep the shared MSWEP/MSWX source and W drive read-only, including aliases."""
    for path in paths:
        if path:
            ensure_writable_output(path)
            target = Path(path).resolve()
            if source.get('dataset') == 'mswep_mswx':
                for root in (source['root'], source.get('mswx_root')):
                    require(not root or not target.is_relative_to(Path(root).resolve()),
                            'MSWEP/MSWX outputs must remain outside the read-only source root and W drive: ' + str(target))


def read_json(path):
    return json.loads(Path(path).read_text())


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def resolve(value, base):
    if not isinstance(value, str) or not value.strip():
        raise RequestError('An explicit nonempty path is required')
    expanded = os.path.expandvars(os.path.expanduser(value))
    if '$' in expanded:
        raise RequestError('Unresolved environment variable in path: ' + value)
    p = Path(expanded)
    return str((p if p.is_absolute() else Path(base) / p).resolve())


def ini(path):
    cp = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=('#',))
    cp.optionxform = str
    with open(path) as f:
        cp.read_file(f)
    return {s: dict(cp[s]) for s in cp.sections()}


def write_ini(path, settings):
    cp = configparser.ConfigParser(interpolation=None)
    cp.optionxform = str
    cp.read_dict(settings)
    with Path(path).open('w') as f:
        cp.write(f)


def require(condition, message):
    if not condition:
        raise RequestError(message)


def evaluation_api():
    """Load configuration-only helpers without importing model dependencies."""
    workflow = str(Path(__file__).resolve().parents[1] / 'workflow')
    if workflow not in sys.path:
        sys.path.insert(0, workflow)
    import flow_evaluation
    return flow_evaluation


def normalize_analysis(value, base, task, policy, comid, *, station=None):
    require(isinstance(value, dict) and set(value) == {'evaluation_config'},
            'analysis requires exactly evaluation_config')
    require(task == 'simulate' and policy['purpose'] == 'evaluation',
            'analysis requires task=simulate and time_policy.purpose=evaluation')
    path = resolve(value['evaluation_config'], base)
    config = evaluation_api().load_config(path)
    target = config['station']
    if station:
        expected = 'GRDC_' + station['station_id'] + '_OUTLET'
        require(target['source'] == 'grdc' and target['id'] == station['station_id'],
                'Evaluation station must match the registered GRDC station')
    else:
        expected = 'merit' + str(comid) + '_OUTLET'
    require(target['outlet'] == expected,
            'Evaluation outlet must exactly match the simulation target: ' + expected)
    span = policy['evaluation']
    for period in config['periods']:
        require(span['start'] <= period['start'] <= period['end'] <= span['end'],
                'Analysis periods must be within time_policy.evaluation and exclude warmup')
    return {'evaluation_config': path}


def analysis_input_paths(analysis):
    api = evaluation_api()
    config = api.load_config(analysis['evaluation_config'])
    return api.input_paths(config)


def calibration_api():
    if PROJECT_SOURCE not in sys.path:
        sys.path.append(PROJECT_SOURCE)
    from scripts.calibration import settings
    return settings


def calibration_threads(request):
    return request['calibration'].get('model_threads', request['resources']['threads'])


def calibration_parallelism(request):
    return calibration_api().candidate_parallelism(request['calibration'], calibration_threads(request))


def normalize(path, *, default_output_root=None):
    """The registry binds COMIDs to three input INIs and explicit model runtimes."""
    path = Path(path).resolve()
    raw = read_config_json(path)
    require(isinstance(raw, dict), 'Request must be a JSON object')
    allowed = {'schema_version', 'task', 'task_id', 'basin', 'period', 'registry', 'output_root', 'resources',
               'time_policy', 'forcing', 'calibration', 'execution_policy', 'station', 'analysis'}
    require(not set(raw) - allowed, 'Unknown request fields: ' + ', '.join(sorted(set(raw) - allowed)))
    require(raw.get('schema_version') in (1, 2), 'schema_version must be 1 or 2')
    task = raw.get('task')
    require(task in ('simulate', 'calibrate'), 'Explicit task must be simulate or calibrate')
    execution_policy = raw.get('execution_policy', {'checks': 'inputs_once' if task == 'simulate' else 'full'})
    require(isinstance(execution_policy, dict) and set(execution_policy) == {'checks'}
            and execution_policy['checks'] in ('full', 'inputs_once'),
            'execution_policy requires checks=full|inputs_once')
    require(task == 'simulate' or execution_policy['checks'] == 'full',
            'inputs_once is limited to normal simulation')
    for key in ('basin', 'period', 'registry', 'task_id'):
        require(key in raw, 'Missing request field: ' + key)
    require(isinstance(raw['basin'], dict) and set(raw['basin']) == {'comid'}, 'basin requires exactly one comid')
    comid = str(raw['basin']['comid'])
    require(bool(re.fullmatch(r'[1-9][0-9]*', comid)), 'COMID must be a positive integer')
    station = deepcopy(raw.get('station'))
    if 'station' in raw:
        validate_station_target(station)
        require(raw['schema_version'] == 2, 'station requires schema_version=2')
    require(isinstance(raw['period'], dict) and set(raw['period']) == {'start', 'end'}, 'period requires start and end dates')
    start, end = (date.fromisoformat(raw['period'][k]) for k in ('start', 'end'))
    require(start < end, 'Simulation requires start < end')
    policy = temporal_contract(raw['period'], raw.get('time_policy'), task)
    analysis = (normalize_analysis(raw['analysis'], path.parent, task, policy, comid,
                                  station=station) if 'analysis' in raw else None)
    forcing = deepcopy(raw.get('forcing'))
    require(isinstance(forcing, dict) and forcing.get('mode') in ('run', 'reuse'),
            'Explicit forcing.mode must be run|reuse; convert-existing is retired, regenerate VIC forcing with run')
    require(not set(forcing) - {'mode', 'prefix'}, 'Unknown forcing field')
    if forcing['mode'] == 'reuse':
        require('prefix' in forcing, 'Missing forcing.prefix')
        forcing['prefix'] = resolve(forcing['prefix'], path.parent)
    calibration = deepcopy(raw.get('calibration', {}))
    if task == 'calibrate':
        require(isinstance(calibration, dict) and not set(calibration) - {
            'station_id', 'missing_observations', 'archive_root', 'algorithm', 'candidate_workers',
            'model_threads', 'max_total_cores'}, 'Unknown calibration field')
        require(isinstance(calibration.get('station_id'), str) and bool(re.fullmatch(r'[0-9]+', calibration['station_id'])), 'Explicit numeric GRDC station_id string required')
        require(not station or station['station_id'] == calibration['station_id'],
                'station.station_id and calibration.station_id must match')
        require(calibration.get('missing_observations') in ('block', 'simulate'), 'Explicit missing_observations=block|simulate required')
        if calibration.get('archive_root'):
            calibration['archive_root'] = resolve(calibration['archive_root'], path.parent)
    else:
        require(not calibration, 'Simulation cannot contain a calibration request')
    task_id = raw['task_id']
    require(isinstance(task_id, str) and bool(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,100}', task_id)), 'task_id must be a simple identifier')
    if 'output_root' in raw:
        output_root = resolve(raw['output_root'], path.parent)
    elif default_output_root is not None:
        output_root = str(Path(default_output_root).resolve())
    else:
        storage = load_storage(ROOT, directories=('results_dir',))
        require(storage is not None, f'Missing output_root; set it explicitly or register storage in {STORAGE_CONFIG}')
        storage_subdirectory(storage['results_dir'], task_id)
        output_root = str(storage['results_dir'])
    registry_path = Path(resolve(raw['registry'], path.parent))
    registry = read_config_json(registry_path)
    require(isinstance(registry, dict), 'Registry must be a JSON object')
    require(registry.get('schema_version') in (1, 2), 'Registry schema_version must be 1 or 2')
    require(comid in registry.get('basins', {}), 'COMID is not registered: ' + comid)
    entry = registry['basins'][comid]
    profiles, origins = {}, {}
    for stage in MODULES:
        require(stage in entry, 'Registry basin is missing ' + stage + ' input profile')
        source = Path(resolve(entry[stage], registry_path.parent))
        profiles[stage] = ini(source)
        origins[stage] = str(source)
        for section, keys in PROFILE_PATHS[stage].items():
            for key in keys:
                require(bool(profiles[stage].get(section, {}).get(key)), f'{source}: missing [{section}] {key}')
                profiles[stage][section][key] = resolve(profiles[stage][section][key], source.parent)
        if stage == 'meteorology' and profiles[stage]['source'].get('mswx_root'):
            weather = profiles[stage]['source']
            weather['mswx_root'] = resolve(weather['mswx_root'], source.parent)
    grdc = bool(station) or task == 'calibrate'
    for stage in (('grdc',) if grdc else ()) + (('calibration',) if task == 'calibrate' else ()):
        require(stage in entry, 'Registry basin is missing ' + stage + ' profile')
        source = Path(resolve(entry[stage], registry_path.parent))
        profiles[stage] = ini(source)
        origins[stage] = str(source)
    if grdc:
        g = profiles['grdc']
        for section, key in [('grdc', 'stations')] + ([('temporal', 'data_root')] if task == 'calibrate' else []):
            require(g.get(section, {}).get(key), 'GRDC profile requires [' + section + '] ' + key)
            g[section][key] = resolve(g[section][key], Path(origins['grdc']).parent)
        if task == 'simulate':
            g.pop('temporal', None)
    if task == 'calibrate':
        api = calibration_api()
        optimizer = profiles['calibration'].setdefault('optimizer', {})
        configured_algorithm = calibration.get('algorithm', optimizer.get('algorithm', api.DEFAULT_ALGORITHM))
        algorithm = configured_algorithm.strip().lower() if isinstance(configured_algorithm, str) else None
        require(algorithm in api.ALGORITHMS, 'calibration.algorithm must be cmaes or sceua')
        calibration['algorithm'] = optimizer['algorithm'] = algorithm
        for key, default in (('candidate_workers', 1), ('max_total_cores', None)):
            if key in calibration:
                amount = calibration[key]
            else:
                try:
                    amount = int(optimizer[key]) if key in optimizer else default
                except ValueError as error:
                    raise RequestError(f'Calibration profile [optimizer] {key} must be a positive integer') from error
            if amount is None and key == 'max_total_cores':
                optimizer.pop(key, None)
                calibration.pop(key, None)
            else:
                require(type(amount) is int and amount > 0, f'calibration.{key} must be a positive integer')
                calibration[key] = amount
                optimizer[key] = str(amount)
        threads = calibration.get('model_threads')
        if threads is None:
            calibration.pop('model_threads', None)
        else:
            require(type(threads) is int and threads > 0, 'calibration.model_threads must be a positive integer')
        prep = profiles['calibration'].get('calibration', {}).get('preparation_manifest', '').strip()
        if prep:
            profiles['calibration']['calibration']['preparation_manifest'] = resolve(prep, Path(origins['calibration']).parent)
    versions = registry.get('data_versions', {})
    weather_versions = meteorology_version_keys(profiles['meteorology'].get('source', {}))
    required_versions = ('routing', 'vicglobal', 'merit_dem') + weather_versions + (('forcing',) if forcing['mode'] != 'run' else ()) + (('grdc',) if grdc else ())
    for name in required_versions:
        version = versions.get(name)
        require(isinstance(version, str) and version.strip().lower() not in ('', 'unspecified', 'unknown', 'latest'), 'Explicit immutable data_versions.' + name + ' required')
    verification = registry.get('source_verification', {'mode': 'metadata'})
    require(isinstance(verification, dict) and verification.get('mode') in ('metadata', 'cached-sha256'), 'source_verification.mode must be metadata|cached-sha256')
    require(not set(verification) - {'mode', 'checksums'}, 'Unknown source_verification field')
    if verification['mode'] == 'cached-sha256':
        require(verification.get('checksums'), 'cached-sha256 requires an explicit checksums manifest')
        verification['checksums'] = resolve(verification['checksums'], registry_path.parent)
        require(Path(verification['checksums']).is_file(), 'Missing source checksum manifest')
    route, params, met = (profiles[k] for k in MODULES)
    require(route.get('source', {}).get('version') == versions['routing'], 'Routing profile version must match data_versions.routing')
    require(params.get('source', {}).get('version') == versions['vicglobal'], 'VICGlobal profile version must match data_versions.vicglobal')
    require(route['source'].get('dataset') == 'merit_hydro',
            'Routing requires MERIT Hydro flow direction and official upstream area (upa)')
    require('vicglobal_root' in registry, 'Registry must identify the shared vicglobal_root')
    vicglobal_root = Path(resolve(registry['vicglobal_root'], registry_path.parent))
    parameter_source = Path(params['paths']['source_parameters'])
    domain_source = Path(params['paths']['source_domain'])
    require(parameter_source.parent == vicglobal_root and domain_source.parent == vicglobal_root,
            'VICGlobal regional originals must come from the registered shared root')
    require(parameter_source.name.endswith('_params.nc') and domain_source.name == parameter_source.name.replace('_params.nc', '_domain.nc'),
            'VICGlobal requires a matching regional parameters/domain pair')
    require(route.get('basin', {}).get('id') == comid and route.get('outlet', {}).get('id') == comid,
            'Registered basin.id and outlet.id must match the requested COMID')
    require(route.get('outlet', {}).get('mode') == 'vector_reach', 'Routing profile must explicitly use vector_reach')
    require(float(route.get('grid', {}).get('resolution_deg', '.1')) == .1, 'Only 0.1 degree grids are supported')
    require(params.get('domain', {}).get('mode') == 'target' and params['domain'].get('mask_source') == 'target', 'VIC parameters must retain the target domain')
    require(params.get('snow_bands', {}).get('mode') == 'merit_dem', 'VIC snow bands require MERIT DEM')
    require(met.get('source', {}).get('dataset') in ('era5land', 'mswep_mswx'),
            'Meteorology requires ERA5-Land or daily MSWEP/MSWX')
    meteorology_source_patterns(met['source'])
    check_meteorology_versions(met['source'], versions)
    check_meteorology_output_paths(met['source'], output_root, calibration.get('archive_root'))
    for stage in ('parameters', 'meteorology'):
        require(profiles[stage].get('validation', {}).get('strict', 'true').lower() in ('true', 'yes', '1'), 'Strict validation cannot be disabled')
    runtime = registry.get('runtime', {})
    required = ('routing_python', 'parameters_python', 'meteorology_python', 'python', 'metsim_python') + (('calibration_python',) if task == 'calibrate' else ()) + ('vic_binary',)
    for key in required:
        require(key in runtime, 'Registry runtime is missing ' + key)
    runtime = {k: resolve(runtime[k], registry_path.parent) for k in required}
    environment_root = (ROOT / '.venv').resolve()
    for key in required[:-1]:
        executable = Path(runtime[key])
        require(environment_root in executable.parents and (executable.parent.parent / 'conda-meta').is_dir(),
                f'{key} must identify an independent checkout-local Conda interpreter')
        require(executable.is_file() and os.access(executable, os.X_OK), key + ' is missing or not executable')
    require(len({str(Path(runtime[k]).parent.parent) for k in required[:-1]}) == len(required) - 1,
            'Python roles require separate checkout-local Conda prefixes')
    require(Path(runtime['vic_binary']).is_file() and os.access(runtime['vic_binary'], os.X_OK),
            'vic_binary is missing or not executable')
    templates = registry.get('templates', {})
    for key in ('vic_global', 'metsim', 'convolution'):
        require(key in templates, 'Registry templates is missing ' + key)
    templates = {k: resolve(templates[k], registry_path.parent) for k in ('vic_global', 'metsim', 'convolution')}
    resources = dict(DEFAULTS)
    require(not set(raw.get('resources', {})) - resources.keys(), 'Unknown resource option')
    resources.update(raw.get('resources', {}))
    for k, v in resources.items():
        require(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v > 0, k + ' must be finite and positive')
    require(isinstance(resources['threads'], int), 'threads must be an integer')
    require(resources['check_interval_seconds'] <= 10, 'Resource monitoring interval must be <=10 seconds')
    require(resources['max_log_mb'] <= resources['max_file_gb'] * 1024 <= resources['max_task_gb'] * 1024, 'Require log <= file <= task budgets')
    if task == 'calibrate':
        calibration_parallelism({'calibration': calibration, 'resources': resources})
    # Output paths and periods in registered profiles are deliberately non-authoritative.
    for stage in MODULES:
        for section, keys in PROFILE_MANAGED_FIELDS.items():
            for key in keys:
                profiles[stage].get(section, {}).pop(key, None)
    route['rvic']['command'] = shlex.quote(runtime['python'])
    met.setdefault('build', {})['state_days'] = '90'
    return {'schema_version': 2, 'task': task, 'time_policy': policy, 'forcing': forcing,
            'calibration': calibration, 'execution_policy': execution_policy,
            **({'station': station} if station else {}),
            **({'analysis': analysis} if analysis is not None else {}),
            'data_versions': versions, 'source_verification': verification, 'task_id': task_id, 'comid': comid,
            'period': {'start': start.isoformat(), 'end': end.isoformat()},
            'meteorology_period': {'start': f'{start.year}-01-01', 'end': f'{end.year}-12-31'},
            'output_root': output_root, 'runtime': runtime,
            'resources': resources, 'profiles': profiles, 'templates': templates,
            'provenance': {'request': str(path), 'registry': str(registry_path), 'profiles': origins,
                           'defaults': {k: 'user' if k in raw.get('resources', {}) else 'project_default' for k in resources},
                           'forcing_mode': forcing['mode'],
                           'meteorology_padding': 'full forcing years plus 90-day state' + (
                               '' if met['source'].get('temporal_mode') == 'daily' else ' and next-day precipitation endpoint')}}


def configs(request, stage, attempt, upstream):
    """Produce isolated CLI configuration; every generated path is absolute."""
    attempt = Path(attempt)
    case = 'merit' + request['comid']
    if stage in MODULES:
        c = deepcopy(request['profiles'][stage])
        c.setdefault('case', {}).update(id=case, grid_id='vic_01')
        if stage == 'routing':
            c['case'].update(run_id='candidate', output_root=str(attempt / 'work'))
        else:
            c['paths'].update(output_root=str(attempt / 'work'), promote_root='')
            c['paths']['target_grid' if stage == 'parameters' else 'domain'] = upstream['routing']['domain']
        if stage == 'meteorology':
            c['period'] = request['meteorology_period']
        if request.get('execution_policy', {}).get('checks') == 'inputs_once':
            c.setdefault('validation', {})['recheck_products'] = 'false'
        return c
    if stage == 'grdc':
        c = deepcopy(request['profiles']['grdc'])
        c['case'] = {'output_dir': str(attempt / 'work')}
        c['routing'] = {'config': upstream['routing']['config']}
        c['grdc']['station_ids'] = grdc_station_id(request)
        if request['task'] == 'calibrate':
            for period in ('calibration', 'validation'):
                dates = request['time_policy'][period]
                for endpoint in ('start', 'end'):
                    c['temporal'][period + '_' + endpoint] = dates[endpoint] if dates else ''
        else:
            c.pop('temporal', None)
        return c
    if stage == 'station_routing':
        return {'station': {'grdc_run': upstream['grdc']['run_dir'], 'station_id': grdc_station_id(request),
                            'routing_parameter': upstream['routing']['parameter_file']}}
    if stage == 'evaluation':
        e = request['time_policy']['evaluation']
        source = upstream.get('simulation') or upstream['calibration']
        c = {'evaluation': {'purpose': request['time_policy']['purpose'],
                               'run_dir': source.get('best_simulation', source['run_dir']),
                               'metrics_reference': source['report'] if source.get('outcome') == 'calibration' else '',
                               'start': e['start'] if e else '', 'end': e['end'] if e else ''}}
        if request.get('analysis'):
            c['evaluation']['evaluation_config'] = request['analysis']['evaluation_config']
            c['evaluation']['observation_spatial_support'] = (
                'registered_station_identity' if request.get('station')
                else 'explicit_parent_outlet_binding_not_spatially_verified')
        if request.get('station') and request['task'] == 'simulate':
            c['evaluation'].update(station_source='grdc', station_id=grdc_station_id(request),
                                   parent_comid=request['comid'],
                                   station_parameters=upstream['station_routing']['station_parameters'])
        return c
    if stage == 'calibration' and upstream['grdc'].get('eligible') != 'false':
        c = deepcopy(request['profiles']['calibration'])
        preparation = c.get('calibration', {}).get('preparation_manifest', '')
        c['calibration'] = {'output_dir': str(attempt / 'work'), 'simulation_config': str(attempt / 'simulation.ini'),
                            'station_id': request['calibration']['station_id'],
                            'station_parameters': upstream['station_routing'].get('station_parameters', '')}
        c['calibration']['grdc_check'] = upstream['grdc']['run_dir']
        if preparation:
            c['calibration']['preparation_manifest'] = preparation
        storage = c.setdefault('storage', {})
        limits = request['resources']
        # Defaults mirror existing scripts/calibration/settings.py:StorageLimits.
        # Disk limits remain local. A managed trial inherits the task's absolute deadline.
        local_mb = min(float(storage.get('max_local_mb', 2048)), limits['max_task_gb'] * 1024)
        file_mb = min(float(storage.get('max_file_mb', 1024)), limits['max_file_gb'] * 1024, local_mb)
        file_mb = int(file_mb * 1024**2) / 1024**2  # align the guard with RLIMIT_FSIZE exactly
        storage.update(max_local_mb=str(local_mb), max_file_mb=str(file_mb),
                       max_log_mb=str(min(float(storage.get('max_log_mb', 64)), limits['max_log_mb'], file_mb)),
                       minimum_free_mb=str(max(float(storage.get('minimum_free_mb', 10240)), limits['min_free_gb'] * 1024)),
                       max_task_seconds=str(limits['max_task_seconds']),
                       check_interval_seconds=str(min(float(storage.get('check_interval_seconds', 1)), limits['check_interval_seconds'])))
        storage['archive_dir'] = (str(Path(request['calibration']['archive_root']) / request['task_id'] / attempt.name)
                                                     if request['calibration'].get('archive_root') else '')
        return c
    return simulation_config(request, attempt, upstream, prepare=stage == 'forcing')


def metsim_daily_source(dataset):
    name = {'era5land': 'ERA5-Land', 'mswep_mswx': 'MSWEP V2.8 + MSWX V1.0'}[dataset]
    return {'daily_template': dataset + '_metsim_daily_{year}.nc', 'source_name': name}


def simulation_config(request, attempt, upstream, prepare=False, *, calibrate=False):
    attempt = Path(attempt)
    r, p = (upstream[k] for k in ('routing', 'parameters'))
    m = upstream.get('meteorology', {})
    weather_dataset = request.get('profiles', {}).get('meteorology', {}).get('source', {}).get('dataset', 'era5land')
    threads = calibration_threads(request) if calibrate else request['resources']['threads']
    c = {
        'case': {'id': 'merit' + request['comid'], **request['period'], 'output_root': str(attempt / 'work')},
        'vic': {'global_template': request['templates']['vic_global'], 'domain': p['domain'],
                'parameters': p['parameters'], 'binary': request['runtime']['vic_binary']},
        'rvic': {'parameters_template': r['parameters_template'], 'convolution_template': request['templates']['convolution'],
                 'domain': r['domain'], 'routing': r['routing'], 'stations': r['stations'],
                 'uh_box': r['uh_box'], 'parameter_file': r['parameter_file']},
        'forcing': {'mode': request['forcing']['mode'] if prepare else 'reuse', 'publication': 'stage' if prepare and request['forcing']['mode'] != 'reuse' else 'shared',
                    'prefix': str(attempt / 'forcing' / 'forcing_'), 'suffix': '.nc',
                    'config': request['templates']['metsim'], 'daily_dir': m.get('daily_dir', ''),
                    **metsim_daily_source(weather_dataset),
                    'elevation': m.get('domain', ''),
                    'initial_state': m.get('initial_state', '')},
        'runtime': {'python': request['runtime']['python'], 'metsim_python': request['runtime']['metsim_python'],
                    'launch_mode': 'direct', 'threads': str(threads)}}
    if request.get('station') and request['task'] == 'simulate' and not prepare:
        station = upstream['station_routing']
        c['rvic'].update(domain=station['domain'], parameter_file=station['parameter_file'],
                         stations=station['stations'], domain_scope='subset')
    if prepare:
        if request['forcing']['mode'] == 'reuse':
            c['forcing']['prefix'] = request['forcing']['prefix']
    else:
        c['forcing']['prefix'] = upstream['forcing']['prefix']
    if request.get('execution_policy', {}).get('checks') == 'inputs_once':
        c['execution'] = {'checks': 'inputs_once'}
    if not prepare and request.get('analysis'):
        c['analysis'] = dict(request['analysis'])
    return c



def source_files(request, stage):
    """Bounded file metadata inventory, without reading entire meteorological archives."""
    c = request['profiles'].get(stage, {})
    files = set()
    archive_members = {}

    def tar_source(raw):
        """Bind a local, uncompressed TAR rather than pretending its member is a file."""
        raw = raw[len('/vsitar/'):]
        archive_name, separator, member_name = raw.partition('.tar/')
        require(separator and raw.startswith('/') and not raw.startswith(('//', '/vsi'))
                and '://' not in raw and '\\' not in raw and '\0' not in raw,
                'VRT TAR source requires an absolute local .tar archive and relative TIFF member')
        archive_name += '.tar'
        require('..' not in archive_name.split('/')
                and member_name and all(part not in ('', '.', '..') for part in member_name.split('/'))
                and Path(member_name).suffix.lower() in ('.tif', '.tiff'),
                'VRT TAR source must name a TIFF member without path traversal')
        if archive_name not in archive_members:
            archive = Path(archive_name).resolve()
            require(archive.is_file(), 'Missing VRT source archive: ' + str(archive))
            before = archive.stat()
            try:
                with tarfile.open(archive, 'r:') as stream:
                    members = {}
                    for member in stream:
                        members[member.name] = None if member.name in members else member
            except (tarfile.TarError, OSError) as error:
                raise RequestError('Cannot read local VRT source TAR: ' + str(archive)) from error
            after = archive.stat()
            require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns),
                    'VRT source archive changed during inventory: ' + str(archive))
            archive_members[archive_name] = (archive, members, before.st_size)
        archive, members, size = archive_members[archive_name]
        member = members.get(member_name)
        require(member is not None and member.isfile()
                and member.offset_data + member.size <= size,
                'Missing, duplicate, linked or incomplete VRT source TAR member: ' + member_name)
        return archive

    def add(raw, pattern=None):
        p = Path(raw)
        if p.is_dir():
            require(pattern is not None, 'Expected a file: ' + str(p))
            matches = sorted(x for x in p.glob(pattern) if x.is_file())
            require(bool(matches), f'No files match {p}/{pattern}')
            for match in matches:
                add(match)
        else:
            require(p.is_file(), 'Missing input file: ' + str(p))
            if p in files:
                return
            files.add(p)
            if p.suffix.lower() == '.vrt':
                # VRT indexes contain no pixels: fingerprint their local backing
                # rasters too, so changing DEM originals invalidates resume.
                for entry in ET.parse(p).getroot().iter('SourceFilename'):
                    require(bool(entry.text), 'Empty VRT source: ' + str(p))
                    if entry.text.startswith('/vsitar/'):
                        require(entry.get('relativeToVRT') != '1',
                                'VRT TAR source must be an absolute archive reference')
                        files.add(tar_source(entry.text))
                        continue
                    require(not entry.text.startswith('/vsi'),
                            'Unsupported nonlocal or virtual VRT source: ' + entry.text)
                    source = Path(entry.text)
                    if entry.get('relativeToVRT') == '1':
                        source = p.parent / source
                    require(source.is_absolute(), 'VRT source must resolve to a local absolute path')
                    add(source.resolve())
            if p.suffix.lower() == '.shp':
                for suffix in ('.shx', '.dbf', '.prj'):
                    sidecar = p.with_suffix(suffix)
                    require(sidecar.is_file(), 'Missing vector sidecar: ' + str(sidecar))
                    files.add(sidecar)
    if stage == 'routing':
        for section, key in [('basin', 'path'), ('outlet', 'reach'), ('rvic', 'uh_box')]:
            if section == 'outlet' and c.get('outlet', {}).get('mode') == 'native_pixel':
                continue
            add(c[section][key])
        for key in ('direction', 'upstream_area'):
            add(c['source'][key], c['source'].get(key + '_pattern', '**/*.tif'))
    elif stage == 'parameters':
        for key in ('source_parameters', 'source_domain'):
            add(c['paths'][key])
        add(c['snow_bands']['dem_root'], c['snow_bands'].get('dem_pattern', 'dem_tif_*/*_dem.tif'))
    elif stage == 'meteorology':
        add(c['paths']['elevation_root'], c['domain'].get('elevation_pattern', 'dem_tif_*/*_dem.tif'))
        first = date.fromisoformat(request['meteorology_period']['start']) - timedelta(days=90)
        last = date.fromisoformat(request['meteorology_period']['end'])
        patterns = meteorology_source_patterns(c['source'])
        if c['source'].get('file_layout') == 'yearly':
            for _, _, path in annual_meteorology_files(c['source'], first.year, last.year):
                add(path)
        elif c['source'].get('dataset', 'era5land') == 'mswep_mswx':
            daily_files = set()
            while first <= last:
                for variable, pattern in patterns.items():
                    path = Path(c['source']['root']) / pattern.format(year=first.year, month=first.month,
                        day=first.day, doy=first.timetuple().tm_yday, variable=variable)
                    require(path not in daily_files,
                            'MSWEP/MSWX requires a distinct native file for each variable and day: ' + str(path))
                    daily_files.add(path)
                    add(path)
                first += timedelta(days=1)
        else:
            months = set()
            while first <= last:
                months.add((first.year, first.month))
                first += timedelta(days=1)
            for year, month in sorted(months):
                for variable, pattern in patterns.items():
                    add(Path(c['source']['root']) / pattern.format(year=year, month=month, variable=variable))
        if c['source'].get('temporal_mode', 'hourly') != 'daily':
            endpoint = last + timedelta(days=1)
            add(Path(c['source']['root']) / patterns['tp'].format(year=endpoint.year, month=endpoint.month, variable='tp'))
    elif stage == 'grdc':
        add(c['grdc']['stations'])
        with open(c['grdc']['stations'], newline='', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            require({'grdc_no', 'latitude', 'longitude', 'catchment_area_km2'} <= set(reader.fieldnames or []),
                    'GRDC catalog requires grdc_no, latitude, longitude and catchment_area_km2')
            matches = [r for r in reader if r.get('grdc_no') == grdc_station_id(request)]
        require(len(matches) == 1, 'Requested GRDC station must appear exactly once in catalog')
        if request['task'] == 'simulate':
            row = matches[0]
            lon, lat, area = (float(row[k]) for k in ('longitude', 'latitude', 'catchment_area_km2'))
            require(math.isfinite(lon) and math.isfinite(lat) and -180 <= lon <= 180 and -90 < lat < 90
                    and math.isfinite(area) and area > 0, 'GRDC station requires valid coordinates and positive reported area')
            require(row.get('metadata_conflict', '').lower() in ('', '0', 'false'), 'Resolve GRDC station metadata conflict')
        else:
            require(Path(c['temporal']['data_root']).is_dir(), 'GRDC data_root must exist')
            _observation_source(request, c, matches[0], add)
    elif stage in ('station_routing', 'evaluation'):
        pass
    elif stage == 'forcing' and request['forcing']['mode'] == 'reuse':
        for year in range(date.fromisoformat(request['period']['start']).year, date.fromisoformat(request['period']['end']).year + 1):
            add(request['forcing']['prefix'] + str(year) + '.nc')
    else:
        for p in request['templates'].values():
            add(p)
        add(request['runtime']['vic_binary'])
    if stage == 'calibration':
        prep = request['profiles']['calibration'].get('calibration', {}).get('preparation_manifest')
        if prep:
            add(prep)
    if stage == 'simulation' and request.get('analysis'):
        for item in analysis_input_paths(request['analysis']):
            add(item)
    if request.get('source_verification', {}).get('checksums'):
        add(request['source_verification']['checksums'])
    return sorted(map(str, files))


def _observation_source(request, c, row, add):
    """Keep the legacy calibration observation gate separate from spatial simulation."""
    require('daily_path' in row, 'GRDC catalog requires explicit daily_path')
    if row['daily_path'].strip():
        observation = Path(resolve(row['daily_path'], c['temporal']['data_root']))
        if observation.is_file():
            add(observation)
        else:
            require(request['calibration']['missing_observations'] == 'simulate', 'Missing observation file; calibration blocked: ' + str(observation))
    else:
        require(request['calibration']['missing_observations'] == 'simulate', 'No observation path; calibration blocked')


def plan(request):
    stages, blockers = {}, []
    symbolic = {'routing': {k: '<routing.' + k + '>' for k in ('domain', 'routing', 'stations', 'uh_box', 'parameters_template', 'parameter_file')},
                'parameters': {k: '<parameters.' + k + '>' for k in ('domain', 'parameters')},
                'meteorology': {k: '<meteorology.' + k + '>' for k in ('daily_dir', 'domain', 'initial_state')}}
    symbolic['routing']['config'] = '<routing.config>'
    symbolic.update(forcing={'prefix': '<forcing.prefix>'}, grdc={'run_dir': '<grdc.run_dir>', 'eligible': 'unknown'},
                    station_routing={k: '<station_routing.' + k + '>' for k in ('station_parameters', 'domain', 'parameter_file', 'stations')},
                    simulation={'run_dir': '<simulation.run_dir>', 'report': '<simulation.report>'},
                    calibration={'run_dir': '<calibration.run_dir>', 'best_simulation': '<calibration.best_simulation>', 'report': '<calibration.report>', 'outcome': 'calibration'})
    graph = stage_graph(request)
    for stage in graph:
        try:
            sources = source_files(request, stage)
        except (OSError, ValueError, KeyError) as exc:
            sources = []
            blockers.append({'stage': stage, 'reason': str(exc)})
        stages[stage] = {'depends_on': graph[stage], 'sources': sources,
                         'acceptance': ('module completion and recorded paths' if request.get('execution_policy', {}).get('checks') == 'inputs_once'
                                        else 'public CLI validation plus recorded artifact fingerprints'),
                         'configuration_preview': configs(request, stage,
                             Path(request['output_root']) / request['task_id'] / 'stages' / stage / '<new-attempt>', symbolic)}
        if stage == 'calibration':
            stages[stage]['candidate_parallelism'] = calibration_parallelism(request)
    return {'schema_version': 2, 'time_policy': request['time_policy'], 'data_versions': request['data_versions'],
            'routing_target': routing_target(request),
            'request_digest': digest(request), 'status': 'blocked' if blockers else 'planned',
            'task_dir': str(Path(request['output_root']) / request['task_id']),
            'stages': stages, 'blockers': blockers,
            'execution_mode': ('parallel_preprocessing_direct' if any(len(b) > 1 for b in execution_batches(request)) else 'serial_direct'),
            'execution_batches': execution_batches(request),
            'not_evaluated': ['hydrological accuracy', 'spin-up adequacy', 'optimizer convergence'],
            'source_verification': request['source_verification'],
            'source_verification_limits': 'Small source files hashed; large unlisted sources use size/mtime. Cached listed SHA-256 relies on path/size/mtime stability; clear cache to force fresh verification.',
            'artifact_verification': ('size and mtime for recovery' if request.get('execution_policy', {}).get('checks') == 'inputs_once'
                                      else 'full sha256 for accepted task products')}
