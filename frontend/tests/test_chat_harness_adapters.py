"""Native chat process contracts and committed-text event normalization."""
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from backend.chat_harness_adapters import DSH_DISABLED, Events, TOOLS, prepare_chat


class ChatAdapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.project = self.root / 'project'
        self.project.mkdir()
        self.attempt = self.root / 'attempt'
        self.attempt.mkdir()
        self.broker = SimpleNamespace(socket_path=self.root / 'tools.sock', token='fixture-private-tool-token',
                                      tools=[{'name': name} for name in TOOLS])
        self.profile = dict(harness='claude', protocol='anthropic', model='exact-model',
                            base_url='https://example.test/v1', api_key='fixture-private-provider-key',
                            executable=sys.executable)

    def tearDown(self):
        self.tmp.cleanup()

    def prepare(self, harness, protocol):
        profile = dict(self.profile, harness=harness, protocol=protocol)
        return prepare_chat(profile, self.project, self.attempt, 'A private chat turn.', self.broker, sys.executable)

    def assert_private(self, result):
        self.assertEqual(result['env']['VIC_CHAT_TOOL_TOKEN'], self.broker.token)
        self.assertEqual(result['env']['VIC_HARNESS_API_KEY'], self.profile['api_key'])
        self.assertEqual(result['stdin'], 'A private chat turn.')
        self.assertEqual(result['cwd'], str(self.attempt))
        for secret in result['secrets']:
            self.assertNotIn(secret, repr(result['argv']))
            for file in self.attempt.rglob('*'):
                if file.is_file():
                    self.assertNotIn(secret, file.read_text())

    def test_claude_disables_builtin_tools_and_only_mounts_private_workbench_mcp(self):
        with patch.dict(os.environ, {'UNRELATED_SECRET': 'not-inherited'}):
            result = self.prepare('claude', 'anthropic')
        self.assertNotIn('UNRELATED_SECRET', result['env'])
        argv = result['argv']
        self.assertEqual(argv[argv.index('--tools') + 1], '')
        self.assertIn('--bare', argv)
        self.assertIn('--strict-mcp-config', argv)
        self.assertEqual(argv[argv.index('--allowedTools') + 1:], ['mcp__vic__' + tool for tool in TOOLS])
        config = json.loads((self.attempt / 'claude-mcp.json').read_text())
        self.assertEqual(set(config['mcpServers']), {'vic'})
        command = config['mcpServers']['vic']
        self.assertEqual(command['command'], '/usr/bin/env')
        self.assertIn('VIC_HARNESS_API_KEY', command['args'])
        self.assertIn('ANTHROPIC_API_KEY', command['args'])
        self.assert_private(result)

    def test_opencode_uses_only_exact_mcp_tools_and_environment_key_references(self):
        result = self.prepare('opencode', 'responses')
        config = json.loads(result['env']['OPENCODE_CONFIG_CONTENT'])
        self.assertEqual(config['permission'], {'*': 'deny', **{'vic_' + name: 'allow' for name in TOOLS}})
        self.assertEqual(config['provider']['vic_chat']['options']['apiKey'], '{env:VIC_HARNESS_API_KEY}')
        self.assertEqual(config['mcp']['vic']['environment']['VIC_CHAT_TOOL_TOKEN'], '{env:VIC_CHAT_TOOL_TOKEN}')
        self.assertEqual(result['argv'][1:4], ['run', '--format', 'json'])
        self.assert_private(result)

    def test_native_cache_can_live_outside_private_control_directory(self):
        self.profile['cache_root'] = str(self.root / 'data-cache')
        result = self.prepare('opencode', 'chat_completions')
        self.assertEqual(result['env']['XDG_CACHE_HOME'], str(self.root / 'data-cache' / 'opencode'))

    def test_injected_tools_replace_the_default_permission_allowlist(self):
        self.broker.tools = [{'name': 'workbench_context'}, {'name': 'project_read_file'}]
        result = self.prepare('claude', 'anthropic')
        argv = result['argv']
        self.assertEqual(argv[argv.index('--allowedTools') + 1:],
                         ['mcp__vic__workbench_context', 'mcp__vic__project_read_file'])
        result = self.prepare('opencode', 'chat_completions')
        config = json.loads(result['env']['OPENCODE_CONFIG_CONTENT'])
        self.assertEqual(config['permission'], {'*': 'deny', 'vic_workbench_context': 'allow',
                                               'vic_project_read_file': 'allow'})

    def test_deepseek_patch_inserts_mcp_and_disables_native_execution(self):
        result = self.prepare('deepseek', 'chat_completions')
        text = (self.attempt / 'deepseek-chat.patch.yml').read_text()
        self.assertIn('\n- insert:\n', text)
        self.assertIn('!!js process.env.VIC_CHAT_TOOL_TOKEN', text)
        self.assertIn('failOnStartupError: true', text)
        rows = [json.loads(line[2:]) for line in text.splitlines() if line.startswith('- {')]
        self.assertEqual({row['id'] for row in rows if row.get('disabled')}, set(DSH_DISABLED))
        self.assertTrue({'tool-bash', 'tool-fs', 'tool-subagent', 'tool-workflow'} <= set(DSH_DISABLED))
        self.assertEqual(next(row['config'] for row in rows if row['id'] == 'sandbox-policy'),
                         {'mode': 'read-only', 'workspaceRoot': str(self.attempt)})
        self.assertEqual(next(row['config'] for row in rows if row['id'] == 'approval'), {'policy': 'never'})
        self.assertNotIn('--permission-mode', result['argv'])
        self.assert_private(result)

    def test_attempt_config_is_never_overwritten(self):
        self.prepare('claude', 'anthropic')
        with self.assertRaises(FileExistsError):
            self.prepare('claude', 'anthropic')


class NativeChatEventTests(unittest.TestCase):
    def test_claude_ignores_thinking_and_deduplicates_final_result(self):
        events = Events('claude')
        self.assertEqual(events.feed({'type': 'system', 'subtype': 'init', 'session_id': 's'}),
                         [{'kind': 'session', 'id': 's'}])
        emitted = events.feed({'type': 'assistant', 'message': {'id': 'm', 'content': [
            {'type': 'thinking', 'thinking': 'private reasoning'},
            {'type': 'text', 'text': 'Hello '}, {'type': 'text', 'text': 'world'},
            {'type': 'tool_use', 'name': 'mcp__vic__basin_simulation_status'}]}})
        self.assertEqual(emitted[0], {'kind': 'text', 'id': 'm', 'text': 'Hello world'})
        self.assertEqual(emitted[1]['kind'], 'activity')
        self.assertFalse(events.completed)
        self.assertEqual(events.feed({'type': 'result', 'subtype': 'success', 'is_error': False,
                                      'result': 'Hello world'}), [])
        self.assertTrue(events.completed)

    def test_failed_claude_result_never_becomes_success(self):
        events = Events('claude')
        events.feed({'type': 'assistant', 'message': {'content': [{'type': 'text', 'text': 'Partial'}]}})
        result = events.feed({'type': 'result', 'subtype': 'error_during_execution', 'is_error': True,
                              'errors': ['provider failed']})
        self.assertFalse(events.completed)
        self.assertEqual(result, [{'kind': 'error', 'message': 'provider failed'}])

    def test_opencode_uses_full_part_text_and_requires_terminal_stop(self):
        events = Events('opencode')
        self.assertEqual(events.feed({'type': 'reasoning', 'part': {'text': 'private reasoning'}}), [])
        first = events.feed({'type': 'text', 'part': {'id': 'p', 'text': 'First'}})
        second = events.feed({'type': 'text', 'part': {'id': 'p', 'text': 'First and second'}})
        self.assertEqual(first[0]['id'], second[0]['id'])
        self.assertEqual(second[0]['text'], 'First and second')
        events.feed({'type': 'step_finish', 'part': {'reason': 'tool-calls'}})
        self.assertFalse(events.completed)
        events.feed({'type': 'step_finish', 'part': {'reason': 'stop'}})
        self.assertTrue(events.completed)
        events.feed({'type': 'error', 'error': {'data': {'message': 'later failure'}}})
        self.assertFalse(events.completed)
        self.assertEqual(events.error, 'later failure')

    def test_opencode_emits_native_session_once(self):
        events = Events('opencode')
        event = {'type': 'step_start', 'sessionID': 'native-session', 'part': {}}
        self.assertEqual(events.feed(event), [{'kind': 'session', 'id': 'native-session'}])
        self.assertEqual(events.feed(event), [])

    def test_deepseek_collects_committed_blocks_and_checks_final_reason(self):
        events = Events('deepseek')
        self.assertEqual(events.feed({'type': 'thinking', 'text': 'private reasoning'}), [])
        first = events.feed({'type': 'text', 'text': 'Hello '})
        second = events.feed({'type': 'text', 'text': 'world'})
        self.assertEqual(first[0]['id'], second[0]['id'])
        self.assertEqual(second[0]['text'], 'Hello world')
        self.assertEqual(events.feed({'type': 'final', 'reason': {'kind': 'completed'}, 'text': 'Hello world'}), [])
        self.assertTrue(events.completed)
        interrupted = Events('deepseek')
        result = interrupted.feed({'type': 'final', 'reason': {'kind': 'aborted'}, 'text': 'Partial'})
        self.assertEqual(result[0]['kind'], 'error')
        self.assertFalse(interrupted.completed)

    def test_released_deepseek_uses_turn_end_reason_before_final(self):
        events = Events('deepseek')
        events.feed({'type': 'text', 'text': 'Done'})
        events.feed({'type': 'status', 'phase': 'turn_end', 'reason': {'kind': 'completed'}})
        self.assertFalse(events.completed)
        self.assertEqual(events.feed({'type': 'final', 'text': 'Done'}), [])
        self.assertTrue(events.completed)

    def test_success_without_displayable_output_is_not_completed(self):
        for harness, event in (
            ('claude', {'type': 'result', 'subtype': 'success', 'is_error': False, 'result': ''}),
            ('opencode', {'type': 'step_finish', 'part': {'reason': 'stop'}}),
            ('deepseek', {'type': 'final', 'reason': {'kind': 'completed'}, 'text': ''}),
        ):
            with self.subTest(harness=harness):
                events = Events(harness)
                events.feed(event)
                self.assertFalse(events.completed)


if __name__ == '__main__':
    unittest.main()
