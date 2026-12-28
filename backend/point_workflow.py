"""Prepared-input workflow for an accepted coordinate-only D8 basin.

The numerical work remains in rvic_route_prep, vic_parameter_prep,
met_forcing_prep and the shared MetSim/VIC/RVIC launchers.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time
import uuid

PROJECT = Path(__file__).resolve().parent.parent
# This adapter itself runs in the registered routing Conda interpreter.
os.environ['PROJ_DATA'] = str(Path(sys.prefix) / 'share/proj')
os.environ['GDAL_DATA'] = str(Path(sys.prefix) / 'share/gdal')
os.environ.pop('PROJ_LIB', None)
sys.path.insert(0, str(PROJECT / 'scripts/orchestration'))
from request import configs, write_ini, ini, require, evaluation_api, source_files
from prepare_inputs import copy_model_templates, read_config, profiles
from engine import command, task_lock, fingerprints
from engine_json import write_json
from budgets import TaskBudget, TaskWallTimeout
import adapters
from backend.stations import manifest_identity


def prepare_profiles(config, output, geometry):
    """Bind the same registered parameter/met profiles to the D8 routing domain."""
    from rasterio.shutil import copy as raster_copy
    from rvic_route_prep.merit_input_prep import plan_dem

    output.mkdir(parents=True, exist_ok=False)
    dem = plan_dem(geometry, config['sources']['merit_dem'])
    index = output / 'dem_index'
    index.mkdir()
    for tile in dem['tiles']:
        source = Path(tile['path'])
        require(source.stat().st_size == tile['size_bytes'] and source.stat().st_mtime_ns == tile['mtime_ns'],
                'Selected DEM source changed during preparation')
        target = index / (source.stem + '.vrt')
        require(not target.exists(), 'Duplicate DEM index basename')
        raster_copy(source, target, driver='VRT')
    write_json(output / 'dem_index.json', dem)
    prepared = profiles(config)
    params, met = prepared['parameters'], prepared['meteorology']
    vg = config['sources']['vicglobal']
    params['paths'].update(source_parameters=str(Path(vg['root']) / (vg['region'] + '_params.nc')),
                          source_domain=str(Path(vg['root']) / (vg['region'] + '_domain.nc')), promote_root='')
    params['source'].update(dataset='VICGlobal_' + vg['region'], version=config['data_versions']['vicglobal'])
    params['snow_bands'].update(dem_root=str(index), dem_pattern='*.vrt')
    met['paths'].update(elevation_root=str(index), promote_root='')
    met['domain']['elevation_pattern'] = '*.vrt'
    weather = config['sources']['mswep_mswx'] if 'mswep_mswx' in config['sources'] else config['sources']['era5land']
    met['source'].update({key: str(value).lower() if isinstance(value, bool) else str(value)
                          for key, value in weather.items()})
    met['build']['state_days'] = '90'
    paths = copy_model_templates(config, output / 'templates')
    return {name: {section: dict(cp[section]) for section in cp.sections()}
            for name, cp in prepared.items()}, paths


def routing_outputs(manifest):
    handoff = manifest['handoff']
    require(manifest['status'] == 'parameters_validated', 'Custom point routing did not complete')
    run = Path(handoff['routing_manifest']).parent
    generated = json.loads(Path(handoff['routing_manifest']).read_text())
    templates = [run / name for name in generated['rvic']['artifacts'] if name.endswith('/parameters.cfg')]
    require(len(templates) == 1, 'Routing producer must name exactly one RVIC parameters configuration')
    model_run = Path(handoff.get('model_routing_manifest', handoff['routing_manifest'])).parent
    result = dict(domain=handoff.get('model_domain', handoff['domain']), routing=str(model_run / 'outputs/rout_params.nc'),
                stations=str(run / 'inputs/Station.csv'), uh_box=str(run / 'inputs/UH_box.csv'),
                parameters_template=str(templates[0]), parameter_file=handoff['rvic_parameters'],
                config=handoff.get('model_routing_config', handoff['routing_config']))
    if 'model_domain' in handoff:
        result.update(rvic_domain=handoff['domain'], model_manifest=handoff['model_routing_manifest'])
    return result


def apply_point_routing(settings, upstream):
    """Keep VIC's complete MERIT domain while routing only the selected point."""
    if upstream['routing'].get('rvic_domain') and 'station_routing' not in upstream:
        settings['rvic'].update(domain=upstream['routing']['rvic_domain'], domain_scope='subset')
    return settings


def parent_routing_config(config, station, accepted, stage, request):
    """Bind the saved whole MERIT unit selection to the original native sources."""
    model = station['model_domain']
    require(str(model['comid']) == str(config['request']['basin']['comid']), 'MERIT model domain COMID changed')
    route = profiles(config)['routing']
    route['case'].update(id='merit'+str(model['comid']), run_id='parent', output_root=str(stage/'work/parent'))
    route['basin'].update(path=model['geometry'], id_field='COMID', id=str(model['comid']))
    route['outlet'] = dict(mode='vector_reach', reach=model['reach'], id_field='COMID', id=str(model['comid']),
        search_radius_m=route.get('outlet', 'search_radius_m', fallback='10000'), ambiguity_iou_margin='0.000001')
    source = accepted['request']['source']
    route['source'] = {key: str(source[key]) for key in ('dataset', 'version', 'direction',
        'direction_pattern', 'upstream_area', 'upstream_area_pattern', 'encoding', 'area_units') if key in source}
    route['grid']['area_method'] = 'whole_native_pixels'
    route['build'].update(max_native_pixels=str(config['preparation']['max_native_pixels']),
                          max_memory_gb=str(config['preparation'].get('max_memory_gb', 16)), plots='false')
    route['validation'].update(recheck_products='true', maximum_unrepresented_fraction='0', boundary_nodata_policy='error')
    route['rvic'].update(command=shlex.quote(request['runtime']['python']),
        uh_box=str(PROJECT/'preprocessing/rvic_route_prep/unit_hydrographs/UH_all.txt'))
    write_ini(stage/'parent-routing.ini', route)
    write_json(stage/'model-domain.json', model)
    return stage/'parent-routing.ini'


def recovery_files(record, state, request):
    manifest_path = Path(record['station']['manifest'])
    files = [record['config'], Path(record['task_dir'])/'request.json', manifest_path,
             Path(__file__), PROJECT/'backend/workflow.py']
    manifest = json.loads(manifest_path.read_text())
    files.extend(entry['path'] for entry in manifest.get('artifacts', {}).values())
    source_window = manifest_path.parent.parent/'source_window.json'
    if source_window.is_file():
        files.append(source_window)
        for layer in json.loads(source_window.read_text())['layers'].values():
            for source in layer:
                path = Path(source['path'])
                st = path.stat()
                require((st.st_size, st.st_mtime_ns) == (source['size_bytes'], source['mtime_ns']),
                        'Accepted native source changed: ' + str(path))
                files.append(path)
    for name in ('parameters', 'meteorology', 'forcing'):
        files.extend(source_files(request, name))
    for name in ('routing', 'parameters', 'meteorology', 'forcing'):
        files.extend(state['stages'][name]['artifacts'])
    for key, executable in request['runtime'].items():
        if not isinstance(executable, str) or not Path(executable).is_file():
            continue
        files.append(executable)
        if 'python' in key:
            metadata = Path(executable).parent.parent/'conda-meta'
            files.extend(metadata.glob('*.json'))
            if (metadata/'history').is_file():
                files.append(metadata/'history')
    for folder in ('scripts/orchestration', 'scripts/workflow', 'scripts/metsim', 'src/rvic', 'src/metsim'):
        files.extend((PROJECT/folder).rglob('*.py'))
    if record['station'].get('model_domain'):
        files.extend((PROJECT/'preprocessing/rvic_route_prep/src/rvic_route_prep').glob('*.py'))
        files.extend(record['station']['model_domain'][key] for key in ('geometry', 'reach'))
    if record.get('evaluation'):
        files.extend(record['evaluation']['inputs'])
        files.append(PROJECT/'backend/evaluation_support.py')
        api = evaluation_api()
        files.extend(api.code_paths(api.load_config(record['evaluation']['config'])))
    return files


def verify_evaluation_inputs(record):
    if record.get('evaluation'):
        from backend.evaluation_support import verify_evaluation
        verify_evaluation(record['evaluation'])


def read_point_config(record):
    """Validate shared inputs and bind evaluation to the accepted D8 outlet."""
    if record['contract']['purpose'] != 'evaluation':
        return read_config(record['config'])
    from backend.evaluation_support import configuration, time_policy, verify_evaluation
    info = record.get('evaluation')
    require(isinstance(info, dict), 'Point evaluation lacks recorded input fingerprints')
    verify_evaluation(info)
    raw = json.loads(Path(record['config']).read_text())
    analysis = raw['request'].pop('analysis', None)
    require(analysis == {'evaluation_config': info['config']}, 'Point evaluation configuration changed')
    # Generic input assembly targets the MERIT outlet. This adapter instead owns
    # the previously accepted D8 station and checks its exact outlet name here.
    config = read_config(record['config'], content=raw)
    target = record['contract']
    evaluation = configuration(target['evaluation'], target['period'], target['comid'], record['station'])
    require(config['request']['time_policy'] == time_policy(evaluation, target['period']),
            'Point evaluation time policy differs from its configured periods')
    config['request']['analysis'] = analysis
    return config


def resumable(record, verify=False):
    """Only the prepared simulation has a native resume protocol."""
    if record['contract']['purpose'] == 'calibration':
        from backend.calibration_workflow import resumable as calibration_resumable
        return calibration_resumable(record, verify=verify)
    task = Path(record['task_dir'])
    checkpoint = task/'recovery.json'
    receipt = task/'stages/simulation/receipt.json'
    if not checkpoint.is_file() or not receipt.is_file():
        return False, 'The point basin has no complete simulation recovery record yet. A new attempt can be created; existing files are retained.'
    saved = json.loads(checkpoint.read_text())
    run = Path(json.loads(receipt.read_text())['run_dir']).resolve()
    if (task/'stages/simulation').resolve() not in run.parents or not (run/'case.json').is_file():
        return False, 'The simulation receipt is incomplete; the original task cannot be resumed.'
    state = json.loads((task/'state.json').read_text())
    if not all(state.get('stages', {}).get(k, {}).get('status') == 'complete'
               for k in ('routing', 'parameters', 'meteorology', 'forcing')):
        return False, 'Upstream stages are not complete. A new attempt can be created; existing files are retained.'
    if verify:
        require(fingerprints(saved['files']) == saved['files'], 'Recovery inputs, code, or environment have changed. Create a new attempt')
    return True, 'Resume the prepared simulation; the existing execution entry point will verify input and artifact fingerprints.'


def resume_simulation(record):
    task = Path(record['task_dir'])
    request = json.loads((task/'request.json').read_text())
    with task_lock(task) as lock_fd:
        verify_evaluation_inputs(record)
        possible, reason = resumable(record, verify=True)
        require(possible, reason)
        state_path = task/'state.json'
        state = json.loads(state_path.read_text())
        audit = task/'recovery_attempts'/uuid.uuid4().hex[:12]
        audit.mkdir(parents=True)
        write_json(audit/'before.json', state)
        state.update(status='running')
        state.pop('error', None)
        state['stages']['simulation'].update(status='running', started=time.time())
        state['stages']['simulation'].pop('finished', None)
        state['stages']['simulation'].pop('error', None)
        write_json(state_path, state)
        try:
            budget = TaskBudget(request, Path(record['output_dir']))
            stage = task/'stages/simulation'
            for label, argv in adapters.commands(request, 'simulation', stage, resume=True):
                verify_evaluation_inputs(record)
                command(request, audit, label, argv, lock_fd, budget)
                verify_evaluation_inputs(record)
            accepted = adapters.collect(request, 'simulation', stage)
            state['stages']['simulation'].update(status='complete', finished=time.time(), outputs=accepted['outputs'],
                manifest=accepted['manifest'], artifacts=fingerprints(accepted['files']))
            state['status'] = 'complete'
            write_json(state_path, state)
            return dict(status='complete', station=record['station'], rvic_outlet=state['rvic_outlet'],
                        simulation=accepted['outputs'], state=str(state_path), not_evaluated=state['not_evaluated'])
        except BaseException as error:
            state.update(status='failed', error=str(error))
            if isinstance(error, TaskWallTimeout):
                state['outcome_reason'] = 'wall_budget_exhausted'
            elif isinstance(error, subprocess.TimeoutExpired):
                state['outcome_reason'] = 'command_timeout'
            state['stages']['simulation'].update(status='failed', error=str(error), finished=time.time())
            write_json(state_path, state)
            raise


def execute(record_path):
    from shapely.geometry import shape

    record = json.loads(record_path.read_text())
    config = read_point_config(record)
    station = record['station']
    manifest_path = Path(station['manifest'])
    require(manifest_identity(manifest_path) == station['manifest_sha256'], 'Accepted point extraction changed')
    parent = json.loads(manifest_path.read_text())
    require(parent['status'] == 'delineated' and parent['handoff']['station_id'] == station['id'], 'Point identity mismatch')
    require(all(parent['handoff']['snapped_outlet'][k] == v for k, v in station['outlet'].items()), 'Accepted point outlet changed')
    if record.get('resume_requested'):
        if record['contract']['purpose'] == 'calibration':
            from backend.calibration_workflow import resume
            return resume(record)
        return resume_simulation(record)
    require(station.get('model_domain'), 'A confirmed MERIT model domain is required for a new run')
    task = Path(record['task_dir'])
    task.mkdir(parents=True, exist_ok=False)
    request = dict(task_id=config['request']['task_id'], comid=str(record['contract']['comid']),
                   resources=config['request']['resources'], runtime=config['runtime'],
                   data_versions=config['data_versions'],
                   period=config['request']['period'], forcing={'mode': 'run'},
                   time_policy=config['request']['time_policy'], execution_policy={'checks': 'inputs_once'})
    if config['request'].get('analysis'):
        request['analysis'] = dict(config['request']['analysis'])
    if record['contract']['purpose'] == 'calibration':
        request['execution_policy'] = {'checks': 'full'}
    request['meteorology_period'] = dict(start=request['period']['start'][:4] + '-01-01',
                                       end=request['period']['end'][:4] + '-12-31')
    state = dict(schema_version=1, workflow='custom_station_d8_prepared', station=station,
                 status='running', stages={}, not_evaluated=['hydrological accuracy thresholds', 'spin-up adequacy'])
    state_path = task / 'state.json'
    write_json(state_path, state)
    budget = TaskBudget(request, Path(record['output_dir']))
    with task_lock(task) as lock_fd:
        current = 'routing'
        try:
            budget.check(os.getpid())
            stage = task / 'stages/routing'
            stage.mkdir(parents=True)
            route = ini(PROJECT / 'preprocessing/rvic_route_prep/configs/custom_routing.ini')
            source_profile = profiles(config)['routing']
            route['rvic'].update(dict(source_profile['rvic']))
            route['rvic'].update(command=shlex.quote(request['runtime']['python']),
                uh_box=str(PROJECT / 'preprocessing/rvic_route_prep/unit_hydrographs/UH_all.txt'))
            route['build'].update(max_native_pixels=str(config['preparation']['max_native_pixels']),
                                  max_memory_gb=str(config['preparation'].get('max_memory_gb', 16)), plots='false')
            route['grid']['area_method'] = 'whole_native_pixels'
            write_ini(stage / 'routing.ini', route)
            state['stages'][current] = {'status': 'running', 'started': time.time()}
            write_json(state_path, state)
            parent_config = parent_routing_config(config, station, parent, stage, request)
            argv = [request['runtime']['routing_python'], '-B', '-m', 'rvic_route_prep.point_merit_routing',
                '--delineation-manifest', str(manifest_path), '--station-config', str(stage/'routing.ini'),
                '--parent-config', str(parent_config), '--model-domain', str(stage/'model-domain.json'),
                '--output-dir', str(stage/'work')]
            command(request, stage, 'point-routing', argv, lock_fd, budget)
            verify_evaluation_inputs(record)
            routing = json.loads((stage / 'work/manifest.json').read_text())
            require(routing['handoff']['snapped_outlet'] == parent['handoff']['snapped_outlet'],
                    'Routing moved the accepted point outlet')
            upstream = {'routing': routing_outputs(routing)}
            state['stages'][current].update(status='complete', finished=time.time(), outputs=upstream[current],
                manifest=str(stage/'work/manifest.json'), artifacts=fingerprints([stage/'work/manifest.json', *upstream[current].values()]))
            state['rvic_outlet'] = routing['handoff']['rvic_outlet']
            write_json(state_path, state)
            geometry_path = station.get('model_domain', {}).get('geometry', parent['handoff']['basin_geometry'])
            geometry = shape(json.loads(Path(geometry_path).read_text())['features'][0]['geometry'])
            request['profiles'], request['templates'] = prepare_profiles(config, Path(config['output_dir']), geometry)
            write_json(task / 'request.json', dict(request, station=station))
            calibrating = record['contract']['purpose'] == 'calibration'
            for current in (('parameters', 'meteorology', 'forcing') if calibrating else ('parameters', 'meteorology', 'forcing', 'simulation')):
                verify_evaluation_inputs(record)
                stage = task / 'stages' / current
                stage.mkdir(parents=True)
                # Point simulations use the managed worker's full input preflight.
                stage_request = deepcopy(request)
                if current == 'simulation':
                    stage_request['execution_policy'] = {'checks': 'full'}
                settings = configs(stage_request, current, stage, upstream)
                if current in ('forcing', 'simulation'):
                    apply_point_routing(settings, upstream)
                if current in ('simulation', 'forcing'):
                    settings['case']['id'] = station['id']
                write_ini(stage / 'config.ini', settings)
                if current == 'simulation':
                    write_json(task/'recovery.json', {'files': fingerprints(recovery_files(record, state, request))})
                state['stages'][current] = {'status': 'running', 'started': time.time()}
                write_json(state_path, state)
                for label, argv in adapters.commands(stage_request, current, stage):
                    verify_evaluation_inputs(record)
                    command(stage_request, stage, label, argv, lock_fd, budget)
                    verify_evaluation_inputs(record)
                accepted = adapters.collect(stage_request, current, stage)
                upstream[current] = accepted['outputs']
                state['stages'][current].update(status='complete', finished=time.time(), outputs=accepted['outputs'],
                    manifest=accepted['manifest'], artifacts=fingerprints(accepted['files']))
                write_json(state_path, state)
            if calibrating:
                from backend.calibration_workflow import run_point_calibration
                current = 'calibration'
                upstream['calibration'] = run_point_calibration(record, request, state, upstream, lock_fd, budget)
            budget.check(os.getpid())
            state['status'] = 'complete'
            write_json(state_path, state)
            result = dict(status='complete', station=station, rvic_outlet=state['rvic_outlet'],
                          state=str(state_path), not_evaluated=state['not_evaluated'])
            result['calibration' if calibrating else 'simulation'] = upstream['calibration' if calibrating else 'simulation']
            return result
        except BaseException as error:
            state.update(status='failed', error=str(error))
            if isinstance(error, TaskWallTimeout):
                state['outcome_reason'] = 'wall_budget_exhausted'
            elif isinstance(error, subprocess.TimeoutExpired):
                state['outcome_reason'] = 'command_timeout'
            failed = state.get('failed_stage', current)
            state['stages'].setdefault(failed, {}).update(status='failed', error=str(error), finished=time.time())
            write_json(state_path, state)
            raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--record', type=Path, required=True)
    print(json.dumps(execute(parser.parse_args().record), ensure_ascii=False))
