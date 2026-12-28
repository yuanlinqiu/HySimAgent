"""Exercise web area constraints through real native snapping and delineation."""
import csv
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid

import server  # Configure the checkout's GIS runtime before spatial imports.
import numpy as np
import pyflwdir
import rasterio
from rasterio import Affine
from shapely.geometry import LineString, box, mapping

from backend.codex_bridge import write_private
from backend.merit import QueryError
from backend.spatial import SpatialService, report_proof, verify_report_proof
from backend.stations import NativeOutletReviewRequired, PointBasins


class StationAreaSnappingTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='vic-station-area-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.transform = Affine(.001, 0, .9845, 0, -.001, 2.0155)
        self.direction = np.zeros((31, 31), dtype=np.uint8)
        self.direction[15, 12:25] = 1  # The station lies on the smaller branch.
        self.direction[17, 2:25] = 1   # The larger channel is about 221 m away.
        self.update_area()
        self.reference = float(self.area[17, 15])
        self.point = dict(longitude=1., latitude=2., name='Synthetic station',
                          snap_radius_m=300., minimum_channel_area_km2=.02)
        self.bounds = [.9845, 1.9845, 1.0155, 2.0155]
        geometry = dict(type='FeatureCollection', features=[dict(type='Feature',
            properties={'COMID':17042505}, geometry=mapping(box(*self.bounds)))])
        self.candidate = self.reach(17)
        self.store = SimpleNamespace(cache=self.root/'cache', config={},
            locate=lambda *args, **kwargs: {'candidates':[self.candidate]}, review_rivers=lambda bounds: [],
             reach_confluence=lambda candidate: dict(next_comid=0, downstream=None, tributaries=[]),
             reach_shortlist=lambda rows, reference_area_km2=None: dict(
                 groups=[dict(representative=rows[0], backups=[])], shared=[], excluded=[],
                 topology_complete=True, topology_problems=[], topology_sources={}, downstream_candidates={},
                 distance_tie=False, rank_tie=False),
            upstream=lambda comid, progress: dict(exact=geometry, boundary=geometry, network={'features':[]},
                reach=dict(type='FeatureCollection', features=[self.candidate['reach']]),
                report=dict(comid=comid, upstream_comids=[comid], polygon_area_km2=10.,
                            merged_unit_catchments=1, geographic_bounds=self.bounds)))
        settings = self.root/'workflow.json'
        write_private(settings, dict(input_preparation=dict(sources={'hydro':{'area_provenance':'official'}},
            data_versions={'routing':'synthetic-two-channels-v1'}, preparation={'max_native_pixels':1000})))
        self.points = PointBasins(self.store, settings)

    def update_area(self):
        flow = pyflwdir.from_array(self.direction, ftype='d8', transform=self.transform, latlon=True)
        self.area = flow.upstream_area(unit='km2').astype(np.float64)

    def coordinate(self, row, column=15):
        return list(self.transform * (column+.5, row+.5))

    def reach(self, row):
        return dict(comid=17042505, snapped=self.coordinate(row), distance_m=111 * abs(row-15),
                    uparea_km2=float(self.area[row,15]), reach=dict(type='Feature',
            properties={'COMID':17042505},
            geometry=mapping(LineString([self.coordinate(row, 12), self.coordinate(row, 25)]))))

    def write_native(self, native, hydro, output):
        output.mkdir(parents=True)
        for name, data, nodata in (('direction', self.direction, 247), ('upstream_area', self.area, -9999.)):
            with rasterio.open(output/f'{name}.tif', 'w', driver='GTiff', width=31, height=31,
                               count=1, dtype=data.dtype, crs='EPSG:4326',
                               transform=self.transform, nodata=nodata) as dataset:
                dataset.write(data, 1)
        return {}

    def extract(self, **overrides):
        self.job_id = uuid.uuid4().hex
        with patch('rvic_route_prep.merit_input_prep.plan_native', return_value={'bounds':self.bounds}), \
             patch('rvic_route_prep.merit_input_prep.write_native', side_effect=self.write_native):
            return self.points.extract(self.job_id, 17042505, dict(self.point, **overrides), lambda _: None)

    def check(self):
        paths = list((self.points.root/self.job_id).glob('*/check/manifest.json'))
        self.assertEqual(len(paths), 1)
        return json.loads(paths[0].read_text())

    def assert_no_delineation(self):
        self.assertEqual(list((self.points.root/self.job_id).glob('*/basin')), [])

    def catalogue(self, area):
        path = self.root/'stations.csv'
        with path.open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['grdc_no','station_name','river_name','country',
                             'longitude','latitude','catchment_area_km2'])
            writer.writerow(['123','Synthetic','River','Country',1.,2.,area])
        self.store.config['grdc_stations'] = str(path)

    def test_custom_station_uses_selected_reach_across_nearer_parallel_branch(self):
        # The original point is on row 15. The explicit MERIT choice follows row 17.
        report = self.extract()['report']
        station = report['station']
        self.assertEqual(station['requested'], [1., 2.])
        self.assertEqual(station['vector_snapped'], self.coordinate(17))
        self.assertAlmostEqual(station['outlet']['latitude'], self.coordinate(17)[1])
        self.assertGreater(station['snap_distance_m'], 200.)
        self.assertEqual(report['selected_reach_check']['comid'], 17042505)

    def test_reference_area_filters_only_the_selected_reach_footprint(self):
        self.candidate = self.reach(15)
        nearest = self.extract()['report']
        self.assertAlmostEqual(nearest['station']['outlet']['latitude'], self.coordinate(15)[1])
        self.assertEqual(nearest['native_cell_count'], 4)
        self.assertIsNone(self.check()['request']['station']['drainage_area_km2'])
        self.assertNotIn('reference_area_comparison', nearest)

        with self.assertRaisesRegex(QueryError, 'No native channel cell within the snap radius meets the area criterion'):
            self.extract(reference_area_km2=self.reference)
        self.assert_no_delineation()
        self.candidate = self.reach(17)
        matched = self.extract(reference_area_km2=self.reference)['report']
        self.assertAlmostEqual(matched['station']['outlet']['latitude'], self.coordinate(17)[1])
        self.assertEqual(matched['native_cell_count'], 14)
        self.assertGreater(matched['station']['snap_distance_m'], 200.)
        self.assertEqual(self.check()['snapping']['area_comparison']['status'], 'passed')
        self.assertEqual(self.check()['request']['station']['drainage_area_km2'], self.reference)
        self.assertEqual(matched['reference_area_comparison']['status'], 'consistent')
        self.assertEqual(matched['reference_area_comparison']['delineated_area_km2'], matched['station_area_km2'])
        self.assertGreater(matched['station_area_km2'], nearest['station_area_km2'] * 3)
        self.assertEqual(matched['polygon_area_km2'], nearest['polygon_area_km2'])
        self.points.accepted(matched['station'])

    def test_native_extraction_writes_to_separate_data_root(self):
        self.store.data_cache = self.root/'data-cache'
        self.points = PointBasins(self.store, self.points.config_path)
        report = self.extract(reference_area_km2=self.reference)['report']
        manifest = self.points.accepted(report['station'])
        self.assertTrue(manifest.is_relative_to(self.store.data_cache/'stations'/self.job_id))
        self.assertTrue((manifest.parent.parent/'native/direction.tif').is_file())
        self.assertTrue((manifest.parent.parent/'native/upstream_area.tif').is_file())
        self.assertEqual(report['native_cell_count'], 14)
        self.assertFalse((self.store.cache/'stations').exists())

    def test_unmatched_area_stops_without_falling_back_to_nearest_channel(self):
        with self.assertRaisesRegex(QueryError, 'No native channel cell within the snap radius meets the area criterion.*allowed area difference 10%') as caught:
            self.extract(reference_area_km2=self.reference * 10)
        for label in ('allowed range', 'closest area', 'difference', 'Review'):
            self.assertIn(label, str(caught.exception))
        self.assertEqual(self.check()['status'], 'unmatched')
        self.assert_no_delineation()

    def test_area_matching_channel_outside_radius_is_not_selected(self):
        with self.assertRaisesRegex(QueryError, 'vector snap point on the reach is outside the station snap radius'):
            self.extract(reference_area_km2=self.reference, snap_radius_m=100.)
        self.assert_no_delineation()

    def test_native_candidate_must_also_be_in_original_station_radius(self):
        self.candidate = self.reach(15)
        self.candidate['snapped'][0] += .0016
        report = self.extract(snap_radius_m=205.)['report']
        station = report['station']
        self.assertEqual(station['requested'], [1., 2.])
        self.assertAlmostEqual(station['outlet']['longitude'], self.coordinate(15, 16)[0])
        self.assertLess(station['snap_distance_m'], 205.)
        snap = self.check()['snapping']
        self.assertAlmostEqual(snap['selected']['original_distance_m'], station['snap_distance_m'])
        self.assertEqual(snap['snap_reference'], station['vector_snapped'])

    def test_final_native_area_warning_is_separate_from_snap_tolerance(self):
        self.area *= .97
        with self.assertRaises(NativeOutletReviewRequired) as caught:
            self.extract(reference_area_km2=self.reference / 1.12)
        report = caught.exception.report
        self.assertEqual(caught.exception.reason, 'final_area_mismatch')
        self.assertEqual(self.check()['snapping']['area_comparison']['status'], 'passed')
        self.assertEqual(report['reference_area_comparison']['status'], 'warning')
        self.assertGreater(report['reference_area_comparison']['relative_difference'], .1)

    def test_only_selected_chain_can_enter_review_candidates(self):
        self.direction[13, 2:25] = 1
        self.update_area()
        report = self.extract(reference_area_km2=self.reference)['report']
        self.assertAlmostEqual(report['station']['outlet']['latitude'], self.coordinate(17)[1])
        self.assertTrue(all(abs(row['latitude']-self.coordinate(17)[1]) < 1e-10
                            for row in self.check()['snapping']['candidates']))

    def test_failed_native_outlet_emits_diagnostics_and_keeps_merit_choices(self):
        self.candidate = self.reach(15)
        service = SpatialService(self.store, self.points.config_path)
        issued = service.candidates(dict(self.point, reference_area_km2=self.reference,
                                         extraction_mode='merit', outlet_mode='point'))
        with patch('rvic_route_prep.merit_input_prep.plan_native', return_value={'bounds':self.bounds}) as plan, \
             patch('rvic_route_prep.merit_input_prep.write_native', side_effect=self.write_native):
            result = service.prepare(issued['candidate_set_id'], 'reach-17042505')
        plan.assert_called_once()
        self.assertEqual(result['status'], 'outlet_review_required')
        self.assertEqual(result['candidates'][0]['candidate_id'], 'reach-17042505')
        self.assertEqual(result['native_attempts'][0]['reason'], 'native_outlet_not_verified')
        self.assertEqual(Path(result['figure']).name, 'native-candidates.png')
        self.assertTrue(Path(result['figure']).read_bytes().startswith(b'\x89PNG'))
        self.assertNotIn('evidence_id', result)

    def test_native_and_web_confirm_same_selected_reach_with_one_window_each(self):
        self.direction[14, 2:15] = 1
        self.direction[14, 15] = 4
        self.update_area()
        self.candidate = self.reach(15)
        self.candidate['snapped'][0] -= .0005
        service = SpatialService(self.store, self.points.config_path)
        issued = service.candidates(dict(self.point, longitude=.9995, reference_area_km2=None,
                                         extraction_mode='merit', outlet_mode='point'))
        with patch('rvic_route_prep.merit_input_prep.plan_native', return_value={'bounds':self.bounds}) as plan, \
             patch('rvic_route_prep.merit_input_prep.write_native', side_effect=self.write_native) as write:
            prepared = service.prepare(issued['candidate_set_id'], 'reach-17042505')
        plan.assert_called_once()
        write.assert_called_once()
        self.assertEqual(prepared['status'], 'prepared')
        self.assertEqual(prepared['reference_area']['status'], 'not_provided')
        self.assertEqual(prepared['spatial_release']['status'], 'needs_confirmation')
        self.assertNotIn('reference_area_comparison', prepared['report'])
        evidence = service.evidence(prepared['evidence_id'])
        web_job = uuid.uuid4().hex
        with patch('rvic_route_prep.merit_input_prep.plan_native', return_value={'bounds':self.bounds}) as plan, \
             patch('rvic_route_prep.merit_input_prep.write_native', side_effect=self.write_native) as write:
            web_result = service.extract(web_job, 17042505, dict(self.point, longitude=.9995), lambda *_: None)
        plan.assert_called_once()
        write.assert_called_once()
        self.assertEqual(web_result['report']['station']['id'], 'point_' + web_job)
        for field in ('station_area_km2', 'native_cell_count', 'station_geographic_bounds'):
            self.assertEqual(web_result['report'][field], evidence['report'][field])
        self.assertEqual(web_result['report']['station']['outlet'], evidence['report']['station']['outlet'])
        self.points.accepted(web_result['report']['station'])
        Path(prepared['figure']).write_bytes(b'different figure')
        with self.assertRaisesRegex(QueryError, 'spatial review map changed'):
            service.evidence(prepared['evidence_id'])

    def test_grdc_uses_catalogue_area_and_preserves_selected_reach(self):
        self.catalogue(self.reference)
        report = self.extract(grdc_station_id='123', reference_area_km2=self.reference * 10)['report']
        self.assertEqual(self.check()['request']['station']['drainage_area_km2'], self.reference)
        self.assertEqual(report['native_cell_count'], 14)
        self.assertEqual(report['station']['requested'], [1., 2.])
        self.assertEqual(report['selected_reach_check']['status'], 'passed')
        self.assertEqual(report['reference_area_comparison']['source'], 'grdc')
        self.points.accepted(report['station'])
        proof = report_proof(report)
        verify_report_proof(self.store, self.points.config_path, proof, report['station'])
        self.catalogue(self.reference * 10)
        with self.assertRaisesRegex(QueryError, 'reference drainage area changed'):
            verify_report_proof(self.store, self.points.config_path, proof, report['station'])

    def test_grdc_area_match_cannot_override_a_conflicting_selected_reach(self):
        self.catalogue(self.reference)
        self.candidate = self.reach(15)
        with self.assertRaisesRegex(QueryError, 'No native channel cell within the snap radius meets the area criterion'):
            self.extract(grdc_station_id='123')
        self.assertEqual(self.check()['status'], 'unmatched')
        self.assert_no_delineation()

    def test_grdc_missing_area_keeps_threshold_mode_and_ignores_client_reference(self):
        self.catalogue('')
        self.candidate = self.reach(15)
        report = self.extract(grdc_station_id='123', reference_area_km2=self.reference)['report']
        self.assertIsNone(self.check()['request']['station']['drainage_area_km2'])
        self.assertEqual(self.check()['snapping']['area_comparison']['status'], 'not_evaluated')
        self.assertEqual(report['native_cell_count'], 4)
        self.assertNotIn('reference_area_comparison', report)

    def test_grdc_without_area_resolves_only_the_candidate_on_the_selected_d8_chain(self):
        self.catalogue('')
        self.direction[14, 2:25] = 1
        self.update_area()
        self.candidate = self.reach(15)
        # Both channels fall within 100 m of the best distance; the other
        # channel is closer. Area and distance alone cannot choose the reach.
        self.candidate['snapped'][1] += .0006
        self.candidate['reach']['geometry'] = mapping(LineString([
            self.coordinate(15, 12), self.candidate['snapped'], self.coordinate(15, 25)]))
        result = self.extract(grdc_station_id='123')['report']
        snap = self.check()['snapping']
        self.assertEqual(snap['reason'], 'unique_candidate_on_selected_reach')
        self.assertGreater(snap['selected']['distance_m'], 60.)
        self.assertEqual(snap['selected'], snap['candidates'][0])
        self.assertTrue(all(abs(row['latitude']-self.coordinate(15)[1]) < 1e-10
                            for row in snap['candidates']))
        self.assertEqual(result['selected_reach_check']['comid'], 17042505)
        self.assertAlmostEqual(result['station']['outlet']['latitude'], self.coordinate(15)[1])
        self.assertIsNone(result['grdc_registered_area_km2'])

    def test_grdc_ambiguous_channels_without_a_candidate_on_the_selected_reach_stop(self):
        self.catalogue('')
        self.direction[14, 2:25] = 1
        self.update_area()
        self.candidate = self.reach(17)
        self.candidate['snapped'] = self.coordinate(15)
        self.candidate['snapped'][1] += .0006
        self.candidate['reach']['geometry'] = mapping(LineString([
            self.coordinate(17, 12), self.candidate['snapped'], self.coordinate(17, 25)]))
        with self.assertRaisesRegex(QueryError, 'selected MERIT reach has no acceptable native outlet'):
            self.extract(grdc_station_id='123', snap_radius_m=120.)
        self.assertEqual(self.check()['status'], 'unmatched')
        self.assertEqual(self.check()['snapping']['candidates'], [])
        self.assert_no_delineation()

    def test_grdc_nearest_pixel_is_resolved_on_the_verified_reach(self):
        self.catalogue('')
        self.direction[14, 2:15] = 1
        self.direction[14, 15] = 4  # Larger tributary joins halfway along the selected reach.
        self.update_area()
        self.candidate = self.reach(15)
        self.candidate['snapped'][0] -= .0005
        result = self.extract(grdc_station_id='123')['report']
        snap = self.check()['snapping']
        self.assertEqual(snap['candidates'], [snap['selected']])
        self.assertAlmostEqual(result['station']['outlet']['latitude'], self.coordinate(15)[1])
        self.assertAlmostEqual(abs(result['station']['outlet']['longitude'] - .9995), .0005)
        self.assertEqual(result['selected_reach_check']['status'], 'passed')

    def test_grdc_unverified_endpoint_does_not_offer_other_channels(self):
        self.catalogue('')
        self.direction[14, 2:25] = 1
        self.update_area()
        self.candidate = self.reach(15)
        self.candidate['snapped'][1] += .0006
        self.candidate['reach']['geometry'] = mapping(LineString([
            (.98, 2.), self.candidate['snapped'], self.coordinate(15, 25)]))
        with self.assertRaisesRegex(NativeOutletReviewRequired, 'outside the native study bounds') as caught:
            self.extract(grdc_station_id='123')
        self.assertEqual(caught.exception.reason, 'native_outlet_not_verified')
        self.assertEqual(self.check()['snapping']['reason'], 'selected_native_chain_unverified')
        self.assertEqual(self.check()['snapping']['candidates'], [])
        self.assert_no_delineation()
