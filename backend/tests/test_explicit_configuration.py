"""Validate the configured launcher and its model profiles."""
from pathlib import Path
import json
import tempfile
import unittest
from backend.harness_config import Settings
from backend.codex_bridge import BridgeError, discover_codex

class ExplicitConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)
        self.launcher = self.project / 'config/harness/launcher.local.json'
        self.launcher.parent.mkdir(parents=True)
        self.config = dict(output_root=str(self.project / 'output'),
                           profiles={'codex': {'harness': 'codex', 'config_file': 'shared.local.toml'}})

    def test_missing_launcher_fails_before_output_creation(self):
        with self.assertRaisesRegex(ValueError, 'launcher'):
            Settings(self.project).load()
        self.assertFalse((self.project/'output').exists())

    def test_missing_output_or_profiles_is_rejected(self):
        for key in ('output_root', 'profiles'):
            config = self.config.copy()
            del config[key]
            self.launcher.write_text(json.dumps(config))
            with self.subTest(field=key), self.assertRaises(ValueError):
                Settings(self.project).load()

    def test_profile_toml_is_required_when_resolving_the_profile(self):
        self.launcher.write_text(json.dumps(self.config))
        settings = Settings(self.project)
        value = settings.load()
        self.assertEqual(value['output_root'], str(self.project/'output'))
        self.assertEqual(list(value['profiles']), ['codex'])
        with self.assertRaisesRegex(ValueError, 'TOML'):
            settings.profile()

    def test_codex_entry_must_be_explicit(self):
        with self.assertRaises(BridgeError):
            discover_codex()
