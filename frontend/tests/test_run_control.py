"""Lifecycle controls use fixed contracts, durable attempts and owned processes."""
import json
import fcntl
import os
from pathlib import Path
from types import SimpleNamespace
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

from backend.codex_bridge import write_private
from backend.workflow import read, fingerprint, run_worker, worker_alive
from lifecycle import alive, identity
from . import test_workflow as fixtures


class RunControlTests(unittest.TestCase):
    setUp = fixtures.WorkflowTests.setUp
    tearDown = fixtures.WorkflowTests.tearDown
    def configured_plan(self):
        settings = read(self.config)
        settings['input_preparation']['runtime'] = {'routing_python': sys.executable, 'python': sys.executable}
        settings['input_preparation']['request']['resources'] = {'command_timeout_seconds': 60, 'max_task_seconds': 60}
        write_private(self.config, settings)
        return self.workflow.plan(self.context)

    def test_cancel_before_worker_start_is_not_lost(self):
        plan = self.configured_plan()
        path = self.workflow.record_path(plan['id'])
        record = read(path)
        record.update(attempt='queued-test', status='queued', started=time.time())
        write_private(path, record)
        self.workflow.cancel(plan['id'])
        with patch('backend.workflow.subprocess.Popen') as launch:
            run_worker(path)
            launch.assert_not_called()
        self.assertEqual(read(path)['status'], 'cancelled')
        self.assertTrue((path.parent/'attempts/queued-test/result.json').is_file())

    def test_cancel_stops_real_child_and_separate_session_grandchild(self):
        plan = self.configured_plan()
        path = self.workflow.record_path(plan['id'])
        children = self.root/'children.json'
        child_program = ('import subprocess,sys,time,json,os; '
            'from pathlib import Path; '
            "child=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)'],start_new_session=True); "
            f'Path({str(children)!r}).write_text(json.dumps([os.getpid(),child.pid])); time.sleep(60)')
        helper = ('from backend import workflow; import subprocess,sys; from pathlib import Path; original=subprocess.Popen; '
            f'workflow.subprocess.Popen=lambda cmd,**kw: original([sys.executable,"-c",{child_program!r}],**kw); '
            f'workflow.run_worker(Path({str(path)!r}))')
        worker = subprocess.Popen([sys.executable, '-B', '-c', helper], cwd=Path(__file__).resolve().parents[2],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, start_new_session=True)
        records = []
        try:
            deadline = time.monotonic()+8
            while not children.exists() and time.monotonic()<deadline:
                time.sleep(.03)
            self.assertTrue(children.exists())
            records = [identity(pid) for pid in read(children)]
            self.assertTrue(self.workflow.status(plan['id'])['can_cancel'])
            self.workflow.cancel(plan['id'])
            worker.communicate(timeout=8)
            self.assertEqual(read(path)['status'], 'cancelled')
            self.assertFalse(any(alive(item) for item in records))
            self.assertTrue(self.workflow.status(plan['id'])['can_retry'])
        finally:
            if worker.poll() is None:
                worker.kill(); worker.wait()
            for item in records:
                if alive(item):
                    os.kill(item['pid'], 9)

    def test_stale_pid_cannot_enable_cancel_or_block_recovery(self):
        plan = self.configured_plan()
        path = self.workflow.record_path(plan['id'])
        record = read(path)
        owner = identity(os.getpid()); owner['start_ticks'] = 'invalid'
        record.update(status='running', owner=owner, pid=os.getpid(), started=time.time()-20, attempt='old')
        write_private(path, record)
        self.assertFalse(worker_alive(record))
        status = self.workflow.status(plan['id'])
        self.assertEqual(status['status'], 'interrupted')
        self.assertFalse(status['can_cancel'])
        self.assertIsNone(status['elapsed_seconds'])

    def test_live_task_lock_blocks_own_recovery_and_cleanup_but_allows_other_runs(self):
        plan = self.configured_plan()
        path = self.workflow.record_path(plan['id'])
        record = read(path); record['status'] = 'failed'; write_private(path, record)
        task = Path(record['task_dir']); task.mkdir(parents=True)
        with (task/'.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            status = self.workflow.status(plan['id'])
            self.assertTrue(status['active_executor'])
            self.assertFalse(status['can_retry'])
            self.assertFalse(status['can_resume'])
            self.context['draft']['period']['end'] = '2000-12-31'
            other = self.workflow.plan(self.context)
            with patch.object(self.workflow, '_spawn', return_value=SimpleNamespace(pid=1)) as spawn:
                self.assertTrue(self.workflow.start(other['id'])['launched'])
                spawn.assert_called_once()
            with self.assertRaisesRegex(ValueError, 'Wait for the model run to finish before clearing its results'):
                self.workflow.clear_results([plan['id']])
        # An orphan remains active while only its numerical child holds the Run lock.
        with (path.parent/'execution.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertTrue(self.workflow.status(plan['id'])['active_executor'])
            self.assertFalse(self.workflow.status(plan['id'])['can_retry'])
            with self.assertRaisesRegex(ValueError, 'Wait for the model run to finish before clearing its results'):
                self.workflow.clear_results([plan['id']])
        self.assertFalse(self.workflow.status(plan['id'])['active_executor'])

    def test_retry_keeps_original_outputs_and_returns_latest_plan(self):
        plan = self.configured_plan()
        path = self.workflow.record_path(plan['id'])
        record = read(path); record.update(status='failed', error='fixture')
        write_private(path, record)
        output = Path(record['output_dir']); output.mkdir(parents=True)
        (output/'original.txt').write_text('keep')
        retry = self.workflow.retry(plan['id'])
        self.assertNotEqual(retry['id'], plan['id'])
        self.assertNotEqual(retry['output_dir'], plan['output_dir'])
        self.assertEqual(retry['status'], 'planned')
        self.assertEqual((output/'original.txt').read_text(), 'keep')
        self.assertEqual(read(path), record)
        self.assertEqual(self.workflow.plan(self.context)['id'], retry['id'])

    def test_resume_uses_exact_unified_task_and_keeps_previous_logs(self):
        plan = self.configured_plan()
        path = self.workflow.record_path(plan['id'])
        task = Path(plan['task_dir']); task.mkdir(parents=True)
        write_private(task/'request.json', {})
        write_private(task/'state.json', {'status':'failed', 'request':str(task/'request.json')})
        record = read(path); record.update(status='failed', resume_requested=True)
        write_private(path, record)
        old = path.parent/'simulation.log'; old.write_text('old evidence')
        self.assertTrue(self.workflow.status(plan['id'])['can_resume'])
        calls=[]
        def launch(command, *, stdout, **kwargs):
            calls.append(command)
            write_private(task/'state.json', {'status':'complete'})
            stdout.write('{"status":"complete"}'); stdout.flush()
            return type('Process', (), {'wait':lambda self,**kw:0})()
        with patch('backend.workflow.subprocess.Popen', side_effect=launch):
            run_worker(path)
        self.assertEqual(calls[0][-2:], ['--resume', str(task)])
        self.assertEqual(old.read_text(), 'old evidence')
        self.assertEqual(read(path)['status'], 'completed')

    def test_point_resume_uses_receipt_and_rejects_changed_checkpoint(self):
        from backend.point_workflow import resumable, resume_simulation
        from engine import fingerprints
        plan = self.configured_plan()
        path = self.workflow.record_path(plan['id'])
        record = read(path); record['station']={'id':'test-point'}
        task = Path(record['task_dir']); stage = task/'stages/simulation'
        run = stage/'work/test-point/run'; run.mkdir(parents=True)
        write_private(run/'case.json', {})
        write_private(stage/'receipt.json', {'run_dir':str(run)})
        input_file = task/'input.nc'; input_file.write_text('unchanged')
        state = {'status':'failed', 'rvic_outlet':{}, 'not_evaluated':[], 'stages':{
            k:{'status':'complete'} for k in ('routing','parameters','meteorology','forcing')}}
        state['stages']['simulation']={'status':'failed'}
        write_private(task/'state.json', state)
        write_private(task/'request.json', {'runtime':{'python':sys.executable}, 'resources':{'max_task_seconds':60}})
        write_private(task/'recovery.json', {'files':fingerprints([input_file])})
        self.assertTrue(resumable(record, verify=True)[0])
        captured=[]
        with patch('backend.point_workflow.TaskBudget'), patch('backend.point_workflow.command', side_effect=lambda *args:captured.append(args[3])), \
             patch('backend.point_workflow.adapters.collect', return_value={'outputs':{'run_dir':str(run)},'manifest':str(run/'case.json'),'files':[run/'case.json']}):
            self.assertEqual(resume_simulation(record)['status'], 'complete')
        self.assertEqual(Path(captured[0][-3]).name, '_simulation_worker.py')
        self.assertEqual(captured[0][-2:], ['resume', str(stage)])
        self.assertTrue(list((task/'recovery_attempts').glob('*/before.json')))
        input_file.write_text('tampered')
        with self.assertRaisesRegex(ValueError, 'have changed'):
            resumable(record, verify=True)


if __name__ == '__main__':
    unittest.main()
