"""Product telemetry scopes, provenance and task copies, with no provider or Run."""
import json
from pathlib import Path
import tempfile
import time
import unittest
import uuid
from types import SimpleNamespace

from backend.turn_telemetry import TurnMeter, query


class TurnTelemetryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.session = uuid.uuid4().hex
        self.thread = str(uuid.uuid4())
        self.turn = str(uuid.uuid4())

    def meter(self, harness='codex'):
        return TurnMeter(self.root/'meters', self.session, uuid.uuid4().hex, harness, 'model',
                         self.thread, self.root/'home')

    def test_rollout_uses_named_turn_not_thread_or_other_run(self):
        meter = self.meter()
        path = self.root/'home/sessions/2026/11/27'/f'rollout-test-{self.thread}.jsonl'
        path.parent.mkdir(parents=True)
        events = [dict(type='session_meta', payload={'id': self.thread})]
        for turn, count in [(self.turn, 14), (self.turn, 32), (str(uuid.uuid4()), 470)]:
            events.append(dict(type='token_usage_record', payload=dict(thread_id=self.thread, turn_id=turn,
                usage={'input_tokens': 14}, turn_token_usage={'input_tokens': count, 'cached_input_tokens': 0},
                thread_token_usage={'input_tokens': 999999})))
        path.write_text('\n'.join(map(json.dumps, events)))
        meter.provider('codex.tokenUsage.total', 'thread', {'inputTokens': 10000})
        meter.finish('completed', self.turn, [])
        [record] = query(self.root/'meters', self.session, turn_id=self.turn)['turns']
        self.assertEqual(record['tokens'], {'input_tokens': 32, 'cached_input_tokens': 0})
        self.assertEqual(record['provider_records'][0]['scope'], 'thread')
        self.assertEqual(query(self.root/'meters', 'another')['turns'], [])

    def test_provider_scopes_verified_skill_and_unknown_retry(self):
        meter = self.meter('claude')
        meter.cli_event('claude', dict(type='assistant', message={'usage': {'input_tokens': 30}}))
        meter.cli_event('claude', dict(type='result', usage={'input_tokens': 30, 'output_tokens': 15}))
        meter.tool_call('1', 'project_skill', time.monotonic(), {'skills': ['vic-example']})
        meter.tool_call('2', 'project_skill', time.monotonic(), dict(path='vic-example/SKILL.md', text='secret'))
        meter.tool_call('3', 'diagnostic_script', time.monotonic(), dict(status='failed', duration_seconds=1.5))
        meter.finish('completed', self.turn, [])
        record = meter.record
        self.assertEqual(record['tokens'], {'input_tokens': 30, 'output_tokens': 15})
        self.assertEqual(record['skill_reads'], ['vic-example/SKILL.md'])
        self.assertEqual(record['calls'][2]['script_status'], 'failed')
        self.assertIsNone(record['calls'][2]['retry_count'])
        self.assertNotIn('secret', meter.path.read_text())

    def test_command_must_confirm_successful_read(self):
        meter = self.meter()
        skill = self.root/'.agents/skills/vic-test/SKILL.md'
        skill.parent.mkdir(parents=True)
        skill.write_text('private answer')
        event = dict(id='cmd', type='commandExecution', cwd=str(self.root), status='completed',
                     commandActions=[dict(type='read', path=str(skill))], exitCode=1, aggregatedOutput='private answer')
        meter.native_item(self.root, event, False)
        meter.native_item(self.root, event, True)
        meter.native_item(self.root, dict(event, id='cmd2', exitCode=0, durationMs=75), True)
        meter.finish('interrupted', self.turn, [])
        self.assertIsNone(meter.record['tokens'])
        self.assertEqual(meter.record['skill_reads'], ['vic-test/SKILL.md'])
        self.assertEqual(meter.record['calls'][1]['duration_seconds'], 0.075)
        self.assertNotIn('private answer', meter.path.read_text())
