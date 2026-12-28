"""The local model list remains available without a task submission endpoint."""
import http.client
from http.server import ThreadingHTTPServer
import json
from types import SimpleNamespace
from unittest.mock import Mock
import threading
import unittest

from server import Handler
from backend.workbench_connections import ConnectionSettingsError


class HarnessHttpTests(unittest.TestCase):
    def setUp(self):
        self.profiles = Mock(return_value={'profiles': [{'id': 'custom', 'harness': 'codex'}]})
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.server.app = SimpleNamespace(harness=SimpleNamespace(profiles=self.profiles))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def request(self, method, path, value=None, *, raw=None, headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        request_headers = {'Content-Type': 'application/json'}
        request_headers.update(headers or {})
        body = raw if raw is not None else (json.dumps(value).encode() if value is not None else None)
        conn.request(method, path, body=body, headers=request_headers)
        response = conn.getresponse()
        data = json.loads(response.read())
        status = response.status
        conn.close()
        return status, data

    def test_profiles_are_available_and_retired_routes_are_unknown(self):
        status, profiles = self.request('GET', '/api/harnesses')
        self.assertEqual(status, 200)
        self.assertEqual(profiles['profiles'][0]['harness'], 'codex')
        root = '/api/agent-runs'
        run = root + '/' + 'a' * 32
        for method, path in [('GET', root), ('GET', run), ('POST', root), ('POST', run + '/stop'),
                             ('POST', run + '/accept'), ('POST', '/api/harnesses')]:
            with self.subTest(method=method, path=path):
                self.assertEqual(self.request(method, path, {})[0], 404)
        self.profiles.assert_called_once_with()

    def test_localhost_and_origin_are_checked_before_access(self):
        for headers in ({'Host': 'malicious.example'}, {'Origin': 'https://malicious.example'}):
            self.assertEqual(self.request('GET', '/api/harnesses', headers=headers)[0], 403)
        self.assertEqual(self.request('GET', '/api/harnesses?api_key=private')[0], 400)
        self.profiles.assert_not_called()

    def test_profile_errors_do_not_expose_secrets(self):
        for error, expected in [(ValueError, 400), (RuntimeError, 500)]:
            self.profiles.side_effect = error('secret-token-from-provider')
            status, data = self.request('GET', '/api/harnesses')
            self.assertEqual(status, expected)
            self.assertNotIn('secret-token', json.dumps(data))

    def test_settings_work_before_selecting_a_basin(self):
        connection = Mock()
        connection.view.return_value = {'installed': [], 'configured': False}
        connection.test.return_value = {'tested': True, 'test_id': 'temporary'}
        connection.save.return_value = {'configured': True}
        connection.disable.return_value = {'configured': False}
        self.server.app.model_connections = connection
        route = '/api/settings/connection'
        self.assertEqual(self.request('GET', route), (200, connection.view.return_value))
        data = {'api_key': 'private-test-marker'}
        self.assertEqual(self.request('POST', route + '/test', data), (200, connection.test.return_value))
        connection.test.assert_called_once_with(data)
        self.assertEqual(self.request('POST', route + '/save', {'test_id': 'temporary'})[0], 200)
        self.assertEqual(self.request('POST', route + '/disable', {})[0], 200)
        self.assertEqual(self.request('POST', route + '/disable', data)[0], 400)
        connection.disable.assert_called_once_with()

    def test_settings_reject_cross_origin_and_redact_unexpected_errors(self):
        connection = Mock()
        self.server.app.model_connections = connection
        route = '/api/settings/connection/test'
        for headers in ({'Origin': 'https://other.example'}, {'Host': 'other.example'}):
            self.assertEqual(self.request('POST', route, {}, headers=headers)[0], 403)
        self.assertEqual(self.request('POST', route, {}, headers={'Content-Type': 'text/plain'})[0], 415)
        self.assertEqual(self.request('POST', route, raw='[')[0], 400)
        connection.test.assert_not_called()
        connection.test.side_effect = RuntimeError('private-test-marker')
        status, data = self.request('POST', route, {})
        self.assertEqual(status, 500)
        self.assertNotIn('private-test-marker', json.dumps(data))
        connection.test.side_effect = ConnectionSettingsError('Credential rejected.')
        self.assertEqual(self.request('POST', route, {}), (400, {'error': 'Credential rejected.'}))

    def test_offline_guide_routes_allow_only_registered_pages(self):
        root = '/api/settings/guides'
        status, index = self.request('GET', root)
        self.assertEqual(status, 200)
        self.assertIn('blumenau', [row['id'] for row in index['topics']])
        status, page = self.request('GET', root + '/blumenau')
        self.assertEqual(status, 200)
        self.assertIn('BLUMENAU', page['html'])
        self.assertEqual(self.request('GET', root + '/config/harness/shared.local.toml')[0], 404)
        self.assertEqual(self.request('GET', root + '?path=anything')[0], 400)


if __name__ == '__main__':
    unittest.main()
