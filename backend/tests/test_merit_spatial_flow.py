"""Regression tests for the MERIT-first spatial workflow shared with the web."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import RLock
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid

import numpy as np

from backend.merit import MeritStore, QueryError, signature
from backend.spatial import SpatialService
from backend.stations import NativeOutletReviewRequired


def reach(comid, distance, area):
    return dict(comid=comid, distance_m=distance, uparea_km2=area, snapped=[1.0, 2.0],
                reach=dict(type='Feature', properties={'COMID': comid},
                           geometry=dict(type='LineString', coordinates=[[1.0, 2.0], [1.01, 2.0]])))


class SpatialFlowTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(prefix='merit-spatial-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.settings = self.root/'workflow.json'
        self.settings.write_text('{}')
        self.vector = self.root/'merit.vectors'
        self.vector.write_text('original source')
        self.catalogue = self.root/'grdc.csv'
        self.catalogue.write_text(
            'grdc_no,station_name,river_name,country,longitude,latitude,catchment_area_km2\n'
            '123,Example,River,Region,1,2,1000\n')
        self.station = dict(grdc_station_id='123', name='Example', snap_radius_m=5000,
                            minimum_channel_area_km2=1, extraction_mode='merit', outlet_mode='point')
        self.candidates = [reach(17000001, 100, 970), reach(17000002, 200, 1100), reach(17000003, 75, 1200)]
        self.topology = {17000001: 17000002, 17000002: 0, 17000003: 0}
        store = SimpleNamespace(cache=self.root/'cache', config={'grdc_stations': str(self.catalogue)},
                                locate=self.locate, lock=RLock(), tables={},
                                topology=self.load_topology, source_files=lambda code: [self.vector])
        store.reach_shortlist = MeritStore.reach_shortlist.__get__(store)
        self.store = store
        self.service = SpatialService(self.store, self.settings)
        self.result_manifest = self.root/'station'/'basin'/'manifest.json'
        self.result_manifest.parent.mkdir(parents=True)
        self.result_manifest.write_text('{}')
        patcher = patch.object(self.service, '_plot_review', side_effect=lambda path, *_, **k: path.write_bytes(b'PNG'))
        patcher.start()
        self.addCleanup(patcher.stop)

    def locate(self, lon, lat, *, all_candidates, preferred_comid):
        self.assertTrue(all_candidates)
        return dict(candidates=sorted(self.candidates, key=lambda row: row['distance_m']),
                    vector_sources={'17': signature([self.vector])})

    def load_topology(self, code):
        ids = sorted(self.topology)
        table = {'COMID': np.array(ids), 'NextDownID': np.array([self.topology[comid] for comid in ids])}
        self.store.tables[code] = (signature([self.vector]), table)
        return table

    def result(self, comid, native_area=1000, area=1000):
        collection = dict(type='FeatureCollection', features=[next(row['reach'] for row in self.candidates
                                                                    if row['comid'] == comid)])
        comparison = dict(reference_area_km2=1000, status='consistent')
        station = dict(outlet=dict(longitude=1.0, latitude=2.0), manifest=str(self.result_manifest))
        return dict(boundary={}, reach=collection,
                    report=dict(comid=comid, polygon_area_km2=1000, native_upstream_area_km2=native_area,
                                station_area_km2=area, selected_reach_check=dict(status='passed'), station=station,
                                reference_area_comparison=comparison))

    def test_vector_only_scan_and_same_path_fallback(self):
        def extract(key, comid, point, progress, *_, **kwargs):
            self.assertEqual(kwargs['candidate']['comid'], comid)
            self.assertEqual(kwargs['reference_area_km2'], 1000)
            if comid == 17000001:
                raise NativeOutletReviewRequired('native_outlet_not_verified', 'Fixture first outlet failed', parent={})
            return self.result(comid)

        with patch.object(self.service.stations, 'extract', side_effect=extract) as native:
            query = self.service.candidates(self.station)
            preview = self.service.locate(1, 2, grdc_station_id='123')
            native.assert_not_called()
            self.assertEqual(preview['recommended_comid'], 17000001)
            self.assertEqual(query['automatic_candidate_id'], 'reach-17000001')
            self.assertEqual(query['merit_shortlist']['excluded'][0]['candidate_id'], 'reach-17000003')
            result = self.service.prepare(query['candidate_set_id'])
        self.assertEqual([call.args[1] for call in native.call_args_list], [17000001, 17000002])
        self.assertEqual(result['candidate']['comid'], 17000002)
        self.assertTrue(result['merit_selection']['used_same_path_fallback'])
        self.assertEqual(result['spatial_release']['status'], 'auto_pass')

    def test_equal_vector_distance_uses_area_before_default_d8_prepare(self):
        self.candidates[1].update(distance_m=100, uparea_km2=1004, snapped=[1.0, 2.001])
        with patch.object(self.service.stations, 'extract', return_value=self.result(17000002)) as native:
            query = self.service.candidates(self.station)
            preview = self.service.locate(1, 2, grdc_station_id='123')
            native.assert_not_called()
            self.assertTrue(query['merit_shortlist']['distance_tie'])
            self.assertFalse(query['merit_shortlist']['rank_tie'])
            self.assertEqual(query['automatic_candidate_id'], 'reach-17000002')
            self.assertEqual(preview['recommended_comid'], 17000002)
            prepared = self.service.prepare(query['candidate_set_id'])
        self.assertEqual(native.call_args.args[1], 17000002)
        self.assertEqual(prepared['spatial_release']['status'], 'auto_pass')

        self.candidates[1]['uparea_km2'] = 1030  # The absolute area deviation matches that of another candidate.
        with patch.object(self.service.stations, 'extract') as native:
            query = self.service.candidates(self.station)
            self.assertTrue(query['merit_shortlist']['rank_tie'])
            self.assertIsNone(query['automatic_candidate_id'])
            pending = self.service.prepare(query['candidate_set_id'])
            native.assert_not_called()
        self.assertEqual(pending['status'], 'needs_merit_review')
        self.assertEqual(pending['spatial_release']['reason'], 'equal_vector_distance_and_area')

    def test_branches_wait_without_native_work_and_pinned_web_never_falls_back(self):
        self.topology[17000001] = 0
        failure = NativeOutletReviewRequired('native_outlet_not_verified', 'Fixture outlet failed', parent={})
        with patch.object(self.service.stations, 'extract', side_effect=failure) as native:
            query = self.service.candidates(self.station)
            self.assertIsNone(query['automatic_candidate_id'])
            result = self.service.prepare(query['candidate_set_id'])
            self.assertEqual(result['status'], 'needs_merit_review')
            self.assertEqual(Path(result['figure']).name, 'merit-candidates.png')
            native.assert_not_called()
            picked = dict(self.station, longitude=1, latitude=2)
            picked.pop('extraction_mode')
            picked.pop('outlet_mode')
            result = self.service.extract(uuid.uuid4().hex, 17000002, picked, lambda *_: None)
            self.assertEqual(result['status'], 'outlet_review_required')
            self.assertEqual(Path(result['figure']).name, 'native-candidates.png')
        self.assertEqual([call.args[1] for call in native.call_args_list], [17000002])
        journal = json.loads((Path(result['figure']).parent/'review.json').read_text())
        self.assertEqual(journal['candidate_set_digest'], result['candidate_set_digest'])
        self.assertEqual(journal['native_attempts'][0]['reason'], 'native_outlet_not_verified')

    def test_original_point_without_reference_recommends_nearest_and_requires_confirmation(self):
        point = dict(self.station, longitude=1, latitude=2, reference_area_km2=None)
        point.pop('grdc_station_id')
        with patch.object(self.service.stations, 'extract', return_value=self.result(17000003)) as native:
            query = self.service.candidates(point)
            self.assertEqual(query['recommended_candidate_id'], 'reach-17000003')
            self.assertIsNone(query['automatic_candidate_id'])
            result = self.service.prepare(query['candidate_set_id'], query['recommended_candidate_id'])
        native.assert_called_once()
        self.assertEqual(result['spatial_release']['status'], 'needs_confirmation')

    def test_area_mismatch_never_auto_passes_and_sources_are_rechecked(self):
        with patch.object(self.service.stations, 'extract', return_value=self.result(17000001, area=1120)):
            query = self.service.candidates(self.station)
            result = self.service.prepare(query['candidate_set_id'])
        self.assertEqual(result['spatial_release']['status'], 'needs_recheck')
        self.vector.write_text('modified vector source')
        with self.assertRaisesRegex(QueryError, 'MERIT reach or topology source changed'):
            self.service.prepare(query['candidate_set_id'])
