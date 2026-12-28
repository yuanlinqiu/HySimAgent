"""Real stdio MCP to Unix-socket tools, with immutable workbench ownership."""
from copy import deepcopy
import json
import os
from pathlib import Path
import socket
import stat
import subprocess
import sys
import tempfile
import unittest

from backend.chat_tools import ChatTools, MAX_FILE, MAX_MESSAGE, MCP_TOOLS
from backend.chat_mcp import broker_call


class Workflow:
    def __init__(self):
        self.calls = []

    def call(self, name, arguments, context):
        self.calls.append((name, deepcopy(arguments), deepcopy(context)))
        return dict(id='run1', status='planned', job_id=context['job_id'],
                    fixture='provider-secret-fixture')


class ChatToolTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.project = Path(self.temporary.name) / 'project'
        self.project.mkdir()
        self.runtime = self.project / 'frontend/.cache/chat'
        self.runtime.mkdir(parents=True)
        (self.project / 'MODELING.md').write_text('中文 source text.\n')
        self.workflow = Workflow()
        self.context = {'job_id': 'bound-job', 'configuration_revision': 2, 'basin': {'comid': 123}}
        self.broker = ChatTools(self.project, self.runtime, self.workflow, self.context,
                               redact=lambda value: value.replace('provider-secret-fixture', '[REDACTED]'))
        environment = {key: value for key, value in os.environ.items()
                       if key in ('PATH', 'HOME', 'LANG', 'SYSTEMROOT')}
        environment.update(VIC_CHAT_TOOL_TOKEN=self.broker.token,
                           VIC_HARNESS_API_KEY='provider-secret-fixture',
                           ANTHROPIC_API_KEY='provider-secret-fixture')
        self.proxy = subprocess.Popen([sys.executable, '-B', str(Path(__file__).resolve().parents[2] / 'backend/chat_mcp.py'),
                                       '--socket', self.broker.socket_path],
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                      text=True, env=environment)
        self.sequence = 0

    def tearDown(self):
        if self.proxy.poll() is None:
            self.proxy.stdin.close()
            self.proxy.wait(timeout=3)
        self.proxy.stdout.close()
        self.proxy.stderr.close()
        self.broker.close()
        self.temporary.cleanup()

    def call(self, method, params=None):
        self.sequence += 1
        request = dict(jsonrpc='2.0', id=self.sequence, method=method, params=params or {})
        return self.raw(json.dumps(request))

    def raw(self, line):
        self.proxy.stdin.write(line + '\n')
        self.proxy.stdin.flush()
        value = self.proxy.stdout.readline()
        self.assertNotIn('provider-secret-fixture', value)
        self.assertNotIn(self.broker.token, value)
        return json.loads(value)

    def tool(self, name, arguments=None):
        response = self.call('tools/call', dict(name=name, arguments=arguments or {}))
        return response['result']

    def save(self, relative, text):
        path = self.project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def test_native_initialize_list_and_workflow_calls_use_bound_context_once(self):
        result = self.call('initialize', {'protocolVersion': '2025-03-26', 'clientInfo': {'name': 'fixture'}})
        self.assertEqual(result['result']['protocolVersion'], '2025-03-26')
        self.assertEqual(self.call('ping')['result'], {})
        names = {item['name'] for item in self.call('tools/list')['result']['tools']}
        self.assertEqual(names, {item['name'] for item in MCP_TOOLS})
        self.context['job_id'] = 'modified-after-creation'
        self.context['basin']['comid'] = 999
        result = self.tool('basin_simulation_plan')
        self.assertFalse(result['isError'])
        value = json.loads(result['content'][0]['text'])
        self.assertEqual(value['job_id'], 'bound-job')
        self.assertEqual(value['fixture'], '[REDACTED]')
        self.assertEqual(self.workflow.calls, [('basin_simulation_plan', {},
                         {'job_id': 'bound-job', 'configuration_revision': 2, 'basin': {'comid': 123}})])

    def test_notifications_do_not_write_responses(self):
        self.proxy.stdin.write(json.dumps({'jsonrpc': '2.0', 'method': 'notifications/initialized'}) + '\n')
        self.proxy.stdin.flush()
        response = self.call('ping')
        self.assertEqual(response['id'], self.sequence)
        self.assertEqual(response['result'], {})

    def test_unknown_tools_and_argument_overrides_never_reach_workflow(self):
        cases = [('shell', {'command': 'echo nope'}),
                 ('basin_simulation_plan', {'context': {'job_id': 'other'}}),
                 ('basin_simulation_start', {}),
                 ('basin_simulation_status', {'run_id': 42}),
                 ('basin_simulation_start', {'run_id': 'x', 'job_id': 'other'}),
                 ('project_read_file', {'path': 'MODELING.md', 'max_chars': True})]
        for name, arguments in cases:
            with self.subTest(name=name, arguments=arguments):
                self.assertTrue(self.tool(name, arguments)['isError'])
        self.assertFalse(self.workflow.calls)

    def test_bounded_source_read_has_no_write_or_private_file_access(self):
        source = self.save('scripts/example.py', '0123456789' * 3000)
        result = self.tool('project_read_file', {'path': 'scripts/example.py', 'max_chars': 5, 'offset': 2})
        self.assertFalse(result['isError'])
        value = json.loads(result['content'][0]['text'])
        self.assertEqual(value['text'], '23456')
        self.assertTrue(value['truncated'])
        self.assertEqual(source.read_text(), '0123456789' * 3000)
        for path in ('frontend/codex.local.toml', 'config/harness/shared.local.toml', 'config/harness/launcher.local.json',
                     'frontend/.cache/chat/conversation.json', 'docs/local/report.md',
                     'scripts/credentials.json', 'config/private.json', 'data/tiny.csv'):
            self.save(path, 'private content')
            with self.subTest(path=path):
                self.assertTrue(self.tool('project_read_file', {'path': path})['isError'])
        self.save('config/harness/shared.example.toml', 'api_key = ""')
        self.assertFalse(self.tool('project_read_file', {'path': 'config/harness/shared.example.toml'})['isError'])

    def test_expert_reading_is_limited_to_documents_and_excludes_configured_private_files(self):
        root = '.agents/skills/hydrological-knowledge/'
        reference = self.save(root + 'references/parameters/depth.md', 'soil layer depths')
        self.assertEqual(self.broker.read_source(str(reference.relative_to(self.project)))['text'], 'soil layer depths')
        private = self.save('docs/provider.toml', 'private test settings')
        broker = ChatTools(self.project, self.runtime, None, {}, private_files=[private])
        self.addCleanup(broker.close)
        with self.assertRaisesRegex(ValueError, 'Private'):
            broker.read_source('docs/provider.toml')
        for name in ('local.md', 'references/private.local.md', 'references/credentials.md'):
            self.save(root + name, 'private')
            self.assertTrue(self.tool('project_read_file', {'path': root + name})['isError'])

    def test_traversal_symlink_binary_and_large_file_reads_are_denied(self):
        outside = self.project.parent / 'outside.txt'
        outside.write_text('outside private')
        self.save('scripts/place.py', 'x')
        (self.project / 'scripts/link.txt').symlink_to(outside)
        local = self.save('frontend/settings.local.json', '{}')
        (self.project / 'scripts/local-link.json').symlink_to(local)
        self.save('scripts/binary.py', 'a\x00b')
        self.save('scripts/large.py', 'x' * (MAX_FILE + 1))
        for path in ('../outside.txt', str(outside), 'scripts/link.txt', 'scripts/local-link.json',
                     'scripts/binary.py', 'scripts/large.py'):
            with self.subTest(path=path):
                self.assertTrue(self.tool('project_read_file', {'path': path})['isError'])

    def test_broker_is_private_authenticated_and_rejects_unknown_fields(self):
        self.assertEqual(stat.S_IMODE(Path(self.broker.socket_path).stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.broker.directory.stat().st_mode), 0o700)
        with self.assertRaisesRegex(ValueError, 'authorized'):
            broker_call(self.broker.socket_path, 'wrong-token', 'basin_simulation_plan', {})
        with self.assertRaisesRegex(ValueError, 'Invalid broker'):
            self.broker.dispatch({'token': self.broker.token, 'name': 'basin_simulation_plan',
                                  'arguments': {}, 'context': {'job_id': 'other'}})
        self.assertFalse(self.workflow.calls)

    def test_strict_protocol_rejects_duplicate_keys_nonfinite_and_unknown_methods(self):
        for line in ('{"jsonrpc":"2.0","id":1,"id":2,"method":"ping"}',
                     '{"jsonrpc":"2.0","id":1,"method":"ping","params":{"value":NaN}}',
                     '{"jsonrpc":"2.0","id":1,"method":"ping","params":{"value":1e999}}'):
            with self.subTest(line=line):
                self.assertEqual(self.raw(line)['error']['code'], -32700)
        self.assertEqual(self.call('unknown')['error']['code'], -32601)
        self.assertFalse(self.workflow.calls)

    def test_socket_parser_rejects_duplicate_keys_before_dispatch(self):
        line = ('{"token":' + json.dumps(self.broker.token) + ',"name":"basin_simulation_plan",'
                '"name":"basin_simulation_start","arguments":{}}\n').encode()
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            connection.connect(self.broker.socket_path)
            connection.sendall(line)
            value = json.loads(connection.makefile('rb').readline())
        self.assertFalse(value['ok'])
        self.assertFalse(self.workflow.calls)

    def test_closed_turn_does_not_dispatch_or_leave_socket(self):
        self.broker.close()
        self.assertFalse(Path(self.broker.socket_path).exists())
        self.assertTrue(self.tool('basin_simulation_plan')['isError'])
        self.assertFalse(self.workflow.calls)

    def test_unbound_broker_only_lists_project_reader(self):
        broker = ChatTools(self.project, self.runtime, None, {})
        try:
            names = [item['name'] for item in broker_call(broker.socket_path, broker.token, '__tools__', {})]
            self.assertEqual(names, ['project_read_file'])
            with self.assertRaisesRegex(ValueError, 'not available'):
                broker_call(broker.socket_path, broker.token, 'basin_simulation_plan', {})
        finally:
            broker.close()

    def test_injected_tool_contract_uses_the_bound_context_and_rejects_basin_tools(self):
        self.workflow.tools = [{'type': 'function', 'name': 'inspect_evidence',
                                'description': 'Read a bound evidence record.',
                                'inputSchema': {'type': 'object', 'properties': {},
                                                'required': [], 'additionalProperties': False}}]
        broker = ChatTools(self.project, self.runtime, self.workflow, {'job_id': 'independent-session'})
        try:
            names = [item['name'] for item in broker_call(broker.socket_path, broker.token, '__tools__', {})]
            self.assertEqual(names, ['inspect_evidence', 'project_read_file'])
            result = broker_call(broker.socket_path, broker.token, 'inspect_evidence', {})
            self.assertEqual(result['job_id'], 'independent-session')
            with self.assertRaisesRegex(ValueError, 'not available'):
                broker_call(broker.socket_path, broker.token, 'basin_simulation_plan', {})
            self.assertEqual(len(self.workflow.calls), 1)
        finally:
            broker.close()


if __name__ == '__main__':
    unittest.main()
