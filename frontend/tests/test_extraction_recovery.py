"""Saved extraction jobs recover their current selection after a service restart."""
import gzip
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from server import App, QueryError
from backend.spatial import SpatialService


class PendingExecutor:
    def __init__(self, **kwargs):
        self.pending = []

    def submit(self, function, *args):
        self.pending.append((function, args))

    def drain(self):
        while self.pending:
            function, args = self.pending.pop(0)
            function(*args)


class ExtractionRecoveryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='vic-extraction-recovery-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root/'workflow.json').write_text('{}')
        self.cache = self.root / 'cache'
        (self.cache / 'jobs').mkdir(parents=True)
        self.point = dict(longitude=1., latitude=2., name='station',
                          snap_radius_m=1000, minimum_channel_area_km2=1)

    def save(self, key, **fields):
        value = dict(id=key, comid=17042505, status='queued', created=1.)
        value.update(fields)
        with gzip.open(self.cache/'jobs'/f'{key}.json.gz', 'wt') as stream:
            json.dump(value, stream)
        return value

    def start(self):
        store = SimpleNamespace(cache=self.cache, upstream=Mock(return_value={'report': {}}), config={})
        points = SimpleNamespace(extract=Mock(side_effect=lambda *args: {'report': {'extraction_mode': args[-2]}}))
        spatial = SimpleNamespace(stations=points, grdc=Mock())
        spatial.validate_selection = SpatialService(
            store, self.root/'workflow.json').validate_selection

        def extract(key, comid, point, progress, mode, outlet):
            spatial.validate_selection(point, mode, outlet)
            if point is None:
                return dict(store.upstream(comid, progress), report={'extraction_mode': mode})
            return points.extract(key, comid, point, progress, mode, outlet)

        spatial.extract = Mock(side_effect=extract)
        with patch('server.MeritStore', return_value=store), \
             patch('server.BasinWorkflow', return_value=SimpleNamespace(config_path=self.root/'workflow.json')), \
             patch('server.SpatialService', return_value=spatial), patch('server.Conversations'), \
             patch('server.ThreadPoolExecutor', PendingExecutor):
            return App({}, cache=self.cache)

    def test_archived_and_completed_records_are_not_restarted_or_rewritten(self):
        self.save('b' * 32, point=self.point, extraction_mode='d8', outlet_mode='point',
                  status='completed', result={'report': {'scope': 'custom_station_d8'}})
        self.save('c' * 32, extraction_mode='merit', outlet_mode='reach', archived=True)
        before = {p: p.read_bytes() for p in (self.cache/'jobs').glob('*.json.gz')}
        app = self.start()
        self.assertEqual(app.executor.pending, [])
        self.assertEqual(before, {p: p.read_bytes() for p in before})

    def test_pending_jobs_resume_with_their_saved_modes(self):
        for index, (mode, outlet, status) in enumerate((
                ('merit', 'point', 'queued'), ('merit', 'reach', 'queued'))):
            with self.subTest(mode=mode, outlet=outlet, status=status):
                key = f'{index:032x}'
                self.save(key, point=self.point if outlet == 'point' else None,
                          extraction_mode=mode, outlet_mode=outlet, status=status)
                app = self.start()
                self.assertEqual(len(app.executor.pending), 1)
                app.executor.drain()
                if outlet == 'reach':
                    app.store.upstream.assert_called_once()
                else:
                    self.assertEqual(app.stations.extract.call_args.args[-2:], (mode, outlet))
                with gzip.open(self.cache/'jobs'/f'{key}.json.gz', 'rt') as stream:
                    saved = json.load(stream)
                self.assertEqual(saved['status'], 'completed')
                self.assertEqual((saved['extraction_mode'], saved['outlet_mode']), (mode, outlet))
                self.assertEqual(saved['result']['report']['extraction_mode'], mode)
                self.assertEqual(self.start().executor.pending, [])

    def test_pending_old_d8_extraction_requests_a_new_merit_extraction(self):
        key = 'd'*32
        self.save(key, point=self.point, extraction_mode='d8', outlet_mode='point', status='running')
        app = self.start()
        app.executor.drain()
        app.stations.extract.assert_not_called()
        self.assertEqual(app.jobs[key]['status'], 'failed')
        self.assertEqual(app.jobs[key]['extraction_mode'], 'd8')
        self.assertIn('MERIT', app.jobs[key]['error'])
        self.assertEqual(self.start().executor.pending, [])

    def test_five_distinct_extractions_queue_and_survive_restart(self):
        app = self.start()
        ids = [app.submit(17042505 + offset, self.point) for offset in range(5)]
        self.assertEqual(len(set(ids)), 5)
        self.assertEqual(len(app.executor.pending), 5)
        with self.assertRaisesRegex(QueryError, '5 basin extraction tasks'):
            app.submit(17042510, self.point)
        recovered = self.start()
        self.assertEqual(len(recovered.executor.pending), 5)
        recovered.executor.drain()
        self.assertEqual({recovered.jobs[key]['status'] for key in ids}, {'completed'})
        self.assertEqual(recovered.stations.extract.call_count, 5)
        next_id = recovered.submit(17042510, self.point)
        self.assertEqual(recovered.jobs[next_id]['status'], 'queued')

    def test_new_point_requests_keep_the_new_merit_default(self):
        app = self.start()
        key = app.submit(17042505, self.point)
        app.executor.drain()
        self.assertEqual(app.stations.extract.call_args.args[-2:], ('merit', 'point'))
        self.assertEqual(app.jobs[key]['extraction_mode'], 'merit')

    def test_failed_native_review_keeps_the_diagnostic_reference_across_restart(self):
        app = self.start()
        key = app.submit(17042505, self.point)
        review = dict(status='outlet_review_required', review_id='3'*32, detail='请选择其他 MERIT 河段。')
        app.spatial.extract.return_value = review
        app.spatial.extract.side_effect = None
        app.executor.drain()
        self.assertEqual(app.jobs[key]['status'], 'failed')
        self.assertEqual(app.jobs[key]['spatial_review_id'], review['review_id'])
        self.assertNotIn('result', app.jobs[key])

        recovered = self.start()
        self.assertEqual(recovered.executor.pending, [])
        self.assertEqual(recovered.jobs[key]['error'], review['detail'])

    def test_historical_pending_d8_review_requires_a_new_merit_extraction(self):
        key = 'a'*32
        old = self.save(key, point=self.point, status='needs_review', outlet_review={'review_id': 'b'*32})
        app = self.start()
        self.assertEqual(app.executor.pending, [])
        self.assertEqual(app.jobs[key]['status'], 'failed')
        self.assertIn('delineate the basin again', app.jobs[key]['error'])
        with gzip.open(self.cache/'jobs'/f'{key}.json.gz', 'rt') as stream:
            self.assertEqual(json.load(stream), old)
