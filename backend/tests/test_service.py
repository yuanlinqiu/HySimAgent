"""Independent sessions exercise shared runtimes without a web checkout or server."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from backend.service import Assistant, SessionError


PROJECT = Path(__file__).resolve().parents[2]
SECRET = 'local-backend-fixture-secret'
FAKE_CLI = r'''
import json, os, pathlib, subprocess, sys
harness = HARNESS
prompt = sys.stdin.read()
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
available = rpc(2, 'tools/list', {})['result']['tools']
names = [t['name'] for t in available]
assert set(names) == {'session_telemetry', 'project_read_file'}, available
data = rpc(3, 'tools/call', {'name':'project_read_file', 'arguments':{'path':'MODELING.md'}})
assert not data['result'].get('isError'), data
proxy.stdin.close()
proxy.wait(timeout=5)
answer = harness + ': 已读取项目资料。'
print(os.environ.get('VIC_HARNESS_API_KEY', ''), file=sys.stderr)
if harness == 'claude':
    print(json.dumps({'type':'assistant','message':{'id':'reply','content':[{'type':'text','text':answer}]}}))
    print(json.dumps({'type':'result','subtype':'success','is_error':False,'result':answer}))
elif harness == 'opencode':
    print(json.dumps({'type':'text','part':{'id':'reply','text':answer}}))
    print(json.dumps({'type':'step_finish','part':{'reason':'stop'}}))
else:
    print(json.dumps({'type':'text','text':answer}))
    print(json.dumps({'type':'final','reason':{'kind':'completed'},'text':answer}))
'''


class IndependentSessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='vic-backend-')
        self.root = Path(self.temp.name)
        self.project = self.root / 'project'
        self.project.mkdir()
        (self.project / 'MODELING.md').write_text('Fixture project rules.\n')
        self.runtime = self.root / 'runtime'
        self.config = self.root / 'launcher.local.json'
        self.value = dict(schema_version=1, output_root=str(self.root / 'outputs'), python=sys.executable,
                          default_profile='claude', harness_timeout_seconds=10, profiles={})
        for harness in ('claude', 'opencode', 'deepseek'):
            executable = self.root / harness
            executable.write_text('#!' + sys.executable + '\n' + FAKE_CLI.replace('HARNESS', repr(harness), 1))
            executable.chmod(0o700)
            self.value['profiles'][harness] = dict(harness=harness, model='fixture-' + harness,
                base_url='https://fixture.invalid', api_key_env='VIC_BACKEND_FIXTURE_KEY',
                protocol='anthropic' if harness == 'claude' else 'chat_completions', executable=str(executable))
        self.config.write_text(json.dumps(self.value))
        self.environment = dict(os.environ, VIC_BACKEND_FIXTURE_KEY=SECRET, PYTHONNOUSERSITE='1')
        for key in ('PYTHONPATH', 'PYTHONHOME'):
            self.environment.pop(key, None)

    def tearDown(self):
        self.temp.cleanup()

    def command(self, *args, expected=0):
        result = subprocess.run([sys.executable, '-B', '-m', 'backend', '--project', str(self.project),
            '--config', str(self.config), '--runtime', str(self.runtime), *args], cwd=PROJECT,
            env=self.environment, text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        self.assertNotIn(SECRET, result.stdout + result.stderr)
        return [json.loads(line) for line in result.stdout.splitlines() if line.strip()]

    def test_no_web_tree_chat_tool_switch_and_resume(self):
        events = self.command('chat', '--message', '读取项目说明', '--json')
        first = events[-1]
        self.assertEqual(first['type'], 'result')
        self.assertEqual(first['messages'][-1]['text'], 'claude: 已读取项目资料。')
        session_id = first['session_id']
        second = self.command('chat', '--session', session_id, '--profile', 'opencode',
                              '--message', '继续检查', '--json')[-1]
        self.assertEqual(second['selected_profile'], 'opencode')
        self.assertEqual(second['messages'][:2], first['messages'])
        third = self.command('chat', '--session', session_id, '--message', '恢复后检查', '--json')[-1]
        self.assertEqual(third['selected_profile'], 'opencode')
        self.assertEqual(len(third['messages']), 6)
        self.assertFalse((self.project / 'frontend').exists())
        sessions = self.command('sessions')
        self.assertEqual(sessions, [[dict(session_id=session_id, task_bound=False)]])

    def test_deepseek_and_default_reset_preserve_history(self):
        first = self.command('chat', '--profile', 'deepseek', '--message', '读取资料', '--json')[-1]
        second = self.command('chat', '--session', first['session_id'], '--use-default',
                              '--message', '使用默认模型', '--json')[-1]
        self.assertEqual(second['selected_profile'], 'claude')
        self.assertIsNone(second['profile_override'])
        self.assertEqual(second['messages'][:2], first['messages'])

    def test_failed_switch_does_not_change_persisted_selection(self):
        first = self.command('chat', '--profile', 'opencode', '--message', '读取资料', '--json')[-1]
        self.command('chat', '--session', first['session_id'], '--profile', 'missing',
                     '--message', '不应发送', '--json', expected=2)
        after = self.command('chat', '--session', first['session_id'], '--message', '恢复', '--json')[-1]
        self.assertEqual(after['selected_profile'], 'opencode')
        self.assertEqual(len(after['messages']), 4)

    def test_one_owner_per_session_and_lock_released_on_close(self):
        with Assistant(self.project, config=self.config, runtime=self.runtime) as owner:
            session_id = owner.id
            with self.assertRaisesRegex(SessionError, 'Another backend process'):
                Assistant(self.project, config=self.config, runtime=self.runtime, session_id=session_id)
        with Assistant(self.project, config=self.config, runtime=self.runtime, session_id=session_id) as restored:
            self.assertEqual(restored.id, session_id)

    def test_web_records_and_paths_cannot_be_used_as_sessions(self):
        record = self.runtime / 'records' / ('a' * 32)
        record.mkdir(parents=True)
        (record / 'conversation.json').write_text('{"messages": []}')
        for session_id in ('a' * 32, '../anything', ''):
            with self.assertRaises(SessionError):
                Assistant(self.project, config=self.config, runtime=self.runtime, session_id=session_id)

    def test_old_bound_session_is_readable_without_a_model_or_record_writes(self):
        session_id = 'b' * 32
        record = self.runtime / 'records' / session_id
        record.mkdir(parents=True)
        meta = dict(type='vic-assistant-session', schema_version=1, id=session_id,
                    project=str(self.project), task=str(self.root / 'removed.json'))
        (record / 'session.json').write_text(json.dumps(meta))
        messages = [dict(role='assistant', text='已记录的回复')]
        (record / 'conversation.json').write_text(json.dumps({'messages': messages}))
        self.config.unlink()
        before = {p.name: p.read_bytes() for p in record.iterdir()}
        self.assertEqual(self.command('sessions'), [[dict(session_id=session_id, task_bound=True)]])
        archived = self.command('chat', '--session', session_id)[0]
        self.assertEqual(archived['messages'], messages)
        self.assertEqual(archived['status'], 'archived')
        self.assertFalse(archived['connected'])
        for change in (('--message', '继续'), ('--profile', 'claude'), ('--use-default',)):
            self.assertEqual(self.command('chat', '--session', session_id, *change, expected=2)[0]['status'],
                             'blocked')
        with Assistant(self.project, config=self.config, runtime=self.runtime, session_id=session_id) as old:
            self.assertIsNone(old.session)
            with self.assertRaisesRegex(SessionError, 'historical messages'):
                old.send('重启任务')
            with self.assertRaisesRegex(SessionError, 'historical messages'):
                old.connect()
        self.assertEqual({p.name: p.read_bytes() for p in record.iterdir()}, before)

    def test_task_commands_are_rejected_before_a_session_or_run_is_created(self):
        self.command('chat', '--task', str(self.root / 'old.json'), expected=2)
        self.command('tasks', 'submit', '--task', str(self.root / 'old.json'), expected=2)
        self.assertFalse(self.runtime.exists())
        self.assertFalse((self.root / 'outputs').exists())

    def test_independent_sessions_have_separate_native_homes(self):
        with Assistant(self.project, config=self.config, runtime=self.runtime) as first:
            with Assistant(self.project, config=self.config, runtime=self.runtime) as second:
                self.assertNotEqual(first.session.native_home, second.session.native_home)
                self.assertEqual(first.session.native_home, self.runtime / 'native' / first.id)

    def test_public_backend_imports_never_load_web_modules(self):
        code = '''
import importlib.abc, sys
class NoWeb(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'frontend', 'server', 'conversations', 'workflow', 'stations', 'merit'}:
            raise AssertionError('Web dependency: ' + fullname)
sys.meta_path.insert(0, NoWeb())
from backend.service import Assistant
from backend.harness_config import Settings
from backend.chat_tools import ChatTools
'''
        result = subprocess.run([sys.executable, '-B', '-c', code], cwd=PROJECT, env=self.environment,
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
