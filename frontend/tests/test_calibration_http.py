"""Observation HTTP boundaries without model execution or real observations."""
from copy import deepcopy
import http.client
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.parse import quote

from calibration_api import check_configuration, observation_files
from backend.codex_bridge import write_private
from conversations import Conversations
from server import App, Handler
from backend.workflow import BasinWorkflow
from .test_workflow import Store


class CalibrationHttpTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='vic-calibration-http-')
        self.root = Path(self.temp.name)
        self.data = self.root / 'observations'
        self.data.mkdir()
        self.settings = self.root / 'workflow.json'
        write_private(self.settings, dict(enabled=True, calibration=dict(observation_roots=[str(self.data)])))
        self.key, self.other = 'a' * 32, 'b' * 32
        self.station = dict(station_id='CUSTOM_A', longitude=35.5, latitude=9.2,
                            extraction_mode='merit', model_domain={'comid': 17042505})
        self.app = App.__new__(App)
        self.app.jobs = {key: dict(id=key, comid=17042505, status='completed',
            result=dict(report=dict(station=dict(self.station, station_id='CUSTOM_A' if key == self.key else 'CUSTOM_B'))))
            for key in (self.key, self.other)}
        self.app.workflow = BasinWorkflow(Store(), self.root / 'cache', self.settings)
        self.app.chat = Conversations(self.app, self.root, self.root / 'absent.toml', self.root / 'chat')
        self.configuration = dict(task_name='测试率定', purpose='calibration',
            basin=dict(comid=17042505, selection_job_id=self.key, station=self.station),
            period=dict(start='2000-01-01', end='2002-12-31'), calibration=dict(
                observation_source='custom', observation_path=str(self.data / 'flow.csv'),
                calibration_start='2001-01-01', calibration_end='2001-12-31',
                validation_start='2002-01-01', validation_end='2002-12-31', max_evaluations=50))
        self.checked = dict(status='ready', items=[dict(label='流量数据', status='ready', detail='可用')],
                            observation=dict(path=str(self.data/'flow.csv'), sha256='fixture'))
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.server.app = self.app
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.app.chat.close()
        self.temp.cleanup()

    def request(self, method, endpoint, value=None, origin=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        headers = {'Content-Type': 'application/json'}
        if origin:
            headers['Origin'] = origin
        conn.request(method, endpoint, json.dumps(value) if value is not None else None, headers)
        response = conn.getresponse()
        data, status = json.loads(response.read()), response.status
        conn.close()
        return status, data

    def test_check_requires_exact_record_and_station_and_does_not_save(self):
        endpoint = f'/api/jobs/{self.key}/calibration-check'
        with patch('backend.calibration_support.check_observations', return_value=self.checked) as check:
            self.assertEqual(self.request('POST', endpoint, {'configuration': self.configuration}), (200, self.checked))
            self.assertEqual(check.call_args.kwargs['station'], self.station)
            self.assertIsNone(self.app.chat.configuration(self.key)['configuration'])
            check.reset_mock()
            changed = deepcopy(self.configuration)
            changed['basin']['selection_job_id'] = self.other
            self.assertEqual(self.request('POST', endpoint, {'configuration': changed})[0], 400)
            changed = deepcopy(self.configuration)
            changed['basin']['station']['longitude'] += 1
            self.assertEqual(self.request('POST', endpoint, {'configuration': changed})[0], 400)
            self.assertEqual(self.request('POST', endpoint, {'configuration': self.configuration, 'command': 'x'})[0], 400)
            self.assertEqual(self.request('POST', endpoint, {'configuration': self.configuration}, 'https://outside.invalid')[0], 403)
            self.app.jobs[self.key]['archived'] = True
            self.assertEqual(self.request('POST', endpoint, {'configuration': self.configuration})[0], 400)
            check.assert_not_called()

    def test_health_exposes_chat_status_and_calibration_settings(self):
        self.app.store = SimpleNamespace(pairs=[], status='ready')
        self.app.config = {'initial_view': {}}
        self.app.grdc = SimpleNamespace(path=None)
        status, value = self.request('GET', '/api/health')
        self.assertIsNone(value['example_simulation_period'])
        self.assertEqual(value['example_single_axis_grids'], {})
        self.app.config['example_single_axis_grids'] = {'123': [1, 3], '456': [2, 1]}
        self.assertEqual(self.request('GET', '/api/health')[1]['example_single_axis_grids'],
                         self.app.config['example_single_axis_grids'])
        self.app.config['example_simulation_period'] = {'start': '2010-01-01', 'end': '2010-03-01'}
        self.assertEqual(self.request('GET', '/api/health')[1]['example_simulation_period'],
                         self.app.config['example_simulation_period'])
        self.assertFalse(value['grdc_layer_available'])
        self.app.grdc.path = self.root / 'station-catalog.csv'
        self.app.grdc.path.touch()
        self.assertTrue(self.request('GET', '/api/health')[1]['grdc_layer_available'])
        self.assertEqual(value['point_defaults']['snap_radius_m'], 5000)
        self.assertEqual(value['reach_search_radius_m'], 5000)
        self.assertEqual(status, 200)
        self.assertFalse(value['chat_connected'])
        settings = value['calibration_settings']
        self.assertEqual(settings['algorithm'], 'cmaes')
        self.assertEqual(settings['max_evaluations'], 50)
        self.assertEqual(settings['algorithms'], {
            'cmaes': {'label': 'CMA-ES', 'initial_population_size': 9, 'minimum_evaluations': 1},
            'sceua': {'label': 'SCE-UA', 'initial_population_size': 39, 'minimum_evaluations': 39},
        })
        self.assertEqual(settings['candidate_parallelism']['default_workers'], 1)
        self.assertEqual(settings['candidate_parallelism']['minimum'], 1)
        self.assertEqual(settings['max_evaluations_limit'], 100000)
        self.assertEqual(settings['minimum_valid_fraction'], {'default': .6, 'exclusiveMinimum': 0, 'maximum': 1})

    def test_unavailable_observations_block_save_without_changing_revision(self):
        endpoint = f'/api/jobs/{self.key}/configuration'
        blocked = dict(status='blocked', items=[dict(label='流量数据', status='blocked', detail='缺少文件')])
        with patch('backend.calibration_support.check_observations', return_value=blocked):
            status, value = self.request('POST', endpoint, {'configuration': self.configuration, 'revision': 0})
            self.assertEqual(status, 400)
            self.assertIn('缺少文件', value['error'])
            self.assertEqual(self.app.chat.configuration(self.key), {'revision': 0, 'configuration': None})
        with patch('backend.calibration_support.check_observations', return_value=self.checked):
            status, value = self.request('POST', endpoint, {'configuration': self.configuration, 'revision': 0})
            self.assertEqual(status, 200)
            self.assertEqual(value['revision'], 1)
            self.assertEqual(value['configuration']['purpose'], 'calibration')
            self.assertEqual(value['configuration']['calibration']['algorithm'], 'cmaes')
            self.assertEqual(self.request('POST', endpoint, {'configuration': self.configuration, 'revision': 0})[0], 400)

    def test_parallel_resource_configuration_round_trips_for_both_algorithms(self):
        endpoint = f'/api/jobs/{self.key}/configuration'
        for revision, algorithm in enumerate(('cmaes', 'sceua')):
            with self.subTest(algorithm=algorithm):
                calibration = self.configuration['calibration']
                calibration.update(algorithm=algorithm, candidate_workers=3, model_threads=2, max_total_cores=8)
                with patch('backend.calibration_support.check_observations', return_value=self.checked):
                    status, saved = self.request('POST', endpoint, {'configuration': self.configuration, 'revision': revision})
                self.assertEqual(status, 200)
                self.assertEqual(self.request('GET', endpoint), (200, saved))
                normalized = saved['configuration']['calibration']
                self.assertEqual(normalized['algorithm'], algorithm)
                for field in ('candidate_workers', 'model_threads', 'max_total_cores'):
                    self.assertEqual(normalized[field], calibration[field])

    def test_observation_fraction_survives_save_and_reload_without_quantization(self):
        endpoint = f'/api/jobs/{self.key}/configuration'
        with patch('backend.calibration_support.check_observations', return_value=self.checked):
            for revision, fraction in enumerate((.625, .005, 1)):
                self.configuration['calibration']['minimum_valid_fraction'] = fraction
                status, saved = self.request('POST', endpoint, {'configuration': self.configuration, 'revision': revision})
                self.assertEqual(status, 200, saved)
                self.assertEqual(saved['configuration']['calibration']['minimum_valid_fraction'], fraction)
                self.assertEqual(self.request('GET', endpoint), (200, saved))
            for invalid in (0, -.1, 1.001, True, '0.625', None):
                self.configuration['calibration']['minimum_valid_fraction'] = invalid
                status, error = self.request('POST', endpoint, {'configuration': self.configuration, 'revision': 3})
                self.assertEqual(status, 400, error)
                self.assertIn('minimum valid observation fraction', error['error'])

    def test_picker_exposes_only_regular_csv_and_directories_inside_roots(self):
        (self.data / 'flow.CSV').write_text('fixture')
        (self.data / 'notes.txt').write_text('private')
        (self.data / '.hidden.csv').write_text('private')
        (self.data / 'folder').mkdir()
        (self.data / 'linked.csv').symlink_to(self.data / 'flow.CSV')
        endpoint = f'/api/jobs/{self.key}/observation-files'
        status, value = self.request('GET', endpoint)
        self.assertEqual(status, 200)
        self.assertEqual([row['name'] for row in value['entries']], ['folder', 'flow.CSV'])
        self.assertIsNone(value['parent'])
        for path in (self.root, self.data / '..', self.data / '.private', Path('relative')):
            self.assertEqual(self.request('GET', endpoint + '?path=' + quote(str(path)))[0], 400)
        (self.data / 'outside').symlink_to(self.root, target_is_directory=True)
        self.assertEqual(self.request('GET', endpoint + '?path=' + quote(str(self.data / 'outside')))[0], 400)
        self.app.jobs[self.key]['archived'] = True
        self.assertEqual(self.request('GET', endpoint)[0], 404)

    def test_picker_cannot_enter_hidden_directory_via_public_symlink(self):
        hidden = self.data / '.private'
        hidden.mkdir()
        (hidden / 'private.csv').write_text('private')
        link = self.data / 'public-link'
        link.symlink_to(hidden, target_is_directory=True)
        with self.assertRaises(ValueError):
            observation_files(self.app, self.key, str(link))

    def test_malformed_basin_is_a_validation_error(self):
        for basin in (None, [], 'invalid'):
            changed = dict(self.configuration, basin=basin)
            with self.subTest(basin=basin), self.assertRaises(ValueError):
                check_configuration(self.app, self.key, changed)


if __name__ == '__main__':
    unittest.main()
