"""Task archives preserve planning, shared queue ownership and attempt evidence."""
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from backend.codex_bridge import write_private
from backend.tests import test_managed_workflow as managed
from backend.workflow import BasinWorkflow, managed_output_directory, read, run_worker


class TaskArchiveTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        legacy, self.context, self.template = managed.ManagedWorkflowTests().configured_workflow(self.directory)
        self.legacy = legacy
        self.workflow = BasinWorkflow(legacy.store, legacy.root.parent, legacy.config_path,
                                      archive_root=self.directory/'runs')

    def test_new_task_owns_record_config_and_products_through_shared_index(self):
        legacy = self.legacy.plan(self.context)
        task_id = self.workflow.register_task({'message': '提交流域模拟'})
        plan = self.workflow.call('basin_simulation_plan', {}, self.context, logical_task_id=task_id)
        task = self.workflow.task_directory(task_id)
        record = self.workflow.record_path(plan['id'])
        self.assertEqual(task, self.directory/'runs'/task_id)
        self.assertEqual(read(task/'task.json')['request'], {'message': '提交流域模拟'})
        self.assertEqual(plan['logical_task_id'], task_id)
        self.assertEqual(record, task/'control'/plan['id']/'record.json')
        self.assertEqual(read(self.workflow.root/plan['id']/'archive.json'), {'logical_task_id': task_id})
        self.assertEqual(managed_output_directory(record, read(record)).parent, task)
        self.assertEqual(Path(plan['task_dir']).parent.parent, Path(plan['output_dir']))
        self.assertEqual(self.workflow.plan(self.context, logical_task_id=task_id)['id'], plan['id'])
        self.assertEqual(set(self.workflow._record_paths()), {record, self.legacy.record_path(legacy['id'])})
        self.assertEqual(self.workflow.status(legacy['id'])['output_dir'], legacy['output_dir'])
        self.assertNotIn('logical_task_id', self.workflow.status(legacy['id']))
        second = self.workflow.register_task()
        self.assertNotEqual(self.workflow.plan(self.context, logical_task_id=second)['id'], plan['id'])
        self.assertEqual(read(self.workflow.config_path)['output_root'], str(self.directory/'outputs'))

    def test_numeric_attempt_and_delivery_stay_in_task_when_resuming_or_retrying(self):
        plan = self.workflow.plan(self.context)
        run_id = plan['id']
        path = self.workflow.record_path(run_id)
        record = read(path)
        task = self.workflow.task_directory(plan['logical_task_id'])
        self.assertEqual(read(task/'task.json')['request'], record['contract'])
        with patch.object(self.workflow, '_spawn', return_value=SimpleNamespace(pid=987654)) as spawn:
            initial = self.workflow.start(run_id)
            first = spawn.call_args.args[2]
            self.assertTrue(first.is_relative_to(task))
            request = Path(record['task_dir'])/'request.json'
            write_private(request, {})
            write_private(request.with_name('state.json'), {'request': str(request), 'status': 'failed'})
            write_private(path, dict(read(path), status='failed'))
            received = self.workflow.mark_delivered(run_id, '第一次尝试已结束')
            self.assertEqual(received['agent_delivery_status'], 'delivered')
            self.assertTrue((first/'delivery.json').is_file())
            self.assertEqual(received['attempt'], initial['attempt'])
            resumed = self.workflow.resume(run_id)
            self.assertNotEqual(resumed['attempt'], initial['attempt'])
            self.assertEqual(resumed['id'], run_id)
            self.assertEqual(resumed['logical_task_id'], plan['logical_task_id'])
            self.assertEqual(self.workflow.summary(run_id)['agent_delivery_status'], 'pending')
            second = spawn.call_args.args[2]
            self.assertEqual(second.parent, first.parent)
            self.assertTrue((first/'delivery.json').is_file())
        write_private(path, dict(read(path), status='failed'))
        retry = self.workflow.retry(run_id)
        self.assertNotEqual(retry['id'], run_id)
        self.assertEqual(retry['logical_task_id'], plan['logical_task_id'])
        self.assertEqual(Path(retry['output_dir']).parent, task)
        self.assertTrue(self.workflow.record_path(retry['id']).is_relative_to(task))

    def test_worker_pickup_uses_original_shared_control_root_and_archives_terminal_log(self):
        plan = self.workflow.plan(self.context)
        path = self.workflow.record_path(plan['id'])
        with patch('backend.workflow.subprocess.Popen', return_value=SimpleNamespace(pid=987654)) as launch:
            status = self.workflow.start(plan['id'])
            worker_env = launch.call_args.kwargs['env']
        self.assertEqual(worker_env['VIC_WORKFLOW_CONTROL_ROOT'], str(self.workflow.root))
        self.assertTrue(Path(worker_env['TMPDIR']).is_relative_to(self.workflow.task_directory(plan['logical_task_id'])))
        # Persist the cancellation signal first; real dispatch must not launch numerical or diagnostic subtasks.
        self.workflow.cancel(plan['id'])
        with patch.dict('backend.workflow.os.environ', worker_env), \
                patch('backend.workflow.subprocess.Popen') as child, \
                patch('backend.diagnostic_tools.publish_saved', return_value={}), \
                patch('backend.expert_diagnostics.safe_auto', return_value={}):
            run_worker(path, expected_attempt=status['attempt'])
            child.assert_not_called()
        attempt = path.parent/'attempts'/status['attempt']
        self.assertEqual(read(attempt/'result.json')['status'], 'cancelled')
        self.assertEqual(self.workflow.summary(plan['id'])['numerical_run_status'], 'cancelled')
        self.assertTrue((attempt/'worker.log').is_file())

    def test_legacy_worker_uses_archive_registration_for_mixed_queue(self):
        legacy = self.legacy.plan(self.context)
        archived = self.workflow.plan(self.context)
        with patch('backend.workflow.subprocess.Popen', return_value=SimpleNamespace(pid=987654)) as launch:
            self.workflow.start(archived['id'])
            status = self.workflow.start(legacy['id'])
            worker_env = launch.call_args.kwargs['env']
        self.assertEqual(worker_env['VIC_WORKFLOW_ARCHIVE_ROOT'], str(self.workflow.archive_root))

        self.workflow.cancel(legacy['id'])
        record = self.workflow.record_path(legacy['id'])
        with patch.dict('backend.workflow.os.environ', worker_env), \
                patch('backend.workflow.subprocess.Popen') as child, \
                patch('backend.diagnostic_tools.publish_saved', return_value={}), \
                patch('backend.expert_diagnostics.safe_auto', return_value={}):
            run_worker(record, expected_attempt=status['attempt'])
            child.assert_not_called()
        self.assertEqual(read(record)['status'], 'cancelled')
        self.assertEqual(read(self.workflow.record_path(archived['id']))['status'], 'queued')

    def test_invalid_archive_pointer_blocks_unknown_capacity_without_overwriting_run(self):
        legacy = self.legacy.plan(self.context)
        archived = self.workflow.plan(self.context)
        with patch('backend.workflow.subprocess.Popen', return_value=SimpleNamespace(pid=987654)) as launch:
            status = self.workflow.start(legacy['id'])
            worker_env = launch.call_args.kwargs['env']
        record = self.workflow.record_path(legacy['id'])
        write_private(self.workflow.root/archived['id']/'archive.json', {'logical_task_id': 'f'*32})
        with patch.dict('backend.workflow.os.environ', worker_env), \
                patch('backend.workflow.subprocess.Popen') as child, \
                self.assertRaisesRegex(ValueError, archived['id']):
            run_worker(record, expected_attempt=status['attempt'])
        child.assert_not_called()
        self.assertEqual(read(record)['status'], 'queued')

    def test_task_and_control_index_refuse_unregistered_or_redirected_paths(self):
        with self.assertRaises(ValueError):
            self.workflow.plan(self.context, logical_task_id='a'*32)
        with self.assertRaises(ValueError):
            self.workflow.task_directory('../shared')
        task_id = self.workflow.register_task()
        task = self.workflow.task_directory(task_id)
        external = self.directory/'outside'
        external.mkdir()
        (task/'control').symlink_to(external)
        with self.assertRaises(ValueError):
            self.workflow.plan(self.context, logical_task_id=task_id)
