"""Record-scoped run controls and bounded artifact HTTP integration."""
import http.client
import json
from http.server import ThreadingHTTPServer
from pathlib import Path
import tempfile
import threading
import time
import unittest

from backend.tests.vicglobal_fixture import MODEL_DOMAIN, write_region
from unittest.mock import patch

from backend.codex_bridge import write_private
from conversations import Conversations, RecordWorkflow
from server import App, Handler
from backend.workflow import BasinWorkflow
from .test_workflow import Store


class RunHttpTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        settings = self.root / 'workflow.json'
        write_private(settings, dict(enabled=True, output_root=str(self.root/'outputs'),
            vicglobal_sources=write_region(self.root), input_preparation=dict(request={},
            sources={'hydro': {'area_provenance': 'official', 'upstream_area': '/fixture/upa.tif'}, 'vicglobal': {}})))
        self.app = App.__new__(App)
        self.key, self.other = 'a'*32, 'b'*32
        self.app.jobs = {key: {'id': key, 'comid': 17042505, 'status': 'completed',
            'result': {'report': {}}} for key in (self.key, self.other)}
        self.app.workflow = BasinWorkflow(Store(), self.root/'cache', settings)
        self.app.chat = Conversations(self.app, self.root, self.root/'absent.toml', self.root/'chat')
        self.run = self.app.workflow.plan({'basin': {'comid': 17042505, **MODEL_DOMAIN}, 'draft': {
            'basin': {'comid': 17042505}, 'purpose': 'engineering',
            'period': {'start': '2000-01-01', 'end': '2000-12-31'}}})
        self.app.chat.attach_run(self.key, self.run['id'])
        self.prefix = '/api/simulations/' + self.run['id']
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.server.app = self.app
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.app.chat.close()
        self.temp.cleanup()

    def request(self, method, path, value=None, origin=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        headers = {'Content-Type': 'application/json'}
        if origin: headers['Origin'] = origin
        conn.request(method, path, json.dumps(value) if value is not None else None, headers)
        response = conn.getresponse()
        data, status, response_headers = response.read(), response.status, dict(response.getheaders())
        conn.close()
        return status, data, response_headers

    def test_list_and_status_require_matching_nonarchived_record(self):
        status, data, _ = self.request('GET', f'/api/jobs/{self.key}/runs')
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(data)['runs'][0]['id'], self.run['id'])
        self.assertEqual(self.request('GET', self.prefix+'?job_id='+self.key)[0], 200)
        for key in ('', self.other):
            self.assertEqual(self.request('GET', self.prefix+'?job_id='+key)[0], 400)
        self.app.jobs[self.key]['archived'] = True
        self.assertEqual(self.request('GET', self.prefix+'?job_id='+self.key)[0], 400)

    def test_control_is_scoped_and_rejects_command_overrides(self):
        with patch.object(self.app.workflow, 'cancel', return_value={'status': 'cancelling'}) as cancel:
            self.assertEqual(self.request('POST', self.prefix+'/cancel', {'job_id': self.other})[0], 400)
            self.assertEqual(self.request('POST', self.prefix+'/cancel?job_id='+self.other, {'job_id': self.key})[0], 400)
            self.assertEqual(self.request('POST', self.prefix+'/cancel', {'job_id': self.key, 'command': 'x'})[0], 400)
            self.assertEqual(self.request('POST', self.prefix+'/cancel', {'job_id': self.key}, 'https://outside.invalid')[0], 403)
            cancel.assert_not_called()
            self.assertEqual(self.request('POST', self.prefix+'/cancel?job_id='+self.key, {'job_id': self.key})[0], 200)
            cancel.assert_called_once_with(self.run['id'])

    def test_readiness_preview_passes_dates_without_saving(self):
        with patch('run_details.readiness', return_value={'status': 'unknown', 'items': []}) as ready:
            status, _, _ = self.request('GET', f'/api/jobs/{self.key}/readiness?start=2000-01-01&end=2000-12-31')
            self.assertEqual(status, 200)
            ready.assert_called_once_with(self.app, self.key, period={'start': '2000-01-01', 'end': '2000-12-31'})
            self.assertIsNone(self.app.chat.configuration(self.key)['configuration'])

    def test_result_and_download_scope_and_utf8_filename(self):
        csv = self.root/'result.csv'
        csv.write_bytes(b'date,q\n2000-01-01,1\n')
        with patch('run_details.artifact', return_value=(csv, 'text/csv', '流量.csv')) as artifact:
            uri = self.prefix+'/files/streamflow?job_id='
            self.assertEqual(self.request('GET', uri+self.other)[0], 400)
            artifact.assert_not_called()
            status, data, headers = self.request('GET', uri+self.key)
            self.assertEqual(status, 200)
            self.assertEqual(data, csv.read_bytes())
            self.assertIn('filename*=UTF-8', headers['Content-Disposition'])

    def test_fixed_tool_cannot_start_blocked_data(self):
        context = {'job_id': self.key, 'basin': {'comid': 17042505, **MODEL_DOMAIN}, 'draft': {
            'basin': {'comid': 17042505}, 'purpose': 'engineering',
            'period': {'start': '2000-01-01', 'end': '2000-12-31'}}}
        with patch('backend.workbench_readiness.readiness_items', return_value={'items': [
                {'label': '数据', 'status': 'blocked', 'detail': '缺少气象文件'}]}), \
                patch('backend.workflow.subprocess.Popen') as launch:
            with self.assertRaisesRegex(ValueError, '缺少气象'):
                RecordWorkflow(self.app.chat, self.key).call('basin_simulation_start',
                    {'run_id': self.run['id']}, context)
            launch.assert_not_called()

    def test_planning_another_record_does_not_block_http_cancellation(self):
        path = self.app.workflow.record_path(self.run['id'])
        record = json.loads(path.read_text())
        record.update(status='queued', started=time.time(), attempt='cancel-during-plan')
        write_private(path, record)
        entered, release, cancelled = threading.Event(), threading.Event(), threading.Event()
        responses, errors = [], []
        context = {'job_id': self.other, 'basin': {'comid': 17042505, **MODEL_DOMAIN}, 'draft': {
            'basin': {'comid': 17042505}, 'purpose': 'engineering',
            'period': {'start': '2001-01-01', 'end': '2001-12-31'}}}
        upstream = self.app.workflow.store.upstream
        def slow_upstream(comid):
            entered.set()
            if not release.wait(5):
                raise RuntimeError('planning fixture timed out')
            return upstream(comid)
        def plan():
            try:
                RecordWorkflow(self.app.chat, self.other).call('basin_simulation_plan', {}, context)
            except Exception as error:
                errors.append(error)
        def cancel():
            try:
                responses.append(self.request('POST', self.prefix+'/cancel', {'job_id': self.key}))
            except Exception as error:
                errors.append(error)
            finally:
                cancelled.set()
        with patch.object(self.app.workflow.store, 'upstream', side_effect=slow_upstream):
            planner = threading.Thread(target=plan)
            planner.start()
            controller = None
            try:
                self.assertTrue(entered.wait(2))
                controller = threading.Thread(target=cancel)
                controller.start()
                self.assertTrue(cancelled.wait(1), 'cancel waited for unrelated planning I/O')
                self.assertTrue((path.parent/'attempts/cancel-during-plan/cancel.json').is_file())
            finally:
                release.set()
                planner.join(5)
                if controller:
                    controller.join(5)
        self.assertFalse(errors)
        self.assertEqual(responses[0][0], 200)

    def test_inflight_tool_keeps_record_and_shared_results_reserved_until_attachment(self):
        context = {'job_id': self.other, 'basin': {'comid': 17042505, **MODEL_DOMAIN}, 'draft': {
            'basin': {'comid': 17042505}, 'purpose': 'engineering',
            'period': {'start': '2000-01-01', 'end': '2000-12-31'}}}
        entered, release = threading.Event(), threading.Event()
        errors = []
        call = self.app.workflow.call
        def pending_attachment(*args):
            result = call(*args)
            entered.set()
            if not release.wait(5):
                raise RuntimeError('attachment fixture timed out')
            return result
        def plan():
            try:
                RecordWorkflow(self.app.chat, self.other).call('basin_simulation_plan', {}, context)
            except Exception as error:
                errors.append(error)
        preview = self.app.chat.deletion_preview(self.key)
        with patch.object(self.app.workflow, 'call', side_effect=pending_attachment):
            planner = threading.Thread(target=plan)
            planner.start()
            try:
                self.assertTrue(entered.wait(2))
                with self.assertRaisesRegex(ValueError, 'Wait for the model task to finish'):
                    self.app.chat.archive(self.other)
                with self.assertRaisesRegex(ValueError, 'Wait for the model task to finish'):
                    self.app.chat.save_configuration(self.other, {}, 0)
                with self.assertRaisesRegex(ValueError, 'Wait for task preparation or submission to finish before clearing results'):
                    self.app.chat.archive(self.key, True, preview['token'])
            finally:
                release.set()
                planner.join(5)
        self.assertFalse(errors)
        self.assertEqual(self.app.chat.runs(self.other), [self.run['id']])
        self.assertFalse(self.app.chat.workflow_calls)
        self.assertFalse(self.app.chat.deletion_preview(self.key)['can_clear'])
