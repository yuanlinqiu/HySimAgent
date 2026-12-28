"""Budgeted trials through the normal VIC/RVIC workflow, with audited cleanup."""
from __future__ import annotations

import copy
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shlex
import shutil
import signal
import subprocess
import sys
from threading import Event

import numpy as np
import pandas as pd
import spotpy
from netCDF4 import Dataset

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/workflow'))
import run_simulation as workflow
from analyze_results import flow_table
import checks

from observations import load_observations, score_flow, select_station, sha256, verified_product, warmup_report
from custom_observations import load_custom_observations
from recovery import EvaluationBudgetReached, ModelEvaluationFailed, digest
from storage import StorageGuard, StorageLimitError, TrialStorageInventory, archive_trial, verify_archive
from constraints import ParameterConstraints
from optimizer import load_cma
from parameter_fields import VEGETATION, apply_fields, field_mask, vegetation_tiles, validate_layout


def utc():
    return datetime.now(timezone.utc).isoformat()


def model_group_alive(record):
    if record.get('status') != 'running':
        return False
    group = int(record['process_group'])
    if group <= 1:
        raise ValueError('Invalid recorded model process group')
    try:
        os.killpg(group, 0)
        return True
    except ProcessLookupError:
        return False


def run_model_command(command, log, env, *, output_root=None, limits=None, inventory=None, cancel=None):
    """Own descendants and enforce bounded time, local bytes and log growth."""
    guard = StorageGuard(output_root or Path(log).parent, limits, inventory=inventory)
    guard.check()
    if cancel is not None and cancel.is_set():
        raise KeyboardInterrupt('Parallel calibration batch cancelled')
    receipt = Path(log).parent/'model_process.json'
    with Path(log).open('w') as stream:
        stream.write(shlex.join(list(map(str, command)))+'\n')
        stream.flush()
        limited = [sys.executable, str(Path(__file__).with_name('limited_exec.py')),
                   str(int(guard.limits.max_file_mb*1024**2)), *map(str, command)]
        env = dict(env, VIC_RUN_DEADLINE_EPOCH=str(guard.deadline_epoch))
        child = subprocess.Popen(limited, cwd=ROOT, env=env,
            stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
        record = dict(status='running', process_group=child.pid, started_utc=utc(), command=list(map(str, command)))
        try:
            workflow.json_write(receipt, record)
            while True:
                if cancel is not None and cancel.is_set():
                    raise KeyboardInterrupt('Parallel calibration batch cancelled')
                guard.check()
                try:
                    code = child.wait(timeout=min(guard.limits.check_interval_seconds, guard.check_wall_time()))
                    guard.check()
                    break
                except subprocess.TimeoutExpired:
                    continue
        except BaseException as exc:
            try:
                os.killpg(child.pid, signal.SIGKILL if isinstance(exc, StorageLimitError) else signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
            finally:
                # The leader may have exited while a descendant is still alive.
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                child.wait()
            record.update(status='interrupted', completed_utc=utc(), error=str(exc), storage=guard.report())
            workflow.json_write(receipt, record)
            raise
        record.update(status='finished', returncode=code, completed_utc=utc(), storage=guard.report())
        workflow.json_write(receipt, record)
        if code:
            raise subprocess.CalledProcessError(code, command)


def same_basin(first, second):
    grid = checks.domain(first)
    with Dataset(first) as a, Dataset(second) as b:
        checks.coordinates(b, grid)
        for key in ('mask', 'frac', 'area'):
            av, bv = np.asarray(a[key][:]), np.asarray(b[key][:])
            selected = grid[2] if key != 'mask' else np.ones(grid[2].shape, bool)
            if not np.allclose(av[selected], bv[selected], rtol=1e-6, atol=1e-10):
                raise ValueError(f'VIC basin differs from the accepted station parent: {key}')


def accepted_parent(parent, *, allow_generated=False, allow_domain_only=False):
    """Bind the VIC domain to the accepted parent basin."""
    state = json.loads((parent/'manifest.json').read_text())
    validated = state['status'] == 'parameters_validated' and state['rvic']['status'] == 'passed'
    generated = (allow_generated and state['status'] == 'parameters_generated'
                 and state['rvic']['status'] == 'complete' and state['rvic'].get('returncode') == 0)
    domain_only = allow_domain_only and state['status'] == 'validated'
    if not (validated or generated or domain_only):
        raise ValueError('Parent routing and RVIC parameters must be accepted')
    paths = [parent/'manifest.json']
    if domain_only:
        # A separately accepted station kernel supplies the convolution. The
        # complete parent still needs a validated build and intact products.
        report = parent/'reports/validation_report.json'
        if not report.is_file() or json.loads(report.read_text()).get('status') != 'passed':
            raise ValueError('Parent domain requires a passed routing validation report')
        paths.append(report)
    for name in ('outputs/domain.nc', 'outputs/rout_params.nc', 'inputs/Station.csv'):
        path, checksum = parent/name, state['artifacts'][name]
        if checksum is None and generated:
            metadata = state.get('artifact_metadata', {}).get(name)
            changed = (not path.is_file() or metadata !=
                       {'size': path.stat().st_size, 'mtime_ns': path.stat().st_mtime_ns})
        else:
            changed = not path.is_file() or checksum is None or sha256(path) != checksum
        if changed:
            raise ValueError(f'Accepted parent artifact changed: {name}')
        paths.append(path)
    return paths


def parameter_slice(ds, spec, grid):
    validate_layout(ds, spec, grid[2])
    v = ds.variables[spec.variable]
    if spec.mode == 'scale':
        values = v[:]
        mask = field_mask(spec, values[..., grid[2]].shape, vegetation_tiles(ds, grid[2]))
        checks.finite(values[..., grid[2]][mask], spec.name)
        return v, (...,), values
    if v.dtype.kind != 'f':
        raise ValueError(f'{spec.name}: calibrated variables must use floating-point storage')
    if spec.layer is None:
        if v.dimensions != ('lat', 'lon'):
            raise ValueError(f'{spec.name}: specify layer for variables with a leading layer dimension')
        index = (slice(None), slice(None))
    else:
        if len(v.dimensions) != 3 or v.dimensions[-2:] != ('lat', 'lon') or spec.layer >= v.shape[0]:
            raise ValueError(f'{spec.name}: invalid layer or variable dimensions')
        index = (spec.layer, slice(None), slice(None))
    values = v[index]
    checks.finite(values[grid[2]], spec.name)
    return v, index, values


def write_parameters(source, target, domain, specifications, values, *, constraints=None):
    grid = checks.domain(domain)
    if set(values) != {p.name for p in specifications}:
        raise ValueError('Candidate must provide exactly the configured parameter names')
    if constraints is not None:
        constraints.validate(values)
    if Path(target).exists():
        raise ValueError('Refusing to overwrite candidate parameter file')
    with Dataset(source) as ds:
        checks.coordinates(ds, grid)
        if not np.array_equal(np.asarray(ds['run_cell'][:]) > 0, grid[2]):
            raise ValueError('VIC run_cell differs from the calibration domain mask')
        for spec in specifications:
            parameter_slice(ds, spec, grid)
        names = {p.variable for p in specifications}
        if 'depth' in names:
            names.add('init_moist')
        fields = {n: np.ma.asarray(ds[n][:][..., grid[2]]) for n in names}
        dtypes = {n: ds[n].dtype for n in names}
        vegetation = vegetation_tiles(ds, grid[2]) if names.intersection(VEGETATION) else None
        expected = apply_fields(fields, specifications, values, dtypes, vegetation)
    shutil.copyfile(source, target)
    with Dataset(target, 'r+') as ds:
        for name, compact in expected.items():
            data = ds[name][:]
            data[..., grid[2]] = compact
            ds[name][:] = data
        ds.calibration_parameter_mode = 'Basin-uniform soil values and optional basin-uniform vegetation multipliers'
        ds.calibration_initial_moisture = 'Preserve source volumetric moisture in calibrated depth layers'
    with Dataset(target) as ds:
        for name, compact in expected.items():
            if not np.ma.allequal(ds[name][:][..., grid[2]], compact):
                raise ValueError(f'Candidate parameter write/read mismatch: {name}')


def configure_station_routing(settings, station, parent, rvic):
    """Bind calibration to the accepted observed gauge, including near-outlet gauges."""
    if settings.station_parameters is None:
        raise ValueError('Calibration requires an accepted station_parameters run for the observed station; '
                         'build the matching station routing product first')
    products, paths = verified_product(settings.station_parameters, 'parameters_validated')
    if products['grdc_no'] != settings.station_id or Path(products['parent_routing_run']).resolve() != parent.resolve():
        raise ValueError('Station routing parameters belong to a different gauge or parent basin')
    _, previous_paths = verified_product(products['spatial_run'], 'complete')
    historical = json.loads((Path(products['spatial_run'])/'stations.json').read_text())['stations']
    matched = [r for r in historical if r['grdc_no'] == settings.station_id]
    if len(matched) != 1 or matched[0]['snap']['selected'] != station['snap']['selected']:
        raise ValueError('Station routing uses a different snapped gauge location; rebuild it')
    expected = [f'GRDC_{settings.station_id}_OUTLET']
    if products['rvic_validation']['status'] != 'passed':
        raise ValueError('Station RVIC validation did not pass')
    stations_file = settings.station_parameters/'inputs/Station.csv'
    if checks.stations(stations_file) != expected:
        raise ValueError('Calibration sampling points must contain only the selected observed station')
    rvic.update(domain=products['comparison_domain'], parameter_file=products['parameter_file'],
                stations=str(stations_file), domain_scope='subset')
    return paths+previous_paths


def prepare_model(settings):
    storage = StorageGuard(settings.output_dir, settings.storage_limits)
    storage.check()
    d8 = getattr(settings, 'observation_source', 'grdc') == 'custom_d8'
    if d8:
        state, station, observations, paths = load_custom_observations(settings)
    else:
        state, station, paths = select_station(settings.grdc_check, settings.station_id)
        observations = load_observations(settings.grdc_check, station)
    c = workflow.load_case(settings.simulation_config)
    if c['forcing']['mode'] != 'reuse':
        raise ValueError('Initial calibration requires prepared forcing.mode=reuse')
    if c['runtime']['launch_mode'] != 'direct':
        raise ValueError('Calibration requires runtime.launch_mode=direct')
    warmup = warmup_report(c['case']['start'], c['case']['end'], observations)
    # Candidate trials must not read a warm state computed with another parameter set.
    gp = Path(c['vic']['global_template']).read_text()
    active = [line.split('#', 1)[0].split() for line in gp.splitlines()]
    if any(row and (row[0].upper() == 'STATENAME' or (row[0].upper() == 'INIT_STATE' and
            [s.upper() for s in row[1:]] != ['FALSE'])) for row in active):
        raise ValueError('Use an explicit simulation warm-up period without INIT_STATE or shared STATENAME')
    if not any(row[:2] == ['BASEFLOW', 'ARNO'] for row in active):
        raise ValueError('Calibration requires VIC BASEFLOW ARNO')
    if d8:
        from d8_observations import configure_d8_routing
        parent, routing_paths = configure_d8_routing(settings, station, c['rvic'])
        paths += routing_paths
    else:
        parent = Path(state['routing_run'])
        paths += configure_station_routing(settings, station, parent, c['rvic'])
    same_basin(c['vic']['domain'], parent/'outputs/domain.nc')
    paths += accepted_parent(parent, allow_generated=d8,
                             allow_domain_only=c['rvic'].get('domain_scope') == 'subset')+[settings.path]
    grid = checks.domain(c['vic']['domain'])
    with Dataset(c['vic']['parameters']) as ds:
        checks.coordinates(ds, grid)
        if not np.array_equal(np.asarray(ds['run_cell'][:]) > 0, grid[2]):
            raise ValueError('VIC parameter active cells differ from the model domain')
        for spec in settings.parameters:
            parameter_slice(ds, spec, grid)
    constraint_report = ParameterConstraints.from_case(c, settings.parameters, settings.constraints).report()
    report = workflow.preflight(c)
    report['constraints'] = constraint_report
    report['storage'] = dict(archive_dir=str(settings.archive_dir) if settings.archive_dir else None,
                            archive_policy='after_each_finished_trial_before_next_batch',
                            limits=storage.report()['limits'])
    report['warmup'] = warmup
    report['sampling'] = dict(policy='observed_station_only', station_id=settings.station_id,
                              observation_source=getattr(settings, 'observation_source', 'grdc'),
                              snapped_station=station['snap']['selected'])
    if d8:
        report['observations'] = station['temporal']
    policy = station['temporal']['policy']
    report['evaluation_periods'] = [dict(name=name, start=policy[name+'_start'], end=policy[name+'_end'])
        for name in ('calibration', 'validation') if policy.get(name+'_start')]
    if len(report['stations']) != 1:
        raise ValueError('Initial calibration requires exactly one routed evaluation outlet')
    paths += [p for p in Path(__file__).parent.glob('*.py')]
    paths += list(Path(spotpy.__file__).parent.rglob('*.py'))
    if settings.optimizer['algorithm'] == 'cmaes':
        cma = load_cma()
        report['pycma_version'] = cma.__version__
        paths += list(Path(cma.__file__).parent.rglob('*.py'))
    paths += list((ROOT/'src/rvic').rglob('*.so'))
    if settings.preparation_manifest:
        provenance = json.loads(settings.preparation_manifest.read_text())
        if provenance['status'] != 'verified' or not provenance.get('artifacts'):
            raise ValueError('Preparation manifest must have verified artifacts')
        paths.append(settings.preparation_manifest)
        for name, checksum in provenance['artifacts'].items():
            path = (settings.preparation_manifest.parent/name).resolve()
            if sha256(path) != checksum:
                raise ValueError(f'Preparation artifact changed: {path}')
            paths.append(path)
        report['preparation'] = provenance
    paths += [Path(__file__).parent/'environment.yml']
    # Conda package records bind recovery to the model and optimizer environments.
    for prefix in {Path(sys.executable).parent.parent, Path(c['runtime']['python']).parent.parent}:
        paths += list((prefix/'conda-meta').glob('*.json'))
    report['inputs'].update(workflow.fingerprint(paths))
    return c, observations, report, report['stations'][0]


def persist_trial(trial, table, metrics, candidate, run):
    """Commit and re-read lightweight evidence before any large-file deletion."""
    table.index.name = 'date'
    table.to_csv(trial/'Q.csv', float_format='%.17g')
    workflow.json_write(trial/'metrics.json', metrics)
    workflow.json_write(trial/'parameters.json', candidate)
    saved = pd.read_csv(trial/'Q.csv', parse_dates=['date']).set_index('date')
    if not saved.index.equals(table.index) or list(saved.columns) != list(table.columns):
        raise ValueError('Persisted Q calendar or columns differ from the scored series')
    if not np.allclose(saved.to_numpy(float), table.to_numpy(float), rtol=1e-13, atol=1e-13, equal_nan=True):
        raise ValueError('Persisted Q values differ from the scored series')
    if json.loads((trial/'metrics.json').read_text()) != metrics or json.loads((trial/'parameters.json').read_text()) != candidate:
        raise ValueError('Persisted parameters or metrics differ from the scored trial')
    artifacts = {name: sha256(trial/name) for name in ('Q.csv', 'metrics.json', 'parameters.json', 'vic_parameters.nc')}
    receipt = dict(status='verified', simulation_run=str(run), rows=len(table),
                   start=str(table.index[0].date()), end=str(table.index[-1].date()), artifacts=artifacts)
    workflow.json_write(trial/'persistence.json', receipt)
    if json.loads((trial/'persistence.json').read_text()) != receipt:
        raise ValueError('Persistence receipt failed read-back')
    return receipt


def cleanup_intermediates(trial, run):
    """Delete only verified, trial-owned VIC grids after successful scoring."""
    trial, run = Path(trial).resolve(), Path(run).resolve()
    if not run.is_relative_to(trial/'simulation'):
        raise ValueError('Simulation directory is not owned by this trial')
    receipt = json.loads((trial/'persistence.json').read_text())
    if receipt['status'] != 'verified' or Path(receipt['simulation_run']).resolve() != run:
        raise ValueError('Missing matching verified persistence receipt')
    if set(receipt['artifacts']) != {'Q.csv', 'metrics.json', 'parameters.json', 'vic_parameters.nc'}:
        raise ValueError('Persistence receipt omits required lightweight products')
    for name, checksum in receipt['artifacts'].items():
        path = (trial/name).resolve()
        if not path.is_relative_to(trial) or sha256(path) != checksum:
            raise ValueError('Lightweight trial artifact changed; refusing cleanup')
    metrics = json.loads((trial/'metrics.json').read_text())
    if metrics['calibration']['status'] != 'scored' or not np.isfinite(metrics['calibration']['kge']):
        raise ValueError('Calibration score did not succeed; refusing cleanup')
    status = json.loads((run/'status.json').read_text())
    manifest = json.loads((run/'manifest.json').read_text())
    if status['status'] != 'complete':
        raise ValueError('Normal VIC/RVIC workflow is incomplete; refusing cleanup')
    for stage in ('convolution', 'validate'):
        if stage == 'validate' and stage not in manifest['stages']:
            continue
        entry = manifest['stages'][stage]
        if entry['status'] != 'complete' or workflow.fingerprint(entry['outputs']['files']) != entry['fingerprints']:
            raise ValueError(f'{stage} products changed; refusing cleanup')
    planned = []
    for stage in ('vic', 'convert'):
        if stage == 'convert' and stage not in manifest['stages']:
            continue  # Older recorded trials may still own conversion products.
        entry = manifest['stages'][stage]
        if entry['status'] != 'complete' or workflow.fingerprint(entry['outputs']['files']) != entry['fingerprints']:
            raise ValueError(f'{stage} products changed; refusing cleanup')
        folder = Path(entry['directory']).resolve()
        if not folder.is_relative_to(run/'stages'/stage):
            raise ValueError('Intermediate stage directory is outside its trial')
        for raw in entry['outputs']['files']:
            path = Path(raw)
            if path.is_symlink() or not path.resolve().is_relative_to(folder) or path.suffix != '.nc':
                raise ValueError(f'Unsafe intermediate cleanup target: {path}')
            planned.append(dict(path=str(path), size_bytes=path.stat().st_size, stage=stage))
    record = dict(status='cleaning', started_utc=utc(), files=planned, removed=[])
    workflow.json_write(trial/'cleanup.json', record)
    for item in planned:
        Path(item['path']).unlink()
        record['removed'].append(item['path'])
        workflow.json_write(trial/'cleanup.json', record)
    record.update(status='complete', completed_utc=utc(), bytes_removed=sum(p['size_bytes'] for p in planned))
    workflow.json_write(trial/'cleanup.json', record)
    return record


@dataclass
class Trial:
    directory: Path
    parameters: dict
    state: dict
    retain: bool


class ModelRunner:
    def __init__(self, settings, case, observations, preflight, outlet):
        self.settings, self.case, self.observations = settings, case, observations
        self.preflight, self.outlet = preflight, outlet
        self.constraints = ParameterConstraints.from_case(case, settings.parameters, getattr(settings, 'constraints', None))
        self.context = digest(preflight)
        self.results, self.cache = [], {}
        self.model_calls, self.cache_hits = 0, 0
        self.storage_inventory = TrialStorageInventory(settings.output_dir)
        trials = sorted((settings.output_dir/'trials').glob('[0-9]*'))
        if [p.name for p in trials] != [f'{i:06d}' for i in range(1, len(trials)+1)]:
            raise ValueError('Trial history has missing or unexpected attempt numbers')
        counter = settings.output_dir/'attempts.json'
        if counter.exists():
            reserved = json.loads(counter.read_text())
            if reserved['context'] != self.context or not reserved['model_calls'] <= len(trials) <= reserved['model_calls']+1:
                raise ValueError('Durable model budget or trial history changed')
        for trial in trials:
            state = self.recover_trial(trial)
            self.model_calls += 1
            if state['status'] == 'complete':
                self.read_trial(trial)
                if (state['parameters'] != json.loads((trial/'parameters.json').read_text()) or
                        state['metrics'] != json.loads((trial/'metrics.json').read_text())):
                    raise ValueError('Trial ledger differs from persisted parameters or metrics')
                self.register(trial, state['parameters'], state['metrics'])
            archive_trial(trial, settings.output_dir, getattr(settings, 'archive_dir', None),
                          inventory=self.storage_inventory)
        workflow.json_write(counter, dict(context=self.context, model_calls=self.model_calls))
        # A kill can occur after a trial completes but before this summary is written.
        workflow.json_write(settings.output_dir/'trials.json',
                            dict(trials=self.results, model_evaluations=self.model_calls))

    def recover_trial(self, trial):
        """Apply the same ownership and live-process checks to search and final runs."""
        if not (trial/'trial.json').exists():
            # An empty directory can survive a kill immediately after mkdir.
            if any(trial.iterdir()):
                raise ValueError(f'Trial is missing its durable state: {trial}')
            workflow.json_write(trial/'trial.json', dict(status='interrupted', context=self.context,
                error='interrupted_before_candidate_state', interrupted_utc=utc()))
        state = json.loads((trial/'trial.json').read_text())
        if trial.is_symlink():
            if getattr(self.settings, 'archive_dir', None) is None:
                raise ValueError('Archived trial requires its configured archive directory')
            verify_archive(trial, self.settings.archive_dir/trial.relative_to(self.settings.output_dir))
        if state.get('context') != self.context:
            raise ValueError('Trial context differs from current accepted inputs')
        if state['status'] == 'running':
            process_file = trial/'model_process.json'
            if process_file.exists() and model_group_alive(json.loads(process_file.read_text())):
                raise ValueError(f'Previous model process group is still alive: {process_file}; '
                                 'wait for it to finish before resuming')
            state.update(status='interrupted', interrupted_utc=utc())
            workflow.json_write(trial/'trial.json', state)
        return state

    def check_inputs(self):
        if workflow.fingerprint(self.preflight['inputs']) != self.preflight['inputs']:
            raise ValueError('Calibration input or implementation changed during search')

    def key(self, candidate):
        return digest(dict(context=self.context, candidate=candidate))

    def register(self, trial, candidate, metrics):
        result = dict(trial=str(trial), parameters=candidate, kge=metrics['calibration']['kge'],
                      loss=metrics['calibration']['loss'])
        self.results.append(result)
        self.cache[self.key(candidate)] = trial

    def read_trial(self, trial):
        receipt = json.loads((trial/'persistence.json').read_text())
        required = {'Q.csv', 'metrics.json', 'parameters.json', 'vic_parameters.nc'}
        if receipt['status'] != 'verified' or set(receipt['artifacts']) != required:
            raise ValueError('Incomplete cached trial receipt')
        for name, checksum in receipt['artifacts'].items():
            if sha256(trial/name) != checksum:
                raise ValueError(f'Cached artifact checksum mismatch: {trial/name}')
        table = pd.read_csv(trial/'Q.csv', parse_dates=['date']).set_index('date')
        expected = pd.date_range(self.case['case']['start'], self.case['case']['end'], name='date')
        if not table.index.equals(expected):
            raise ValueError('Cached full-period Q calendar differs from configuration')
        flow = pd.DataFrame({self.outlet: table['Q_sim_m3_s']}, index=table.index)
        scored, metrics = score_flow(flow, self.observations, self.outlet)
        if not np.allclose(scored['Q_obs_m3_s'], table['Q_obs_m3_s'], rtol=1e-13, atol=1e-13, equal_nan=True):
            raise ValueError('Cached observations differ from accepted observations')
        if not np.array_equal(scored[['calibration_mask', 'validation_mask']],
                              table[['calibration_mask', 'validation_mask']]):
            raise ValueError('Cached observation masks changed')
        return table

    def _reserve_trial(self, values, *, retain=False, trial=None):
        self.check_inputs()
        if set(values) != {p.name for p in self.settings.parameters}:
            raise ValueError('Candidate must provide exactly the configured parameter names')
        candidate = {p.name:p.value(values[p.name]) for p in self.settings.parameters}
        # Reject before cache access, reserving a model call, creating a trial or writing inputs.
        self.constraints.validate(candidate)
        key = self.key(candidate)
        if not retain and key in self.cache:
            table = self.read_trial(self.cache[key])
            self.cache_hits += 1
            workflow.json_write(self.settings.output_dir/'cache.json',
                dict(hits=self.cache_hits, last_source=str(self.cache[key]), context=self.context))
            return table.loc[table['calibration_mask'] == 1, 'Q_sim_m3_s'].to_numpy()
        if not retain and self.model_calls >= self.settings.optimizer['max_evaluations']:
            raise EvaluationBudgetReached()
        StorageGuard(self.settings.output_dir, getattr(self.settings, 'storage_limits', None),
                     inventory=self.storage_inventory).check()
        if trial is None:
            trial = self.settings.output_dir/'trials'/f'{self.model_calls+1:06d}'
        trial = Path(trial)
        trial.mkdir(parents=True, exist_ok=False)
        if not retain:
            self.model_calls += 1
        state = dict(status='running', started_utc=utc(), parameters=candidate, context=self.context,
                     purpose='best_full_rerun' if retain else 'search')
        workflow.json_write(trial/'trial.json', state)
        if not retain:
            workflow.json_write(self.settings.output_dir/'attempts.json',
                dict(context=self.context, model_calls=self.model_calls))
        return Trial(trial, candidate, state, retain)

    def _prepare_trial(self, job):
        trial, candidate, retain = job.directory, job.parameters, job.retain
        write_parameters(self.case['vic']['parameters'], trial/'vic_parameters.nc', self.case['vic']['domain'],
                         self.settings.parameters, candidate, constraints=self.constraints)
        c = copy.deepcopy(self.case)
        c['case'].update(id='trial_'+trial.name, output_root=str(trial/'simulation'))
        c['vic']['parameters'] = str(trial/'vic_parameters.nc')
        cp = workflow.read_ini(self.settings.simulation_config)
        # Candidate scoring keeps the accepted masks. Only the full best
        # rerun publishes observation plots through the normal analysis stage.
        c.pop('analysis', None)
        cp.remove_section('analysis')
        if retain and self.preflight.get('evaluation_periods'):
            source = trial/'evaluation_observations.csv'
            self.observations[['discharge_m3_s']].to_csv(source, index_label='date', float_format='%.17g')
            origin = getattr(self.settings, 'observation_source', 'grdc')
            zone = self.preflight.get('observations', {}).get('day_timezone', 'unknown')
            config = dict(schema_version=1, station=dict(id=self.settings.station_id,
                outlet=self.outlet, source='grdc' if origin == 'grdc' else 'custom',
                observations=str(source), format='csv_date', units='m3/s',
                day_timezone='unknown' if origin == 'grdc' else zone, sha256=sha256(source)),
                periods=self.preflight['evaluation_periods'], minimum_valid_fraction=0,
                warmup={key:self.preflight['warmup'][key] for key in ('start', 'end')})
            path = trial/'evaluation.json'
            workflow.json_write(path, config)
            c['analysis'] = {'evaluation_config': str(path)}
        for section, items in c.items():
            if isinstance(items, dict):
                cp[section] = {k:str(v) for k,v in items.items()}
        workflow.write_ini(cp, trial/'simulation.ini')
        command = [c['runtime']['python'], '-B', str(ROOT/'scripts/workflow/_simulation_worker.py')]
        return c, command

    def _run_trial(self, job, case, command, cancel=None):
        trial, state = job.directory, job.state
        env = workflow.runtime_env(case)
        env.update(OMP_THREAD_LIMIT=case['runtime']['threads'], OMP_MAX_ACTIVE_LEVELS='1',
                   BLIS_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')
        # Preflight/integrity errors are fatal, not optimizer penalties.
        options = dict(output_root=self.settings.output_dir, limits=getattr(self.settings, 'storage_limits', None),
                       inventory=self.storage_inventory, cancel=cancel)
        run_model_command(command+['preflight', str(trial)], trial/'preflight.log', env, **options)
        try:
            run_model_command(command+['execute', str(trial)], trial/'simulation.log', env, **options)
        except subprocess.CalledProcessError as exc:
            self.check_inputs()
            receipt = trial/'simulation_receipt.json'
            if receipt.exists():
                failed_run = Path(json.loads(receipt.read_text())['run_dir']).resolve()
                if not failed_run.is_relative_to((trial/'simulation').resolve()):
                    raise ValueError('Failed workflow receipt points outside its trial') from exc
                state['simulation_run'] = str(failed_run)
                if (failed_run/'status.json').exists():
                    state['workflow_status'] = json.loads((failed_run/'status.json').read_text())
            raise ModelEvaluationFailed(f'Model failed; inspect {trial}/simulation.log') from exc

    def _finish_trial(self, job):
        trial, candidate, state, retain = job.directory, job.parameters, job.state, job.retain
        period = self.case['case']
        run = Path(json.loads((trial/'simulation_receipt.json').read_text())['run_dir'])
        if not run.resolve().is_relative_to((trial/'simulation').resolve()):
            raise ValueError('Normal workflow returned a run outside this trial')
        status = json.loads((run/'status.json').read_text())
        manifest = json.loads((run/'manifest.json').read_text())
        if status['status'] != 'complete':
            raise ModelEvaluationFailed('Normal simulation did not complete')
        flow = flow_table(manifest['stages']['convolution']['outputs']['files'], [self.outlet],
                          period['start'], period['end'])
        if not np.isfinite(flow[self.outlet]).all() or (flow[self.outlet] < 0).any():
            raise ModelEvaluationFailed('Model produced nonfinite or negative discharge; trial retained')
        table, metrics = score_flow(flow, self.observations, self.outlet)
        if metrics['calibration']['status'] != 'scored':
            workflow.json_write(trial/'metrics.json', metrics)
            raise ModelEvaluationFailed('Calibration KGE is undefined; trial retained for diagnosis')
        persistence = persist_trial(trial, table, metrics, candidate, run)
        self.check_inputs()
        cleanup = (dict(status='retained_for_acceptance') if retain else cleanup_intermediates(trial, run))
        state.update(status='complete', completed_utc=utc(), simulation_run=str(run),
            metrics=metrics, persistence=persistence, cleanup=cleanup,
            full_grid_outputs='retained' if retain else 'removed_after_verified_persistence')
        workflow.json_write(trial/'trial.json', state)
        # Release finished storage and publish the ordered trial ledger.
        archive_trial(trial, self.settings.output_dir, getattr(self.settings, 'archive_dir', None),
                      inventory=self.storage_inventory)
        if not retain:
            self.register(trial, candidate, metrics)
            workflow.json_write(self.settings.output_dir/'trials.json',
                dict(trials=self.results, model_evaluations=self.model_calls))
        return table.loc[table['calibration_mask'] == 1, 'Q_sim_m3_s'].to_numpy()

    def _fail_trial(self, job, exc):
        trial, state, retain = job.directory, job.state, job.retain
        # A verified archive is immutable even if writing the control ledger failed.
        if trial.is_symlink():
            return
        if state.get('status') == 'complete':
            workflow.json_write(self.settings.output_dir/'archive_failure.json',
                dict(trial=str(trial), error=str(exc), failed_utc=utc()))
            return
        state.update(status='interrupted' if isinstance(exc, (KeyboardInterrupt, SystemExit)) else 'failed',
                     error=str(exc), failed_utc=utc(), recoverable_model_failure=isinstance(exc, ModelEvaluationFailed))
        workflow.json_write(trial/'trial.json', state)
        if not retain:
            workflow.json_write(self.settings.output_dir/'trials.json',
                dict(trials=self.results, model_evaluations=self.model_calls))
        archive_trial(trial, self.settings.output_dir, getattr(self.settings, 'archive_dir', None),
                      inventory=self.storage_inventory)

    def evaluate(self, values, *, retain=False, trial=None):
        job = self._reserve_trial(values, retain=retain, trial=trial)
        if not isinstance(job, Trial):
            return job
        try:
            case, command = self._prepare_trial(job)
            self._run_trial(job, case, command)
            return self._finish_trial(job)
        except BaseException as exc:
            self._fail_trial(job, exc)
            raise

    def evaluate_many(self, values):
        """Reserve and publish in proposal order. Only external workflows overlap."""
        prepared = {}
        ordered = []
        try:
            for candidate in values:
                key = self.key(candidate)
                if key not in prepared:
                    job = self._reserve_trial(candidate)
                    if isinstance(job, Trial):
                        # Keep preparation and all NetCDF access in the owning thread.
                        try:
                            prepared[key] = (job, *self._prepare_trial(job))
                        except BaseException as exc:
                            self._fail_trial(job, exc)
                            raise
                    else:
                        ordered.append(job)
                        continue
                ordered.append(key)
        except EvaluationBudgetReached:
            pass  # The admitted prefix still runs and produces durable results.
        except BaseException:
            for job, _, _ in prepared.values():
                self._fail_trial(job, KeyboardInterrupt('Batch stopped during preparation'))
            raise

        if not prepared:
            return ordered

        cancel = Event()

        def execute(job, case, command):
            try:
                self._run_trial(job, case, command, cancel)
            except ModelEvaluationFailed as exc:
                return exc
            except BaseException as exc:
                cancel.set()
                return exc
            return None

        interruption = None
        with ThreadPoolExecutor(max_workers=len(prepared)) as executor:
            futures = {}
            try:
                for key, request in prepared.items():
                    futures[key] = executor.submit(execute, *request)
                # Await the whole batch before touching the shared storage inventory.
                for future in futures.values():
                    future.result()
            except BaseException as exc:
                cancel.set()
                interruption = exc

        results = {}
        fatal = interruption
        for key, (job, _, _) in prepared.items():
            error = (futures[key].result() if key in futures else
                     KeyboardInterrupt('Batch stopped before launch'))
            if error is None:
                try:
                    results[key] = self._finish_trial(job)
                except BaseException as exc:
                    error = exc
            if error is not None:
                self._fail_trial(job, error)
                results[key] = error
                if not isinstance(error, ModelEvaluationFailed) and (
                        fatal is None or (isinstance(fatal, KeyboardInterrupt) and not isinstance(error, KeyboardInterrupt))):
                    fatal = error
        if fatal is not None:
            raise fatal
        return [results[item] if isinstance(item, str) else item for item in ordered]
