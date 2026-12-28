"""Native thread registration follows the exact injected tool schema."""
import json
from pathlib import Path
import sys
import tempfile
import tomllib
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from backend.codex_bridge import CodexBridge
from backend.tool_contracts import TOOLS, tool


class ToolContractTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.config = self.root / 'codex.local.toml'
        self.config.write_text('base_url="https://example.test/v1"\napi_key="fixture"\nmodel="fixture-model"\n')
        self.calls = []
        self.thread_count = 0

        def call(name, arguments):
            self.calls.append((name, arguments))
            if name == 'thread/start':
                self.thread_count += 1
                return {'thread': {'id': 'thread-' + str(self.thread_count)}}
            if name == 'thread/resume':
                return {'thread': {'id': arguments['threadId']}}
            if name == 'turn/start':
                return {'turn': {'id': 'fixture-turn'}}
            return {}

        self.rpc = SimpleNamespace(call=call, notify=lambda *_: None, close=lambda: None,
                                   process=SimpleNamespace(poll=lambda: None))
        for patcher in (patch('backend.codex_bridge.AppServer', return_value=self.rpc),
                        patch('backend.codex_bridge.discover_codex', return_value=sys.executable)):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.bridge = None

    def tearDown(self):
        if self.bridge:
            self.bridge.close()
        self.temporary.cleanup()

    def create(self, workflow):
        self.bridge = CodexBridge(self.root, self.config, self.root / '.runtime',
                                  workflow=workflow, job_id='a' * 32)
        return self.bridge

    def test_resumed_default_tool_session_reuses_thread_and_sends_model_identity(self):
        bridge = self.create(object())
        bridge.messages = [{'role': 'user', 'text': 'existing history', 'status': 'completed'}]
        first = bridge.connect()
        self.assertEqual(self.calls[-1][1]['dynamicTools'], TOOLS)
        bridge.close()
        bridge = self.create(object())
        resumed = bridge.connect()
        self.assertEqual(resumed['thread_id'], first['thread_id'])
        self.assertEqual(resumed['messages'], first['messages'])
        self.assertEqual(self.calls[-1][0], 'thread/resume')
        bridge.send('当前使用的模型？')
        method, params = self.calls[-1]
        self.assertEqual(method, 'turn/start')
        prompt = params['additionalContext']['workbench_instructions']['value']
        identity = json.loads(prompt.split('<workbench_identity>\n', 1)[1].split('\n</workbench_identity>', 1)[0])
        self.assertEqual(identity, dict(harness='codex', model='fixture-model', profile=None))

    def test_changed_tool_schema_restarts_thread_and_preserves_visible_history(self):
        workflow = SimpleNamespace(tools=[tool('inspect_evidence', 'Read a record.',
                                               {'record_id': {'type': 'string'}}, ['record_id'])])
        bridge = self.create(workflow)
        first = bridge.connect()
        bridge.messages = [{'role': 'user', 'text': 'keep this history', 'status': 'completed'}]
        bridge._save()
        workflow.tools = [tool('inspect_evidence', 'Read a record by token.',
                               {'record_token': {'type': 'string'}}, ['record_token'])]
        changed = bridge.connect()
        self.assertNotEqual(changed['thread_id'], first['thread_id'])
        self.assertEqual(changed['messages'], [{'role': 'user', 'text': 'keep this history',
                                               'status': 'completed'}])
        self.assertNotIn('keep this history', bridge.instructions())
        self.assertIn('keep this history', bridge.tool_history_seed)
        self.assertEqual(self.calls[-1][0], 'thread/start')
        self.assertEqual(self.calls[-1][1]['dynamicTools'], workflow.tools)
        bridge.close()
        bridge = self.create(workflow)
        self.assertEqual(bridge.connect()['thread_id'], changed['thread_id'])
        self.assertEqual(self.calls[-1][0], 'thread/resume')

    def test_explicit_native_homes_keep_session_configuration_separate(self):
        bridge = self.create(None)
        self.assertEqual(bridge.native_home, bridge.runtime / 'home')
        first = CodexBridge(self.root, self.config, bridge.runtime, job_id='b' * 32,
                            native_home=bridge.runtime / 'native' / 'b')
        second = CodexBridge(self.root, self.config, bridge.runtime, job_id='c' * 32,
                             native_home=bridge.runtime / 'native' / 'c')
        settings = {'api_key': 'fixture', 'base_url': 'https://example.test/v1', 'model': 'first-model'}
        first._runtime_config(settings, sys.executable)
        second._runtime_config(dict(settings, model='second-model'), sys.executable)
        self.assertIn('first-model', (first.native_home / 'config.toml').read_text())
        self.assertNotIn('second-model', (first.native_home / 'config.toml').read_text())
        self.assertIn('second-model', (second.native_home / 'config.toml').read_text())

    def test_codex_read_sandbox_denies_shared_and_external_private_configurations(self):
        private = self.root / 'external-provider.toml'
        private.write_text('api_key="fixture"')
        (self.root / 'config/harness').mkdir(parents=True)
        bridge = CodexBridge(self.root, self.config, self.root / '.runtime',
                             private_paths=[private, self.config])
        bridge._runtime_config({'api_key': 'fixture', 'base_url': 'https://example.test/v1',
                                'model': 'fixture-model'}, sys.executable)
        runtime = tomllib.loads((bridge.native_home / 'config.toml').read_text())
        rules = runtime['permissions']['vic_readonly']['filesystem']
        self.assertEqual(rules[str(self.root)], 'read')
        for path in (self.root / 'config/harness', self.config, private, bridge.runtime):
            self.assertEqual(rules[str(path)], 'deny')
        self.assertNotIn(str(bridge.native_home), rules)


if __name__ == '__main__':
    unittest.main()
