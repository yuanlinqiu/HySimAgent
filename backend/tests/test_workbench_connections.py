import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

from backend.harness_config import Settings
from backend.workbench_connections import ConnectionSettingsError, WorkbenchConnections


class Provider(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.seen.append((self.path, self.headers.get('Authorization'), self.headers.get('x-api-key'), body))
        status = self.server.status.get(self.path, 404) if isinstance(self.server.status, dict) else self.server.status
        self.send_response(status)
        if status == 307:
            self.send_header('Location', '/never-follow')
        self.end_headers()
        if status != 200:
            self.wfile.write(b'provider-private-details')
        elif self.path.endswith('/chat/completions'):
            self.wfile.write(b'{"choices":[{"message":{"role":"assistant","content":"OK"}}]}')
        elif self.path.endswith('/responses'):
            self.wfile.write(b'{"object":"response","status":"completed","output":[]}')
        elif self.path.endswith('/messages'):
            self.wfile.write(b'{"type":"message","role":"assistant","content":[]}')
        else:
            self.wfile.write(b'{}')


class ConnectionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.project = self.root / 'checkout'
        self.project.mkdir()
        self.env = self.enterContext(patch.dict(os.environ, {
            'XDG_CONFIG_HOME': str(self.root / 'config'), 'XDG_STATE_HOME': str(self.root / 'state'),
        }))
        self.settings = Settings(self.project)
        self.service = WorkbenchConnections(self.settings)
        self.which = self.enterContext(patch('backend.harness_config.shutil.which',
                                            side_effect=lambda command: sys.executable if command == 'codex' else None))
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Provider)
        self.server.seen, self.server.status = [], 200
        thread = threading.Thread(target=self.server.serve_forever, kwargs={'poll_interval': 0.01}, daemon=True)
        thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.url = 'http://127.0.0.1:' + str(self.server.server_port) + '/v1'
        self.payload = dict(harness='codex', protocol='responses', base_url=self.url,
                            model='test-model', api_key='test-only-credential')

    def test_first_run_discovery_and_protocol_probe(self):
        view = self.service.view()
        self.assertIsNone(view['default_profile'])
        self.assertEqual([row['id'] for row in view['clis'] if row['installed']], ['codex'])
        self.which.side_effect = lambda command: sys.executable
        cases = [('codex', 'responses', '/v1/responses'), ('claude', 'anthropic', '/v1/messages'),
                 ('opencode', 'anthropic', '/v1/messages'), ('deepseek', 'chat_completions', '/v1/chat/completions')]
        for harness, protocol, path in cases:
            with self.subTest(harness=harness):
                result = self.service.test(dict(self.payload, harness=harness, protocol=protocol))
                self.assertTrue(result['tested'])
                seen, bearer, api_key, body = self.server.seen[-1]
                self.assertEqual(seen, path)
                self.assertEqual(api_key or bearer.removeprefix('Bearer '), self.payload['api_key'])
                self.assertEqual(body['model'], self.payload['model'])
        self.assertFalse(self.settings.web_path.exists())

    def test_rejects_redirects_and_sanitizes_provider_errors(self):
        expected = {
            307: 'Use the final provider endpoint. Redirects are disabled.',
            401: 'Authentication failed (HTTP 401). Check that this API key was issued for the configured endpoint.',
            402: "Payment required (HTTP 402). Check the provider account's billing status or available balance.",
            403: 'Access denied (HTTP 403). The request was refused. Check provider access and network restrictions.',
            429: 'The provider rate limit or quota was reached.',
            503: 'The provider rejected the test. Check the endpoint, model and protocol.',
        }
        for status, message in expected.items():
            self.server.status = status
            with self.subTest(status=status):
                with self.assertRaises(ConnectionSettingsError) as caught:
                    self.service.test(self.payload)
                self.assertEqual(str(caught.exception), message)
                self.assertNotIn(self.payload['api_key'], str(caught.exception))
                self.assertNotIn('provider-private-details', str(caught.exception))
        self.assertEqual([x[0] for x in self.server.seen], ['/v1/responses'] * len(expected))

    def test_api_setup_uses_first_model_and_falls_back_to_same_endpoint_chat(self):
        self.which.side_effect = lambda command: sys.executable
        self.server.status = {'/v1/chat/completions': 200, '/v1/messages': 403}
        payload = dict(base_url=self.url, api_key=self.payload['api_key'], models=['model-a', 'model-b'])
        result = self.service.test(payload)
        self.assertTrue(result['tested'])
        self.assertEqual([row[0] for row in self.server.seen], ['/v1/responses', '/v1/chat/completions', '/v1/messages'])
        self.assertEqual({row[3]['model'] for row in self.server.seen}, {'model-a'})
        self.assertFalse(self.settings.web_path.exists())
        for models in ([], ['duplicate','duplicate'], 'model', ['a\nb']):
            with self.subTest(models=models), self.assertRaises(ConnectionSettingsError):
                self.service.test(dict(payload, models=models))
        self.server.seen.clear()
        self.server.status = 401
        with self.assertRaisesRegex(ConnectionSettingsError, '401'):
            self.service.test(payload)
        self.assertEqual(len(self.server.seen), 1)

    def test_legacy_record_shares_only_its_verified_route_and_preserves_bound_id(self):
        self.which.side_effect = lambda command: sys.executable
        self.settings.web_path.parent.mkdir(parents=True)
        self.settings.web_path.write_text(json.dumps(dict(default_profile='workbench-old', profiles={
            'workbench-old':dict(self.payload, executable=sys.executable)})))
        before = self.settings.web_path.read_bytes()
        view = self.service.view()
        self.assertEqual(view['connection']['models'], ['test-model'])
        self.assertEqual({r['harness'] for r in view['profiles']}, {'codex','opencode','deepseek'})
        for row in view['profiles']:
            _, profile = self.settings.profile(row['id'])
            self.assertEqual((profile['protocol'],profile['base_url']), ('responses',self.url))
        self.assertEqual(self.settings.profile('workbench-old')[1]['executable'], sys.executable)
        self.assertEqual(before, self.settings.web_path.read_bytes())
        self.assertFalse(self.server.seen)

    def test_moved_cli_uses_same_install_for_listing_and_selection(self):
        self.which.side_effect = lambda command: sys.executable if command in ('codex', 'opencode') else None
        missing = str(self.root / 'previous-install')
        legacy = dict(self.payload, executable=missing)
        current = dict(harness='codex', models=['model-a', 'model-b'], base_url=self.url,
                       api_key=self.payload['api_key'], routes={'responses': self.url + '/responses'},
                       executables={'codex': missing, 'opencode': missing})
        self.settings.web_path.parent.mkdir(parents=True)
        for record in (current, legacy):
            with self.subTest(models=record.get('models')):
                store = dict(default_profile='workbench-active', profiles={
                    'workbench-active': record, 'workbench-retired': record})
                self.settings.web_path.write_text(json.dumps(store))
                catalog = self.settings.profiles()
                self.assertEqual(catalog['default_profile'], 'workbench-active')
                self.assertEqual({row['harness'] for row in catalog['profiles']}, {'codex', 'opencode'})
                for row in catalog['profiles']:
                    self.assertTrue(row['available'])
                    identifier, selected = self.settings.profile(row['id'])
                    self.assertEqual(identifier, row['id'])
                    self.assertEqual(Path(selected['executable']).resolve(), Path(row['executable']).resolve())
                self.assertEqual(self.settings.profile('workbench-retired')[1]['executable'], missing)
                self.assertEqual(json.loads(self.settings.web_path.read_text()), store)
        self.assertFalse(self.server.seen)

    def test_connection_test_does_not_require_an_installed_cli(self):
        self.which.side_effect = lambda command: None
        self.assertFalse(any(item['installed'] for item in self.service.view()['clis']))
        result = self.service.test(dict(base_url=self.url, api_key=self.payload['api_key'], models=['model-a']))
        self.assertTrue(result['tested'])
        self.assertEqual([row[0] for row in self.server.seen], ['/v1/responses','/v1/messages'])

    @unittest.skipUnless(os.name == 'posix', 'Linux workbench private store')
    def test_single_api_multiple_models_and_adapters_survive_restart_and_rotation(self):
        self.which.side_effect = lambda command: sys.executable
        payload = dict(base_url=self.url, api_key=self.payload['api_key'], models=['model-a','model-b'])
        first = self.service.save({'test_id':self.service.test(payload)['test_id']})
        self.assertEqual(len(first['profiles']), 8)
        self.assertEqual(first['connection']['models'], payload['models'])
        self.assertNotIn(payload['api_key'], json.dumps(first))
        self.assertEqual(self.settings.web_path.read_text().count(payload['api_key']), 1)
        self.assertEqual(WorkbenchConnections(Settings(self.project)).view(),first)
        variants = {}
        for item in first['profiles']:
            _, profile = self.settings.profile(item['id'])
            variants[item['id']] = profile
            self.assertEqual(profile['api_key'], payload['api_key'])
            self.assertEqual(profile['base_url'], self.url.removesuffix('/v1') if item['harness']=='claude' else self.url)
            self.assertEqual(profile['protocol'], 'anthropic' if item['harness']=='claude' else 'responses')
        self.assertEqual([row[0] for row in self.server.seen], ['/v1/responses','/v1/messages'])
        changed = dict(payload, api_key='', models=['model-c'])
        with self.assertRaisesRegex(ConnectionSettingsError, 'Enter an API key'):
            self.service.test(dict(changed, base_url=self.url+'/new'))
        second = self.service.save({'test_id':self.service.test(changed)['test_id']})
        self.assertEqual(len(second['profiles']),4)
        for identifier, profile in variants.items():
            self.assertEqual(self.settings.profile(identifier)[1], profile)

    def test_client_cannot_supply_an_executable_or_an_incompatible_protocol(self):
        for fields in ({'executable': sys.executable}, {'harness':'opencode'},
                       {'protocol':'chat_completions'}, {'base_url':'http://provider.example/v1'},
                       {'base_url':'https://user:pw@provider.example/v1'}):
            with self.subTest(fields=fields), self.assertRaises(ConnectionSettingsError):
                self.service.test(dict(self.payload, **fields))
        self.assertFalse(self.server.seen)

    def test_file_profile_works_with_config_home_inside_checkout(self):
        with patch.dict(os.environ, {'XDG_CONFIG_HOME': str(self.project / 'xdg'), 'W_TEST_TOKEN': 'file-only'}):
            settings = Settings(self.project)
            settings.path.parent.mkdir(parents=True)
            settings.path.write_text(json.dumps({'output_root': str(self.root / 'outputs'), 'profiles': {
                'legacy': {'model': 'legacy', 'base_url': self.url, 'api_key_env': 'W_TEST_TOKEN',
                           'harness': 'codex', 'executable': sys.executable}}}))
            self.assertEqual(settings.profile()[0], 'legacy')
            self.assertEqual(settings.profiles()['default_profile'], 'legacy')
            service = WorkbenchConnections(settings)
            self.assertEqual(service.view()['default_profile'], 'legacy')
            with self.assertRaisesRegex(ConnectionSettingsError, 'outside the checkout'):
                service.test(self.payload)
            with self.assertRaisesRegex(ConnectionSettingsError, 'outside the checkout'):
                service.disable()
            self.assertFalse(self.server.seen)
            with patch('backend.workbench_connections._probe'):
                ticket = self.service.test(self.payload)
            with patch.object(self.settings, 'web_path', settings.web_path):
                with self.assertRaisesRegex(ConnectionSettingsError, 'outside the checkout'):
                    self.service.save({'test_id': ticket['test_id']})
            self.assertFalse(settings.web_path.parent.exists())
            settings.web_path.parent.mkdir(parents=True)
            settings.web_path.write_text('unreadable as JSON')
            with self.assertRaisesRegex(ValueError, 'outside the checkout'):
                settings.web_store()

    @unittest.skipUnless(os.name == 'posix', 'Linux workbench private store')
    def test_first_save_is_restartable_and_separate_from_legacy_credentials(self):
        ticket = self.service.test(self.payload)
        view = self.service.save({'test_id':ticket['test_id']})
        restored = Settings(self.project)
        name, profile = restored.profile()
        self.assertEqual(name, view['default_profile'])
        self.assertEqual(profile['api_key'], self.payload['api_key'])
        self.assertEqual(profile['executable'], str(Path(sys.executable).resolve()))
        self.assertNotIn(self.payload['api_key'], json.dumps(view))
        self.assertNotIn(self.payload['api_key'], json.dumps(restored.load()))
        self.assertEqual(restored.web_path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(restored.web_path.parent.stat().st_mode & 0o777, 0o700)
        self.assertFalse(restored.path.exists())
        self.assertIn(restored.web_path.parent, restored.private_paths())
        self.assertEqual(WorkbenchConnections(restored).view(), view)
        keyless = dict(self.payload, api_key='')
        self.assertTrue(self.service.test(keyless)['tested'])
        with self.assertRaisesRegex(ConnectionSettingsError, 'Enter an API key'):
            self.service.test(dict(keyless, base_url=self.url + '/other'))
        with self.assertRaisesRegex(ConnectionSettingsError, 'default'):
            self.service.disable()

    @unittest.skipUnless(os.name == 'posix', 'Linux workbench private store')
    def test_keeps_bound_profiles_and_rejects_superseded_tests(self):
        self.settings.path.parent.mkdir(parents=True)
        self.settings.path.write_text(json.dumps({'output_root':str(self.root / 'outputs'), 'default_profile':'legacy',
            'profiles':{'legacy':{'model':'legacy-model','base_url':self.url, 'api_key_env':'W_TEST_TOKEN',
                                 'harness':'codex', 'executable':sys.executable}}}))
        self.enterContext(patch.dict(os.environ, {'W_TEST_TOKEN':'legacy-only'}))
        before = self.settings.path.read_bytes()
        self.assertEqual(self.service.view()['default_profile'], 'legacy')
        with self.assertRaisesRegex(ConnectionSettingsError, 'Enter an API key'):
            self.service.test(dict(self.payload, api_key=''))
        ticket = self.service.test(self.payload)
        competing = self.service.test(dict(self.payload, model='model-two'))
        first = self.service.save({'test_id':ticket['test_id']})['default_profile']
        from backend.chat_bridge import HarnessSession
        def session(key):
            return HarnessSession(self.project, self.settings.shared_config, self.root / 'runtime',
                                  self.settings.path, None, key)
        old_session = session('first')
        old_session.state_path.parent.mkdir(parents=True)
        old_session.state_path.write_text(json.dumps({'profile':first, 'messages':[]}))
        with self.assertRaisesRegex(ConnectionSettingsError, 'changed'):
            self.service.save({'test_id':competing['test_id']})
        ticket = self.service.test(dict(self.payload, api_key='test-rotated-credential'))
        second = self.service.save({'test_id':ticket['test_id']})['default_profile']
        self.assertNotEqual(first, second)
        self.assertEqual(self.settings.profile(first)[1]['api_key'], self.payload['api_key'])
        self.assertEqual(self.settings.profile(second)[1]['api_key'], 'test-rotated-credential')
        self.assertEqual([row['id'] for row in self.service.view()['profiles']], [second])
        self.assertEqual(self.settings.profile('legacy')[1]['api_key'], 'legacy-only')
        self.assertEqual(old_session.snapshot()['selected_profile'], first)
        self.assertEqual(session('fresh').snapshot()['selected_profile'], second)
        self.assertEqual(self.service.disable()['default_profile'], 'legacy')
        self.assertEqual(self.settings.profile()[1]['api_key'], 'legacy-only')
        self.assertEqual([row['id'] for row in self.settings.profiles()['profiles']], ['legacy'])
        self.assertEqual(old_session.snapshot()['selected_profile'], first)
        self.assertEqual(self.settings.path.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
