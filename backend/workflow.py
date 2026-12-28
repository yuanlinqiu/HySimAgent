"""Fixed local basin workflow. Model input never supplies commands or filesystem paths."""
from __future__ import annotations

import argparse
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from datetime import date, datetime, timedelta, timezone
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import uuid

from backend.vicglobal import registered_sources, verify_files
from backend.calibration_progress import read_calibration_progress
from backend.interruption_state import TASK_ACTIVE, close_cancelled_task, state_version
from backend.codex_bridge import write_private
from backend.tool_contracts import tool, TOOLS
from backend.task_archive import TaskArchive
from backend.simulation_timing import simulation_stage_metrics
from backend.workbench_registration import load_workflow_settings, workbench_output_root
from scripts.orchestration.engine_json import ensure_writable_output
from scripts.orchestration.storage_registration import storage_subdirectory

PROJECT = Path(__file__).resolve().parent.parent
ACTIVE = {'queued', 'preparing', 'validating', 'running'}
MAX_ACTIVE_RUNS = 10
RECOVERABLE = {'failed', 'interrupted', 'cancelled', 'timed_out'}
WORKBENCH_PURPOSES = ('engineering', 'calibration')
sys.path.append(str(PROJECT / 'scripts/orchestration'))
from lifecycle import identity, alive
from budgets import process_tree, stop_tree
from request import DEFAULTS


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def command_result(path):
    # run_task emits [run]/[reuse] progress lines before its final JSON object.
    # Only accept the terminal object; incomplete or trailing output still fails.
    output = Path(path).read_text(encoding='utf-8-sig').strip()
    start = output.rfind('\n{')
    value = json.loads(output[start+1:] if start >= 0 else output)
    if not isinstance(value, dict):
        raise ValueError('The command returned no structured result.')
    return value


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def plan_digest(record):
    fields = {key: record[key] for key in ('id', 'key', 'settings_hash', 'config_hash')}
    fields.update({key: record[key] for key in ('model_fingerprints', 'inherited_budget', 'logical_task_id',
                                               'archive_root', 'control_root') if key in record})
    return fingerprint(fields)


def submission_budget(value):
    if value is None:
        return None
    fields = {'started_utc', 'max_wall_seconds', 'authorization'}
    if (not isinstance(value, dict) or set(value) != fields
            or not isinstance(value['started_utc'], str)
            or type(value['max_wall_seconds']) is not int or value['max_wall_seconds'] < 1
            or not isinstance(value['authorization'], str) or not value['authorization'].strip()
            or len(value['authorization']) > 512):
        raise ValueError('Specify the UTC start, duration in whole positive seconds and authorisation for the total time limit.')
    try:
        started = datetime.fromisoformat(value['started_utc'].replace('Z', '+00:00'))
        deadline = started + timedelta(seconds=value['max_wall_seconds'])
    except (ValueError, OverflowError) as error:
        raise ValueError('The UTC start time or duration in seconds for the total time limit is invalid.') from error
    if started.utcoffset() != timedelta(0) or started > datetime.now(timezone.utc):
        raise ValueError('The start of the total time limit must be a UTC time in the past.')
    return dict(value, started_utc=started.isoformat(), deadline_utc=deadline.isoformat())


def record_budget(record):
    return record.get('submission', {}).get('budget') or record.get('inherited_budget') or record.get('default_wall_budget')


def ensure_wall_budget(record):
    if record_budget(record):
        return
    limits = read(record['config']).get('request', {}).get('resources', {})
    seconds = limits.get('max_task_seconds', DEFAULTS['max_task_seconds'])
    if type(seconds) not in (int, float) or not 0 < seconds < float('inf'):
        raise ValueError('The total wall-clock limit must be a finite positive number.')
    started_at = record.get('started', time.time())
    if record.get('attempt'):
        # For older runs, started refers to the latest launch; the pre-launch snapshot preserves the previous attempt.
        for snapshot in (Path(record['config']).parent/'attempts').glob('*/before.json'):
            previous = read(snapshot).get('started')
            if previous is not None:
                started_at = min(started_at, previous)
    started = datetime.fromtimestamp(started_at, timezone.utc)
    record['default_wall_budget'] = dict(started_utc=started.isoformat(), max_wall_seconds=seconds,
        deadline_utc=(started + timedelta(seconds=seconds)).isoformat(), authorization='Total wall-clock limit for the confirmed simulation configuration')


def budget_remaining(record):
    budget = record_budget(record)
    return (datetime.fromisoformat(budget['deadline_utc']).timestamp() - time.time()
            if budget else float('inf'))


def managed_output_directory(record_path, record):
    """Bind historical outputs to their sealed, server-generated preparation input."""
    try:
        record_path = Path(record_path).absolute()
        config_path = record_path.parent / 'input-prep.json'
        if (record_path.resolve() != record_path or config_path.resolve() != config_path
                or Path(record['config']) != config_path):
            raise ValueError()
        config = read(config_path)
        if fingerprint(config) != record['config_hash']:
            raise ValueError()
        run_id, comid = record['id'], record['contract']['comid']
        if not isinstance(run_id, str) or not re.fullmatch(r'[a-f0-9]{32}', run_id):
            raise ValueError()
        task_id = f'wb_{comid}_{run_id[:12]}'
        output = Path(config['output_dir']).parent
        request = config['request']
        if (not output.is_absolute() or '..' in output.parts or output.resolve() != output
                or output.name != task_id or output == PROJECT or PROJECT in output.parents
                or Path(config['output_dir']) != output/'inputs'
                or request['task_id'] != task_id or request['basin']['comid'] != comid
                or Path(request['output_root']) != output/'tasks'
                or Path(record['output_dir']) != output
                or Path(record['task_dir']) != output/'tasks'/task_id):
            raise ValueError()
        if logical_task_id := record.get('logical_task_id'):
            archive = TaskArchive(record['archive_root'])
            if (record_path.parent != archive.control_directory(logical_task_id, run_id)
                    or output.parent != archive.directory(logical_task_id)):
                raise ValueError()
        return output
    except (OSError, ValueError, TypeError, KeyError) as error:
        raise ValueError('Results cannot be accessed or cleared because the path differs from the original plan or the preparation settings have changed.') from error


def process_alive(pid):
    try:
        cmd = Path(f'/proc/{int(pid)}/cmdline').read_bytes()
        return (b'workflow.py' in cmd or b'backend.workflow' in cmd) and b'--worker' in cmd
    except (OSError, TypeError, ValueError):
        return False


def worker_alive(record):
    """New workers are identified across PID reuse and WSL boots."""
    owner = record.get('owner')
    return alive(owner) if owner else process_alive(record.get('pid'))


def executor_alive(record, record_path):
    return (worker_active(record, record_path) or alive(record.get('child_owner', {}))
            or any(alive(child) for child in record.get('children', ())) or task_locked(record)
            or attempt_lock_held(record, record_path, 'child.lock')
            or lock_held(record_path.parent/'execution.lock'))


def lock_held(path):
    try:
        with path.open('r') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except FileNotFoundError:
        return False
    except BlockingIOError:
        return True
    else:
        return False


def attempt_lock_held(record, record_path, filename):
    return bool(record.get('attempt') and
                lock_held(record_path.parent/'attempts'/record['attempt']/filename))


def worker_active(record, record_path):
    return worker_alive(record) or attempt_lock_held(record, record_path, 'worker.lock')


def task_locked(record):
    return lock_held(Path(record['task_dir'])/'.lock')


def simulation_run(record, state):
    """Follow exact receipts, never choose a newest run."""
    entry = state.get('stages', {}).get('simulation', {})
    attempt = Path(entry.get('attempt', Path(record['task_dir']) / 'stages/simulation'))
    receipt = attempt / 'receipt.json'
    run = entry.get('outputs', {}).get('run_dir')
    if receipt.is_file():
        run = read(receipt).get('run_dir')
    if run and Path(record['output_dir']).resolve() in Path(run).resolve().parents:
        return Path(run)
    return None


def stage_summary(entry, running):
    result = {k: entry[k] for k in ('status', 'error', 'outputs', 'started_utc', 'finished_utc') if k in entry}
    if not running and result.get('status') in ACTIVE:
        result['status'] = 'interrupted'
    try:
        start = entry.get('started', entry.get('started_utc'))
        end = entry.get('finished', entry.get('completed_utc', entry.get('finished_utc')))
        stamp = lambda value: datetime.fromisoformat(value.replace('Z', '+00:00')).timestamp() if isinstance(value, str) else value
        if start is not None and (running or end is not None):
            result['elapsed_seconds'] = round(max(0, (stamp(end) if end else time.time()) - stamp(start)), 1)
    except (TypeError, ValueError):
        pass
    return result


def validate_simulation_period(period, purpose):
    if not isinstance(period, dict) or set(period) != {'start', 'end'}:
        raise ValueError('Enter the simulation start and end dates.')
    try:
        start, end = (date.fromisoformat(period[key]) for key in ('start', 'end'))
    except (TypeError, ValueError):
        raise ValueError('Enter valid simulation start and end dates.') from None
    if end <= start:
        raise ValueError('The simulation requires at least two days. The end date must follow the start date.')
    if purpose == 'engineering' and (end - start).days > 3 * 366:
        raise ValueError('Engineering trial runs are limited to three years.')


def require_workbench_purpose(purpose):
    if purpose == 'evaluation':
        raise ValueError('Select a trial run or calibration. The separate simulation and observation evaluation option has been removed.')
    if purpose not in WORKBENCH_PURPOSES:
        raise ValueError('Select a trial run or calibration.')


def is_d8_model_domain(report):
    station = report.get('station')
    # Early point-catchment records lack an extraction-mode field; their station manifest supplies the actual VIC domain.
    return (report.get('extraction_mode') == 'd8' or report.get('scope') == 'custom_station_d8'
            or bool(station and (station.get('extraction_mode') == 'd8' or not station.get('model_domain'))))


def require_workbench_domain(report):
    if is_d8_model_domain(report):
        raise ValueError('New tasks only use the complete upstream basin of MERIT units. Extract the basin again before creating the task.')
    comparison = report.get('reference_area_comparison') or {}
    if comparison.get('status') == 'warning':
        from backend.stations import AREA_REVIEW_MESSAGE
        raise ValueError(AREA_REVIEW_MESSAGE)
    # Automatic spatial acceptance skips only separate point selection; configuration and submission still use the existing entrypoints.
    from .station_reference import require_spatial_release
    require_spatial_release(report)


def contract(context):
    basin, draft = context.get('basin', {}), context.get('draft', {})
    comid = basin.get('comid')
    if type(comid) is not int or not 0 < comid < 100000000:
        raise ValueError('Delineate the selected basin first.')
    if draft.get('basin', {}).get('comid') != comid:
        raise ValueError('The simulation settings do not match the current basin. Configure the simulation again.')
    purpose = draft.get('purpose')
    require_workbench_purpose(purpose)
    if 'evaluation' in draft:
        raise ValueError('Remove the separate observation evaluation settings from the trial run or calibration.')
    period = draft.get('period', {})
    validate_simulation_period(period, purpose)
    target = dict(comid=comid, period=dict(period), purpose=purpose)
    if purpose == 'calibration':
        from backend.calibration_support import normalize_calibration
        target['calibration'] = normalize_calibration(draft.get('calibration'), period)
    station = basin.get('station')
    if station:
        target['station'] = deepcopy(station)
        if draft.get('basin', {}).get('station') != station:
            raise ValueError('The configured outlet differs from the station outlet. Save the settings again.')
    elif draft.get('basin', {}).get('station'):
        raise ValueError('The selected station belongs to a different reach record.')
    if purpose == 'calibration':
        from backend.calibration_support import check_station_binding
        check_station_binding(target['calibration'], station)
    return target


def recorded_contract(record):
    target = deepcopy(record['contract'])
    if not isinstance(target, dict):
        raise ValueError('The task configuration saved in this run record is invalid.')
    if target.get('purpose') == 'calibration':
        from backend.calibration_support import normalize_calibration
        # Plans saved before algorithm choice was introduced used SCE-UA.
        target['calibration'].setdefault('algorithm', 'sceua')
        target['calibration'] = normalize_calibration(target['calibration'], target['period'])
    return target


def observation_matches(evidence):
    if not isinstance(evidence, dict):
        return False
    try:
        from backend.calibration_support import verify_observation
        verify_observation(evidence)
    except (OSError, ValueError, TypeError, KeyError):
        return False
    return True


def context_runs(workflow, run_ids, context):
    """Match owned records and sealed observations. Model products are read on demand."""
    try:
        target = contract(context) if context.get('draft') else None
    except (KeyError, TypeError, ValueError):
        target = None
    settings_hash = None
    if target and run_ids:
        try:
            settings_hash = fingerprint(load_workflow_settings(workflow.config_path))
        except (OSError, ValueError):
            pass
    rows, matches, observations = [], [], {}
    for run_id in run_ids:
        try:
            record = read(workflow.record_path(run_id))
            if record['id'] != run_id:
                raise ValueError('The run index ID does not match the run record.')
            saved = recorded_contract(record)
            same_contract = target is not None and saved == target
            same_settings = settings_hash is not None and record.get('settings_hash') == settings_hash
            status = record['status']
            rows.append(dict(id=run_id, status=status, stage=record.get('stage'), period=saved['period'],
                             purpose=saved['purpose'], contract_match=same_contract, settings_match=same_settings))
            if same_contract and same_settings and status not in ('cleared', 'clearing', 'cleanup_failed'):
                if saved['purpose'] == 'calibration':
                    evidence = record.get('observation')
                    key = fingerprint(evidence)
                    if key not in observations:
                        observations[key] = observation_matches(evidence)
                    rows[-1]['observation_match'] = observations[key]
                    if not observations[key]:
                        continue
                matches.append(run_id)
        except (OSError, ValueError, TypeError, KeyError):
            rows.append(dict(id=run_id, status='unavailable'))
    if target is None:
        status = 'no_configuration'
    elif len(matches) > 1:
        status = 'ambiguous'
    elif run_ids and (settings_hash is None or any(row['status'] == 'unavailable' for row in rows)):
        status = 'unavailable'
    else:
        status = 'matched' if matches else 'no_match'
    return dict(match_status=status, matched_run_id=matches[0] if status == 'matched' else None, runs=rows)


class ArchiveIndexError(ValueError):
    pass


class BasinWorkflow:
    def __init__(self, store, cache, config_path=None, *, archive_root=None):
        self.store = store
        self.root = Path(cache).resolve() / 'workflows'
        self.root.mkdir(parents=True, exist_ok=True)
        self.config_path = Path(config_path or PROJECT/'config/tasks/workbench-workflow.local.json')
        self.archive = TaskArchive(archive_root) if archive_root is not None else None
        self.archive_root = self.archive.root if self.archive else None

    def register_task(self, request=None):
        return self.archive.reserve(request).name if self.archive else None

    def task_directory(self, logical_task_id):
        if self.archive is None:
            raise ValueError('The current execution entry point has no task archive registration.')
        return self.archive.directory(logical_task_id)

    def _record_in_slot(self, slot):
        local, pointer = slot/'record.json', slot/'archive.json'
        if not pointer.exists() and not pointer.is_symlink():
            return local if local.is_file() else None
        # The control directory stores references; the task directory owns actual configurations, logs and receipts.
        if self.archive is None or slot.is_symlink() or local.exists() or local.is_symlink() or pointer.is_symlink():
            raise ValueError('The numerical Run archive index does not match the current registration.')
        reference = read(pointer)
        if not isinstance(reference, dict) or set(reference) != {'logical_task_id'}:
            raise ValueError('The numerical Run archive index has an invalid format.')
        path = self.archive.control_directory(reference['logical_task_id'], slot.name)/'record.json'
        if not path.is_file() or path.is_symlink():
            raise ValueError('The numerical Run archive control record is missing or points to another location.')
        record = read(path)
        if (not isinstance(record, dict) or record.get('id') != slot.name
                or record.get('logical_task_id') != reference['logical_task_id']
                or record.get('control_root') != str(self.root) or record.get('archive_root') != str(self.archive_root)):
            raise ValueError('The numerical Run archive control record does not match the index.')
        return path

    def _record_paths(self):
        for slot in self.root.iterdir():
            if not slot.is_dir():
                continue
            try:
                path = self._record_in_slot(slot)
            except (OSError, ValueError, TypeError) as error:
                raise ArchiveIndexError(f'The shared queue cannot verify Run index {slot.name}; the current number of running tasks needs verification.') from error
            if path is not None:
                yield path

    def _run_directory(self, run_id, logical_task_id):
        if logical_task_id is None:
            return self.root/run_id
        return self.archive.control_directory(logical_task_id, run_id, registered=False)

    def _publish_plan(self, run_dir, config, record):
        logical_task_id = record.get('logical_task_id')
        if logical_task_id is not None:
            self.archive.reserve(record['contract'], logical_task_id=logical_task_id)
        run_dir.mkdir(parents=logical_task_id is not None, mode=0o700)
        write_private(run_dir/'input-prep.json', config)
        write_private(run_dir/'record.json', record)
        if logical_task_id is not None:
            write_private(self.root/record['id']/'archive.json', dict(logical_task_id=logical_task_id))

    def _archive_fields(self, logical_task_id):
        if logical_task_id is None:
            return {}
        return dict(logical_task_id=logical_task_id, archive_root=str(self.archive_root),
                    control_root=str(self.root))

    def _historical(self, path, record):
        from backend.run_evidence import historical_output
        return historical_output(self, path, record)

    def _delivery_path(self, run_id, attempt):
        path = self.record_path(run_id)
        history = self._historical(path, read(path))
        control = path.parent if not history else self.archive.control_directory(history[1].parent.name, run_id)
        return control/'attempts'/attempt/'delivery.json'

    @contextmanager
    def transaction(self):
        with (self.root/'control.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def record_path(self, run_id):
        if not isinstance(run_id, str) or not re.fullmatch(r'[a-f0-9]{32}', run_id):
            raise ValueError('Invalid workflow run ID')
        path = self._record_in_slot(self.root/run_id)
        if path is None:
            raise ValueError('This basin task could not be found.')
        return path

    @property
    def enabled(self):
        try:
            return read(self.config_path).get('enabled') is True
        except (OSError, ValueError):
            return False

    def call(self, name, arguments, context, *, logical_task_id=None):
        if not isinstance(arguments, dict):
            raise ValueError('Tool arguments must be an object.')
        if name == 'workbench_context':
            from backend.context_tools import read_context
            return read_context(arguments,context)
        if name.startswith('diagnostic_'):
            from backend.diagnostic_tools import run_call
            return run_call(self,name,arguments,context,project=PROJECT)
        if name.startswith('expert_diagnosis_'):
            return self.expert_call(name,arguments,context)
        if name == 'basin_simulation_plan' and not arguments:
            return (self.plan(context, logical_task_id=logical_task_id) if logical_task_id is not None
                    else self.plan(context))
        if name in ('basin_simulation_start', 'basin_simulation_status') and set(arguments) == {'run_id'}:
            record = read(self.record_path(arguments['run_id']))
            if record['id'] != arguments['run_id'] or recorded_contract(record) != contract(context):
                raise ValueError('The task does not match the basin or period submitted for this turn.')
            return self.start(record['id']) if name.endswith('_start') else self.status(record['id'])
        raise ValueError('Unknown tool or arguments. Commands, paths and configuration overrides cannot be submitted here.')

    def expert_call(self, name, arguments, context):
        from backend.diagnostic_tools import expert_call
        return expert_call(self,name,arguments,context,project=PROJECT)

    def plan(self, context, *, logical_task_id=None):
        if logical_task_id is not None:
            self.task_directory(logical_task_id)
        target = contract(context)
        require_workbench_domain(context['basin'])
        if not self.config_path.is_file():
            raise ValueError('Register the local model data in config/tasks/workbench-workflow.local.json first.')
        source_registrations = {}
        settings = load_workflow_settings(self.config_path, registrations=source_registrations)
        if settings.get('enabled') is not True:
            raise ValueError('The local modelling workflow is disabled.')
        from backend.workbench_readiness import require_readiness
        readiness_report = {key: context['basin'][key]
                            for key in ('geographic_bounds', 'station_geographic_bounds', 'model_interior_point') if key in context['basin']}
        observation = None
        if target['purpose'] == 'calibration':
            from backend.calibration_support import require_observations, workbench_candidate_parallelism
            parallelism = workbench_candidate_parallelism(target['calibration'], settings)
            observation_settings = dict(settings)
            if self.store.config.get('grdc_stations'):
                observation_settings['grdc_stations'] = self.store.config['grdc_stations']
            observation = require_observations(target, observation_settings)
            executable = settings.get('calibration_python') or settings.get('input_preparation', {}).get('runtime', {}).get('calibration_python')
            if not executable or not Path(executable).is_file():
                raise ValueError('Register the project Conda interpreter for calibration_python first.')
            executable_path = Path(executable).resolve()
            other_prefixes = {Path(value).resolve().parent.parent for key, value in
                              settings.get('input_preparation', {}).get('runtime', {}).items()
                              if 'python' in key and key != 'calibration_python'}
            if (not Path(executable).is_absolute() or (PROJECT/'.venv').resolve() not in executable_path.parents
                    or not (executable_path.parent.parent/'conda-meta').is_dir()
                    or executable_path.parent.parent in other_prefixes or not os.access(executable_path, os.X_OK)):
                raise ValueError('Calibration requires a dedicated executable Conda interpreter in the project .venv/ directory.')
        readiness = require_readiness(settings, target, readiness_report, getattr(self.store, 'config', None))
        selection = readiness['vicglobal_selection']
        region = selection['region']
        vicglobal = dict(region=region, root=registered_sources(settings)[region])
        from backend.workbench_config import model_settings, verify_model_fingerprints
        run_id = uuid.uuid4().hex
        archive_id = (logical_task_id or run_id) if self.archive else None
        output_root = (self.archive.directory(archive_id, registered=False) if archive_id is not None
                       else workbench_output_root(settings, PROJECT))
        if output_root is None:
            raise ValueError('Register the workbench output_root or config/tasks/storage.local.json.')
        ensure_writable_output(output_root)
        run_dir = self._run_directory(run_id, archive_id)
        fixed, model_fingerprints, model_templates = model_settings(
            settings['input_preparation'], run_dir, point=bool(target.get('station')), purpose=target['purpose'])
        if target['purpose'] == 'calibration':
            fixed['candidate_parallelism'] = parallelism
        spatial_proof = context.get('_spatial_proof', {})
        basin = context['basin']
        if not spatial_proof and ('source_fingerprint' in basin or 'grdc_registered_area_km2' in basin):
            from backend.spatial import report_proof
            spatial_proof = report_proof(basin)
        if spatial_proof or target.get('station'):
            from backend.spatial import verify_report_proof
            verify_report_proof(self.store, self.config_path, spatial_proof, target.get('station'))
        key_data = dict(contract=target, settings=settings, model_fingerprints=model_fingerprints,
                        readiness_report=readiness_report, spatial_proof=spatial_proof, vicglobal_selection=selection)
        if observation:
            key_data['observation'] = observation
        if self.archive:
            key_data.update(archive_root=str(self.archive_root), logical_task_id=logical_task_id)
        elif settings.get('output_root') is None:
            key_data['output_root'] = str(output_root)
        key = fingerprint(key_data)
        with self.transaction():
            previous = self._matching_plan(key)
        if previous:
            return dict(self.status(previous), readiness=readiness)
        # Source reads and vector copying can take minutes. Keep them outside the
        # control lock so another run can receive its cancellation immediately.
        report = self.store.upstream(target['comid'])['report']
        if spatial_proof.get('source_fingerprint') and report.get('source_fingerprint') != spatial_proof['source_fingerprint']:
            raise ValueError('The MERIT-Basins source partition changed during planning. Prepare the spatial evidence again.')
        codes = sorted({str(cid)[:2] for cid in report['upstream_comids']})
        partitions = [self.store.exact_partition(code, lambda *a, **k: None) for code in codes]
        config = deepcopy(settings['input_preparation'])
        config.get('runtime', {}).pop('calibration_python', None)
        config['model_templates'] = model_templates
        sources = config['sources']
        sources['merit_basins'] = dict(partitions=partitions,
            crs_if_missing=self.store.config.get('crs_if_missing'),
            missing_crs_reason=self.store.config.get('missing_crs_reason'))
        sources['vicglobal'] = vicglobal
        task_id = f'wb_{target["comid"]}_{run_id[:12]}'
        output = (storage_subdirectory(output_root, task_id)
                  if archive_id is None and settings.get('output_root') is None else output_root / task_id)
        if not output.is_absolute() or output == PROJECT or PROJECT in output.parents:
            raise ValueError('Write run outputs to a separate directory on the registered data drive.')
        config['output_dir'] = str(output/'inputs')
        config['request'].update(task_id=task_id, basin={'comid': target['comid']},
            period=target['period'], output_root=str(output/'tasks'), task='simulate',
            time_policy=dict(purpose='engineering', warmup=None, evaluation=None),
            forcing={'mode': 'run'}, execution_policy={'checks': 'inputs_once'})
        config['request'].pop('analysis', None)
        with self.transaction():
            if fingerprint(load_workflow_settings(self.config_path)) != fingerprint(settings):
                raise ValueError('The local data registration changed during planning. Generate a new plan.')
            verify_model_fingerprints(model_fingerprints)
            verify_files(vicglobal, selection)
            # Two concurrent callers may prepare the same contract. Only one
            # publishes a record; both receive the same managed run.
            previous = self._matching_plan(key)
            if previous:
                return dict(self.status(previous), readiness=readiness)
            config_path = run_dir / 'input-prep.json'
            record = dict(id=run_id, key=key, contract=target, status='planned',
                created=time.time(), settings_path=str(self.config_path.resolve()), settings_hash=fingerprint(settings),
                config=str(config_path), config_hash=fingerprint(config),
                model_settings=fixed, model_fingerprints=model_fingerprints,
                output_dir=str(output), task_dir=str(output/'tasks'/task_id),
                area_provenance=sources['hydro']['area_provenance'], stage='planned', readiness_report=readiness_report,
                vicglobal_selection=selection)
            if source_registrations:
                record['source_registrations'] = source_registrations
            if context.get('_expert_binding'):
                record.update(expert_binding=deepcopy(context['_expert_binding']),
                              expert_context_id=context.get('_expert_context_id',''))
            if target.get('station'):
                record['station'] = target['station']
            if spatial_proof:
                record['spatial_proof'] = spatial_proof
            if observation:
                record['observation'] = observation
                record['calibration_python'] = executable
            record.update(self._archive_fields(archive_id))
            self._publish_plan(run_dir, config, record)
            return dict(self.status(run_id), readiness=readiness)

    def _matching_plan(self, key):
        records = (read(path) for path in self._record_paths())
        for record in sorted(records, key=lambda value: value.get('created', 0), reverse=True):
            if record['key'] == key and record['status'] != 'cleared':
                return record['id']
        return None

    def start(self, run_id, *, idempotency_key=None, budget=None, via_host=False, expected_plan_digest=None):
        if idempotency_key is not None and (not isinstance(idempotency_key, str)
                or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', idempotency_key)):
            raise ValueError('Use 1–128 letters, digits or ._:- characters for the submission key.')
        budget = submission_budget(budget)
        with self.transaction():
            path = self.record_path(run_id)
            record = read(path)
            if record.get('inherited_budget'):
                inherited = record['inherited_budget']
                if budget is not None and budget != inherited:
                    raise ValueError('A new attempt must keep the original wall-clock deadline.')
                budget = inherited
            digest = plan_digest(record)
            if expected_plan_digest is not None and expected_plan_digest != digest:
                raise ValueError('The submitted plan digest differs from the saved plan.')
            if idempotency_key is not None:
                for candidate in self._record_paths():
                    bound = read(candidate)
                    if bound.get('submission', {}).get('key') != idempotency_key:
                        continue
                    if (bound['id'] != run_id or bound['submission']['plan_digest'] != digest
                            or bound['submission'].get('budget') != budget):
                        raise ValueError('This submission key is linked to a different plan or budget.')
                    original = bound['submission'].get('attempt')
                    if original is None and bound.get('resume_requested') is False:
                        original = bound.get('attempt')
                    return dict(self.status(run_id), idempotent=True, submitted_attempt=original)
            if record['status'] != 'planned':
                if idempotency_key is not None:
                    raise ValueError('This plan was already submitted. Look it up with the original submission key or run ID.')
                return self.status(run_id)
            require_workbench_purpose(record['contract'].get('purpose'))
            require_workbench_domain(record['contract'])
            if budget is None:
                ensure_wall_budget(record)
            self._check_new_attempt_inputs(record)
            record['submission'] = {'key': idempotency_key, 'plan_digest': digest, 'budget': budget}
            return self._launch(path, record, via_host=via_host)

    def host_owner(self):
        try:
            owner = read(self.root/'host.json')
        except FileNotFoundError:
            return None
        # A shared lock works across PID namespaces even when the client cannot
        # inspect the independent host's /proc entries.
        return owner if lock_held(self.root/'host.lock') else None

    def _starting(self, record):
        if record['status'] not in ACTIVE:
            return False
        if record['status'] == 'queued' and record.get('host_dispatch'):
            receipt = self.record_path(record['id']).parent/'attempts'/record['attempt']/'dispatch.json'
            if not receipt.is_file():
                return self.host_owner() == record['host_dispatch']
            return time.time()-read(receipt)['claimed'] < 10
        return time.time()-record.get('started', 0) < 10

    def _check_capacity(self, path, *, picking_up=False):
        # Review both accepted submissions and dispatch within the control transaction to prevent late starts exceeding concurrency limits.
        occupied = 0
        for candidate in self._record_paths():
            record = read(candidate)
            running = executor_alive(record, candidate)
            if candidate == path:
                if running or (not picking_up and self._starting(record)):
                    raise ValueError('This basin task still has active execution processes: ' + record['id'])
            elif running or self._starting(record):
                occupied += 1
        if occupied >= MAX_ACTIVE_RUNS:
            raise ValueError(f'The basin concurrency limit has been reached ({MAX_ACTIVE_RUNS}). Submit when a slot becomes available.')

    def _launch(self, path, record, resume=False, *, via_host=False):
        ensure_wall_budget(record)
        if budget_remaining(record) <= 0:
            raise ValueError('This submission has reached its wall-clock time limit.')
        host = self.host_owner() if via_host else None
        if via_host and host is None:
            raise ValueError('Start the execution service in its host terminal before launching a run.')
        self._check_capacity(path)
        attempt = uuid.uuid4().hex[:12]
        attempt_dir = path.parent / 'attempts' / attempt
        attempt_dir.mkdir(parents=True)
        write_private(attempt_dir / 'before.json', record)
        if not resume and 'submission' in record:
            record['submission']['attempt'] = attempt
        record.update(status='queued', stage='queued', started=time.time(), attempt=attempt,
                      resume_requested=resume, host_dispatch=host)
        for key in ('finished', 'error', 'outcome_reason', 'owner', 'pid', 'child_owner', 'children',
                    'cancel_requested', 'worker_stages'):
            record.pop(key, None)
        write_private(path, record)
        if via_host:
            return dict(self.status(record['id']), launched=False, submitted=True)
        proc = self._spawn(path, record, attempt_dir)
        return dict(self.status(record['id']), launched=True, worker_pid=proc.pid)

    def _spawn(self, path, record, attempt_dir):
        argv = [sys.executable, '-B', '-m', 'backend.workflow', '--attempt', record['attempt'],
                '--worker', str(path)]
        try:
            with (attempt_dir/'worker.log').open('ab') as log:
                for launch in (1, 2):
                    try:
                        return subprocess.Popen(argv, cwd=PROJECT,
                                                env=worker_environment(path.parent, self.root, self.archive_root),
                                                stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                                start_new_session=True)
                    except OSError as error:
                        if launch != 1 or error.errno != errno.EAGAIN:
                            raise
                        write_private(attempt_dir/'launch-retry.json',
                                      dict(failed_launch=launch, next_launch=2, errno=error.errno,
                                           reason=str(error), recorded_at=time.time()))
                        time.sleep(.1)
        except OSError as error:
            record.update(status='failed', finished=time.time(), outcome_reason='launch_failed', error=str(error))
            write_private(path, record)
            raise

    def serve(self, poll_interval=1):
        """Dispatch filesystem queue receipts from an independently started host."""
        children = set()
        with (self.root/'host.lock').open('a') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise ValueError('An execution host is already using this control directory.') from error
            owner_path = self.root/'host.json'
            owner = dict(identity(os.getpid()), instance=uuid.uuid4().hex)
            write_private(owner_path, owner)
            try:
                while True:
                    children = {child for child in children if child.poll() is None}
                    with self.transaction():
                        for path in self._record_paths():
                            record = read(path)
                            if record['status'] != 'queued' or record.get('host_dispatch') != owner:
                                continue
                            attempt_dir = path.parent/'attempts'/record['attempt']
                            receipt = attempt_dir/'dispatch.json'
                            if receipt.is_file():
                                continue
                            write_private(receipt, dict(claimed=time.time()))
                            try:
                                children.add(self._spawn(path, record, attempt_dir))
                            except OSError:
                                continue
                    time.sleep(poll_interval)
            finally:
                owner_path.unlink(missing_ok=True)

    def cancel(self, run_id):
        with self.transaction():
            path = self.record_path(run_id)
            record = read(path)
            current = self.status(run_id)
            if not current['can_cancel']:
                raise ValueError('This task cannot be stopped in its current state. Check the run status.')
            if not record.get('attempt'):
                raise ValueError('Legacy tasks do not support safe termination here. Stop the task from its original execution terminal.')
            # Worker checks its own attempt marker; HTTP never signals a saved PID.
            write_private(path.parent/'attempts'/record['attempt']/'cancel.json', {'requested': time.time()})
            return dict(self.status(run_id), cancel_requested=True)

    def _unchanged(self, record):
        settings = load_workflow_settings(self.config_path)
        if fingerprint(settings) != record['settings_hash']:
            raise ValueError('The local data registration has changed. Generate a new plan.')
        config = read(record['config'])
        if fingerprint(config) != record['config_hash']:
            raise ValueError('The preparation settings have changed. Generate a new plan.')
        if 'vicglobal_selection' in record:
            verify_files(config['sources']['vicglobal'], record['vicglobal_selection'])
        if 'model_fingerprints' in record:
            from backend.workbench_config import verify_model_fingerprints
            verify_model_fingerprints(record['model_fingerprints'])
        if record.get('observation'):
            from backend.calibration_support import verify_observation
            verify_observation(record['observation'])
        if record.get('evaluation'):
            from backend.evaluation_support import verify_evaluation
            verify_evaluation(record['evaluation'])
        return settings

    def _check_new_attempt_inputs(self, record):
        settings = self._unchanged(record)
        if 'readiness_report' not in record or not record.get('vicglobal_selection'):
            raise ValueError('The VICGlobal source-selection evidence is missing. Generate a new plan.')
        from backend.workbench_readiness import require_readiness
        current = require_readiness(settings, record['contract'], record['readiness_report'],
                                    getattr(self.store, 'config', None))['vicglobal_selection']
        if current != record['vicglobal_selection']:
            raise ValueError('The VICGlobal source-selection evidence has changed. Generate a new plan.')
        if record.get('spatial_proof') or record.get('station'):
            from backend.spatial import verify_report_proof
            verify_report_proof(self.store, self.config_path, record.get('spatial_proof', {}),
                                record.get('station'), require_area_match=True)
        return settings

    def resume(self, run_id, *, via_host=False):
        with self.transaction():
            path = self.record_path(run_id)
            record = read(path)
            current = self.status(run_id)
            if not current['can_resume']:
                raise ValueError(current['recovery_reason'])
            self._unchanged(record)
            return self._launch(path, record, resume=True, via_host=via_host)

    def retry(self, run_id):
        with self.transaction():
            source_path = self.record_path(run_id)
            source = read(source_path)
            require_workbench_purpose(source['contract'].get('purpose'))
            require_workbench_domain(source['contract'])
            if not self.status(run_id)['can_retry']:
                raise ValueError('A new attempt cannot be created in the current task state.')
            ensure_wall_budget(source)
            settings = self._check_new_attempt_inputs(source)
            config = deepcopy(read(source['config']))
            new_id = uuid.uuid4().hex
            task_id = f'wb_{source["contract"]["comid"]}_{new_id[:12]}'
            archive_id = source.get('logical_task_id')
            if self.archive and archive_id is None:
                history = self._historical(source_path, source)
                if history:
                    archive_id = history[1].parent.name
                else:
                    # Retries of unmigrated tasks retain each task's earliest logical identity.
                    origin = source
                    seen = {run_id}
                    while previous := origin.get('retry_of'):
                        if previous in seen:
                            raise ValueError('The historical retry chain contains a cycle.')
                        seen.add(previous)
                        origin = read(self.record_path(previous))
                    archive_id = origin.get('logical_task_id', origin['id'])
            if archive_id is not None:
                output_root = self.archive.directory(archive_id, registered=False)
            elif settings.get('output_root') is not None:
                output_root = workbench_output_root(settings, PROJECT)
            else:
                output_root = Path(source['output_dir']).parent
            ensure_writable_output(output_root)
            output = output_root / task_id
            if output == PROJECT or PROJECT in output.parents:
                raise ValueError('Write run outputs to a separate directory on the registered data drive.')
            config['output_dir'] = str(output / 'inputs')
            config['request'].update(task_id=task_id, output_root=str(output / 'tasks'))
            directory = self._run_directory(new_id, archive_id)
            record = {k: deepcopy(source[k]) for k in ('key', 'contract', 'settings_path', 'settings_hash',
                      'area_provenance', 'station', 'observation', 'calibration_python',
                      'expert_binding', 'expert_context_id', 'model_settings', 'model_fingerprints',
                      'readiness_report', 'spatial_proof', 'vicglobal_selection', 'source_registrations') if k in source}
            if budget := record_budget(source):
                record['inherited_budget'] = budget
            record.update(id=new_id, created=time.time(), status='planned', stage='planned', retry_of=run_id,
                          config=str(directory/'input-prep.json'), config_hash=fingerprint(config),
                          output_dir=str(output), task_dir=str(output/'tasks'/task_id))
            record.update(self._archive_fields(archive_id))
            self._publish_plan(directory, config, record)
            return self.status(new_id)

    def status(self, run_id):
        record_path = self.record_path(run_id)
        record = read(record_path)
        if record['id'] != run_id:
            raise ValueError('The run index ID does not match the run record.')
        result = {k: record[k] for k in ('id', 'contract', 'status', 'stage', 'area_provenance',
                  'output_dir', 'task_dir', 'error', 'finished', 'results', 'started', 'created', 'attempt',
                  'retry_of', 'outcome_reason', 'model_settings', 'logical_task_id') if k in record}
        result['plan_digest'] = plan_digest(record)
        history = self._historical(record_path, record)
        if history:
            from backend.run_evidence import remap_saved_paths
            result = remap_saved_paths(result, history)
            result['logical_task_id'] = history[1].parent.name
        budget = record_budget(record)
        if budget:
            result['wall_deadline_utc'] = budget['deadline_utc']
        live = executor_alive(record, record_path)
        starting = self._starting(record)
        result['active_executor'] = live or starting
        if record['status'] in ACTIVE and not result['active_executor']:
            result.update(status='interrupted', outcome_reason='executor_lost',
                          error='The task execution process has exited; the original attempt is retained.')
        running = result['status'] in ACTIVE
        result['elapsed_seconds'] = round(max(0, record.get('finished', time.time()) - record['started']), 1) if record.get('started') else 0
        if result['status'] == 'interrupted' and not record.get('finished'):
            result['elapsed_seconds'] = None  # The exit time is unknown after a crash/reboot.
        contract = record.get('contract', {})
        historical_evaluation = contract.get('purpose') == 'evaluation'
        historical_d8 = is_d8_model_domain(contract)
        result['can_cancel'] = running and bool(record.get('attempt')) and (worker_active(record, record_path) or starting)
        result['cancel_requested'] = bool(record.get('attempt') and (record_path.parent/'attempts'/record['attempt']/'cancel.json').exists())
        result['can_resume'] = False
        result['can_retry'] = (not historical_evaluation and not historical_d8
                               and result['status'] in RECOVERABLE and not live)
        result['recovery_reason'] = 'The task has not finished yet.' if running else 'The current state does not require recovery.'
        result['stages'] = {k: stage_summary(v, running) for k, v in record.get('worker_stages', {}).items()}
        state_path = Path(result['task_dir'])/'state.json'
        state = {}
        if record['status'] not in ('cleared', 'clearing', 'cleanup_failed') and state_path.is_file():
            state = read(state_path)
            if history:
                state = remap_saved_paths(state, history)
            result['task_status'] = state.get('status')
            if result['status'] in RECOVERABLE and not live and result['task_status'] in TASK_ACTIVE:
                result['task_status'] = 'interrupted'
            result['stages'] = {k: stage_summary(v, running) for k, v in state.get('stages', {}).items()}
            run = simulation_run(remap_saved_paths(record, history) if history else record, state)
            if run and (run/'manifest.json').is_file():
                simulation = read(run/'manifest.json')
                result['simulation_stages'] = {k: stage_summary(v, running) for k, v in simulation.get('stages', {}).items()}
                metrics = simulation_stage_metrics(simulation, outer_status=result['status'],
                                                   attempt_started=record.get('started'))
                if metrics:
                    result['stage_metrics'] = metrics
        if contract.get('purpose') == 'calibration' and record['status'] not in ('cleared', 'clearing', 'cleanup_failed'):
            # A valid stage table can prove calibration has not begun; retain unknown when a finished task lacks its status file.
            before_calibration = record['status'] in ('planned', 'queued', 'preparing', 'validating')
            stage = state.get('stages', {}).get('calibration')
            if stage is None and record['status'] != 'completed' and (state.get('stages') is not None or before_calibration):
                stage = {}
            result['calibration_progress'] = read_calibration_progress(
                result['task_dir'], stage, active=live and running,
                max_evaluations=contract.get('calibration', {}).get('max_evaluations'),
                archive_dir=Path(result['output_dir'])/'archive')
        if result['status'] in RECOVERABLE and not live:
            try:
                self._unchanged(record)
                ensure_wall_budget(record)
                if budget_remaining(record) <= 0:
                    result.update(can_retry=False, recovery_reason='The original run has reached its wall-clock time limit.')
                elif history:
                    result['recovery_reason'] = ('The historical D8 task is archived. Extract again using MERIT before another execution.'
                                                 if historical_d8 else 'The historical task is archived. Create a new attempt if another execution is needed.')
                elif record.get('station'):
                    from backend.point_workflow import resumable
                    result['can_resume'], result['recovery_reason'] = resumable(record, verify=False)
                    if historical_evaluation and not result['can_resume']:
                        result['recovery_reason'] = 'The historical evaluation task has no recoverable point-basin computation state; existing files are retained.'
                    elif historical_d8 and not result['can_resume']:
                        result['recovery_reason'] = 'The historical D8 task has no recoverable computation state. Extract again using MERIT.'
                elif state.get('request') and Path(state['request']).is_file():
                    result.update(can_resume=True, recovery_reason='Resume using the saved task; the execution entry point will verify input and artifact fingerprints.')
                elif historical_evaluation:
                    result['recovery_reason'] = 'The historical evaluation task has no recoverable computation state; existing files are retained.'
                else:
                    result['recovery_reason'] = 'Input preparation is incomplete, so in-place recovery is unavailable. A new attempt can be created; existing files are retained.'
            except (OSError, ValueError, KeyError) as error:
                result.update(can_retry=False, recovery_reason=str(error))
        if record.get('expert_diagnosis'):
            result['expert_diagnosis'] = record['expert_diagnosis']
        result['not_evaluated'] = ['Hydrological accuracy', 'Warm-up adequacy']
        return result

    def summary(self, run_id):
        status = self.status(run_id)
        fields = ('id', 'status', 'stage', 'task_status', 'outcome_reason', 'plan_digest',
                  'active_executor', 'can_cancel', 'cancel_requested', 'can_resume', 'can_retry', 'attempt',
                  'elapsed_seconds', 'calibration_progress', 'wall_deadline_utc', 'not_evaluated', 'logical_task_id',
                  'stage_metrics')
        summary = {key: status[key] for key in fields if key in status}
        summary['numerical_run_status'] = status['status']
        summary['agent_delivery_status'] = ('delivered' if summary.get('attempt') and
            self._delivery_path(run_id, summary['attempt']).is_file() else 'pending')
        if status.get('error'):
            summary['error'] = status['error'][:768]
        if status.get('recovery_reason'):
            summary['recovery_reason'] = status['recovery_reason'][:512]
        summary['stages'] = {name: info['status'] for name, info in status['stages'].items()
                             if 'status' in info}
        return summary

    def result(self, run_id):
        from .run_evidence import accepted_analysis, daily_flows

        status = self.summary(run_id)
        record_path = self.record_path(run_id)
        record = read(record_path)
        evidence = {'record': str(record_path)}
        task_dir = Path(record['task_dir'])
        if history := self._historical(record_path, record):
            task_dir = history[1] / task_dir.relative_to(history[0])
            evidence['record'] = str(self.archive.control_directory(history[1].parent.name, run_id)/'record.json')
        state_path = task_dir/'state.json'
        if state_path.is_file():
            evidence['task_state'] = str(state_path)
        status['acceptance_status'] = 'pending' if status['status'] in ACTIVE | {'planned'} else 'unavailable'
        if status['status'] == 'completed':
            try:
                _, report_path, report, files, receipts = accepted_analysis(self, run_id)
                if report_path is None:
                    raise ValueError('This run has no accepted results report yet.')
                daily_flows(report, files)
            except (ValueError, OSError, KeyError, TypeError) as error:
                status.update(acceptance_status='blocked', acceptance_error=str(error)[:768])
            else:
                status['acceptance_status'] = 'accepted'
                evidence.update(receipts)
                if record.get('contract', {}).get('purpose') == 'calibration':
                    from scripts.diagnostics.calibration_parameters import calibration_schema
                    if schema := calibration_schema(task_dir, history):
                        status['calibration_parameters'] = schema
                catalog_path = record.get('diagnostic_catalog', {}).get('path')
                if history:
                    from .diagnostic_tools import relocated_catalog_path
                    catalog_path = relocated_catalog_path(run_id, history[1], project=PROJECT)
                if catalog_path:
                    evidence['diagnostic_catalog'] = catalog_path
        status['evidence'] = evidence
        return status

    def mark_delivered(self, run_id, summary, *, expected_attempt=None):
        if not isinstance(summary, str) or not summary.strip() or len(summary) > 2048:
            raise ValueError('Provide the actual assistant delivery summary, up to 2048 characters.')
        with self.transaction():
            status = self.summary(run_id)
            if status['active_executor'] or status['status'] in ACTIVE | {'planned'} or not status.get('attempt'):
                raise ValueError('Only finished attempts and their actual assistant deliveries can be registered.')
            if expected_attempt is not None and status['attempt'] != expected_attempt:
                raise ValueError('A different execution attempt is now active; this delivery cannot be registered.')
            path = self._delivery_path(run_id, status['attempt'])
            if path.is_file():
                if read(path)['summary'] != summary:
                    raise ValueError('A delivery has already been recorded for this attempt.')
            else:
                write_private(path, dict(run_id=run_id, attempt=status['attempt'],
                                         numerical_run_status=status['status'], summary=summary,
                                         delivered_utc=datetime.now(timezone.utc).isoformat()))
            return self.summary(run_id)

    def clear_results(self, run_ids):
        """Delete only exact managed output folders, never shared source inputs."""
        with self.transaction():
            checked = []
            for run_id in run_ids:
                record_path = self.record_path(run_id)
                record = read(record_path)
                if record.get('id') != run_id:
                    raise ValueError('Results cannot be cleared because the run index ID does not match.')
                if executor_alive(record, record_path) or self.status(run_id)['status'] in ACTIVE:
                    raise ValueError('Wait for the model run to finish before clearing its results.')
                if self._historical(record_path, record):
                    raise ValueError('This historical task has been migrated. Result removal must use the archive maintenance workflow.')
                target = managed_output_directory(record_path, record)
                checked.append((record_path, record, target))
            for record_path, record, target in checked:
                record.update(status='clearing', stage='clearing')
                write_private(record_path, record)
                try:
                    if target.exists():
                        shutil.rmtree(target)
                    record.pop('error', None)
                    record.update(status='cleared', stage='cleared', results={}, results_cleared_at=time.time())
                except OSError as error:
                    record.update(status='cleanup_failed', stage='cleanup_failed', error=str(error))
                    raise ValueError('Some results could not be cleared. Check file permissions and try again. The original run receipt was retained.') from error
                finally:
                    write_private(record_path, record)


def worker_environment(run_dir, control_root=None, archive_root=None):
    scratch = Path(run_dir)/'tmp'
    scratch.mkdir(exist_ok=True)
    # Deliberately do not inherit provider keys, proxies or the server's GIS env.
    environment = dict(PATH='/usr/bin:/bin', HOME=str(Path.home()), LANG='C.UTF-8',
                       PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1',
                       TMPDIR=str(scratch), MPLCONFIGDIR=str(scratch/'matplotlib'),
                       VIC_WORKFLOW_CONTROL_ROOT=str(control_root if control_root is not None else Path(run_dir).parent))
    if archive_root is not None:
        environment['VIC_WORKFLOW_ARCHIVE_ROOT'] = str(archive_root)
    return environment


def run_worker(record_path, expected_attempt=None):
    path = Path(record_path).resolve()
    record = read(path)
    archived = bool(record.get('logical_task_id'))
    control_root = Path(record['control_root']) if archived else path.parent.parent
    archive_root = os.environ.get('VIC_WORKFLOW_ARCHIVE_ROOT')
    if archived and (Path(os.environ.get('VIC_WORKFLOW_CONTROL_ROOT', '')) != control_root
                     or archive_root != record.get('archive_root')):
        raise ValueError('Archived Run dispatch is not bound to the registered control directory and archive root.')
    if expected_attempt and (record.get('attempt') != expected_attempt or record['status'] != 'queued'):
        raise ValueError('Worker launch receipt no longer matches the managed attempt')
    attempt = record.setdefault('attempt', uuid.uuid4().hex[:12])
    attempt_dir = path.parent/'attempts'/attempt
    attempt_dir.mkdir(parents=True, exist_ok=True)
    cancel_file = attempt_dir/'cancel.json'
    cancelled_state = None

    class Cancelled(Exception):
        pass

    class WallBudgetExpired(TimeoutError):
        pass

    class WorkflowBlocked(ValueError):
        pass

    def check_control():
        if cancel_file.exists():
            raise Cancelled('The user stopped the simulation. Outputs and logs were retained.')
        if budget_remaining(record) <= 0:
            raise WallBudgetExpired('This submission has reached its wall-clock time limit.')

    def verify_evaluation_inputs():
        if record.get('evaluation'):
            from backend.evaluation_support import verify_evaluation
            verify_evaluation(record['evaluation'])
    def step(stage, command):
        nonlocal cancelled_state
        check_control()
        verify_evaluation_inputs()
        record.update(stage=stage, status={'input_preparation': 'preparing', 'task_validation': 'validating'}.get(stage, 'running'))
        record.setdefault('worker_stages', {})[stage] = dict(status='running', started=time.time())
        write_private(path, record)
        out, err = attempt_dir/f'{stage}.json', attempt_dir/f'{stage}.log'
        numerical = stage in ('point_simulation', 'simulation')
        before = state_version(Path(record['task_dir'])/'state.json') if numerical else None
        with out.open('w') as stdout, err.open('w') as stderr, (attempt_dir/'child.lock').open('a') as child_lock:
            fcntl.flock(child_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            env = worker_environment(path.parent, control_root)
            env['VIC_RUN_DEADLINE_EPOCH'] = str(datetime.fromisoformat(record_budget(record)['deadline_utc']).timestamp())
            process = subprocess.Popen(command, cwd=PROJECT, env=env,
                                       stdout=stdout, stderr=stderr, start_new_session=True,
                                       pass_fds=(lock.fileno(), child_lock.fileno()))
            child_pid = getattr(process, 'pid', None)
            if isinstance(child_pid, int):
                try:
                    record['child_owner'] = identity(child_pid)
                    write_private(path, record)
                except OSError:
                    pass
            try:
                while True:
                    check_control()
                    if isinstance(child_pid, int) and record.get('child_owner'):
                        tracked = {child['pid']: child for child in record.get('children', ()) if alive(child)}
                        tracked.update((child['pid'], dict(pid=child['pid'], start_ticks=child['start_ticks'],
                                        boot_id=record['child_owner']['boot_id']))
                                       for child in process_tree(child_pid) if child['pid'] != child_pid)
                        children = [tracked[pid] for pid in sorted(tracked)]
                        if children != record.get('children', []):
                            record['children'] = children
                            write_private(path, record)
                    remaining = max(0, budget_remaining(record))
                    try:
                        code = process.wait(timeout=min(.5, remaining))
                        check_control()
                        break
                    except subprocess.TimeoutExpired:
                        continue
            except BaseException as error:
                owner = record.get('child_owner', {})
                if isinstance(child_pid, int) and alive(owner):
                    if isinstance(error, Cancelled):
                        # Refresh descendants immediately before termination so candidates started between polls are not missed.
                        children = {child['pid']: child for child in record.get('children', ())}
                        children.update((child['pid'], dict(pid=child['pid'], start_ticks=child['start_ticks'],
                                        boot_id=owner['boot_id']))
                                        for child in process_tree(child_pid) if child['pid'] != child_pid)
                        record['children'] = list(children.values())
                    stop_tree(child_pid)
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        if not isinstance(error, Cancelled):
                            raise
                for child in record.get('children', ()):
                    if alive(child):
                        stop_tree(child['pid'])
                if isinstance(error, Cancelled) and numerical and isinstance(child_pid, int) and process.poll() is not None:
                    cancelled_state = (before,)
                raise
            finally:
                if not alive(record.get('child_owner', {})):
                    record.pop('child_owner', None)
                record['children'] = [child for child in record.get('children', ()) if alive(child)]
                record['worker_stages'][stage].update(finished=time.time())
        for child in record.get('children', ()):
            if alive(child):
                stop_tree(child['pid'])
        if record.get('children') and not code:
            raise RuntimeError(f'{stage} has exited, but some child processes have not finished.')
        if code:
            if stage == 'task_validation':
                try:
                    validated = command_result(out)
                except (OSError, ValueError):
                    validated = {}
                if validated.get('status') == 'blocked':
                    raise WorkflowBlocked('The task configuration cannot be executed: ' + str(validated.get('issues'))[:2000])
            state_path = Path(record['task_dir'])/'state.json'
            if stage in ('point_simulation', 'simulation') and state_path.is_file():
                state = read(state_path)
                if state.get('outcome_reason') == 'wall_budget_exhausted':
                    raise WallBudgetExpired(state.get('error', 'This simulation has reached its wall-clock time limit.'))
                if state.get('outcome_reason') == 'command_timeout':
                    raise TimeoutError(state.get('error', 'The numerical computation exceeded its time limit.'))
            with err.open('rb') as log:
                log.seek(max(0, err.stat().st_size - 3000))
                message = log.read(3000).decode('utf-8', errors='replace')
            raise RuntimeError(f'{stage} exit code {code}: ' + message)
        record['worker_stages'][stage]['status'] = 'complete'
        write_private(path, record)
        verify_evaluation_inputs()
        return command_result(out)
    leases = ExitStack()
    owns_attempt = False
    try:
        workflow = BasinWorkflow(None, control_root.parent, archive_root=archive_root)
        if archived and workflow.record_path(record['id']) != path:
            raise ValueError('The archived Run does not match the numerical execution index.')
        with workflow.transaction():
            current = read(path)
            if expected_attempt and (current.get('attempt') != expected_attempt or current['status'] != 'queued'):
                return
            workflow._check_capacity(path, picking_up=True)
            # Direct numerical children keep this lock after the parent exits, preventing premature reuse of the same Run.
            lock = leases.enter_context((path.parent/'execution.lock').open('a'))
            attempt_lock = leases.enter_context((attempt_dir/'worker.lock').open('a'))
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(attempt_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            owns_attempt = True
            ensure_wall_budget(record)
            check_control()
            record.update(pid=os.getpid(), owner=identity(os.getpid()), status='preparing',
                          stage='input_preparation')
            write_private(path, record)
        config = read(record['config'])
        if (record.get('settings_path')
                and fingerprint(load_workflow_settings(record['settings_path'])) != record['settings_hash']):
            raise ValueError('The local data registration changed before launch. Generate a new plan.')
        if fingerprint(config) != record['config_hash']:
            raise ValueError('Input configuration changed before worker startup')
        if 'model_fingerprints' in record:
            from backend.workbench_config import verify_model_fingerprints
            verify_model_fingerprints(record['model_fingerprints'])
        if 'vicglobal_selection' in record:
            verify_files(config['sources']['vicglobal'], record['vicglobal_selection'])
        verify_evaluation_inputs()
        if record.get('observation'):
            from backend.calibration_support import verify_observation
            verify_observation(record['observation'])
        runtime = config['runtime']
        if record.get('station'):
            results = step('point_simulation', [runtime['routing_python'], '-B',
                '-m', 'backend.point_workflow', '--record', str(path)])
            if results.get('status') != 'complete':
                raise RuntimeError('The custom station simulation did not finish.')
            if record.get('observation'):
                verify_observation(record['observation'])
            check_control()
            record.update(status='completed', stage='completed', results=results)
            return
        if record.get('resume_requested'):
            results = step('simulation', [runtime['python'], '-B', str(PROJECT/'scripts/orchestration/run_task.py'),
                '--strict-resume', '--resume', record['task_dir']])
            state = read(Path(record['task_dir'])/'state.json')
            if state['status'] != 'complete':
                raise RuntimeError('The model task did not complete: ' + str(state.get('error', state['status'])))
            if record.get('observation'):
                verify_observation(record['observation'])
            check_control()
            record.update(status='completed', stage='completed', results=results)
            return
        prepared = step('input_preparation', [runtime['routing_python'], '-B',
            str(PROJECT/'scripts/orchestration/prepare_inputs.py'), '--config', record['config'], '--prepare'])
        manifest = read(prepared['manifest'])
        if manifest['status'] != 'prepared':
            raise RuntimeError('Input preparation did not finish.')
        request = manifest['handoff']['request']
        if record['contract']['purpose'] == 'calibration':
            from backend.calibration_support import prepare_grdc_request
            request = prepare_grdc_request(record, request)
        entry = [runtime['python'], '-B', str(PROJECT/'scripts/orchestration/run_task.py')]
        validated = step('task_validation', [*entry, '--request', request, '--validate'])
        if validated['status'] != 'valid':
            raise RuntimeError('The task configuration cannot be executed: ' + str(validated.get('issues')))
        if record.get('observation'):
            verify_observation(record['observation'])
        results = step('simulation', [*entry, '--request', request, '--execute', '--confirm', validated['request_digest']])
        if record.get('observation'):
            verify_observation(record['observation'])
        state = read(Path(record['task_dir'])/'state.json')
        if state['status'] != 'complete':
            raise RuntimeError('The model task did not complete: ' + str(state.get('error', state['status'])))
        check_control()
        record.update(status='completed', stage='completed', results=results)
    except Cancelled as error:
        record.update(status='cancelled', outcome_reason='cancelled_by_user', error=str(error))
    except WallBudgetExpired as error:
        record.update(status='timed_out', outcome_reason='wall_budget_exhausted', error=str(error))
    except TimeoutError as error:
        record.update(status='timed_out', outcome_reason='execution_timeout', error=str(error))
    except WorkflowBlocked as error:
        record.update(status='failed', outcome_reason='input_blocked', error=str(error))
    except ArchiveIndexError:
        raise  # If ownership cannot be confirmed before launch, preserve the dispatch log without overwriting the original receipt.
    except Exception as error:
        record.update(status='failed', outcome_reason='workflow_failed', error=str(error))
    finally:
        with leases:
            if owns_attempt:
                record['finished'] = time.time()
                if record['status'] == 'cancelled' and cancelled_state is not None:
                    try:
                        current = read(path)
                        if current.get('attempt') != attempt or current.get('owner') != record.get('owner'):
                            raise ValueError('The cancellation record does not match this execution attempt.')
                        if (alive(record.get('child_owner', {})) or any(alive(child) for child in record.get('children', ()))
                                or attempt_lock_held(record, path, 'child.lock')):
                            raise ValueError('Numerical processes are still running. Their execution records are available for review.')
                        managed_output_directory(path, record)
                        close_cancelled_task(Path(record['task_dir']), cancelled_state[0], record['finished'], record['error'])
                    except (OSError, ValueError, RuntimeError, TypeError, KeyError) as error:
                        record['cancellation_warning'] = str(error)
                for entry in record.get('worker_stages', {}).values():
                    if entry.get('status') == 'running':
                        entry.update(status=record['status'], finished=record['finished'])
                from backend.diagnostic_tools import publish_saved
                write_private(path, record)
                record['diagnostic_catalog'] = publish_saved(record,project=PROJECT)
                if not record.get('expert_diagnosis',{}).get('id'):
                    from backend.expert_diagnostics import safe_auto
                    record['expert_diagnosis'] = safe_auto(PROJECT,record,'workflow')
                write_private(path, record)
                write_private(attempt_dir/'result.json', record)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--worker', required=True, type=Path)
    parser.add_argument('--attempt', required=True)
    args = parser.parse_args()
    run_worker(args.worker, args.attempt)
