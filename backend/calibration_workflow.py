"""Point-basin calibration handoff to the calibration CLI."""
import json
from pathlib import Path
import subprocess
import time

from backend.calibration_support import calibration_profile, calibration_resource_overrides, grdc_profile, time_policy, verify_observation, _sha
from request import configs, simulation_config, write_ini, require
from engine import command, fingerprints
from engine_json import write_json
from budgets import TaskWallTimeout
import adapters


def execute_calibration_commands(request, stage, lock_fd, budget, observations, *, resume=False):
    for label, argv in adapters.commands(request, 'calibration', stage, resume=resume):
        verify_observation(observations)
        command(request, stage, label, argv, lock_fd, budget)


def run_point_calibration(record, request, state, upstream, lock_fd, budget):
    task = Path(record['task_dir'])
    state_path = task/'state.json'
    value, info = record['contract']['calibration'], record['observation']
    verify_observation(info)
    request['task'] = 'calibrate'
    request['runtime']['calibration_python'] = record['calibration_python']
    request['execution_policy'] = {'checks': 'full'}
    request['time_policy'] = time_policy(value, request['period'])
    cp = calibration_profile(value, record['output_dir'])
    request['calibration'] = dict(station_id=value['grdc_station_id'], missing_observations='block',
                                  algorithm=cp['optimizer']['algorithm'], **calibration_resource_overrides(value))
    profile = (grdc_profile(value, info, station=record['station'],
                           accepted_outlet_path=task/'grdc-accepted-outlet.json')
               if info['source'] == 'grdc' else None)
    request['profiles']['grdc'] = {section: dict(profile[section]) for section in profile.sections()} if profile else {}
    write_json(task/'request.json', request)

    def stage_run(name, settings):
        stage = task/'stages'/name
        stage.mkdir(parents=True)
        write_ini(stage/'config.ini', settings)
        state['stages'][name] = dict(status='running', started=time.time())
        write_json(state_path, state)
        try:
            for label, argv in adapters.commands(request, name, stage):
                command(request, stage, label, argv, lock_fd, budget)
            accepted = adapters.collect(request, name, stage)
            upstream[name] = accepted['outputs']
            state['stages'][name].update(status='complete', finished=time.time(), outputs=accepted['outputs'],
                                        manifest=accepted['manifest'], artifacts=fingerprints(accepted['files']))
            write_json(state_path, state)
            return accepted
        except BaseException as error:
            state['failed_stage'] = name
            state['stages'][name].update(status='failed', finished=time.time(), error=str(error))
            write_json(state_path, state)
            raise

    if info['source'] == 'grdc':
        stage_run('grdc', configs(request, 'grdc', task/'stages/grdc', upstream))
        selected = adapters.selected_station(upstream['grdc']['run_dir'], value['grdc_station_id'])['snap']['selected']
        expected = record['station']['outlet']
        require(all(abs(float(selected[k])-float(expected[k])) < 1e-8 for k in ('longitude', 'latitude')),
                'The routing outlet selected by the GRDC check differs from the extracted station. Extract again for this GRDC station; the outlet will not be moved automatically.')
        stage_run('station_routing', configs(request, 'station_routing', task/'stages/station_routing', upstream))

    stage = task/'stages/calibration'
    stage.mkdir(parents=True)
    simulation = simulation_config(request, stage, upstream, calibrate=True)
    if 'station_routing' not in upstream:
        from backend.point_workflow import apply_point_routing
        apply_point_routing(simulation, upstream)
    simulation['case']['id'] = record['station']['id']
    write_ini(stage/'simulation.ini', simulation)
    cp['calibration'] = dict(output_dir=str(stage/'work'), simulation_config=str(stage/'simulation.ini'),
                             station_id=record['station']['id'], station_parameters='')
    if info['source'] == 'custom':
        manifest = Path(record['station']['manifest'])
        routing_manifest = task/'stages/routing/work/manifest.json'
        # The model uses UTC. A four-column CSV has no day-boundary metadata.
        binding = dict(schema_version=1, kind='custom_d8_observations', station_source='custom',
                       station_id=record['station']['id'],
                       observations=dict(info, day_timezone=info.get('day_timezone', 'unknown'),
                                         model_day_timezone='UTC', day_alignment='source_calendar_date_no_timezone_shift'),
                       delineation=dict(path=str(manifest), sha256=record['station']['manifest_sha256']),
                       routing=dict(path=str(routing_manifest), sha256=_sha(routing_manifest)))
        write_json(stage/'station-observations.json', binding)
        cp['calibration'].update(observation_source='custom_d8', custom_station=str(stage/'station-observations.json'),
                                 station_parameters=str(routing_manifest.parent))
        cp['observations'] = {k: str(value[k]) for k in ('calibration_start', 'calibration_end',
            'validation_start', 'validation_end', 'minimum_valid_fraction')}
    else:
        cp.remove_section('observations')
        cp['calibration'].update(observation_source='grdc', station_id=value['grdc_station_id'],
            grdc_check=upstream['grdc']['run_dir'], station_parameters=upstream['station_routing']['station_parameters'])
    limits = request['resources']
    cp['storage'].update(max_local_mb=str(min(2048, limits['max_task_gb']*1024)),
        max_file_mb=str(min(1024, limits['max_file_gb']*1024)),
        max_log_mb=str(min(64, limits['max_log_mb'])),
        minimum_free_mb=str(max(10240, limits['min_free_gb']*1024)),
        max_task_seconds=str(limits['max_task_seconds']),
        check_interval_seconds=str(min(1, limits['check_interval_seconds'])))
    write_ini(stage/'config.ini', cp)
    from backend.point_workflow import recovery_files
    protected = recovery_files(record, state, request)
    protected += [stage/'config.ini', stage/'simulation.ini', Path(__file__),
                  Path(__file__).with_name('calibration_support.py')]
    protected += list((Path(__file__).resolve().parents[1]/'scripts/calibration').glob('*.py'))
    if (stage/'station-observations.json').is_file():
        protected.append(stage/'station-observations.json')
    if info['source'] == 'grdc':
        protected.append(task/'grdc-accepted-outlet.json')
    for name in ('grdc', 'station_routing'):
        protected.extend(state['stages'].get(name, {}).get('artifacts', {}))
    write_json(task/'calibration-recovery.json', {'files': fingerprints(protected)})
    state['stages']['calibration'] = dict(status='running', started=time.time())
    write_json(state_path, state)
    try:
        execute_calibration_commands(request, stage, lock_fd, budget, info)
        verify_observation(info)
        accepted = adapters.collect(request, 'calibration', stage)
        state['stages']['calibration'].update(status='complete', finished=time.time(), outputs=accepted['outputs'],
            manifest=accepted['manifest'], artifacts=fingerprints(accepted['files']))
        write_json(state_path, state)
        return accepted['outputs']
    except BaseException as error:
        if isinstance(error, TaskWallTimeout):
            state['outcome_reason'] = 'wall_budget_exhausted'
        state['stages']['calibration'].update(status='failed', finished=time.time(), error=str(error))
        write_json(state_path, state)
        raise


def resumable(record, verify=False):
    stage = Path(record['task_dir'])/'stages/calibration'
    checkpoint = Path(record['task_dir'])/'calibration-recovery.json'
    if not checkpoint.is_file() or not (stage/'config.ini').is_file() or not (stage/'work/manifest.json').is_file():
        return False, 'The calibration search has no recovery record yet. A new attempt can be created; existing files are retained.'
    state = json.loads((Path(record['task_dir'])/'state.json').read_text())
    if not all(state.get('stages', {}).get(k, {}).get('status') == 'complete'
               for k in ('routing', 'parameters', 'meteorology', 'forcing')):
        return False, 'Upstream inputs for calibration have not been fully prepared.'
    if verify:
        saved = json.loads(checkpoint.read_text())
        require(fingerprints(saved['files']) == saved['files'], 'Calibration recovery inputs, configuration, code, or environment have changed. Create a new attempt.')
    return True, 'Resume the same calibration search; the existing entry point verifies fingerprints of code, configuration, observations, artifacts, and environment.'


def resume(record):
    from engine import task_lock
    from budgets import TaskBudget
    task = Path(record['task_dir'])
    with task_lock(task) as lock_fd:
        possible, reason = resumable(record, verify=True)
        require(possible, reason)
        request = json.loads((task/'request.json').read_text())
        state = json.loads((task/'state.json').read_text())
        stage = task/'stages/calibration'
        state.update(status='running')
        state.pop('error', None)
        state.pop('outcome_reason', None)
        entry = state['stages']['calibration']
        entry.update(status='running', started=time.time())
        entry.pop('error', None)
        write_json(task/'state.json', state)
        try:
            budget = TaskBudget(request, Path(record['output_dir']))
            execute_calibration_commands(request, stage, lock_fd, budget, record['observation'], resume=True)
            verify_observation(record['observation'])
            accepted = adapters.collect(request, 'calibration', stage)
            entry.update(status='complete', finished=time.time(), outputs=accepted['outputs'],
                         manifest=accepted['manifest'], artifacts=fingerprints(accepted['files']))
            state['status'] = 'complete'
            write_json(task/'state.json', state)
            return dict(status='complete', state=str(task/'state.json'), calibration=accepted['outputs'])
        except BaseException as error:
            state.update(status='failed', error=str(error))
            if isinstance(error, TaskWallTimeout):
                state['outcome_reason'] = 'wall_budget_exhausted'
            elif isinstance(error, subprocess.TimeoutExpired):
                state['outcome_reason'] = 'command_timeout'
            entry.update(status='failed', error=str(error), finished=time.time())
            write_json(task/'state.json', state)
            raise
