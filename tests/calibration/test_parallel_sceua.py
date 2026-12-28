"""Parallel SCE-UA batches complete real SPOTPY evolution and replay in order."""
from pathlib import Path
import sys
from threading import Barrier

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/calibration'))

from optimizer import ConstrainedSCEUA, SpotSetup, sceua
from parallel_sceua import ParallelSCERepeater
from recovery import EvaluationBudgetReached, ModelEvaluationFailed
from settings import Parameter


def search(root, calls, batches, interrupt_after=None):
    observed = np.array([1., 2., 5., 9., 3.])
    specs = (Parameter('scale', 'scale', .1, 3.), Parameter('offset', 'offset', .01, 2.))

    def evaluate(candidate):
        if len(calls) == interrupt_after:
            raise KeyboardInterrupt
        calls.append(candidate)
        if len(calls) in (3, 23):
            raise ModelEvaluationFailed('synthetic model failure')
        return observed*candidate['scale'] + candidate['offset']

    class RecordingSetup(SpotSetup):
        def simulations(self, vectors):
            batches.append((sampler.repeat.phase, len(vectors)))
            return [self.simulation(point) for point in vectors]

    root.mkdir(exist_ok=True)
    np.random.seed(7)
    setup = RecordingSetup(specs, observed, evaluate, 80, journal=root/'journal')
    sampler = ConstrainedSCEUA(setup, dbname=str(root/'spotpy'), dbformat='ram',
                              save_sim=False, parallel='seq', random_state=7)
    sampler.repeat = ParallelSCERepeater(sampler, workers=2)
    try:
        sampler.sample(80, ngs=3, kstop=10, pcento=.001, peps=.00001)
    except EvaluationBudgetReached:
        sampler.final_call()
    return setup


@pytest.mark.parametrize('interrupt_after', [5, 24])
def test_parallel_sceua_replays_burn_in_and_complex_evolution(tmp_path, interrupt_after):
    baseline_calls, recovered_calls, batches = [], [], []
    baseline = tmp_path/'baseline'
    resumed = tmp_path/'resumed'
    original = search(baseline, baseline_calls, batches)
    assert (None, 2) in batches
    assert ('ComplexEvo', 2) in batches
    assert all(1 <= size <= 2 for _, size in batches)

    with pytest.raises(KeyboardInterrupt):
        search(resumed, recovered_calls, [], interrupt_after=interrupt_after)
    recovered = search(resumed, recovered_calls, [])
    assert recovered_calls == baseline_calls
    assert recovered.model_evaluations == original.model_evaluations <= 80
    assert recovered.failures == original.failures == 2
    assert recovered.journal.replayed == interrupt_after
    assert [p.read_bytes() for p in sorted((baseline/'journal').glob('*.json'))] == [
        p.read_bytes() for p in sorted((resumed/'journal').glob('*.json'))]


def test_sceua_launches_overlapping_model_commands_in_both_phases(tmp_path, monkeypatch):
    import model
    from test_calibration_recovery import runner_fixture

    runner, _ = runner_fixture(tmp_path, monkeypatch, maximum=16)
    run_command = model.run_model_command
    burn_in, evolution = Barrier(2, timeout=5), Barrier(2, timeout=5)
    overlap = {1: burn_in, 2: burn_in, 7: evolution, 8: evolution}
    observed_overlap = set()

    def command(args, log, env=None, **kwargs):
        trial_number = int(Path(log).parent.name)
        if args[-2] == 'execute' and trial_number in overlap:
            overlap[trial_number].wait()
            observed_overlap.add(trial_number)
        return run_command(args, log, env, **kwargs)

    monkeypatch.setattr(model, 'run_model_command', command)
    observed = runner.observations.loc[lambda data: data['calibration_mask'] == 1, 'discharge_m3_s']
    output = runner.settings.output_dir
    setup = SpotSetup(runner.settings.parameters, observed, runner.evaluate, 16,
                      journal=output/'journal', workers=2)
    report = sceua(setup, dict(max_evaluations=16, seed=7, complexes=2, kstop=10,
                              pcento=.001, peps=.00001), output/'spotpy')
    assert observed_overlap == set(overlap)
    assert report['effective_candidate_workers'] == 2
    assert len(runner.results) == report['model_evaluations'] <= 16
