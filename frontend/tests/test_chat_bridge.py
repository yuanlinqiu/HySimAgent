"""Browser conversation switching through real CLI subprocesses and local tool RPC."""
from copy import deepcopy
import http.client
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from backend.chat_bridge import HarnessSession
from backend.codex_bridge import BridgeError, discover_codex
from backend.harness_config import read
from .test_codex_bridge import mock_provider


SECRET = 'fixture-multi-chat-secret-never-persist'
JOB_ID = 'c' * 32
SOURCE = Path(__file__).resolve().parents[1]


FAKE = r'''
import json, os, pathlib, subprocess, sys, time
harness = HARNESS
scenario = json.loads(pathlib.Path(SCENARIO).read_text())
prompt = sys.stdin.read()
pathlib.Path('received-prompt.txt').write_text(prompt)
def event(value):
    print(json.dumps(value, ensure_ascii=False), flush=True)
if scenario.get('token_diagnostic'):
    print(os.environ.get('VIC_CHAT_TOOL_TOKEN', ''), file=sys.stderr, flush=True)
if scenario.get('provider_diagnostic'):
    print(os.environ.get('VIC_HARNESS_API_KEY', ''), file=sys.stderr, flush=True)
if scenario.get('tool'):
    if harness == 'claude':
        conf = json.loads(pathlib.Path(sys.argv[sys.argv.index('--mcp-config') + 1]).read_text())['mcpServers']['vic']
        command = [conf['command'], *conf['args']]
    elif harness == 'opencode':
        command = json.loads(os.environ['OPENCODE_CONFIG_CONTENT'])['mcp']['vic']['command']
    else:
        lines = pathlib.Path(sys.argv[sys.argv.index('--patch') + 1]).read_text().splitlines()
        command = ['/usr/bin/env', *json.loads(next(line.split('args:', 1)[1].strip() for line in lines if 'args:' in line))]
    proxy = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    def rpc(i, method, params):
        proxy.stdin.write(json.dumps(dict(jsonrpc='2.0', id=i, method=method, params=params)) + '\n')
        proxy.stdin.flush()
        return json.loads(proxy.stdout.readline())
    rpc(1, 'initialize', {'protocolVersion': '2025-03-26'})
    result = rpc(2, 'tools/call', {'name': scenario['tool'], 'arguments': scenario.get('arguments', {})})
    pathlib.Path('fixture-tool.json').write_text(json.dumps(result))
    proxy.stdin.close()
    proxy.wait(timeout=3)
    if result.get('error') or result.get('result', {}).get('isError'):
        sys.exit(3)
if scenario.get('sleep'):
    pathlib.Path('sleeping').touch()
    time.sleep(scenario['sleep'])
if scenario.get('no_terminal'):
    sys.exit(0)
reply = scenario.get('reply', '已完成当前回复。')
if harness == 'claude':
    event({'type':'system', 'subtype':'init', 'session_id':'native-clause-session'})
    event({'type':'assistant', 'message':{'id':'native-answer','content':[{'type':'thinking','thinking':'hidden-reasoning'}, {'type':'text','text':reply}]}})
    event({'type':'result','subtype':'success','is_error':False,'result':reply})
elif harness == 'opencode':
    event({'type':'reasoning','part':{'text':'hidden-reasoning'}})
    event({'type':'text','part':{'id':'native-answer','text':reply}})
    event({'type':'step_finish','part':{'reason':'stop'}})
else:
    event({'type':'session','sessionId':'native-dsh-session'})
    event({'type':'thinking','text':'hidden-reasoning'})
    if scenario.get('split_reasoning'):
        event({'type':'text','text':'<thi'})
        time.sleep(.1)
        event({'type':'text','text':'nk>hidden-reasoning</think>' + reply})
    else:
        event({'type':'text','text':reply})
    event({'type':'final','reason':{'kind':'completed'},'text':reply})
'''


class FakeWorkflow:
    def __init__(self):
        self.calls = []

    def call(self, name, arguments, context, *, logical_task_id=None):
        self.logical_task_id = logical_task_id
        self.calls.append((name, deepcopy(arguments), deepcopy(context)))
        return {'id': 'run-fixture', 'status': 'planned', 'job_id': context['job_id']}


class ChatBridgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.project = self.root / 'project'
        self.project.mkdir(parents=True)
        (self.project / 'MODELING.md').write_text('Fixture project rules.\n')
        self.runtime = self.root / 'runtime'
        self.output = self.root / 'output'
        self.config = self.root / 'launcher.local.json'
        self.secret_config = self.root / 'shared.local.toml'
        self.scenarios = {}
        self.value = dict(schema_version=1, output_root=str(self.output), python=sys.executable,
                          default_profile='claude', harness_timeout_seconds=10, max_log_mb=1,
                          profiles={})
        for harness in ('claude', 'opencode', 'deepseek'):
            scenario = self.root / (harness + '.json')
            scenario.write_text(json.dumps({'reply': harness + '回复'}))
            self.scenarios[harness] = scenario
            executable = self.root / harness
            executable.write_text('#!' + sys.executable + '\n' + FAKE.replace('harness = HARNESS', 'harness = ' + repr(harness)).replace('SCENARIO', repr(str(scenario))))
            executable.chmod(0o700)
            self.value['profiles'][harness] = dict(harness=harness, model='fixture-model',
                base_url='https://fixture.invalid', api_key_env='VIC_CHAT_FIXTURE_KEY',
                protocol='anthropic' if harness == 'claude' else 'chat_completions', executable=str(executable))
        self.save_config()
        self.environment = patch.dict(os.environ, {'VIC_CHAT_FIXTURE_KEY': SECRET})
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.workflow = FakeWorkflow()
        self.session = HarnessSession(self.project, self.secret_config, self.runtime, self.config,
                                      workflow=self.workflow, job_id=JOB_ID)

    def tearDown(self):
        self.session.close()
        self.temp.cleanup()

    def save_config(self):
        self.config.write_text(json.dumps(self.value))

    def test_shared_model_choice_survives_list_growth_and_session_reload(self):
        for profile in self.value['profiles'].values():
            profile.pop('model')
            profile['config_file'] = 'shared.local.toml'
        self.secret_config.write_text('model = ["model-a", "model-b"]\n')
        self.save_config()
        state = self.session.connect(profile='claude-model-b')
        self.assertEqual(state['model'], 'model-b')
        self.assertEqual(self.send()['messages'][-1]['text'], 'claude回复')
        messages = self.session.messages.copy()
        self.secret_config.write_text('model = ["model-a", "model-c", "model-b"]\n')
        self.session.close()
        self.session = HarnessSession(self.project, self.secret_config, self.runtime, self.config,
                                      workflow=self.workflow, job_id=JOB_ID)
        restored = self.session.connect()
        self.assertEqual(restored['model'], 'model-b')
        self.assertEqual(restored['selected_profile'], 'claude-model-b')
        self.assertEqual(restored['messages'], messages)

    def scenario(self, harness, **options):
        self.scenarios[harness].write_text(json.dumps(options))

    def complete(self, timeout=8):
        deadline = time.monotonic() + timeout
        while self.session.status == 'running' and time.monotonic() < deadline:
            self.session.wait_events(self.session.cursor, timeout=.05)
        value = self.session.snapshot()
        self.assertEqual(value['status'], 'ready', value)
        return value

    def send(self, text='测试当前流域', **context):
        result = self.session.send(text, {'job_id': JOB_ID, 'configuration_revision': 2, **context})
        self.assertTrue(result['accepted'])
        return self.complete()

    def events(self):
        deadline = time.monotonic() + 1
        while time.monotonic() < deadline:
            self.session.wait_events(self.session.cursor, timeout=.02)
            if any(e.get('type') == 'state' and e.get('status') == 'ready' for e in self.session.events):
                break
        return list(self.session.events)

    def test_each_native_cli_has_final_reply_and_no_reasoning_or_secret(self):
        for harness in ('claude', 'opencode', 'deepseek'):
            with self.subTest(harness=harness):
                self.value['default_profile'] = harness
                self.save_config()
                state = self.send('COMID 123', ui_language='en')
                self.assertEqual(state['harness'], harness)
                self.assertEqual(state['messages'][-1]['text'], harness + '回复')
                turn_id = state['messages'][-1]['turn_id']
                prompt = (self.runtime / 'chat-runtime' / JOB_ID / turn_id / 'received-prompt.txt').read_text()
                self.assertIn("user's explicitly requested response language", prompt)
                self.assertIn('language of their current question', prompt)
                self.assertIn('use English.', prompt)
                self.assertEqual(state['messages'][-2]['text'], 'COMID 123')
                self.assertEqual(state['messages'][-1]['status'], 'completed')
                self.assertEqual(state['messages'][-1]['phase'], 'final_answer')
                self.assertNotIn('hidden-reasoning', json.dumps(self.events()))
                self.assertNotIn(SECRET, json.dumps(state))
        self.assertEqual(len(self.session.messages), 6)
        for root in (self.output, self.runtime):
            for path in root.rglob('*'):
                if path.is_file():
                    self.assertNotIn(SECRET, path.read_text())

    def test_terminal_turn_forwards_only_the_neutral_request(self):
        rules = self.root / 'terminal.system.md'
        rules.write_text('请按本轮用户请求验收已有运行。', encoding='utf8')
        self.session.close()
        self.session = HarnessSession(self.project, self.secret_config, self.runtime, self.config,
                                      workflow=self.workflow, job_id=JOB_ID, prompt_path=rules)
        for harness in ('claude', 'opencode', 'deepseek'):
            with self.subTest(harness=harness):
                self.session.connect(profile=harness)
                self.send('先前任务请求')
                request = '运行 fixture 已结束。请验收这次运行并说明结果。'
                state = self.send(request, _native_terminal_delivery=True)
                turn_id = state['messages'][-1]['turn_id']
                prompt = (self.runtime / 'chat-runtime' / JOB_ID / turn_id / 'received-prompt.txt').read_text()
                self.assertIn(rules.read_text(encoding='utf8'), prompt)
                self.assertTrue(prompt.rstrip().endswith(request))
                for hint in ('先前任务请求', 'run_result', '2048', 'evidence.analysis_report', 'basin-modeling'):
                    self.assertNotIn(hint, prompt)

    def test_default_switch_keeps_history_and_monotonic_sse_sequence(self):
        first = self.send('第一轮的问题')
        first_messages = deepcopy(first['messages'])
        first_cursor = self.session.cursor
        self.value['default_profile'] = 'opencode'
        self.save_config()
        self.assertTrue(self.session.snapshot()['configuration_changed'])
        second = self.send('第二轮的问题')
        self.assertEqual(second['messages'][:len(first_messages)], first_messages)
        self.assertEqual(second['harness'], 'opencode')
        prompts = list(self.runtime.glob('chat-runtime/*/*/received-prompt.txt'))
        self.assertEqual(len(prompts), 2)
        for path in prompts:
            prompt = path.read_text()
            identity = json.loads(prompt.split('<workbench_identity>\n', 1)[1].split('\n</workbench_identity>', 1)[0])
            harness = 'opencode' if '第二轮的问题' in prompt else 'claude'
            self.assertIn('第一轮的问题', prompt)
            self.assertEqual(identity, dict(harness=harness, model='fixture-model', profile=harness))
        events = self.events()
        identifiers = [event['id'] for event in events]
        self.assertEqual(identifiers, sorted(set(identifiers)))
        self.assertGreater(self.session.cursor, first_cursor)
        self.assertFalse(self.session.closed)
        self.assertEqual(read(self.session.state_path)['harness'], 'opencode')
        self.session.close()
        self.session = HarnessSession(self.project, self.secret_config, self.runtime, self.config,
                                      workflow=self.workflow, job_id=JOB_ID)
        self.assertEqual(self.session.messages, second['messages'])

    def test_three_clis_reach_existing_bound_workflow_through_real_mcp(self):
        for harness in ('claude', 'opencode', 'deepseek'):
            with self.subTest(harness=harness):
                self.scenario(harness, tool='basin_simulation_plan', reply='计划已读取')
                self.value['default_profile'] = harness
                self.save_config()
                state = self.send(basin={'comid': 123})
                self.assertFalse(state['error'], state)
                self.assertEqual(state['messages'][-1]['text'], '计划已读取')
        self.assertEqual(len(self.workflow.calls), 3)
        for name, arguments, context in self.workflow.calls:
            self.assertEqual(name, 'basin_simulation_plan')
            self.assertEqual(arguments, {})
            self.assertEqual(context['job_id'], JOB_ID)
            self.assertEqual(context['basin'], {'comid': 123})

    def test_explicit_profiles_switch_models_and_harnesses_without_losing_history(self):
        self.value['profiles']['claude_second'] = dict(self.value['profiles']['claude'], model='fixture-second-model')
        self.save_config()
        first = self.send('保留第一轮')
        first_cursor = self.session.cursor
        changed = self.session.connect(profile='claude_second')
        self.assertEqual(changed['harness'], 'claude')
        self.assertEqual(changed['model'], 'fixture-second-model')
        self.assertEqual(changed['selected_profile'], 'claude_second')
        self.assertEqual(changed['profile_override'], 'claude_second')
        second = self.send('使用第二个模型')
        self.assertEqual(second['messages'][:len(first['messages'])], first['messages'])
        prompts = [path.read_text() for path in self.runtime.glob('chat-runtime/*/*/received-prompt.txt')]
        current = next(prompt for prompt in prompts if '使用第二个模型' in prompt)
        identity = json.loads(current.split('<workbench_identity>\n', 1)[1].split('\n</workbench_identity>', 1)[0])
        self.assertEqual(identity, dict(harness='claude', model='fixture-second-model', profile='claude_second'))
        self.session.connect(profile='deepseek')
        third = self.send('切换到另一 harness')
        self.assertEqual(third['harness'], 'deepseek')
        self.assertEqual(third['messages'][:len(second['messages'])], second['messages'])
        self.assertGreater(self.session.cursor, first_cursor)
        self.assertFalse(self.session.closed)
        self.assertNotIn(SECRET, json.dumps(third))

    def test_profile_override_is_saved_per_record_and_null_resumes_default(self):
        other = HarnessSession(self.project, self.secret_config, self.runtime, self.config,
                               workflow=self.workflow, job_id='d' * 32)
        self.addCleanup(other.close)
        self.assertIsNone(other.snapshot()['profile_override'])
        other.connect(profile='opencode')
        self.session.connect(profile='deepseek')
        before = self.send('本记录的消息')
        self.assertEqual(read(self.session.selection_path), {'profile': 'deepseek'})
        self.assertEqual(self.session.selection_path.stat().st_mode & 0o777, 0o600)
        self.session.close()
        self.session = HarnessSession(self.project, self.secret_config, self.runtime, self.config,
                                      workflow=self.workflow, job_id=JOB_ID)
        self.assertEqual(self.session.snapshot()['selected_profile'], 'deepseek')
        self.assertEqual(self.session.connect()['messages'], before['messages'])
        self.assertEqual(other.connect()['selected_profile'], 'opencode')
        self.value['default_profile'] = 'claude'
        self.save_config()
        self.assertEqual(self.session.connect()['selected_profile'], 'deepseek')
        reset = self.session.connect(profile=None)
        self.assertIsNone(reset['profile_override'])
        self.assertEqual(reset['selected_profile'], 'claude')
        self.assertEqual(read(self.session.selection_path), {'profile': None})
        self.value['default_profile'] = 'opencode'
        self.save_config()
        self.assertEqual(self.send()['harness'], 'opencode')

    def test_invalid_selection_keeps_previous_engine_and_saved_override(self):
        self.session.connect(profile='claude')
        old_engine = self.session.engine
        self.value['profiles']['broken'] = dict(self.value['profiles']['opencode'], executable='/missing/harness')
        self.value['profiles']['invalid'] = dict(self.value['profiles']['claude'], protocol='responses')
        self.save_config()
        for profile in ('missing', 'broken', 'invalid', '', False, [], {}):
            with self.subTest(profile=profile), self.assertRaises(BridgeError):
                self.session.connect(profile=profile)
            self.assertIs(self.session.engine, old_engine)
            self.assertFalse(old_engine.closed)
            self.assertEqual(self.session.snapshot()['selected_profile'], 'claude')
            self.assertEqual(read(self.session.selection_path), {'profile': 'claude'})
        del self.value['profiles']['claude']
        self.value['default_profile'] = 'opencode'
        self.save_config()
        self.assertFalse(self.session.snapshot()['configured'])
        with self.assertRaises(BridgeError):
            self.session.send('已移除的选择不能回退到默认配置')
        self.assertEqual(self.session.profile_override, 'claude')
        self.assertEqual(self.session.messages, [])

    def test_failed_connection_keeps_previous_selection(self):
        self.session.connect(profile='claude')
        old_engine = self.session.engine
        with patch('backend.chat_bridge.CLIChat.connect', side_effect=BridgeError('fixture connection failure')):
            with self.assertRaises(BridgeError):
                self.session.connect(profile='deepseek')
        self.assertIs(self.session.engine, old_engine)
        self.assertFalse(old_engine.closed)
        self.assertEqual(self.session.status, 'ready')
        self.assertEqual(read(self.session.selection_path), {'profile': 'claude'})

    def test_connecting_session_rejects_another_selection(self):
        from backend.chat_bridge import CLIChat
        started, proceed = threading.Event(), threading.Event()
        original = CLIChat.connect
        def delayed(engine, *args, **kwargs):
            started.set()
            if not proceed.wait(timeout=5):
                raise RuntimeError('fixture connection timed out')
            return original(engine, *args, **kwargs)
        with patch.object(CLIChat, 'connect', delayed):
            worker = threading.Thread(target=lambda: self.session.connect(profile='claude'))
            worker.start()
            try:
                self.assertTrue(started.wait(timeout=3))
                self.assertEqual(self.session.status, 'connecting')
                with self.assertRaisesRegex(BridgeError, 'Wait for the current response'):
                    self.session.connect(profile='opencode')
            finally:
                proceed.set()
                worker.join(timeout=5)
        self.assertEqual(self.session.profile_override, 'claude')

    def test_invalid_default_does_not_fall_back_to_previous_ready_engine(self):
        self.send()
        old_count = len(self.session.messages)
        self.value['default_profile'] = 'missing'
        self.save_config()
        self.assertFalse(self.session.snapshot()['configured'])
        with self.assertRaises(BridgeError):
            self.session.send('不应发送')
        self.assertEqual(len(self.session.messages), old_count)
        self.assertEqual(self.session.engine.harness, 'claude')

    def test_active_turn_cannot_switch_and_interrupt_stops_only_harness(self):
        self.scenario('claude', sleep=20, reply='不会出现')
        self.session.connect()
        self.session.send('等待', {'job_id': JOB_ID})
        deadline = time.monotonic() + 5
        while not list(self.runtime.glob('chat-runtime/*/*/sleeping')) and time.monotonic() < deadline:
            time.sleep(.02)
        self.assertTrue(list(self.runtime.glob('chat-runtime/*/*/sleeping')))
        self.value['default_profile'] = 'opencode'
        self.save_config()
        with self.assertRaisesRegex(BridgeError, 'Wait for the current response'):
            self.session.connect()
        with self.assertRaisesRegex(BridgeError, 'Wait for the current response'):
            self.session.connect(profile='deepseek')
        self.assertIsNone(self.session.profile_override)
        self.assertFalse(self.session.selection_path.exists())
        self.assertEqual(self.session.engine.harness, 'claude')
        self.assertTrue(self.session.interrupt()['interrupted'])
        self.complete()
        results = [read(path) for path in self.output.glob('chat/*/*/result.json')]
        self.assertEqual(results[-1]['status'], 'interrupted')
        self.assertFalse(self.workflow.calls)
        self.assertEqual(self.send()['harness'], 'opencode')

    def test_zero_exit_without_terminal_reply_is_failed(self):
        self.scenario('claude', no_terminal=True)
        state = self.send()
        self.assertTrue(state['error'])
        self.assertEqual(len(state['messages']), 1)
        results = [read(path) for path in self.output.glob('chat/*/*/result.json')]
        self.assertEqual(results[-1]['status'], 'failed')
        self.assertEqual(results[-1]['exit_code'], 0)

    def test_native_tool_text_alone_is_recorded_as_failed_without_invoking_workflow(self):
        for harness in ('claude', 'opencode', 'deepseek'):
            with self.subTest(harness=harness):
                self.value['default_profile'] = harness
                self.save_config()
                self.scenario(harness, reply='<tool_call>{"name":"basin_simulation_plan"}</tool_call>')
                state = self.send()
                self.assertIn('returned tool-call text without executing the tool', state['error'])
                self.assertEqual(state['messages'][-1]['output_error'], 'invalid_tool_text')
                self.assertEqual(state['messages'][-1]['turn_status'], 'failed')
        self.assertFalse(self.workflow.calls)

    def test_new_private_file_for_another_profile_is_protected_on_next_turn(self):
        self.session.connect()
        previous = self.session.engine
        path = self.project/'docs/distribution.md'
        path.parent.mkdir()
        path.write_text('# Empty TOML fixture\n')
        self.value['profiles']['opencode']['config_file'] = str(path)
        self.save_config()
        self.assertFalse(self.send()['error'])
        self.assertIsNot(self.session.engine, previous)
        self.assertIn(path, self.session.engine.private_paths)

    def test_configuration_failure_in_worker_finishes_turn_without_stuck_running(self):
        self.session.connect()
        original = self.session.settings.load
        def changed_configuration():
            if threading.current_thread().name == 'chat-claude':
                raise ValueError('fixture configuration changed at launch')
            return original()
        with patch.object(self.session.settings, 'load', side_effect=changed_configuration):
            state = self.send()
        self.assertIn('configuration changed', state['error'])
        self.assertIsNone(self.session.engine.active_turn)
        self.assertIsNone(self.session.engine.process)
        self.assertEqual(len(state['messages']), 1)

    def test_split_thinking_wrapper_never_enters_browser_events(self):
        self.value['default_profile'] = 'deepseek'
        self.save_config()
        self.scenario('deepseek', split_reasoning=True, reply='最终文字')
        state = self.send()
        self.assertEqual(state['messages'][-1]['text'], '最终文字')
        for event in self.events():
            text = event.get('message', {}).get('text', '')
            self.assertNotEqual(text, '<thi')
            self.assertNotIn('hidden-reasoning', text)

    def test_stderr_redacts_provider_and_broker_credentials(self):
        from backend.chat_tools import ChatTools
        tokens = []
        def broker(*args, **kwargs):
            value = ChatTools(*args, **kwargs)
            tokens.append(value.token)
            return value
        self.scenario('claude', token_diagnostic=True, provider_diagnostic=True, reply='完成')
        with patch('backend.chat_tools.ChatTools', side_effect=broker):
            self.send()
        self.assertTrue(tokens)
        for path in self.output.rglob('*'):
            if path.is_file():
                self.assertNotIn(SECRET, path.read_text(), str(path))
                for token in tokens:
                    self.assertNotIn(token, path.read_text(), str(path))

    def test_native_codex_to_cli_and_back_keeps_visible_conversation(self):
        try:
            executable = discover_codex(os.environ.get("VIC_TEST_CODEX", ""))
        except BridgeError:
            self.skipTest('Native Codex CLI is not installed')
        provider = mock_provider()
        self.addCleanup(provider.server_close)
        self.addCleanup(provider.shutdown)
        self.value['profiles']['codex'] = dict(harness='codex', model='gpt-5.3-codex',
            base_url=f'http://127.0.0.1:{provider.server_port}/v1', api_key_env='VIC_CHAT_FIXTURE_KEY',
            protocol='responses', executable=executable)
        self.value['default_profile'] = 'codex'
        self.save_config()
        first = self.send('Codex第一轮')
        self.assertEqual(first['harness'], 'codex')
        self.value['default_profile'] = 'claude'
        self.save_config()
        middle = self.send('Claude第二轮')
        self.assertEqual(middle['messages'][:len(first['messages'])], first['messages'])
        self.value['default_profile'] = 'codex'
        self.save_config()
        last = self.send('Codex第三轮')
        self.assertEqual(last['harness'], 'codex')
        self.assertEqual(last['messages'][:len(middle['messages'])], middle['messages'])
        self.assertEqual(len(last['messages']), 6)
        self.assertEqual(len(provider.requests), 2)
        body = json.dumps(provider.requests[-1]['body'], ensure_ascii=False)
        self.assertIn('Claude第二轮', body)
        self.assertIn('Codex第一轮', body)

    def test_bound_native_chat_turn_archives_only_current_messages(self):
        from backend.codex_bridge import write_private
        from backend.task_archive import TaskArchive
        from conversations import Conversations

        archive = TaskArchive(self.root/'tasks')
        self.workflow.archive_root = archive.root
        self.workflow.task_directory = archive.directory
        self.workflow.record_path = lambda run_id: self.root / (run_id + '.json')

        def register(request):
            task = archive.reserve(request)
            write_private(self.workflow.record_path('run-fixture'), dict(logical_task_id=task.name))
            return task.name

        self.workflow.register_task = register
        app = SimpleNamespace(workflow=self.workflow, jobs={JOB_ID: {
            'id': JOB_ID, 'status': 'completed', 'comid': 123, 'result': {'report': {}}}},
            chat_context=lambda value: {'basin': {'comid': 123}, 'draft': value.get('draft')})
        sessions = Conversations(app, self.project, self.secret_config, self.root/'record-runtime',
                                 harness_config=self.config)
        self.addCleanup(sessions.close)
        sessions.connect(JOB_ID)
        bridge = sessions.get(JOB_ID)
        write_private(sessions.directory(JOB_ID)/'configuration.json', dict(
            revision=1, configuration=dict(purpose='engineering')))

        def send(text):
            sessions.send(JOB_ID, text, 1)
            deadline = time.monotonic() + 5
            while bridge.status == 'running' and time.monotonic() < deadline:
                bridge.wait_events(bridge.cursor, .05)
            state = bridge.snapshot()
            self.assertEqual(state['status'], 'ready', state)
            self.assertFalse(state['error'], state)

        send('unrelated conversation')
        self.assertFalse(archive.root.exists())
        self.scenario('claude', tool='basin_simulation_plan', reply='Task plan saved')
        send('triggering request')
        directory = archive.directory(self.workflow.logical_task_id)/'agent/web'
        [path] = list((directory/'turns').glob('*.json'))
        state = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(state['request']['text'], 'triggering request')
        self.assertEqual(state['replies'][0]['text'], 'Task plan saved')
        self.assertNotIn('unrelated conversation', path.read_text(encoding='utf-8'))
        self.assertTrue((directory/'requests'/path.name).is_file())
        workflow = bridge.workflow
        results = workflow.call('session_telemetry', {}, {'job_id': JOB_ID})['turns']
        self.assertEqual(len(results), 2)
        bound, unbound = results
        self.assertEqual(unbound['bindings'], [])
        self.assertEqual(bound['bindings'][0]['runs'][0]['run_id'], 'run-fixture')
        self.assertEqual(bound['observed_tool_calls'], 1)
        [bound] = workflow.call('session_telemetry', {'turn_id': bound['request_id']}, {'job_id': JOB_ID})['turns']
        self.assertEqual(bound['calls'][0]['tool'], 'basin_simulation_plan')
        [task_meter] = (archive.directory(self.workflow.logical_task_id)/'diagnostics/telemetry').glob('*.json')
        self.assertEqual(json.loads(task_meter.read_text()), bound)
        self.assertNotIn('triggering request', task_meter.read_text())
        self.assertNotIn('unrelated conversation', json.dumps(results))

    def test_http_conversations_follow_default_profile_with_persistent_sse_and_record_tools(self):
        from conversations import Conversations
        from server import Handler
        self.workflow.record_path = lambda run_id: self.root / (run_id + '.json')
        app = SimpleNamespace(workflow=self.workflow, jobs={JOB_ID: {
            'id': JOB_ID, 'status': 'completed', 'comid': 123, 'result': {'report': {}}}},
            chat_context=lambda value: {'basin': {'comid': 123}, 'draft': value.get('draft')})
        sessions = Conversations(app, self.project, self.secret_config, self.root / 'http-runtime',
                                 harness_config=self.config)
        app.chat = sessions
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        server.app = app
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        stream_connection = None
        def request(method, path, value=None):
            connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
            connection.request(method, path, json.dumps(value) if value is not None else None,
                               {'Content-Type': 'application/json'})
            response = connection.getresponse()
            status, body = response.status, json.loads(response.read())
            connection.close()
            return status, body
        def completed():
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                status, state = request('GET', '/api/chat/status?job_id=' + JOB_ID)
                self.assertEqual(status, 200)
                if state['status'] != 'running':
                    self.assertEqual(state['status'], 'ready', state)
                    self.assertFalse(state['error'], state)
                    return state
                time.sleep(.02)
            self.fail('HTTP conversation did not finish')
        try:
            stream_connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
            stream_connection.request('GET', '/api/chat/events?job_id=' + JOB_ID)
            stream = stream_connection.getresponse()
            self.assertEqual(stream.status, 200)
            self.assertEqual(stream.getheader('Content-Type'), 'text/event-stream; charset=utf-8')
            identifiers = []
            def next_event():
                while True:
                    line = stream.readline().decode()
                    if not line:
                        self.fail('SSE stream closed during profile switching')
                    if line.startswith('data: '):
                        event = json.loads(line[len('data: '):])
                        identifiers.append(event['id'])
                        return event
            self.assertEqual(next_event()['type'], 'snapshot')
            self.scenario('claude', tool='basin_simulation_plan', reply='Claude已读取计划')
            status, connection = request('POST', '/api/chat/connect', {'job_id': JOB_ID})
            self.assertEqual(status, 200)
            self.assertEqual(connection['harness'], 'claude')
            message = {'job_id': JOB_ID, 'configuration_revision': 0, 'text': '读取当前计划'}
            self.assertEqual(request('POST', '/api/chat/message', message)[0], 202)
            first = completed()
            self.assertEqual(sessions.runs(JOB_ID), ['run-fixture'])
            self.assertEqual(first['messages'][-1]['text'], 'Claude已读取计划')
            self.assertEqual(self.workflow.calls[0][2]['ui_language'], 'zh-CN')
            self.value['default_profile'] = 'opencode'
            self.save_config()
            message.update(text='继续解释', ui_language='en')
            for invalid_language in ('unrecognized', [], None):
                self.assertEqual(request('POST', '/api/chat/message',
                    dict(message, ui_language=invalid_language))[0], 400)
            self.assertEqual(request('POST', '/api/chat/message', message)[0], 202)
            second = completed()
            turn = second['messages'][-1]['turn_id']
            prompt = (sessions.runtime / 'chat-runtime' / JOB_ID / turn / 'received-prompt.txt').read_text()
            self.assertIn('use English.', prompt)
            self.assertEqual(second['harness'], 'opencode')
            old_status, old_state = request('GET', '/api/chat/status?job_id=' + JOB_ID)
            self.assertEqual(old_status, 200)
            self.assertEqual(old_state['messages'], second['messages'])
            self.assertEqual(second['messages'][:len(first['messages'])], first['messages'])
            self.assertEqual(second['messages'][-1]['text'], 'opencode回复')
            while True:
                event = next_event()
                if event.get('message', {}).get('text') == 'opencode回复':
                    break
            self.assertEqual(identifiers, sorted(set(identifiers)))
            self.assertEqual(self.workflow.calls[0][2]['job_id'], JOB_ID)
            self.assertEqual(request('POST', '/api/chat/message',
                dict(message, configuration_revision=1))[0], 400)
            status, explicit = request('POST', '/api/chat/connect', {'job_id': JOB_ID, 'profile': 'deepseek'})
            self.assertEqual(status, 200)
            self.assertEqual(explicit['selected_profile'], 'deepseek')
            self.assertEqual(explicit['profile_override'], 'deepseek')
            self.assertEqual(request('POST', '/api/chat/connect', {'job_id': JOB_ID})[1]['selected_profile'], 'deepseek')
            for value in ('missing', '', False, [], {}):
                self.assertEqual(request('POST', '/api/chat/connect', {'job_id': JOB_ID, 'profile': value})[0], 400)
            self.assertEqual(request('POST', '/api/chat/connect',
                {'job_id': JOB_ID, 'profile': 'claude', 'api_key': SECRET})[0], 400)
            self.assertEqual(request('POST', '/api/chat/interrupt', {'job_id': JOB_ID, 'profile': 'claude'})[0], 400)
            reset_status, reset = request('POST', '/api/chat/connect', {'job_id': JOB_ID, 'profile': None})
            self.assertEqual(reset_status, 200)
            self.assertIsNone(reset['profile_override'])
            self.assertEqual(reset['selected_profile'], 'opencode')
            self.assertNotIn(SECRET, json.dumps(reset))
        finally:
            sessions.close()
            if stream_connection:
                stream_connection.close()
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


if __name__ == '__main__':
    unittest.main()
