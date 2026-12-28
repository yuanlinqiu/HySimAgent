"""Regression checks for measured simulation phase boundaries."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from backend.codex_bridge import write_private
from backend.simulation_timing import simulation_stage_metrics
from backend.workflow import BasinWorkflow


BASE = datetime(2026, 11, 25, tzinfo=timezone.utc)


def timestamp(offset):
    return (BASE + timedelta(seconds=offset)).isoformat()


def stage(start, finish=None, status='complete', execution='this'):
    timing = dict(execution_id=execution, started_utc=timestamp(start), started_offset_s=start)
    if finish is not None:
        timing.update(finished_utc=timestamp(finish), finished_offset_s=finish, wall_seconds=finish - start)
    return dict(status=status, timing=timing)


def manifest(**stages):
    return dict(timing_execution_id='this', stages=stages)


class SimulationTimingTests(unittest.TestCase):
    def test_complete_simulation_and_analysis_have_nonoverlapping_measured_clocks(self):
        data = manifest(vic=stage(2, 5), parameters=stage(5.2, 6),
                        convolution=stage(6.2, 7.5), analysis=stage(8, 10.25))
        phases = simulation_stage_metrics(data, outer_status='completed', attempt_started=BASE.timestamp())
        self.assertEqual(phases['P3']['started_utc'], timestamp(2))
        self.assertEqual(phases['P3']['finished_utc'], timestamp(7.5))
        self.assertEqual(phases['P3']['wall_seconds'], 5.5)
        self.assertEqual(phases['P4']['wall_seconds'], 2.25)
        self.assertLess(phases['P3']['finished_utc'], phases['P4']['started_utc'])
        for row in phases.values():
            self.assertEqual((row['status'], row['token_basis'], row['token_total']),
                             ('complete', 'no_model_calls', 0))

    def test_failed_or_interrupted_stage_preserves_only_measured_boundaries(self):
        phases = simulation_stage_metrics(manifest(vic=stage(2, 3, 'failed')), outer_status='failed')
        self.assertEqual(phases['P3']['status'], 'failed')
        self.assertEqual(phases['P3']['wall_seconds'], 1)
        self.assertNotIn('P4', phases)
        data = manifest(vic=stage(1, 2), convolution=stage(3, 4), analysis=stage(5, status='running'))
        for status, expected in (('running', 'running'), ('cancelled', 'interrupted')):
            row = simulation_stage_metrics(data, outer_status=status)['P4']
            self.assertEqual(row['status'], expected)
            self.assertIsNone(row['wall_seconds'])
            self.assertIsNone(row['finished_utc'])

    def test_resume_does_not_count_reused_vic_or_previous_attempt_time(self):
        data = manifest(vic=stage(2, 5, execution='old'), convolution=stage(7, 9), analysis=stage(10, 11))
        started = (BASE + timedelta(seconds=6)).timestamp()
        phases = simulation_stage_metrics(data, outer_status='completed', attempt_started=started)
        self.assertIsNone(phases['P3']['started_utc'])
        self.assertIsNone(phases['P3']['wall_seconds'])
        self.assertEqual(phases['P4']['wall_seconds'], 1)
        future_attempt = (BASE + timedelta(seconds=12)).timestamp()
        self.assertEqual(simulation_stage_metrics(data, outer_status='running', attempt_started=future_attempt), {})
        self.assertEqual(simulation_stage_metrics({'stages': {'analysis': {'status': 'complete'}}},
                                                  outer_status='completed'), {})

    def test_workflow_summary_follows_exact_current_run_manifest(self):
        with TemporaryDirectory() as directory:
            base = Path(directory)
            workflow = BasinWorkflow(None, base / 'control', base / 'settings.json')
            run_id = 'a' * 32
            record_dir = workflow.root / run_id
            record_dir.mkdir()
            output = base / 'outputs'
            task = output / 'task'
            run = task / 'stages/simulation/attempt/work/run'
            run.mkdir(parents=True)
            configured = {
                'id': run_id, 'attempt': 'current', 'status': 'completed', 'stage': 'completed',
                'contract': {'purpose': 'engineering'}, 'output_dir': str(output), 'task_dir': str(task),
                'key': 'fixture', 'settings_hash': 'fixture', 'config_hash': 'fixture',
                'started': BASE.timestamp(),
            }
            write_private(record_dir / 'record.json', configured)
            write_private(task / 'state.json', {'status': 'complete', 'stages': {
                'simulation': {'status': 'complete', 'attempt': str(run.parents[1]),
                               'outputs': {'run_dir': str(run)}}}})
            write_private(run / 'manifest.json',
                          manifest(vic=stage(2, 4), convolution=stage(5, 6), analysis=stage(7, 8)))
            status = workflow.summary(run_id)
            self.assertEqual(status['stage_metrics']['P3']['wall_seconds'], 4)
            self.assertEqual(status['stage_metrics']['P4']['wall_seconds'], 1)
            self.assertEqual(status['stages'], {'simulation': 'complete'})


if __name__ == '__main__':
    unittest.main()
