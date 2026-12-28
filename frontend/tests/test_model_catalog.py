"""A shared model list expands without repeating endpoints or losing selections."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from backend.codex_bridge import CodexBridge
from backend.harness_config import Settings


class ModelCatalogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='vic-models-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.api = self.root / 'shared.local.toml'
        self.config = self.root / 'launcher.local.json'
        self.value = dict(output_root=str(self.root/'tasks'), default_profile='codex', profiles={
            name: dict(harness=name, config_file='shared.local.toml')
            for name in ('codex', 'claude', 'opencode', 'deepseek')})
        self.write_models(['GLM-5.3-Flash', 'MiMo-V2.6-Pro', 'MiniMax-M3.1-Flash', 'DeepSeek-V4.1-Flash-1017'])
        self.save()
        self.settings = Settings(self.root, self.config, self.api)

    def save(self):
        self.config.write_text(json.dumps(self.value))

    def write_models(self, models):
        self.api.write_text('base_url = "https://provider.invalid/v1/"\napi_key = "private-fixture-key"\n'
                            'model = ' + json.dumps(models) + '\nmodel_context_window = 1000000\n')

    def test_one_list_populates_all_harnesses_and_keeps_credentials_private(self):
        with patch('backend.harness_adapters.discover', return_value=sys.executable):
            catalog = self.settings.profiles()
        self.assertNotIn('supported_through', catalog)
        self.assertNotIn('supported_modes', catalog)
        self.assertEqual(len(catalog['profiles']), 16)
        self.assertTrue(all(item['available'] for item in catalog['profiles']))
        self.assertNotIn('private-fixture-key', json.dumps(catalog))
        for harness in self.value['profiles']:
            self.assertEqual([p['model'] for p in catalog['profiles'] if p['harness'] == harness],
                             ['GLM-5.3-Flash', 'MiMo-V2.6-Pro', 'MiniMax-M3.1-Flash', 'DeepSeek-V4.1-Flash-1017'])
        _, claude = self.settings.profile('claude-mimo-v2-6-pro')
        self.assertEqual(claude['base_url'], 'https://provider.invalid')
        self.assertEqual(claude['api_key'], 'private-fixture-key')
        self.assertEqual(self.settings.profile('codex')[1]['options'], {'model_context_window': 1000000})
        self.assertEqual(self.settings.profile('codex-mimo-v2-6-pro')[1]['options'], {})

    def test_adding_and_reordering_additional_models_preserves_existing_profile_ids(self):
        before = self.settings.profile('claude-mimo-v2-6-pro')
        self.write_models(['GLM-5.3-Flash', 'New/Model', 'MiMo-V2.6-Pro'])
        self.assertEqual(self.settings.profile('claude-mimo-v2-6-pro'), before)
        self.assertEqual(self.settings.profile('claude-new-model')[1]['model'], 'New/Model')
        self.write_models(['GLM-5.3-Flash'])
        with self.assertRaisesRegex(ValueError, 'Unknown harness profile'):
            self.settings.profile('claude-mimo-v2-6-pro')

    def test_explicit_profiles_keep_their_endpoint_model_and_options(self):
        self.value['profiles']['custom'] = dict(harness='codex', config_file='shared.local.toml',
            model='Custom-Model', base_url='https://custom.invalid/v1', options={'model_reasoning_effort': 'low'})
        self.value['profiles']['claude']['base_url'] = 'https://custom.invalid/anthropic'
        self.save()
        name, custom = self.settings.profile('custom')
        self.assertEqual(name, 'custom')
        self.assertEqual(custom['model'], 'Custom-Model')
        self.assertEqual(custom['base_url'], 'https://custom.invalid/v1')
        self.assertEqual(custom['options'], {'model_reasoning_effort': 'low'})
        self.assertEqual(self.settings.profile('claude-mimo-v2-6-pro')[1]['base_url'], 'https://custom.invalid/anthropic')

    def test_invalid_and_colliding_lists_are_rejected(self):
        for models in ([], [''], ['Good', 42], ['Repeated', 'Repeated'], ['Good', 'Bad\nModel'], ['Default', 'A.B', 'A-B']):
            with self.subTest(models=models):
                self.write_models(models)
                with self.assertRaises(ValueError):
                    self.settings.load()
        self.write_models(['Default', 'Extra'])
        self.value['profiles']['codex-extra'] = dict(harness='codex', model='Unrelated')
        self.save()
        with self.assertRaisesRegex(ValueError, 'profile'):
            self.settings.load()

    def test_single_model_populates_all_harnesses(self):
        self.write_models('Existing-Model')
        self.assertEqual(len(self.settings.load()['profiles']), 4)
        self.assertEqual(self.settings.profile('codex')[1]['model'], 'Existing-Model')

    def test_default_codex_entrypoint_uses_the_first_shared_model(self):
        bridge = CodexBridge(self.root, self.api, self.root / 'runtime')
        self.addCleanup(bridge.close)
        self.assertEqual(bridge._config()['model'], 'GLM-5.3-Flash')

    def test_default_shared_name_and_explicit_profile_specific_files(self):
        folder = self.root / 'config/harness'
        folder.mkdir(parents=True)
        shared = folder / 'shared.local.toml'
        base = self.api.read_text()
        config = folder / 'launcher.local.json'
        dedicated = folder / 'dedicated.toml'
        dedicated.write_text(base.replace('GLM-5.3-Flash', 'Dedicated'))
        config.write_text(json.dumps({'output_root': str(self.root/'tasks'), 'profiles': {
            'default': {'harness': 'codex', 'config_file': shared.name},
            'other': {'harness': 'deepseek', 'config_file': dedicated.name}}}))
        with self.assertRaisesRegex(ValueError, 'Cannot read profile'):
            Settings(self.root).profile('default')
        shared.write_text(base.replace('GLM-5.3-Flash', 'Shared'))
        self.assertEqual(Settings(self.root).profile('default')[1]['model'], 'Shared')
        selected = Settings(self.root, shared_config=self.api)
        self.assertEqual(selected.profile('default')[1]['model'], 'GLM-5.3-Flash')
        self.assertEqual(selected.profile('other')[1]['model'], 'Dedicated')
        self.assertIn(dedicated, selected.private_paths())


if __name__ == '__main__':
    unittest.main()
