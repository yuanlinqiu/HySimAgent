"""On-demand GRDC coverage and catalogue identity, using only synthetic files."""
import csv
import http.client
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import server  # Select this interpreter's GIS runtime before source imports.
from backend.grdc import GrdcLayer, _observation_summary
from backend.spatial import SpatialService
from rvic_route_prep.grdc_temporal import read_daily
from backend.stations import selection


class GrdcObservationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='vic-grdc-observation-')
        self.root = Path(self.temp.name)
        self.data = self.root / 'GRDC'
        (self.data / 'index').mkdir(parents=True)
        self.catalog = self.data / 'index/stations.csv'
        self.daily = self.data / 'daily.txt'
        self.catalogue()
        self.write_daily()
        self.layer = GrdcLayer(self.catalog)
        _observation_summary.cache_clear()
        self.app = server.App.__new__(server.App)
        store = SimpleNamespace(config={'grdc_stations': self.catalog}, cache=self.root/'cache')
        self.app.spatial = SpatialService(store, self.root/'workflow.json')
        self.app.grdc = self.app.spatial.grdc
        self.app.jobs = {}
        self.app.jobs_lock = threading.Lock()
        self.app.save_job = Mock()
        self.app.executor = Mock()
        self.http = ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
        self.http.app = self.app
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def tearDown(self):
        self.http.shutdown()
        self.http.server_close()
        _observation_summary.cache_clear()
        self.temp.cleanup()

    def catalogue(self, daily_path='daily.txt'):
        with self.catalog.open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['grdc_no', 'station_name', 'river_name', 'country', 'longitude',
                             'latitude', 'catchment_area_km2', 'daily_path', 'metadata_conflict'])
            writer.writerow(['123', 'Fixture', 'River', 'Country', 35.5, 9.2, 100, daily_path, 0])

    def write_daily(self, station_id='123', rows=None):
        if rows is None:
            rows = [('2000-02-28', '0'), ('2000-03-01', '2'), ('2000-03-02', '-999'), ('2000-03-04', '5')]
        self.daily.write_text(f'# GRDC-No.: {station_id}\n# Data Set Content: MEAN DAILY DISCHARGE (Q)\n'
            '# Unit of measure: m3/s\n# missing values are indicated by -999\n'
            'YYYY-MM-DD; hh:mm; Value\n' + ''.join(f'{day}; --:--; {value}\n' for day, value in rows))

    def request(self, method='GET', path='/api/grdc/123/observations', value=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.http.server_port, timeout=5)
        conn.request(method, path, json.dumps(value) if value is not None else None,
                     {'Content-Type': 'application/json'})
        response = conn.getresponse()
        status, data = response.status, json.loads(response.read())
        conn.close()
        return status, data

    def assert_private(self, value):
        encoded = json.dumps(value)
        self.assertNotIn(str(self.root), encoded)
        self.assertNotIn('daily_path', encoded)
        self.assertNotIn('records', value)

    def test_coverage_includes_absent_calendar_days_and_zero_is_valid(self):
        status, result = self.request()
        self.assertEqual(status, 200)
        self.assertEqual(result['status'], 'ready')
        self.assertEqual((result['start'], result['end']), ('2000-02-28', '2000-03-04'))
        self.assertEqual((result['total'], result['valid'], result['fraction']), (6, 3, .5))
        self.assertEqual((result['valid_start'], result['valid_end']), ('2000-02-28', '2000-03-04'))
        self.assert_private(result)

    def test_all_missing_and_empty_series_have_no_valid_period(self):
        self.write_daily(rows=[('2000-02-28', '-999'), ('2000-03-01', '')])
        result = self.layer.observations('123')
        self.assertEqual((result['status'], result['total'], result['valid'], result['fraction']), ('unavailable', 3, 0, 0))
        self.assertIsNone(result['valid_start'])
        self.write_daily(rows=[])
        result = self.layer.observations('123')
        self.assertEqual((result['status'], result['total'], result['valid'], result['fraction']), ('unavailable', 0, 0, None))

    def test_mismatched_identity_unknown_station_and_missing_file_are_unavailable(self):
        self.write_daily(station_id='456')
        for station_id in ('123', '999'):
            result = self.layer.observations(station_id)
            self.assertEqual(result['status'], 'unavailable')
            self.assert_private(result)
        self.daily.unlink()
        result = self.layer.observations('123')
        self.assertEqual(result['status'], 'unavailable')
        self.assert_private(result)
        self.assertEqual(self.request(path='/api/grdc/not-a-number/observations')[0], 400)

    def test_catalogue_traversal_and_symlink_cannot_read_outside_data_root(self):
        outside = self.root / 'outside.txt'
        outside.write_text(self.daily.read_text())
        linked = self.data / 'link.txt'
        linked.symlink_to(outside)
        with patch('rvic_route_prep.grdc_temporal.read_daily') as parser:
            for path in ('../outside.txt', str(outside), 'link.txt'):
                self.catalogue(path)
                result = self.layer.observations('123')
                self.assertEqual(result['status'], 'unavailable')
                self.assert_private(result)
            parser.assert_not_called()

    def test_viewport_remains_catalogue_only_and_summary_cache_refreshes(self):
        with patch('rvic_route_prep.grdc_temporal.read_daily', wraps=read_daily) as parser:
            for zoom in (3, 8):
                points = self.layer.viewport([35, 9, 36, 10], zoom)
                self.assertEqual(len(points['features']), 1)
                self.assert_private(points)
            parser.assert_not_called()
            self.assertEqual(self.layer.observations('123')['valid'], 3)
            self.assertEqual(self.layer.observations('123')['valid'], 3)
            self.assertEqual(parser.call_count, 1)
            self.write_daily(rows=[('2000-02-28', '0')])
            self.assertEqual(self.layer.observations('123')['valid'], 1)
            self.assertEqual(parser.call_count, 2)

    def test_grdc_selection_is_bound_to_catalogue_coordinates_before_queueing(self):
        point = dict(longitude=35.5, latitude=9.2, name='Fixture', snap_radius_m=300,
                     minimum_channel_area_km2=1, grdc_station_id='123')
        self.assertEqual(selection(point)['grdc_station_id'], '123')
        for changed in (dict(point, longitude=35.6), dict(point, latitude=9.3),
                        dict(point, grdc_station_id='999'), dict(point, grdc_station_id=123)):
            status, _ = self.request('POST', '/api/delineate', dict(comid=17042505, point=changed))
            self.assertEqual(status, 400)
        self.assertEqual(self.app.jobs, {})
        self.app.executor.submit.assert_not_called()
        status, payload = self.request('POST', '/api/delineate', dict(comid=17042505, point=point))
        self.assertEqual(status, 202)
        self.assertEqual(self.app.jobs[payload['job_id']]['point']['grdc_station_id'], '123')
        self.app.executor.submit.assert_called_once()

    def test_observation_failure_does_not_expose_filesystem_path(self):
        with patch('backend.grdc._observation_summary', side_effect=PermissionError(13, 'Permission denied', str(self.daily))):
            status, result = self.request()
        self.assertEqual(status, 200)
        self.assertEqual(result['status'], 'unavailable')
        self.assert_private(result)


if __name__ == '__main__':
    unittest.main()
