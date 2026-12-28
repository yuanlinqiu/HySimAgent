#!/usr/bin/env python3
"""Recoverable calibration through the normal VIC/RVIC workflow."""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime
import fcntl
import json
import os
from pathlib import Path
import shutil
import signal
import sys

if __name__ == '__main__':
    # Limit numerical libraries in the coordinator before NumPy is imported.
    for name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS',
                 'NUMEXPR_NUM_THREADS', 'BLIS_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'):
        os.environ[name] = '1'

import numpy as np
import spotpy

from calibration_resources import available_cpu_threads
from settings import candidate_parallelism, initial_population_size, load_settings
from model import ModelRunner, prepare_model, run_model_command, utc, workflow
from observations import sha256
from optimizer import OPTIMIZERS, CalibrationSetup, SpotSetup
from recovery import digest
from storage import StorageGuard, StorageLimitError, TrialStorageInventory, archive_trial, checkpoint_control


def finalize(runner, root, best):
    """Rerun the winner through the normal CLI, retaining full grids and analysis."""
    folder = root/'best'
    folder.mkdir(exist_ok=True)
    files = ('Q.csv', 'metrics.json', 'parameters.json', 'vic_parameters.nc')
    for name in files:
        source, target = Path(best['trial'])/name, folder/name
        if not target.exists():
            shutil.copyfile(source, target)
        if sha256(source) != sha256(target):
            raise ValueError(f'Best-trial copy mismatch: {name}')
    # A completed final rerun can be verified again; incomplete attempts are retained.
    complete = []
    attempts = sorted(folder.glob('full_[0-9]*'))
    if [p.name for p in attempts] != [f'full_{i:06d}' for i in range(1, len(attempts)+1)]:
        raise ValueError('Final rerun history has missing or unexpected attempt numbers')
    for attempt in attempts:
        state = runner.recover_trial(attempt)
        if state['status'] == 'complete':
            if state['parameters'] != best['parameters']:
                raise ValueError('Existing final rerun does not match selected parameters')
            runner.read_trial(attempt)
            complete.append(attempt)
        archive_trial(attempt, root, getattr(runner.settings, 'archive_dir', None),
                      inventory=runner.storage_inventory)
    full = complete[0] if complete else folder/f'full_{len(attempts)+1:06d}'
    if not complete:
        runner.evaluate(best['parameters'], retain=True, trial=full)
    runner.read_trial(full)
    workflow.json_write(folder/'manifest.json', dict(status='awaiting_independent_acceptance',
        selected_by='calibration_KGE_only', source_trial=best['trial'], full_trial=str(full),
        artifacts={name:sha256(folder/name) for name in files}, promoted_to_production=False))
    command = [sys.executable, str(Path(__file__).with_name('verify_calibration.py')), '--run', str(root)]
    run_model_command(command, root/'independent_acceptance.log', os.environ.copy(),
                      output_root=root, limits=getattr(runner.settings, 'storage_limits', None),
                      inventory=runner.storage_inventory)
    acceptance = json.loads((root/'independent_acceptance.json').read_text())
    if acceptance['status'] != 'passed':
        raise ValueError('Independent best-run acceptance did not pass')
    state = json.loads((folder/'manifest.json').read_text())
    state.update(status='verified', acceptance_sha256=sha256(root/'independent_acceptance.json'))
    workflow.json_write(folder/'manifest.json', state)
    return dict(report=str(root/'independent_acceptance.json'), status=acceptance['status'],
                full_trial=str(full), full_simulation_days=acceptance['full_simulation_days'])


def run(settings, mode, values=None, resume=False):
    started = utc()
    c, obs, preflight, outlet = prepare_model(settings)
    population = initial_population_size(settings.optimizer, len(settings.parameters))
    parallelism = candidate_parallelism(settings.optimizer, int(c['runtime']['threads']),
                                        available_cpu_threads=available_cpu_threads())
    workers = min(parallelism['effective_candidate_workers'], population, settings.optimizer['max_evaluations'])
    parallelism['effective_candidate_workers'] = workers
    report = dict(status='preflight_passed', station_id=settings.station_id, outlet=outlet,
        simulation_start=c['case']['start'], simulation_end=c['case']['end'], warmup=preflight['warmup'],
        calibration_pairs=int(obs['calibration_mask'].sum()), validation_pairs=int(obs['validation_mask'].sum()),
        parameters=[asdict(p) for p in settings.parameters], optimizer=settings.optimizer,
        parallel='seq' if workers == 1 else 'local', candidate_parallelism=parallelism,
        parameter_application='basin_uniform_values_or_source_multipliers',
        derived_parameters=preflight['constraints']['initial_moisture_policy'],
        initial_population_size=population,
        cleanup='VIC_and_converted_grids_only_after_successful_score_and_verified_persistence',
        storage=preflight['storage'], constraints=preflight['constraints'],
        inputs=preflight['inputs'], environment=dict(python=sys.version, executable=sys.executable,
                                                    spotpy=spotpy.__version__, numpy=np.__version__))
    if settings.optimizer['algorithm'] == 'cmaes':
        report['environment']['pycma'] = preflight['pycma_version']
    if 'preparation' in preflight:
        report['preparation'] = preflight['preparation']
    report['observation_source'] = settings.observation_source
    if 'sampling' in preflight:
        report['sampling'] = preflight['sampling']
    if 'observations' in preflight:
        report['observations'] = preflight['observations']
    if mode == 'check':
        if settings.optimizer['algorithm'] == 'cmaes':
            # Show whether the authorized budget covers the first generation; this display field must not change preflight fingerprints when restoring old ledgers.
            report['initial_generation_budgeted'] = settings.optimizer['max_evaluations'] >= population
        return report
    root = settings.output_dir
    if not resume:
        root.mkdir(parents=True, exist_ok=False)
    lock = (root/'.lock').open('a')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        lock.close()
        raise ValueError('Calibration attempt is already running') from None
    try:
        if resume:
            manifest = json.loads((root/'manifest.json').read_text())
            if manifest.get('schema_version') != 2 or digest(manifest['preflight']) != digest(report):
                raise ValueError('Cannot resume: configuration, inputs, code or environments changed')
            mode = manifest['mode']
            values = manifest.get('single_candidate')
        else:
            shutil.copyfile(settings.path, root/'calibration.ini')
            workflow.json_write(root/'preflight.json', report)
            inherited = os.environ.get('VIC_RUN_DEADLINE_EPOCH')
            deadline = float(inherited) if inherited else datetime.fromisoformat(started).timestamp() + settings.storage_limits.max_task_seconds
            manifest = dict(schema_version=2, status='running', started_utc=started, deadline_epoch=deadline, mode=mode,
                configuration=str(settings.path), simulation_configuration=str(settings.simulation_config),
                single_candidate=values, objective='maximize KGE_2009 by minimizing 1-KGE', preflight=report)
            workflow.json_write(root/'manifest.json', manifest)
        runner = ModelRunner(settings, c, obs, preflight, outlet)
        try:
            if manifest.get('optimization') is not None:
                optimization = manifest['optimization']
            elif mode == 'evaluate':
                candidate = values if values is not None else preflight['constraints']['feasible_witness']
                runner.evaluate(candidate)
                optimization = dict(status='single_evaluation_only', model_evaluations=runner.model_calls,
                                    convergence_assessed=False)
            else:
                observed = obs.loc[obs['calibration_mask'] == 1, 'discharge_m3_s']
                options = settings.optimizer
                journal = root/'optimizer_journal'
                optimize = OPTIMIZERS[options['algorithm']]
                if options['algorithm'] == 'cmaes':
                    setup = CalibrationSetup(settings.parameters, observed, runner.evaluate,
                                             options['max_evaluations'], journal=journal, workers=workers)
                    optimization = optimize(setup, options, preflight['constraints']['feasible_witness'])
                else:
                    np.random.seed(options['seed'])
                    setup = SpotSetup(settings.parameters, observed, runner.evaluate,
                                      options['max_evaluations'], journal=journal, workers=workers)
                    # Preserve the database from each prior SCE-UA attempt.
                    databases = sorted(root.glob('spotpy_*.csv'))
                    optimization = optimize(setup, options, root/f'spotpy_{len(databases)+1:06d}')
            if not runner.results:
                raise ValueError('No successful model evaluations; failed attempts retained')
            best = max(runner.results, key=lambda r:r['kge'])
            manifest.update(status='finalizing', optimization=optimization, best=best,
                            successful_trials=len(runner.results), cache_hits=runner.cache_hits)
            workflow.json_write(root/'manifest.json', manifest)
            accepted = finalize(runner, root, best)
            StorageGuard(root, settings.storage_limits, inventory=runner.storage_inventory).check_wall_time()
            manifest.update(status='complete', completed_utc=utc(), acceptance=accepted,
                model_evaluations=runner.model_calls, validation_used_for_selection=False,
                best_promoted_to_production=False, final_rerun_budget='one_additional_model_call_per_finalization_attempt')
            workflow.json_write(root/'manifest.json', manifest)
            return manifest
        except BaseException as exc:
            manifest.update(status='interrupted' if isinstance(exc, (KeyboardInterrupt, SystemExit)) else 'failed',
                failed_utc=utc(), error=str(exc), successful_trials=len(runner.results), model_evaluations=runner.model_calls)
            workflow.json_write(root/'manifest.json', manifest)
            raise
    finally:
        try:
            checkpoint_control(settings)
        finally:
            lock.close()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path)
    actions = p.add_mutually_exclusive_group(required=True)
    actions.add_argument('--check-only', action='store_true')
    actions.add_argument('--evaluate', action='store_true', help='One model trial, then a full best rerun')
    actions.add_argument('--optimize', action='store_true')
    actions.add_argument('--resume', type=Path, help='Exact calibration attempt to recover')
    p.add_argument('--values', help='JSON object of named parameter values; only with --evaluate')
    args = p.parse_args(argv)
    if args.values and not args.evaluate:
        p.error('--values requires --evaluate')
    if args.resume and args.config:
        p.error('--resume uses its recorded configuration; do not also supply --config')
    if not args.resume and args.config is None:
        p.error('--config is required for a new attempt or preflight')
    for key in ('PYTHONPATH', 'PYTHONHOME'):
        os.environ.pop(key, None)
    if args.resume:
        root = args.resume.resolve()
        manifest = json.loads((root/'manifest.json').read_text())
        settings = load_settings(manifest['configuration'])
        if settings.output_dir != root:
            raise ValueError('Resume directory differs from its recorded output_dir')
        mode = manifest['mode']
    else:
        settings = load_settings(args.config)
        mode = 'check' if args.check_only else 'evaluate' if args.evaluate else 'optimize'
    def interrupted(signum, frame):
        raise KeyboardInterrupt(f'Interrupted by signal {signum}')
    signal.signal(signal.SIGTERM, interrupted)
    # The standalone CLI also supervises preflight, optimization and acceptance; propagate any deadline already registered by the parent.
    inventory = TrialStorageInventory(settings.output_dir) if args.resume else None
    guard = StorageGuard(settings.output_dir, settings.storage_limits, inventory=inventory)
    prior_deadline = os.environ.get('VIC_RUN_DEADLINE_EPOCH')
    def wall_expired(signum, frame):
        raise StorageLimitError('Task wall-clock deadline reached')
    previous_handler = signal.signal(signal.SIGALRM, wall_expired)
    try:
        os.environ['VIC_RUN_DEADLINE_EPOCH'] = str(guard.deadline_epoch)
        signal.setitimer(signal.ITIMER_REAL, guard.check_wall_time())
        result = run(settings, mode, json.loads(args.values) if args.values else None, resume=bool(args.resume))
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous_handler)
        if prior_deadline is None:
            os.environ.pop('VIC_RUN_DEADLINE_EPOCH', None)
        else:
            os.environ['VIC_RUN_DEADLINE_EPOCH'] = prior_deadline
    print(json.dumps({k:v for k,v in result.items() if k not in ('inputs', 'preflight')}, indent=2))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        raise SystemExit(1) from exc
