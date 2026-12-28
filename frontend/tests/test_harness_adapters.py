"""Model profile validation, executable discovery and nested secret redaction."""
from pathlib import Path
import tempfile
import unittest

from backend.harness_adapters import discover, redact, validate_profile


class HarnessAdapterTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def profile(self, harness='codex', protocol='responses'):
        return dict(harness=harness, protocol=protocol, base_url='https://example.invalid/v1',
                    model='exact-model', api_key='test-secret')

    def test_mismatched_protocol_fails_validation(self):
        for harness, protocol in [('codex', 'chat_completions'), ('claude', 'responses')]:
            with self.subTest(harness=harness), self.assertRaisesRegex(ValueError, 'does not support protocol'):
                validate_profile(self.profile(harness, protocol))

    def test_missing_executable_does_not_create_or_install_anything(self):
        profile = self.profile('claude', 'anthropic')
        profile['executable'] = str(self.root / 'missing')
        with self.assertRaises(ValueError):
            discover(profile)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_nested_records_redact_known_secrets(self):
        value = {'test-secret': ['begin test-secret']}
        self.assertEqual(redact(value, ['test-secret']), {'[REDACTED]': ['begin [REDACTED]']})

    def test_reject_invalid_config_and_endpoint_credentials(self):
        cases = [{'base_url': 'https://user:secret@example.invalid'},
                 {'base_url': 'https://example.invalid/?api_key=secret'},
                 {'base_url': 'https://example.invalid:bad'}, {'api_key': 'key\nvalue'},
                 {'timeout_seconds': True}, {'executable': 'relative/path'},
                 {'writable_roots': ['relative']}, {'options': {'unknown': 1}}]
        for change in cases:
            profile = self.profile()
            profile.update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_profile(profile)
