"""Shared private Harness process supervision and model configuration."""
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch

from backend.harness_config import Settings, loads, read
from backend.harness_launcher import alive, identity, run_harness


SECRET = 'fixture-api-credential-must-not-be-saved'


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding='utf-8')
    return path


class ModelSettingsTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.project = Path(temporary.name)
        self.config = save(self.project / 'launcher.json', dict(
            output_root=str(self.project / 'runs'), default_profile='test',
            profiles={'test': dict(harness='codex', model='fixture-model',
                                   base_url='https://example.test/v1', api_key_env='TEST_HARNESS_KEY',
                                   executable=sys.executable)}))
        self.settings = Settings(self.project, self.config)
        patcher = patch.dict(os.environ, {'TEST_HARNESS_KEY': SECRET})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_unavailable_cli_keeps_model_visible_without_provider_credentials(self):
        with patch('backend.harness_adapters.discover', side_effect=ValueError(SECRET)):
            listing = self.settings.profiles()
        item = listing['profiles'][0]
        self.assertFalse(item['available'])
        self.assertEqual(item['model'], 'fixture-model')
        self.assertNotIn(SECRET, json.dumps(listing))
        self.assertNotIn('api_key', item)

    def test_worker_identity_accepts_extra_job_evidence_fields(self):
        job = dict(identity(os.getpid()), input={'path': '/exact/input', 'sha256': 'abc'},
                   created_utc='fixture')
        self.assertTrue(alive(job))
        job['start_ticks'] = 'wrong-process-revision'
        self.assertFalse(alive(job))

    def test_strict_configuration_rejects_duplicate_nonfinite_and_unsupported_values(self):
        for text in ('{"schema_version":1,"schema_version":1}',
                     '{"max_log_mb":NaN}', '{"max_log_mb":1e999}'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                loads(text)
        original = read(self.config)
        for field, value in [('schema_version', True), ('python', 'python'),
                             ('poll_seconds', 0), ('max_log_mb', True), ('extra', 'unsupported')]:
            with self.subTest(field=field):
                save(self.config, dict(original, **{field: value}))
                with self.assertRaises(ValueError):
                    Settings(self.project, self.config).load()
        save(self.config, original)
        original['profiles']['test']['protocol'] = 'anthropic'
        save(self.config, original)
        with self.assertRaisesRegex(ValueError, 'protocol'):
            Settings(self.project, self.config).profile('test')


class HarnessProcessTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)

    def tearDown(self):
        self.temporary.cleanup()

    def run_script(self, text, *, timeout=3, limit=1):
        script = self.root / 'fixture.py'
        script.write_text(text)
        plan = dict(argv=[sys.executable, '-B', str(script)], cwd=str(self.root),
                    env={}, stdin='test\n', secrets=[SECRET])
        return run_harness(plan, self.root, self.root / 'stop.json', timeout, limit)

    def test_secret_split_between_reads_is_redacted_in_both_logs(self):
        split = len(SECRET) // 2
        receipt = self.run_script(
            'import os, time\n'
            'os.write(1, ' + repr(('开始 ' + SECRET[:split]).encode()) + ')\n'
            'os.write(2, ' + repr(SECRET[:split].encode()) + ')\n'
            'time.sleep(.15)\n'
            'os.write(1, ' + repr((SECRET[split:] + ' 结束\n').encode()) + ')\n'
            'os.write(2, ' + repr((SECRET[split:] + "\n").encode()) + ')\n')
        self.assertEqual(receipt['execution_status'], 'exited')
        self.assertEqual(receipt['exit_code'], 0)
        self.assertEqual((self.root / 'stdout.jsonl').read_text(), '开始 [REDACTED] 结束\n')
        self.assertEqual((self.root / 'stderr.log').read_text(), '[REDACTED]\n')
        for name in ('stdout.jsonl', 'stderr.log', 'execution.json'):
            path = self.root / name
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            self.assertNotIn(SECRET, path.read_text())

    def test_timeout_stops_harness_and_retains_terminal_receipt(self):
        receipt = self.run_script('import time\ntime.sleep(30)\n', timeout=.15)
        self.assertEqual(receipt['execution_status'], 'timeout')
        self.assertNotEqual(receipt['exit_code'], 0)
        self.assertFalse(alive(receipt['owner']))
        self.assertEqual(read(self.root / 'execution.json'), receipt)

    def test_log_budget_is_enforced_even_when_producer_exits_immediately(self):
        receipt = self.run_script('import os\nos.write(1, b"x" * 200000)\n', limit=.01)
        self.assertEqual(receipt['execution_status'], 'log_limit')
        self.assertLessEqual((self.root / 'stdout.jsonl').stat().st_size, int(.01 * 1024 * 1024))
