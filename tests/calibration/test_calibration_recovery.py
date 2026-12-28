"""Recovery must reproduce the same candidate stream across evolution."""
import json
from pathlib import Path
import random
import sys
from threading import Barrier, Event, Lock

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/calibration'))
from settings import Parameter, ConstraintOptions, candidate_parallelism
from constraints import ConstraintViolation
from observations import auxiliary_metrics, warmup_report
from optimizer import CalibrationSetup, SpotSetup, cmaes, sceua
from recovery import EvaluationJournal, ModelEvaluationFailed, digest, rng_state
from verify_calibration import independent_metrics


def test_candidates_and_replay_inherit_first_wall_deadline(tmp_path, monkeypatch):
    from datetime import datetime, timezone
    from settings import StorageLimits
    from storage import StorageGuard, StorageLimitError, TrialStorageInventory

    epoch = 100000
    monkeypatch.delenv('VIC_RUN_DEADLINE_EPOCH', raising=False)
    started = datetime.fromtimestamp(epoch, timezone.utc).isoformat()
    (tmp_path/'manifest.json').write_text(json.dumps({'started_utc': started, 'deadline_epoch': epoch + 30}))
    limits = StorageLimits(max_task_seconds=5, minimum_free_mb=.01)
    monkeypatch.setattr('storage.time.time', lambda: epoch + 10)
    StorageGuard(tmp_path, limits, inventory=TrialStorageInventory(tmp_path)).check()
    monkeypatch.setattr('storage.time.time', lambda: epoch + 31)
    with pytest.raises(StorageLimitError, match='wall-clock'):
        StorageGuard(tmp_path, limits, inventory=TrialStorageInventory(tmp_path)).check()


def test_complete_calendar_year_and_leap_day_warmup():
    obs = pd.DataFrame(index=pd.date_range('2000-01-01', '2001-12-31'))
    with pytest.raises(ValueError, match='1999-01-01'):
        warmup_report('2000-01-01', '2001-12-31', obs)
    assert warmup_report('1999-01-01', '2001-12-31', obs)['days'] == 365
    obs = pd.DataFrame(index=pd.date_range('2001-01-01', '2001-12-31'))
    assert warmup_report('2000-01-01', '2001-12-31', obs)['days'] == 366
    with pytest.raises(ValueError, match='complete warm-up'):
        warmup_report('2000-01-02', '2001-12-31', obs)


def test_auxiliary_metrics_zero_flow_bias_sign_and_fixed_pairs():
    obs = np.array([0., 1., 4., 9.])
    sim = obs*2
    scored = auxiliary_metrics(obs, sim)
    assert scored['volume_bias_percent']['value'] == pytest.approx(100)
    assert scored['volume_error_m3']['value'] == pytest.approx(obs.sum()*86400)
    assert scored['nse']['value'] == pytest.approx(1-np.sum(obs**2)/np.sum((obs-obs.mean())**2))
    assert scored['log_nse']['epsilon_m3_s'] == pytest.approx(.035)
    independently = independent_metrics(obs, sim)
    for key, value in scored.items():
        assert value['value'] == pytest.approx(independently[key])
    for value in auxiliary_metrics(obs, obs).values():
        assert value['status'] == 'scored'
    assert auxiliary_metrics(obs, obs)['log_nse']['value'] == pytest.approx(1)
    assert auxiliary_metrics([], [])['nse']['value'] is None
    assert auxiliary_metrics([0, 0], [1, 2])['log_nse']['reason'] == 'zero_observed_mean'
    assert auxiliary_metrics([2, 2], [1, 2])['nse']['value'] is None
    with pytest.raises(ValueError, match='nonnegative'):
        auxiliary_metrics([0, 1], [-1, 2])


def search(path, callback, maximum=80):
    specs = (Parameter('scale', 'scale', .1, 3), Parameter('offset', 'offset', .01, 2))
    obs = np.array([1., 2., 5., 9., 3.])
    options = dict(max_evaluations=maximum, seed=7, complexes=3, kstop=10, pcento=.001, peps=.00001)
    np.random.seed(options['seed'])
    setup = SpotSetup(specs, obs, callback, maximum, journal=path/'journal')
    return sceua(setup, options, path/'spotpy')


@pytest.mark.parametrize('interrupt_after', [7, 19, 37, 45])
def test_resume_replays_population_rng_failures_and_discarded_evaluations(tmp_path, interrupt_after):
    obs = np.array([1., 2., 5., 9., 3.])
    baseline, resumed = [], []
    def compute(candidate, calls):
        calls.append(candidate)
        # Also test exact RNG restoration if a model consumes RNG values.
        np.random.random(3); random.random()
        if len(calls) in (3, 21):
            raise ModelEvaluationFailed('synthetic model exit failure')
        return obs*candidate['scale']+candidate['offset']
    first, second = tmp_path/'baseline', tmp_path/'resumed'
    first.mkdir(); second.mkdir()
    full_report = search(first, lambda c: compute(c, baseline))
    def interrupted(candidate):
        if len(resumed) == interrupt_after:
            raise KeyboardInterrupt('simulated interruption')
        return compute(candidate, resumed)
    with pytest.raises(KeyboardInterrupt):
        search(second, interrupted)
    report = search(second, lambda c: compute(c, resumed))
    assert resumed == baseline
    assert report['model_evaluations'] == full_report['model_evaluations'] <= 80
    assert report['penalized_proposals'] == 2
    assert report['replayed_proposals'] == interrupt_after
    assert [json.loads(p.read_text()) for p in (first/'journal').glob('*.json')] == [
        json.loads(p.read_text()) for p in (second/'journal').glob('*.json')]


def test_cmaes_resumes_partial_generation_and_preserves_budget(tmp_path):
    specs = (Parameter('scale', 'scale', .1, 3), Parameter('offset', 'offset', .01, 200))
    observed = np.array([1., 2., 5., 9., 3.])
    options = dict(max_evaluations=23, seed=0, sigma=.2, population_size=6)

    class Constraints:
        policy = ConstraintOptions()

        def candidate(self, vector):
            return dict(zip((spec.name for spec in specs), vector))

        def validate(self, values):
            if values['scale'] > 1.6:
                raise ConstraintViolation('synthetic_limit', 'scale > 1.6')

    def search(journal, calls, interrupt_after=None):
        def evaluate(candidate):
            assert .1 <= candidate['scale'] <= 1.6
            assert .01 <= candidate['offset'] <= 200
            if len(calls) == interrupt_after:
                raise KeyboardInterrupt
            calls.append(candidate)
            np.random.random(3)
            random.random()
            if len(calls) in (3, 11):
                raise ModelEvaluationFailed('synthetic model failure')
            return observed*candidate['scale'] + candidate['offset']

        setup = CalibrationSetup(specs, observed, evaluate, options['max_evaluations'],
                                 journal=journal, constraints=Constraints())
        return cmaes(setup, options, {'scale': 1.5, 'offset': 40})

    full_calls, resumed_calls = [], []
    baseline, resumed = tmp_path/'baseline', tmp_path/'resumed'
    full_report = search(baseline, full_calls)
    with pytest.raises(KeyboardInterrupt):
        search(resumed, resumed_calls, interrupt_after=8)
    report = search(resumed, resumed_calls)
    assert resumed_calls == full_calls
    assert report == dict(full_report, replayed_proposals=8)
    assert report['model_evaluations'] == 23
    assert report['completed_generations'] == 3
    assert report['penalized_proposals'] == 2
    assert report['constraint_rejections']['synthetic_limit'] > 0
    assert report['stop_reason'] == 'model_evaluation_budget_reached'
    assert [p.read_bytes() for p in sorted(baseline.glob('*.json'))] == [
        p.read_bytes() for p in sorted(resumed.glob('*.json'))]


@pytest.mark.parametrize('maximum,generations', [(2, 0), (13, 3)])
def test_cmaes_single_parameter_and_partial_generation(maximum, generations):
    specs = (Parameter('scale', 'scale', .1, 2.),)
    observed = np.array([1., 2., 5., 9., 3.])
    setup = CalibrationSetup(specs, observed, lambda values: observed*values['scale'], maximum)
    report = cmaes(setup, dict(max_evaluations=maximum, seed=42, sigma=.2, population_size=4),
                   {'scale': 1.2})
    assert report['model_evaluations'] == maximum
    assert report['completed_generations'] == generations


def test_journal_tamper_or_different_rng_prevents_any_new_model_call(tmp_path):
    folder = tmp_path/'journal'
    np.random.seed(3); random.seed(3)
    journal = EvaluationJournal(folder)
    journal.evaluate({'x':1.}, lambda c: [1., 2.])
    path = folder/'00000001.json'
    data = json.loads(path.read_text()); data['entry']['result'][0] = 9
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match='checksum'):
        EvaluationJournal(folder).evaluate({'x':1.}, lambda c: pytest.fail('must not evaluate'))
    data['sha256'] = digest(data['entry']); path.write_text(json.dumps(data))
    np.random.seed(7)
    with pytest.raises(ValueError, match='diverged'):
        EvaluationJournal(folder).evaluate({'x':1.}, lambda c: pytest.fail('must not evaluate'))


def runner_fixture(tmp_path, monkeypatch, maximum=2):
    from types import SimpleNamespace
    from netCDF4 import Dataset
    import model
    from model import ModelRunner, workflow
    # Use a self-contained synthetic grid and valid parameters, avoiding dependencies on tests not shipped with the repository.
    fraction = np.array([[1., 0.], [.2, 1.]])
    for filename in ('domain.nc', 'source.nc'):
        with Dataset(tmp_path/filename, 'w') as dataset:
            for name, values in (('lat', [10., 10.1]), ('lon', [20., 20.1])):
                dataset.createDimension(name, 2)
                dataset.createVariable(name, 'f8', (name,))[:] = values
            if filename == 'domain.nc':
                for name, values in (('mask', fraction > 0), ('frac', fraction), ('area', np.full((2, 2), 1.e8))):
                    dataset.createVariable(name, 'f8', ('lat', 'lon'))[:] = values
            else:
                dataset.createDimension('nlayer', 3)
                dataset.createVariable('run_cell', 'i4', ('lat', 'lon'))[:] = fraction > 0
                for name, value in dict(infilt=.2, Ds=.01, Dsmax=1., Ws=.8, c=2., dp=4.).items():
                    dataset.createVariable(name, 'f8', ('lat', 'lon'))[:] = value
                fields = dict(depth=[.1, .3, .7], init_moist=[10., 30., 70.],
                              bulk_density=1300., soil_density=2600., resid_moist=.01,
                              Wpwp_FRACT=.2, Wcr_FRACT=.6, expt=6., Ksat=100., bubble=10., quartz=.3)
                for name, value in fields.items():
                    dataset.createVariable(name, 'f8', ('nlayer', 'lat', 'lon'))[:] = np.broadcast_to(
                        np.asarray(value).reshape(-1, 1, 1), (3, 2, 2))
    config = tmp_path/'simulation.ini'; config.write_text('[case]\n')
    global_file = tmp_path/'global.txt'; global_file.write_text('BASEFLOW ARNO\nFROZEN_SOIL FALSE\n')
    settings = SimpleNamespace(output_dir=tmp_path/'attempt', simulation_config=config,
        parameters=(Parameter('infilt', 'infilt', .001, .4),), optimizer=dict(max_evaluations=maximum),
        constraints=ConstraintOptions())
    settings.output_dir.mkdir()
    obs = pd.DataFrame(dict(discharge_m3_s=[1., 2., 3., 4., 5.],
                            calibration_mask=[1, 1, 1, 0, 0], validation_mask=[0, 0, 0, 1, 1]),
                       index=pd.date_range('2000-01-01', periods=5))
    case = dict(case=dict(start=str(obs.index[0].date()), end=str(obs.index[-1].date())),
                vic=dict(parameters=str(tmp_path/'source.nc'), domain=str(tmp_path/'domain.nc'),global_template=str(global_file)),
                runtime=dict(python=sys.executable, threads='1', launch_mode='direct'))
    commands = []
    def command(args, log, env=None, **kwargs):
        import subprocess
        commands.append(args)
        trial = Path(log).parent
        if args[-2] == 'preflight':
            return
        values = json.loads((trial/'trial.json').read_text())['parameters']
        if values['infilt'] == .1:
            raise subprocess.CalledProcessError(1, args)
        run = trial/'simulation/run'; run.mkdir(parents=True)
        workflow.json_write(trial/'simulation_receipt.json', dict(run_dir=str(run)))
        workflow.json_write(run/'status.json', dict(status='complete'))
        workflow.json_write(run/'manifest.json', dict(stages=dict(convolution=dict(outputs=dict(files=[])))))
    monkeypatch.setattr(workflow, 'run_command', command)
    monkeypatch.setattr(model, 'run_model_command', command)
    monkeypatch.setattr(model, 'flow_table', lambda *a: pd.DataFrame({'station':[1., 2., 3., 4., 5.]}, index=obs.index))
    monkeypatch.setattr(model, 'cleanup_intermediates', lambda *a: dict(status='complete'))
    runner = ModelRunner(settings, case, obs, dict(inputs={}), 'station')
    return runner, commands


def test_failed_candidate_retained_then_success_cache_and_durable_budget(tmp_path, monkeypatch):
    from model import ModelRunner
    from recovery import EvaluationBudgetReached
    runner, commands = runner_fixture(tmp_path, monkeypatch)
    with pytest.raises(ModelEvaluationFailed):
        runner.evaluate({'infilt':.1})
    first = runner.evaluate({'infilt':.2})
    assert runner.model_calls == 2
    assert len(commands) == 4
    assert json.loads((runner.settings.output_dir/'trials/000001/trial.json').read_text())['status'] == 'failed'
    assert json.loads((runner.settings.output_dir/'trials/000002/trial.json').read_text())['status'] == 'complete'
    np.testing.assert_array_equal(runner.evaluate({'infilt':.2}), first)
    assert len(commands) == 4 and runner.cache_hits == 1
    reloaded = ModelRunner(runner.settings, runner.case, runner.observations, runner.preflight, runner.outlet)
    assert reloaded.model_calls == 2
    np.testing.assert_array_equal(reloaded.evaluate({'infilt':.2}), first)
    with pytest.raises(EvaluationBudgetReached):
        reloaded.evaluate({'infilt':.3})
    assert len(commands) == 4
    (runner.settings.output_dir/'trials/000002/Q.csv').write_text('changed')
    with pytest.raises(ValueError, match='checksum'):
        reloaded.evaluate({'infilt':.2})


def test_parallel_batch_caps_calls_overlaps_workflows_and_commits_in_order(tmp_path, monkeypatch):
    import model
    runner, commands = runner_fixture(tmp_path, monkeypatch, maximum=3)
    command = model.run_model_command
    barrier = Barrier(3, timeout=5)
    lock = Lock()
    workflow_started = []

    def overlap(args, log, env, **kwargs):
        assert env['OMP_THREAD_LIMIT'] == '1'
        if args[-2] == 'execute':
            with lock:
                workflow_started.append(Path(log).parent.name)
            barrier.wait()
        return command(args, log, env, **kwargs)

    monkeypatch.setattr(model, 'run_model_command', overlap)
    output = runner.evaluate_many([{'infilt': x} for x in (.25, .1, .3, .2)])
    assert sorted(workflow_started) == ['000001', '000002', '000003']
    assert len(output) == 3 and isinstance(output[1], ModelEvaluationFailed)
    np.testing.assert_array_equal(output[0], output[2])
    assert len(commands) == 6 and runner.model_calls == 3
    assert [item['parameters'] for item in runner.results] == [{'infilt': .25}, {'infilt': .3}]
    reloaded = model.ModelRunner(runner.settings, runner.case, runner.observations, runner.preflight, runner.outlet)
    assert reloaded.model_calls == 3
    assert len(reloaded.evaluate_many([{'infilt': .25}, {'infilt': .2}])) == 1
    assert len(commands) == 6


def test_cmaes_runs_ten_candidates_in_two_batches_of_five(tmp_path, monkeypatch):
    import model
    runner, _ = runner_fixture(tmp_path, monkeypatch, maximum=10)
    run_command = model.run_model_command
    barriers = [Barrier(5, timeout=5), Barrier(5, timeout=5)]
    active = []
    lock = Lock()

    def command(args, log, env, **kwargs):
        if args[-2] == 'execute':
            number = int(Path(log).parent.name)
            with lock:
                active.append(number)
            barriers[(number-1)//5].wait()
        return run_command(args, log, env, **kwargs)

    monkeypatch.setattr(model, 'run_model_command', command)
    observed = runner.observations.loc[lambda df: df['calibration_mask'] == 1, 'discharge_m3_s']
    setup = CalibrationSetup(runner.settings.parameters, observed, runner.evaluate, 10,
                             journal=runner.settings.output_dir/'optimizer_journal', workers=5)
    report = cmaes(setup, dict(max_evaluations=10, seed=42, sigma=.2, population_size=10), {'infilt': .2})
    assert sorted(active[:5]) == list(range(1, 6))
    assert sorted(active[5:]) == list(range(6, 11))
    assert report['completed_generations'] == 1
    assert report['model_evaluations'] == 10
    assert len(setup.journal.files) == 10


@pytest.mark.parametrize('budget, generations', [(3, 0), (9, 1), (50, 5)])
def test_cmaes_nine_member_population_budget_and_failed_proposal(budget, generations):
    specs = tuple(Parameter('p'+str(i), 'parameter'+str(i), .1, 2.) for i in range(6))
    obs = np.arange(1., 7.)
    candidates = []
    def evaluate(candidate):
        candidates.append(candidate)
        if len(candidates) == 2:
            raise ModelEvaluationFailed('synthetic model failure')
        return obs*candidate['p0']
    setup = CalibrationSetup(specs, obs, evaluate, budget, workers=3)
    result = cmaes(setup, dict(max_evaluations=budget, seed=42, sigma=.2, population_size=9),
                   {spec.name: 1. for spec in specs})
    assert len(candidates) == result['model_evaluations'] == budget
    assert result['penalized_proposals'] == 1
    assert result['completed_generations'] == generations
    assert result['search_scope'] == ('initial_candidate_screening' if generations == 0 else 'cmaes_search')


def test_six_parameter_first_generation_screening_and_single_final_rerun(tmp_path, monkeypatch):
    import model
    from run_calibration import finalize
    base, commands = runner_fixture(tmp_path, monkeypatch, maximum=3)
    initial = dict(infilt=.2, Ds=.01, Dsmax=1., Ws=.8, D2=.3, D3=.7)
    base.settings.parameters = (Parameter('infilt','infilt',.001,.4), Parameter('Ds','Ds',.001,1),
                                Parameter('Dsmax','Dsmax',.01,30), Parameter('Ws','Ws',.01,.99),
                                Parameter('D2','depth',.05,1,layer=1), Parameter('D3','depth',.5,2.5,layer=2))
    runner = model.ModelRunner(base.settings, base.case, base.observations, base.preflight, base.outlet)
    root = runner.settings.output_dir
    observed = runner.observations.loc[lambda df: df['calibration_mask'] == 1, 'discharge_m3_s']
    options = dict(max_evaluations=3, seed=42, sigma=.2, population_size=9)
    def search():
        setup = CalibrationSetup(runner.settings.parameters, observed, runner.evaluate, 3,
                                 journal=root/'optimizer_journal', workers=3)
        return cmaes(setup, options, initial)
    # Initially allow only three actual candidates; recovery replays the same results without adding another candidate.
    report = search()
    assert report['model_evaluations'] == 3 and len(runner.results) == 3
    assert report['completed_generations'] == 0 and report['search_scope'] == 'initial_candidate_screening'
    repeat = search()
    assert repeat['model_evaluations'] == 3 and repeat['replayed_proposals'] == 3
    assert sum(args[-2] == 'execute' for args in commands) == 3
    # Use production selection and final-rerun functions; fixtures supply flow, and a stub supplies the independent acceptance receipt.
    monkeypatch.setattr('run_calibration.run_model_command', lambda *a, **kw: model.workflow.json_write(
        root/'independent_acceptance.json', dict(status='passed', full_simulation_days=5)))
    best = max(runner.results, key=lambda record: record['kge'])
    receipt = finalize(runner, root, best)
    again = finalize(runner, root, best)
    assert receipt['status'] == 'passed' and again == receipt
    assert len(list((root/'best').glob('full_*'))) == 1
    assert runner.model_calls == 3 and sum(args[-2] == 'execute' for args in commands) == 4


def test_parallel_cpu_budget_combines_available_threads_and_explicit_limit():
    options = {'candidate_workers': 5}
    assert candidate_parallelism(options, 2)['effective_candidate_workers'] == 5
    assert candidate_parallelism(options, 2, available_cpu_threads=8)['effective_candidate_workers'] == 4
    options['max_total_cores'] = 7
    assert candidate_parallelism(options, 2, available_cpu_threads=32)['effective_candidate_workers'] == 3
    with pytest.raises(ValueError, match='One VIC candidate requires 8 threads'):
        candidate_parallelism(options, 8, available_cpu_threads=32)


def test_cgroup_quota_reads_current_group_and_ancestor(tmp_path):
    from calibration_resources import _cgroup_cpu_limits
    mount = tmp_path/'cgroup'
    group = mount/'outer'/'job'
    group.mkdir(parents=True)
    (tmp_path/'mountinfo').write_text(f'42 31 0:26 / {mount} rw - cgroup2 cgroup rw\n')
    (tmp_path/'cgroup_proc').mkdir()
    proc = tmp_path/'cgroup_proc'
    (tmp_path/'mountinfo').rename(proc/'mountinfo')
    (proc/'cgroup').write_text('0::/outer/job\n')
    (group/'cpu.max').write_text('850000 100000\n')
    (group.parent/'cpu.max').write_text('600000 100000\n')
    (mount/'cpu.max').write_text('max 100000\n')
    assert list(_cgroup_cpu_limits(proc)) == [8, 6]


def test_parallel_cancellation_stops_both_model_process_groups(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    import os
    import time
    from model import run_model_command
    from settings import StorageLimits

    command = [sys.executable, '-c', 'import time; time.sleep(30)']
    folders = [tmp_path/str(i) for i in range(2)]
    for folder in folders:
        folder.mkdir()
    receipts = [folder/'model_process.json' for folder in folders]
    cancel = Event()
    with ThreadPoolExecutor(max_workers=2) as executor:
        calls = [executor.submit(run_model_command, command, folder/'model.log', os.environ.copy(),
                                 cancel=cancel, limits=StorageLimits(check_interval_seconds=.02))
                 for folder in folders]
        try:
            deadline = time.monotonic() + 5
            while not all(path.is_file() for path in receipts) and time.monotonic() < deadline:
                time.sleep(.01)
            assert all(path.is_file() for path in receipts)
        finally:
            cancel.set()
        for call in calls:
            with pytest.raises(KeyboardInterrupt, match='batch cancelled'):
                call.result(timeout=5)
    for path in receipts:
        record = json.loads(path.read_text())
        assert record['status'] == 'interrupted'
        with pytest.raises(ProcessLookupError):
            os.killpg(record['process_group'], 0)


def test_retained_best_rerun_bypasses_cache_and_search_budget(tmp_path, monkeypatch):
    runner, commands = runner_fixture(tmp_path, monkeypatch, maximum=1)
    runner.evaluate({'infilt':.2})
    full = runner.settings.output_dir/'best/full_000001'
    runner.evaluate({'infilt':.2}, retain=True, trial=full)
    state = json.loads((full/'trial.json').read_text())
    assert runner.model_calls == 1 and len(commands) == 4
    assert state['full_grid_outputs'] == 'retained'
    assert state['cleanup']['status'] == 'retained_for_acceptance'
    assert len(runner.results) == 1


@pytest.mark.parametrize('source,zone,expected', [('custom_d8', 'UTC', 'UTC'), ('custom_d8', 'unknown', 'unknown'),
                                                   ('grdc', 'UTC', 'unknown')])
def test_best_rerun_publishes_accepted_observations_and_periods_only(tmp_path, monkeypatch, source, zone, expected):
    from flow_evaluation import load_config, read_observations
    runner, commands = runner_fixture(tmp_path, monkeypatch, maximum=1)
    runner.settings.station_id = '123' if source == 'grdc' else 'S1'
    runner.settings.observation_source = source
    runner.preflight['observations'] = {'day_timezone': zone}
    runner.preflight['evaluation_periods'] = [dict(name='calibration',
        start=str(runner.observations.index[0].date()), end=str(runner.observations.index[-1].date()))]
    runner.preflight['warmup'] = dict(start='1999-01-01', end='1999-12-31')
    runner.evaluate({'infilt': .2})
    assert not (runner.settings.output_dir/'trials/000001/evaluation.json').exists()
    full = runner.settings.output_dir/'best/full_000001'
    runner.evaluate({'infilt': .2}, retain=True, trial=full)
    config = load_config(full/'evaluation.json')
    records, _ = read_observations(config)
    assert config['periods'] == runner.preflight['evaluation_periods']
    assert config['station']['outlet'] == runner.outlet
    assert config['station']['day_timezone'] == expected
    assert list(records) == [day.date() for day in runner.observations.index]
    np.testing.assert_allclose([r['value'] if r['value'] is not None else np.nan for r in records.values()],
                               runner.observations.discharge_m3_s, equal_nan=True)
    assert '[analysis]' in (full/'simulation.ini').read_text()
    assert '[analysis]' not in (runner.settings.output_dir/'trials/000001/simulation.ini').read_text()
    assert runner.model_calls == 1 and len(commands) == 4


def test_input_change_is_fatal_and_does_not_receive_failure_penalty(tmp_path, monkeypatch):
    from model import workflow
    runner, commands = runner_fixture(tmp_path, monkeypatch)
    source = tmp_path/'immutable'; source.write_text('original')
    runner.preflight['inputs'] = workflow.fingerprint([source])
    source.write_text('changed')
    with pytest.raises(ValueError, match='changed'):
        runner.evaluate({'infilt':.2})
    assert not commands


def test_removed_attempt_cannot_reset_the_durable_model_budget(tmp_path, monkeypatch):
    import shutil
    from model import ModelRunner
    runner, commands = runner_fixture(tmp_path, monkeypatch)
    with pytest.raises(ModelEvaluationFailed):
        runner.evaluate({'infilt':.1})
    shutil.rmtree(runner.settings.output_dir/'trials/000001')
    with pytest.raises(ValueError, match='budget or trial history'):
        ModelRunner(runner.settings, runner.case, runner.observations, runner.preflight, runner.outlet)


@pytest.mark.parametrize('maximum', [3, 50])
def test_four_parameter_search_enforces_configured_real_call_cap(tmp_path, maximum):
    specs=tuple(Parameter(name,name,.01,1.) for name in ['a','b','c','d'])
    obs=np.arange(1.,11.)
    values=[]
    def evaluate(c):
        values.append(c)
        return obs*c['a']+c['b']+c['c']*obs**.5+c['d']
    options=dict(max_evaluations=maximum,seed=42,complexes=5,kstop=10,pcento=.1,peps=.001)
    np.random.seed(42)
    setup=SpotSetup(specs,obs,evaluate,maximum)
    result=sceua(setup,options,tmp_path/'spotpy')
    assert len(values)==maximum and result['model_evaluations']==maximum


def test_interrupt_terminates_model_descendants_and_records_it(tmp_path, monkeypatch):
    import os
    import subprocess
    import time
    import model
    child_file=tmp_path/'child.pid'
    program=('import subprocess,sys,time; from pathlib import Path; '
             'p=subprocess.Popen([sys.executable,"-c","import time; time.sleep(60)"]); '
             'Path(sys.argv[1]).write_text(str(p.pid)); time.sleep(60)')
    original=subprocess.Popen
    class InterruptedProcess(original):
        interrupted=False
        def wait(self, timeout=None):
            if not self.interrupted:
                self.interrupted=True
                deadline=time.monotonic()+10
                while not child_file.exists() and time.monotonic()<deadline:
                    time.sleep(.02)
                assert child_file.exists()
                raise KeyboardInterrupt('test graceful interruption')
            return super().wait(timeout=timeout)
    monkeypatch.setattr(model.subprocess, 'Popen', InterruptedProcess)
    with pytest.raises(KeyboardInterrupt):
        model.run_model_command([sys.executable,'-c',program,str(child_file)],tmp_path/'model.log',os.environ.copy())
    record=json.loads((tmp_path/'model_process.json').read_text())
    assert record['status']=='interrupted'
    pid=int(child_file.read_text())
    path=Path(f'/proc/{pid}/stat')
    deadline=time.monotonic()+3
    while path.exists() and path.read_text().split()[2] not in ('Z','X') and time.monotonic()<deadline:
        time.sleep(.02)
    assert not path.exists() or path.read_text().split()[2] in ('Z','X')


def test_resume_refuses_to_overlap_an_orphaned_live_model(tmp_path, monkeypatch):
    import model
    from model import ModelRunner, workflow
    runner, commands = runner_fixture(tmp_path, monkeypatch)
    trial=runner.settings.output_dir/'trials/000001'
    trial.mkdir(parents=True)
    workflow.json_write(trial/'trial.json',dict(status='running',context=runner.context))
    workflow.json_write(trial/'model_process.json',dict(status='running',process_group=99999999))
    monkeypatch.setattr(model,'model_group_alive',lambda record: True)
    with pytest.raises(ValueError,match='still alive'):
        ModelRunner(runner.settings,runner.case,runner.observations,runner.preflight,runner.outlet)
    assert not commands


def test_journal_from_another_input_context_cannot_be_reused(tmp_path):
    before=rng_state()
    EvaluationJournal(tmp_path/'journal',context='station-A').evaluate({'x':1.},lambda c:[1.,2.])
    from recovery import restore_rng
    restore_rng(before)
    with pytest.raises(ValueError,match='different input context'):
        EvaluationJournal(tmp_path/'journal',context='station-B').evaluate({'x':1.},lambda c:pytest.fail('must not evaluate'))


def test_standalone_calibration_wall_deadline_covers_preflight(tmp_path, monkeypatch):
    import os
    import signal
    import time
    from types import SimpleNamespace
    import run_calibration
    from settings import StorageLimits
    from storage import StorageLimitError

    monkeypatch.delenv('VIC_RUN_DEADLINE_EPOCH', raising=False)
    settings = SimpleNamespace(output_dir=tmp_path, storage_limits=StorageLimits(max_task_seconds=.15))
    monkeypatch.setattr(run_calibration, 'load_settings', lambda path: settings)
    def stalled_preflight(*args, **kwargs):
        assert float(os.environ['VIC_RUN_DEADLINE_EPOCH']) > time.time()
        time.sleep(4)
        pytest.fail('Preflight outlasted the total wall-clock limit')
    monkeypatch.setattr(run_calibration, 'run', stalled_preflight)
    prior = signal.getsignal(signal.SIGTERM)
    try:
        with pytest.raises(StorageLimitError, match='wall-clock'):
            run_calibration.main(['--config', str(tmp_path/'test.ini'), '--check-only'])
    finally:
        signal.signal(signal.SIGTERM, prior)
    assert 'VIC_RUN_DEADLINE_EPOCH' not in os.environ


def test_independent_acceptance_stops_its_process_group_at_shared_deadline(tmp_path, monkeypatch):
    import time
    from settings import StorageLimits
    from storage import StorageLimitError
    from run_calibration import finalize
    import run_calibration

    runner, _ = runner_fixture(tmp_path, monkeypatch)
    runner.evaluate({'infilt': .2})
    root = runner.settings.output_dir
    runner.settings.storage_limits = StorageLimits(minimum_free_mb=.01, check_interval_seconds=.01)
    real_command = run_calibration.run_model_command
    marker = root/'acceptance-child'
    def slow_verifier(argv, log, env, **options):
        assert Path(argv[1]).name == 'verify_calibration.py'
        # Both the acceptance script and its child sleep indefinitely to verify that deadline expiry reclaims the entire process group.
        child = "import pathlib,sys,time;time.sleep(.8);pathlib.Path(sys.argv[1]).touch()"
        leader = "import subprocess,sys,time;subprocess.Popen([sys.executable,'-c',sys.argv[1],sys.argv[2]]);time.sleep(10)"
        options['inventory'].deadline_epoch = time.time()+.35
        return real_command([sys.executable, '-c', leader, child, str(marker)], log, env, **options)
    monkeypatch.setattr(run_calibration, 'run_model_command', slow_verifier)
    with pytest.raises(StorageLimitError, match='wall-clock'):
        finalize(runner, root, runner.results[0])
    receipt = json.loads((root/'model_process.json').read_text())
    assert receipt['status'] == 'interrupted'
    assert not (root/'independent_acceptance.json').exists()
    time.sleep(.8)
    assert not marker.exists()


def test_finalization_refuses_to_overlap_a_live_full_rerun(tmp_path, monkeypatch):
    import model
    from model import workflow
    from run_calibration import finalize
    runner, commands = runner_fixture(tmp_path, monkeypatch)
    runner.evaluate({'infilt': .2})
    full = runner.settings.output_dir/'best/full_000001'
    full.mkdir(parents=True)
    workflow.json_write(full/'trial.json', dict(status='running', context=runner.context,
                                               parameters={'infilt': .2}))
    workflow.json_write(full/'model_process.json', dict(status='running', process_group=99999999))
    monkeypatch.setattr(model, 'model_group_alive', lambda record: True)
    with pytest.raises(ValueError, match='still alive'):
        finalize(runner, runner.settings.output_dir, runner.results[0])
    assert len(commands) == 2
    assert not (full.parent/'full_000002').exists()


def test_recovery_rebuilds_ledger_after_completed_trial_checkpoint_loss(tmp_path, monkeypatch):
    from model import ModelRunner
    runner, commands = runner_fixture(tmp_path, monkeypatch, maximum=1)
    runner.evaluate({'infilt': .2})
    ledger = runner.settings.output_dir/'trials.json'
    ledger.unlink()
    resumed = ModelRunner(runner.settings, runner.case, runner.observations, runner.preflight, runner.outlet)
    state = json.loads(ledger.read_text())
    assert state['trials'] == resumed.results
    assert state['model_evaluations'] == 1
    assert len(commands) == 2


@pytest.mark.parametrize('status', ['running', 'failed', 'empty'])
def test_finalization_archives_interrupted_attempt_before_retry(tmp_path, monkeypatch, status):
    from model import workflow
    from run_calibration import finalize
    runner, commands = runner_fixture(tmp_path, monkeypatch)
    runner.settings.archive_dir = tmp_path/'archive'
    runner.evaluate({'infilt': .2})
    root = runner.settings.output_dir
    previous = root/'best/full_000001'
    previous.mkdir(parents=True)
    if status != 'empty':
        workflow.json_write(previous/'trial.json', dict(status=status, context=runner.context,
                                                       parameters={'infilt': .2}))
    original = runner.evaluate
    def evaluate(*args, **kwargs):
        assert previous.is_symlink()
        state = json.loads((previous/'trial.json').read_text())
        assert state['status'] == ('failed' if status == 'failed' else 'interrupted')
        return original(*args, **kwargs)
    monkeypatch.setattr(runner, 'evaluate', evaluate)
    monkeypatch.setattr('run_calibration.run_model_command', lambda *args, **kwargs: workflow.json_write(
        root/'independent_acceptance.json', dict(status='passed', full_simulation_days=5)))
    result = finalize(runner, root, runner.results[0])
    assert result['status'] == 'passed'
    assert (root/'best/full_000002').is_symlink()
    assert len(commands) == 4
