"""Regression tests for managed cancellation and preserved historical state."""

import fcntl
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest

from backend.codex_bridge import write_private
from backend.interruption_state import close_cancelled_task
from backend.tests.test_managed_workflow import wait_for
from backend.workflow import BasinWorkflow, PROJECT, fingerprint, read


class CancelledStateTests(unittest.TestCase):
    def fixture(self, temporary):
        root = Path(temporary)
        settings = root/'settings.json'
        write_private(settings, {'enabled': True})
        workflow = BasinWorkflow(None, root/'control', settings)
        run_id = 'c'*32
        attempt = 'fixture-attempt'
        record_path = workflow.root/run_id/'record.json'
        config_path = record_path.with_name('input-prep.json')
        task_id = f'wb_17048521_{run_id[:12]}'
        output = root/task_id
        task = output/'tasks'/task_id
        runtime = root/'fixture-python'
        config = {'output_dir': str(output/'inputs'), 'runtime': {'routing_python': str(runtime)},
                  'request': {'task_id': task_id, 'output_root': str(output/'tasks'),
                              'basin': {'comid': 17048521}, 'resources': {'max_task_seconds': 30}}}
        write_private(config_path, config)
        record = dict(id=run_id, key='fixture', config=str(config_path), config_hash=fingerprint(config),
                      settings_path=str(settings), settings_hash=fingerprint(read(settings)),
                      contract={'comid': 17048521, 'purpose': 'calibration',
                                'calibration': {'max_evaluations': 10}},
                      output_dir=str(output), task_dir=str(task), station={'id': 'fixture'},
                      attempt=attempt, status='queued', stage='queued', started=time.time())
        write_private(record_path, record)
        return workflow, record_path, record, task, runtime

    def test_historical_status_projects_without_writing_any_evidence(self):
        with TemporaryDirectory() as temporary:
            workflow, record_path, record, task, _ = self.fixture(temporary)
            state = task/'state.json'
            write_private(state, {'status': 'running', 'stages': {
                'forcing': {'status': 'complete'}, 'calibration': {'status': 'running'}}})
            write_private(record_path, dict(record, status='cancelled', outcome_reason='cancelled_by_user'))
            source_bytes = {path: path.read_bytes() for path in (record_path, state)}
            for receipt in (workflow.summary(record['id']), workflow.result(record['id'])):
                self.assertEqual(receipt['status'], 'cancelled')
                self.assertEqual(receipt['task_status'], 'interrupted')
                self.assertEqual(receipt['stages'], {'forcing': 'complete', 'calibration': 'interrupted'})
            self.assertEqual({path: path.read_bytes() for path in source_bytes}, source_bytes)

    def test_optimizer_lock_prevents_reconciliation(self):
        with TemporaryDirectory() as temporary:
            _, _, _, task, _ = self.fixture(temporary)
            stage = task/'stages/calibration'
            work = stage/'work'
            state = task/'state.json'
            manifest = work/'manifest.json'
            write_private(state, {'status': 'running', 'stages': {'calibration': {'status': 'running'}}})
            write_private(manifest, {'status': 'running'})
            original = {path: path.read_bytes() for path in (state, manifest)}
            with (work/'.lock').open('a') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                with self.assertRaises(BlockingIOError):
                    close_cancelled_task(task, None, time.time(), '取消')
            self.assertEqual({path: path.read_bytes() for path in original}, original)

    def test_cancelled_worker_closes_only_active_calibration_records(self):
        with TemporaryDirectory() as temporary:
            workflow, record_path, record, task, runtime = self.fixture(temporary)
            runtime.write_text(f"""#!{sys.executable}
import fcntl, hashlib, json, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path
task = Path({str(task)!r})
stage = task/'stages/calibration'
work = stage/'work'
work.mkdir(parents=True)
def save(file, value):
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(value))
with (task/'.lock').open('a') as task_lock, (work/'.lock').open('a') as optimizer_lock:
    fcntl.flock(task_lock, fcntl.LOCK_EX)
    fcntl.flock(optimizer_lock, fcntl.LOCK_EX)
    started = time.time()
    preflight = dict(inputs=['fixture'])
    context = hashlib.sha256(json.dumps(preflight, sort_keys=True, allow_nan=False).encode()).hexdigest()
    save(work/'manifest.json', dict(status='running', schema_version=2,
         configuration=str(stage/'config.ini'), simulation_configuration=str(stage/'simulation.ini'),
         preflight=preflight))
    save(work/'attempts.json', dict(context=context, model_calls=4))
    for index, status in enumerate(('complete', 'running', 'running', 'failed'), 1):
        trial = work/'trials'/f'{{index:06d}}'
        row = dict(status=status, purpose='search', started_utc=datetime.now(timezone.utc).isoformat(),
                   context=context, parameters={{'p': index}})
        save(trial/'trial.json', row)
        if status == 'running':
            model = subprocess.Popen([sys.executable, '-B', '-c', 'import time; time.sleep(30)'],
                                     start_new_session=True)
            save(trial/'model_process.json', dict(status='running', process_group=model.pid))
    save(task/'state.json', dict(status='running', stages=dict(
         forcing=dict(status='complete', proof='keep'), calibration=dict(status='running', started=started))))
    time.sleep(30)
""", encoding='utf-8')
            runtime.chmod(0o700)
            proc = subprocess.Popen([sys.executable, '-B', '-m', 'backend.workflow', '--worker',
                                     str(record_path), '--attempt', record['attempt']], cwd=PROJECT,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            work = task/'stages/calibration/work'
            try:
                wait_for(lambda: (task/'state.json').is_file() and read(task/'state.json')['status'] == 'running')
                before = [(work/'trials'/f'{index:06d}'/'trial.json').read_bytes() for index in (1, 4)]
                self.assertTrue(workflow.cancel(record['id'])['cancel_requested'])
                _, errors = proc.communicate(timeout=12)
                self.assertEqual(proc.returncode, 0, errors)

                self.assertEqual(read(record_path)['status'], 'cancelled')
                state = read(task/'state.json')
                self.assertEqual(state['status'], 'interrupted')
                self.assertEqual(state['outcome_reason'], 'cancelled_by_user')
                self.assertEqual(state['stages']['forcing'], {'status': 'complete', 'proof': 'keep'})
                self.assertEqual(state['stages']['calibration']['status'], 'interrupted')
                self.assertEqual(read(work/'manifest.json')['status'], 'interrupted')
                self.assertEqual([read(work/'trials'/f'{index:06d}'/'trial.json')['status']
                                  for index in (2, 3)], ['interrupted', 'interrupted'])
                after = [(work/'trials'/f'{index:06d}'/'trial.json').read_bytes() for index in (1, 4)]
                self.assertEqual(after, before)
                progress = workflow.summary(record['id'])['calibration_progress']
                self.assertEqual([progress[f'{key}_evaluations'] for key in ('completed', 'interrupted', 'failed')],
                                 [1, 2, 1])
                self.assertEqual(progress['current_trials'], [])
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.communicate(timeout=5)
