"""Exercise live calibration progress through the real status interfaces."""
import hashlib
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from backend.codex_bridge import write_private
from backend.workflow import BasinWorkflow


class CalibrationProgressTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.output = self.root / 'output'
        self.archive = self.output / 'archive'
        self.task = self.output / 'tasks/case'
        self.work = self.task / 'stages/calibration/work'
        self.workflow = BasinWorkflow(None, self.root / 'cache')
        self.run_id = 'a' * 32
        self.record = dict(id=self.run_id, key='case', settings_hash='settings', config_hash='inputs', contract={'purpose': 'calibration',
            'calibration': {'max_evaluations': 50}}, task_dir=str(self.task),
            output_dir=str(self.output), status='running', started=time.time()-10)
        self.stage = {'status': 'running', 'started': time.time()-10}
        self.save(self.workflow.root/self.run_id/'record.json', self.record)
        self.save(self.task/'state.json', {'status': 'running', 'stages': {'calibration': self.stage}})
        self.context = 'same-calibration-context'

    def save(self, path, value):
        write_private(path, value)

    def ledger(self, statuses, archived=()):
        self.save(self.work/'attempts.json', {'context': self.context, 'model_calls': len(statuses)})
        for number, status in enumerate(statuses, 1):
            trial = self.work/'trials'/f'{number:06d}'
            self.save(trial/'trial.json', dict(status=status, context=self.context, purpose='search',
                started_utc='2026-11-17T04:00:00+00:00',
                metrics={'validation': {'private_score': 999}}))
            if number in archived:
                target = self.archive/'trials'/trial.name
                target.parent.mkdir(parents=True, exist_ok=True)
                trial.rename(target)
                trial.symlink_to(target, target_is_directory=True)

    def status(self, active=True):
        with patch('backend.workflow.executor_alive', return_value=active), \
             patch.object(self.workflow, '_starting', return_value=False), \
             patch.object(self.workflow, '_unchanged', side_effect=ValueError('fixture')):
            return self.workflow.status(self.run_id)

    def test_live_archived_completed_failed_and_running_are_exposed_without_mutation(self):
        self.ledger(['complete', 'failed', 'running'], archived=(1, 2))
        files = list(self.work.glob('trials/*/trial.json'))+[self.work/'attempts.json']
        before = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
        value = self.status()
        p = value['calibration_progress']
        self.assertEqual(p['status'], 'available')
        self.assertEqual((p['search_evaluations_counted'], p['completed_evaluations'],
                          p['failed_evaluations'], p['running_evaluations']), (3, 1, 1, 1))
        self.assertEqual(p['current_trials'], ['000003'])
        self.assertEqual(p['search_evaluation_limit'], 50)
        self.assertTrue(p['updated_at'])
        self.assertTrue(p['checked_at'])
        self.assertNotIn('private_score', json.dumps(value))
        self.assertEqual(before, {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files})

    def test_parallel_trials_expose_all_current_candidates_and_count_preparation(self):
        self.ledger(['complete', 'running', 'running', 'failed'], archived=(1, 4))
        # Register trials before input preparation; counts and active lists do not depend on process receipts.
        p = self.status()['calibration_progress']
        self.assertEqual(p['status'], 'available')
        self.assertEqual(p['search_evaluations_counted'], 4)
        self.assertEqual(p['running_evaluations'], 2)
        self.assertEqual(p['current_trials'], ['000002', '000003'])

        p = self.status(active=False)['calibration_progress']
        self.assertEqual((p['running_evaluations'], p['interrupted_evaluations']), (0, 2))
        self.assertEqual(p['current_trials'], [])

    def test_cancelled_and_exited_workers_do_not_report_stale_trial_as_running(self):
        self.ledger(['complete', 'running'], archived=(1,))
        for status in ('cancelled', 'running'):
            with self.subTest(status=status):
                self.record['status'] = status
                self.save(self.workflow.root/self.run_id/'record.json', self.record)
                p = self.status(active=False)['calibration_progress']
                self.assertEqual(p['interrupted_evaluations'], 1)
                self.assertEqual(p['running_evaluations'], 0)
                self.assertEqual(p['current_trials'], [])

    def test_cache_and_best_full_reruns_do_not_consume_search_budget(self):
        self.ledger(['complete'], archived=(1,))
        self.save(self.work/'cache.json', dict(context=self.context, hits=4))
        self.save(self.work/'best/full_000001/trial.json',
                  dict(status='failed', purpose='best_full_rerun', context=self.context))
        self.save(self.work/'best/full_000002/trial.json',
                  dict(status='running', purpose='best_full_rerun', context=self.context))
        p = self.status()['calibration_progress']
        self.assertEqual((p['search_evaluations_counted'], p['completed_evaluations']), (1, 1))
        self.assertEqual(p['cache_hits'], 4)
        self.assertEqual(p['best_reruns'], dict(completed=0, running=1, failed=1, interrupted=0))
        self.assertEqual(p['running_evaluations'], 0)
        self.assertEqual(p['current_best_rerun'], 'full_000002')

    def test_completed_search_and_best_rerun_remain_separate(self):
        self.ledger(['complete', 'complete'], archived=(1, 2))
        self.save(self.work/'best/full_000001/trial.json',
                  dict(status='complete', purpose='best_full_rerun', context=self.context))
        self.record['status'] = 'completed'
        self.save(self.workflow.root/self.run_id/'record.json', self.record)
        p = self.status(active=False)['calibration_progress']
        self.assertEqual(p['completed_evaluations'], 2)
        self.assertEqual(p['best_reruns']['completed'], 1)

    def test_only_registered_attempt_is_read(self):
        original = self.work
        self.work = self.task/'stages/calibration/attempt_2/work'
        self.ledger(['running'])
        self.save(original/'attempts.json', dict(context='other-attempt', model_calls=99))
        self.save(self.task/'state.json', dict(status='running', stages={'calibration': {
            **self.stage, 'attempt': str(self.work.parent)}}))
        p = self.status()['calibration_progress']
        self.assertEqual(p['search_evaluations_counted'], 1)

    def test_not_started_is_distinct_from_missing_running_ledger(self):
        self.save(self.task/'state.json', dict(status='running', stages={}))
        p = self.status()['calibration_progress']
        self.assertEqual((p['status'], p['search_evaluations_counted']), ('not_started', 0))
        self.save(self.task/'state.json', dict(status='running', stages={'calibration': self.stage}))
        p = self.status()['calibration_progress']
        self.assertEqual(p['status'], 'unavailable')
        self.assertIsNone(p['completed_evaluations'])
        self.assertTrue(p['reason'])
        self.assertEqual(p['search_evaluation_limit'], 50)

    def test_unreadable_and_wrong_context_metadata_do_not_break_status(self):
        self.ledger(['running'])
        path = self.work/'trials/000001/trial.json'
        for value in ('{', json.dumps(dict(status='running', purpose='search', context='wrong')),
                      json.dumps(dict(status='unknown', purpose='search', context=self.context))):
            with self.subTest(value=value):
                path.write_text(value)
                p = self.status()['calibration_progress']
                self.assertEqual(p['status'], 'unavailable')
                self.assertEqual(p['search_evaluations_counted'], 1)
                self.assertIsNone(p['completed_evaluations'])
                self.assertTrue(p['reason'])

    def test_archive_outside_current_run_is_rejected(self):
        self.ledger(['complete'])
        trial = self.work/'trials/000001'
        outside = self.root/'other-run'
        trial.rename(outside)
        trial.symlink_to(outside, target_is_directory=True)
        p = self.status()['calibration_progress']
        self.assertEqual(p['status'], 'unavailable')
        self.assertIsNone(p['completed_evaluations'])

    def test_attempt_from_another_run_is_rejected(self):
        self.ledger(['complete'])
        self.save(self.task/'state.json', dict(stages={'calibration': {
            **self.stage, 'attempt': str(self.root/'other-run')}}))
        self.assertEqual(self.status()['calibration_progress']['status'], 'unavailable')

    def test_counter_change_during_query_returns_updating_not_a_mixed_count(self):
        self.ledger(['complete'])
        original = Path.read_text
        reads = 0
        def changing(path, *a, **kw):
            nonlocal reads
            text = original(path, *a, **kw)
            if path == self.work/'attempts.json':
                reads += 1
                if reads == 2:
                    return json.dumps(dict(context=self.context, model_calls=2))
            return text
        with patch.object(Path, 'read_text', changing):
            p = self.status()['calibration_progress']
        self.assertEqual(p['status'], 'updating')
        self.assertIsNone(p['completed_evaluations'])

    def test_invalid_counter_and_missing_trial_keep_budget_and_detail_distinct(self):
        self.ledger(['complete'])
        for count, counted in [(-1, None), (True, None), (2, 2)]:
            with self.subTest(count=count):
                self.save(self.work/'attempts.json', dict(context=self.context, model_calls=count))
                p = self.status()['calibration_progress']
                self.assertEqual(p['status'], 'unavailable')
                self.assertEqual(p['search_evaluations_counted'], counted)
                self.assertIsNone(p['completed_evaluations'])

    def test_non_calibration_status_is_unchanged(self):
        self.record['contract']['purpose'] = 'engineering'
        self.save(self.workflow.root/self.run_id/'record.json', self.record)
        self.assertNotIn('calibration_progress', self.status())

    def test_cli_status_matches_the_workbench_with_archived_trials(self):
        from backend.run_cli import parser, dispatch
        self.record['status'] = 'completed'
        self.save(self.workflow.root/self.run_id/'record.json', self.record)
        self.work = self.task/'stages/calibration/001/work'
        self.archive = self.output/'archive'/self.task.name/'001'
        self.save(self.task/'state.json', dict(status='complete', stages={'calibration': {
            **self.stage, 'status': 'complete', 'attempt': str(self.work.parent)}}))
        self.ledger(['complete', 'complete'], archived=(1, 2))
        args = parser().parse_args(['--runtime', str(self.workflow.root.parent), 'status', '--run-id', self.run_id])
        summary = dispatch(args)
        actual = dict(summary['calibration_progress'])
        expected = dict(self.status(active=False)['calibration_progress'])
        self.assertTrue(actual.pop('checked_at') and expected.pop('checked_at'))
        self.assertEqual(actual, expected)
        self.assertEqual((actual['search_evaluations_counted'], actual['search_evaluation_limit'],
                          actual['completed_evaluations']), (2, 50, 2))
        self.assertLessEqual(len(json.dumps(summary).encode()), 4096)

    def test_incomplete_ledger_keeps_budget_count(self):
        self.save(self.work/'attempts.json', {'model_calls': 4})
        p = self.status()['calibration_progress']
        self.assertEqual(p['status'], 'unavailable')
        self.assertEqual((p['search_evaluations_counted'], p['search_evaluation_limit']), (4, 50))
        self.assertIsNone(p['completed_evaluations'])

    def test_missing_terminal_state_is_distinct_from_a_planned_calibration(self):
        (self.task/'state.json').unlink()
        for status, state, count in [('planned', 'not_started', 0), ('completed', 'unavailable', None)]:
            self.record['status'] = status
            self.save(self.workflow.root/self.run_id/'record.json', self.record)
            p = self.status(active=False)['calibration_progress']
            self.assertEqual((p['status'], p['search_evaluations_counted']), (state, count))
        self.record['status'] = 'cleared'
        self.save(self.workflow.root/self.run_id/'record.json', self.record)
        self.assertNotIn('calibration_progress', self.status(active=False))

    def test_missing_contract_limit_is_not_inferred_from_optimizer_configuration(self):
        self.record['contract']['calibration'] = {}
        self.save(self.workflow.root/self.run_id/'record.json', self.record)
        self.ledger(['complete'])
        (self.work/'calibration.ini').write_text('[optimizer]\nmax_evaluations = 40\n')
        p = self.status()['calibration_progress']
        self.assertEqual((p['status'], p['search_evaluation_limit'], p['completed_evaluations']), ('available', None, 1))

    def test_archive_from_a_different_attempt_is_rejected(self):
        self.work = self.task/'stages/calibration/new/work'
        self.archive = self.output/'archive'/self.task.name/'old'
        self.save(self.task/'state.json', dict(stages={'calibration': {
            **self.stage, 'attempt': str(self.work.parent)}}))
        self.ledger(['complete'], archived=(1,))
        p = self.status()['calibration_progress']
        self.assertEqual(p['status'], 'unavailable')
        self.assertIsNone(p['completed_evaluations'])

    def test_recovered_empty_trial_counts_as_interrupted(self):
        self.ledger(['complete', 'interrupted'])
        self.save(self.work/'trials/000002/trial.json', dict(context=self.context, status='interrupted',
                  error='interrupted_before_candidate_state', interrupted_utc='2026-11-17T04:10:00+00:00'))
        p = self.status()['calibration_progress']
        self.assertEqual((p['completed_evaluations'], p['interrupted_evaluations']), (1, 1))


if __name__ == '__main__':
    unittest.main()
