"""Real local app-server + mock Responses API; no external key or paid inference."""
import os
import json
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import tempfile
import threading
import time
import tomllib
import unittest

from backend.codex_bridge import CodexBridge, BridgeError, discover_codex


class ResponsesHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        body = json.dumps({'data': [{'id': 'gpt-5.3-codex', 'object': 'model'}]}).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.requests.append(dict(path=self.path, auth=self.headers.get('Authorization'), body=request))
        if self.server.fail:
            body = json.dumps({'error': {'message': 'Invalid test credentials', 'type': 'authentication_error'}}).encode()
            self.send_response(401)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.send_header('Cache-Control', 'no-cache')
        self.end_headers()
        def event(kind, **payload):
            self.wfile.write(('data: ' + json.dumps(dict(type=kind, **payload), ensure_ascii=False) + '\n\n').encode())
            self.wfile.flush()
        rid = 'resp_local_' + str(len(self.server.requests))
        item = dict(id='msg_' + rid, type='message', role='assistant', status='in_progress', content=[])
        if self.server.phase:
            item['phase'] = self.server.phase
        response = dict(id=rid, object='response', created_at=int(time.time()), status='in_progress', output=[])
        text = self.server.reply
        try:
            event('response.created', response=response)
            scripted = len(self.server.requests) <= len(self.server.sequence)
            if scripted or ((self.server.command or self.server.tool) and len(self.server.requests) == 1):
                names = [tool.get('name') for tool in request.get('tools', [])]
                if scripted:
                    name, args = self.server.sequence[len(self.server.requests) - 1]
                elif self.server.tool:
                    name, args = self.server.tool
                elif 'exec_command' in names:
                    name, args = 'exec_command', {'cmd': self.server.command, 'max_output_tokens': 1000}
                elif 'shell_command' in names:
                    name, args = 'shell_command', {'command': self.server.command, 'timeout_ms': 10000}
                else:
                    raise AssertionError(f'No supported shell tool in {names}')
                item = dict(type='function_call', id='fc_' + rid, call_id='call_' + rid, name=name,
                            arguments=json.dumps(args), status='completed')
                event('response.output_item.added', output_index=0, item=item)
                event('response.output_item.done', output_index=0, item=item)
                response.update(status='completed', output=[item])
                event('response.completed', response=response)
                return
            event('response.output_item.added', output_index=0, item=item)
            event('response.content_part.added', item_id=item['id'], output_index=0, content_index=0,
                  part=dict(type='output_text', text='', annotations=[]))
            for chunk in [text[:len(text)//2], text[len(text)//2:]]:
                time.sleep(self.server.delay)
                event('response.output_text.delta', item_id=item['id'], output_index=0, content_index=0, delta=chunk)
            part = dict(type='output_text', text=text, annotations=[])
            event('response.output_text.done', item_id=item['id'], output_index=0, content_index=0, text=text)
            event('response.content_part.done', item_id=item['id'], output_index=0, content_index=0, part=part)
            item.update(status='completed', content=[part])
            event('response.output_item.done', output_index=0, item=item)
            response.update(status='completed', output=[item], usage=dict(input_tokens=40, output_tokens=12,
                total_tokens=52, input_tokens_details={'cached_tokens': 0}, output_tokens_details={'reasoning_tokens': 0}))
            event('response.completed', response=response)
        except (BrokenPipeError, ConnectionResetError):
            pass


def mock_provider():
    server = ThreadingHTTPServer(('127.0.0.1', 0), ResponsesHandler)
    server.requests, server.fail, server.delay = [], False, .08
    server.command = None
    server.tool = None
    server.sequence = []
    server.phase = None
    server.reply = '已收到当前流域信息。可以继续讨论模拟配置。'
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='vic-codex-')
        self.root = Path(self.temp.name)
        self.project = self.root/'project'
        self.project.mkdir()
        (self.project/'fixture.txt').write_text('source-stays-readonly')
        self.provider = mock_provider()
        self.config = self.project/'codex.local.toml'
        self.config.write_text(f'base_url="http://127.0.0.1:{self.provider.server_port}/v1"\n'
            'api_key="local-test-secret-do-not-log"\nmodel="gpt-5.3-codex"\n'
            f'codex_executable={json.dumps(discover_codex(os.environ.get("VIC_TEST_CODEX", "")))}\n')
        self.bridge = CodexBridge(self.project, self.config, self.project/'.private')

    def tearDown(self):
        self.bridge.close()
        self.provider.shutdown()
        self.provider.server_close()
        self.temp.cleanup()

    def complete(self):
        deadline = time.monotonic() + 20
        while self.bridge.snapshot()['status'] == 'running' and time.monotonic() < deadline:
            self.bridge.wait_events(self.bridge.cursor, timeout=.2)
        state = self.bridge.snapshot()
        self.assertEqual(state['status'], 'ready', state)
        return state

    def test_config_missing_never_falls_back_to_desktop_login(self):
        self.config.write_text('base_url=""\napi_key=""\nmodel=""\n')
        with self.assertRaisesRegex(BridgeError, 'Complete'):
            self.bridge.connect()
        self.assertIsNone(self.bridge.rpc)
        self.assertFalse(self.provider.requests)

    def test_invalid_model_settings_fail_before_starting_codex(self):
        original = self.config.read_text()
        invalid = (
            ('model_reasoning_effort', 'model_reasoning_effort = "unavailable"'),
            ('model_reasoning_summary', 'model_reasoning_summary = "unsupported"'),
            ('model_verbosity', 'model_verbosity = 1'),
            ('model_supports_reasoning_summaries', 'model_supports_reasoning_summaries = "true"'),
            ('model_context_window', 'model_context_window = true'),
            ('model_context_window', 'model_context_window = 0'),
            ('model_auto_compact_token_limit', 'model_auto_compact_token_limit = -1'),
            ('model_auto_compact_token_limit',
             'model_context_window = 1000000\nmodel_auto_compact_token_limit = 1000000'),
        )
        for field, settings in invalid:
            with self.subTest(settings=settings):
                self.config.write_text(original + settings + '\n')
                with self.assertRaisesRegex(BridgeError, field):
                    self.bridge.connect()
                self.assertIsNone(self.bridge.rpc)
                self.assertFalse(self.provider.requests)
                self.assertNotIn('local-test-secret-do-not-log', self.bridge.error)

    def test_model_settings_reach_provider_and_update_on_resume(self):
        original = self.config.read_text().replace('gpt-5.3-codex', 'vic-custom-test-model')
        self.config.write_text(original + '\nmodel_reasoning_effort = "medium"\n'
            'model_context_window = 1000000\nmodel_auto_compact_token_limit = 900000\n'
            'model_reasoning_summary = "none"\nmodel_supports_reasoning_summaries = true\n')
        first_thread = self.bridge.connect()['thread_id']
        native = self.bridge.rpc.call('config/read', {'includeLayers': False})['config']
        self.assertEqual(native['model_context_window'], 1000000)
        self.assertEqual(native['model_auto_compact_token_limit'], 900000)
        self.bridge.send('测试模型参数')
        self.assertEqual(self.complete()['messages'][-1]['text'], self.provider.reply)
        self.assertEqual(self.provider.requests[-1]['body']['reasoning']['effort'], 'medium')
        runtime_text = (self.bridge.runtime/'home/config.toml').read_text()
        self.assertNotIn('local-test-secret-do-not-log', runtime_text)
        self.assertIs(tomllib.loads(runtime_text)['model_supports_reasoning_summaries'], True)

        self.config.write_text(original + '\nmodel_reasoning_effort = "high"\n'
            'model_context_window = 128000\nmodel_auto_compact_token_limit = 100000\n')
        self.bridge.connect()
        self.assertEqual(self.bridge.thread_id, first_thread)
        native = self.bridge.rpc.call('config/read', {'includeLayers': False})['config']
        self.assertEqual(native['model_context_window'], 128000)
        self.assertEqual(native['model_auto_compact_token_limit'], 100000)
        self.bridge.send('重连后使用新参数')
        self.assertEqual(self.complete()['messages'][-1]['text'], self.provider.reply)
        self.assertEqual(self.provider.requests[-1]['body']['reasoning']['effort'], 'high')

    def test_provider_reasoning_wrapper_is_filtered_through_real_app_server(self):
        self.provider.reply = '</think>\n最终回复。'
        self.bridge.connect()
        self.bridge.send('返回结果')
        self.assertEqual(self.complete()['messages'][-1]['text'], '最终回复。')
        for event in self.bridge.events:
            self.assertNotIn('</think>', json.dumps(event, ensure_ascii=False))
        self.bridge.close()
        self.bridge = CodexBridge(self.project, self.config, self.project/'.private')
        self.assertEqual(self.bridge.snapshot()['messages'][-1]['text'], '最终回复。')

    def test_message_phase_survives_real_app_server_and_reload(self):
        self.provider.phase = 'final_answer'
        self.bridge.connect()
        self.bridge.send('返回最终结果')
        answer = self.complete()['messages'][-1]
        self.assertEqual(answer['phase'], 'final_answer')
        self.assertEqual(answer['turn_status'], 'completed')
        self.assertTrue(answer['turn_id'])
        self.bridge.close()
        self.bridge = CodexBridge(self.project, self.config, self.project/'.private')
        self.assertEqual(self.bridge.snapshot()['messages'][-1], answer)

    def test_real_server_stream_resume_and_new_conversation(self):
        state = self.bridge.connect()
        self.assertTrue(state['connected'])
        first_thread = state['thread_id']
        self.bridge.send('请解释当前流域', {'basin': {'comid': 17039807}})
        state = self.complete()
        self.assertEqual(state['messages'][-1]['text'], self.provider.reply)
        self.assertTrue(any(event['type'] == 'delta' for event in self.bridge.events))
        self.assertEqual(self.provider.requests[0]['path'], '/v1/responses')
        self.assertEqual(self.provider.requests[0]['auth'], 'Bearer local-test-secret-do-not-log')
        self.assertIn('17039807', json.dumps(self.provider.requests[0]['body']))
        self.assertIn('use Simplified Chinese.', json.dumps(self.provider.requests[0]['body']))
        self.assertNotIn('local-test-secret-do-not-log', json.dumps(state))
        self.bridge.close()
        self.bridge = CodexBridge(self.project, self.config, self.project/'.private')
        self.bridge.connect()
        self.assertEqual(self.bridge.thread_id, first_thread)
        self.bridge.send('继续上一轮', {'ui_language': 'en'})
        state = self.complete()
        self.assertEqual(len([x for x in state['messages'] if x['role'] == 'assistant']), 2)
        self.assertIn('请解释当前流域', json.dumps(self.provider.requests[-1]['body'], ensure_ascii=False))
        self.assertIn('use English.', json.dumps(self.provider.requests[-1]['body']))
        self.bridge.connect(new=True)
        self.assertNotEqual(self.bridge.thread_id, first_thread)
        self.assertEqual(self.bridge.messages, [])

    def test_empty_new_thread_survives_reconnect_and_restart(self):
        self.bridge.connect()
        self.bridge.connect(new=True)
        state = self.bridge.connect()
        self.assertTrue(state['connected'])
        self.assertEqual(state['messages'], [])
        self.bridge.close()
        self.bridge = CodexBridge(self.project, self.config, self.project/'.private')
        state = self.bridge.connect()
        self.assertTrue(state['connected'])
        self.assertEqual(state['messages'], [])
        self.assertFalse(self.provider.requests)
        self.bridge.send('新建后继续对话')
        self.assertEqual(self.complete()['messages'][-1]['text'], self.provider.reply)

    def test_missing_rollout_preserves_existing_messages(self):
        self.bridge.connect()
        self.bridge.send('保留这条历史消息')
        original = self.complete()['messages']
        self.bridge.thread_id = '00000000-0000-0000-0000-000000000000'
        with self.assertRaisesRegex(BridgeError, 'Your messages have been retained'):
            self.bridge.connect()
        self.assertEqual(self.bridge.messages, original)
        self.bridge.connect(new=True)
        self.assertEqual(self.bridge.messages, [])
        archived = [json.loads(path.read_text()) for path in (self.bridge.runtime/'history').glob('*.json')]
        self.assertTrue(any(item['messages'] == original for item in archived))

    def test_system_prompt_is_sent_and_updated_for_new_conversation(self):
        prompt = self.project/'assistant.system.md'
        prompt.write_text('VIC_TEST_PROMPT_ONE\n项目只读，按实际工具结果回答。', encoding='utf-8')
        self.bridge.prompt_path = prompt
        self.bridge.connect()
        first_thread = self.bridge.thread_id
        self.bridge.send('验证系统提示词')
        self.complete()
        self.assertTrue('VIC_TEST_PROMPT_ONE' in json.dumps(self.provider.requests[-1]['body']), 'Initial system prompt missing')
        prompt.write_text('VIC_TEST_PROMPT_TWO\n先给结论，保持代码不变。', encoding='utf-8')
        self.bridge.connect()
        self.assertEqual(self.bridge.thread_id, first_thread)
        self.bridge.send('继续验证当前对话的提示词更新')
        self.complete()
        self.assertTrue('VIC_TEST_PROMPT_TWO' in json.dumps(self.provider.requests[-1]['body']), 'Resumed prompt did not update')
        self.bridge.connect(new=True)
        self.assertNotEqual(self.bridge.thread_id, first_thread)
        self.bridge.send('验证提示词更新')
        self.complete()
        self.assertTrue('VIC_TEST_PROMPT_TWO' in json.dumps(self.provider.requests[-1]['body']), 'Updated system prompt missing')

    def test_api_failure_and_interrupt_finish_the_turn(self):
        self.bridge.connect()
        self.provider.fail = True
        self.bridge.send('触发认证错误')
        state = self.complete()
        self.assertTrue(state['error'])
        self.provider.fail, self.provider.delay = False, 2
        self.bridge.connect()
        self.bridge.send('停止这次回复')
        deadline = time.monotonic() + 10
        while not any(event['type'] == 'delta' for event in self.bridge.events) and time.monotonic() < deadline:
            self.bridge.wait_events(self.bridge.cursor, timeout=.1)
        self.assertEqual(self.bridge.status, 'running', self.bridge.snapshot())
        self.bridge.interrupt()
        state = self.complete()
        self.assertEqual(state['status'], 'ready')

    def test_sandbox_blocks_code_writes_and_secret_reads(self):
        self.bridge.connect()
        def command(args):
            return self.bridge.rpc.call('command/exec', dict(command=args, cwd=str(self.project),
                permissionProfile='vic_readonly', timeoutMs=10000), timeout=15)
        read = command(['/bin/cat', str(self.project/'fixture.txt')])
        self.assertEqual(read['exitCode'], 0, read)
        self.assertIn('source-stays-readonly', read['stdout'])
        write = command(['/bin/sh', '-c', 'printf changed > fixture.txt'])
        self.assertNotEqual(write['exitCode'], 0, write)
        self.assertEqual((self.project/'fixture.txt').read_text(), 'source-stays-readonly')
        secret = command(['/bin/cat', str(self.config)])
        self.assertNotEqual(secret['exitCode'], 0, secret)
        env = command(['/usr/bin/env'])
        self.assertNotIn('local-test-secret-do-not-log', env['stdout'])

    def test_model_tool_can_read_and_compute_without_writing(self):
        self.provider.command = '/bin/cat fixture.txt; /usr/bin/expr 21 \\* 2; printf changed > fixture.txt'
        self.bridge.connect()
        self.bridge.send('读取 fixture.txt 并计算 21 乘以 2，不修改文件。')
        state = self.complete()
        self.assertFalse(state['error'], state)
        self.assertGreater(len(self.provider.requests), 1)
        inputs = self.provider.requests[-1]['body']['input']
        output = '\n'.join(str(item.get('output', '')) for item in inputs if item.get('type') == 'function_call_output')
        self.assertIn('source-stays-readonly', output)
        self.assertIn('42', output)
        self.assertEqual((self.project/'fixture.txt').read_text(), 'source-stays-readonly')

    def test_fixed_workflow_tool_uses_submission_context(self):
        calls = []
        class Workflow:
            def call(self, name, arguments, context):
                calls.append((name, arguments, context))
                return {'id': 'a'*32, 'status': 'planned', 'contract': {'comid': 17048521}}
        self.bridge.workflow = Workflow()
        self.provider.tool = ('basin_simulation_plan', {})
        context = {'basin': {'comid': 17048521}, 'draft': {'period': {'start': '2000-01-01', 'end': '2001-12-31'}}}
        self.bridge.connect()
        self.bridge.send('为当前流域准备测试计划', context)
        context['basin']['comid'] = 999
        self.complete()
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][2]['basin']['comid'], 17048521)
        names = [t.get('name') for t in self.provider.requests[0]['body']['tools']]
        self.assertIn('basin_simulation_plan', names)
        output = json.dumps(self.provider.requests[-1]['body']['input'])
        self.assertIn('planned', output)

    def test_http_stream_context_and_local_only_boundary(self):
        from server import App, Handler
        from conversations import Conversations
        app = App.__new__(App)
        self.bridge.close()
        key = 'a' * 32
        report = dict(comid=17039807, polygon_area_km2=1444910.35, merged_unit_catchments=31074,
                      geographic_bounds=[20, -5, 40, 20], scope='upstream', validation='not_run')
        app.jobs = {key: {'id': key, 'comid': 17039807, 'status': 'completed', 'result': {'report': report}}}
        app.workflow = object()
        app.chat = Conversations(app, self.project, self.config, self.project/'.private-records')
        self.bridge = app.chat.get(key)
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        server.app = app
        threading.Thread(target=server.serve_forever, daemon=True).start()
        def request(method, path, value=None, extra=None):
            conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=10)
            headers = {'Content-Type': 'application/json', **(extra or {})}
            conn.request(method, path, body=json.dumps(value) if value is not None else None, headers=headers)
            response = conn.getresponse()
            status, body = response.status, response.read().decode()
            conn.close()
            self.assertNotIn('local-test-secret-do-not-log', body)
            return status, body
        stream = None
        try:
            self.assertEqual(request('GET', '/codex.local.toml')[0], 404)
            self.assertEqual(request('GET', '/../codex.local.toml')[0], 404)
            self.assertEqual(request('POST', '/api/chat/connect', {}, {'Origin': 'https://external.invalid'})[0], 403)
            self.assertEqual(request('POST', '/api/chat/connect', {'api_key': 'browser-override'})[0], 400)
            self.assertEqual(request('POST', '/api/chat/command', {'command': 'anything'})[0], 404)
            self.assertEqual(request('POST', '/api/chat/new', {'job_id': key})[0], 404)
            self.assertEqual(request('POST', '/api/chat/connect', {'job_id': key})[0], 200)
            stream = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=10)
            stream.request('GET', '/api/chat/events?job_id=' + key)
            response = stream.getresponse()
            def event():
                while True:
                    line = response.readline().decode()
                    if line.startswith('data: '):
                        self.assertNotIn('local-test-secret-do-not-log', line)
                        return json.loads(line[6:])
            self.assertEqual(event()['type'], 'snapshot')
            self.assertEqual(request('POST', '/api/chat/message', {'text': '当前流域', 'job_id': key, 'configuration_revision': 0})[0], 202)
            state = self.complete()
            self.assertEqual(state['messages'][-1]['text'], self.provider.reply)
            kinds = []
            while True:
                value = event()
                kinds.append(value['type'])
                if value['type'] == 'state' and value['status'] == 'ready':
                    break
            self.assertIn('delta', kinds)
            self.assertIn('17039807', json.dumps(self.provider.requests[-1]['body']))
            self.assertEqual(request('POST', '/api/chat/message', {'text': 'x', 'context': {'command': 'x'}})[0], 400)
            self.assertEqual(request('GET', '/api/chat/status?job_id=' + key)[0], 200)
        finally:
            self.bridge.close()
            if stream:
                stream.close()
            server.shutdown()
            server.server_close()

    def test_long_context_is_read_by_tool_and_history_stays_out_of_rules(self):
        from backend.context_tools import CONTEXT_TOOL, read_context
        class Workflow:
            tools=[CONTEXT_TOOL]
            def call(self,name,arguments,context):
                if name!='workbench_context':
                    raise ValueError('unexpected tool')
                return read_context(arguments,context)
        self.bridge.workflow=Workflow()
        self.bridge.connect()
        self.bridge.tool_history_seed='HISTORICAL_ONLY_'*2000
        self.assertNotIn('HISTORICAL_ONLY_',self.bridge.instructions())
        self.provider.sequence=[('workbench_context',{'section':'run','offset':6000,'max_chars':12000})]
        context={'basin':{'comid':123},'filler':'x'*9000,'current_evidence':'CURRENT_MEDIAN_MARKER',
                 'ui_language':'en'}
        self.bridge.send('读取当前参数依据',context)
        self.complete()
        self.assertEqual(len(self.provider.requests),2)
        first = json.dumps(self.provider.requests[0]['body'])
        self.assertNotIn('CURRENT_MEDIAN_MARKER', first)
        self.assertIn('language of their current question', first)
        self.assertIn('use English.', first)
        self.assertIn('CURRENT_MEDIAN_MARKER',json.dumps(self.provider.requests[-1]['body']))


if __name__ == '__main__':
    unittest.main(verbosity=2)
