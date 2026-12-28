"""Point identity and catalogue boundaries; scientific execution is checked locally."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from backend.tests.vicglobal_fixture import MODEL_DOMAIN, write_region

import server  # Select this interpreter's PROJ/GDAL data before GIS imports.

from backend.codex_bridge import write_private
from backend.grdc import GrdcLayer
from backend.stations import PointBasins, selection, manifest_identity, model_domain_identity
from backend.workflow import BasinWorkflow, contract
from .test_workflow import Store


class PointTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.store = Store()
        self.store.cache = self.root / 'cache'
        self.settings = self.root / 'workflow.json'
        write_private(self.settings, dict(enabled=True, output_root=str(self.root / 'outputs'),
            vicglobal_sources=write_region(self.root), input_preparation=dict(request={},
            sources={'hydro': {'area_provenance': 'official', 'upstream_area': '/fixture/upa.tif'}, 'vicglobal': {}})))
        self.points = PointBasins(self.store, self.settings)
        self.workflow = BasinWorkflow(self.store, self.store.cache, self.settings)

    def tearDown(self):
        self.temp.cleanup()

    def context(self, key, lon, *, legacy_d8=False):
        from shapely.geometry import LineString, box, mapping

        path = self.points.root / (key * 32) / 'attempt/basin/manifest.json'
        path.parent.mkdir(parents=True)
        outlet = dict(longitude=lon, latitude=9.2, upstream_area_km2=200.)
        write_private(path, dict(status='delineated', request={'source': {'upstream_area_provenance': 'official'}},
                                 handoff=dict(station_id='point_' + key * 32, snapped_outlet=outlet)))
        station = dict(id='point_' + key * 32, outlet=outlet, manifest=str(path), manifest_sha256=manifest_identity(path))
        comid = 17042505
        station['extraction_mode'] = 'd8' if legacy_d8 else 'merit'
        if not legacy_d8:
            parent = dict(report=dict(comid=comid, upstream_comids=[comid]),
                exact=dict(type='FeatureCollection', features=[dict(type='Feature',
                    properties={'COMID': comid}, geometry=mapping(box(35.5, 9.1, 35.6, 9.3)))]),
                reach=dict(type='FeatureCollection', features=[dict(type='Feature',
                    properties={'COMID': comid}, geometry=mapping(LineString([(35.55, 9.3), (35.55, 9.1)])))]))
            station['model_domain'] = model_domain_identity(parent, comid, path.parent.parent)
        basin = dict(comid=comid, station=station, **MODEL_DOMAIN)
        return dict(basin=basin, draft=dict(basin=deepcopy(basin),
                    period={'start': '2000-01-01', 'end': '2000-01-03'}, purpose='engineering'))

    def test_same_reach_different_points_have_distinct_model_runs(self):
        a, b = self.context('a', 35.55), self.context('b', 35.56)
        first, second = self.workflow.plan(a), self.workflow.plan(b)
        self.assertNotEqual(first['id'], second['id'])
        self.assertEqual(first['id'], self.workflow.plan(a)['id'])
        with self.assertRaisesRegex(ValueError, 'does not match'):
            self.workflow.call('basin_simulation_start', {'run_id': first['id']}, b)

    def test_old_station_domain_is_readable_and_merit_parent_can_plan(self):
        d8 = self.context('a', 35.55, legacy_d8=True)
        station = d8['basin']['station']
        self.assertEqual(self.points.accepted(station), Path(station['manifest']))
        with self.assertRaisesRegex(ValueError, 'MERIT'):
            self.workflow.plan(d8)
        current = self.context('b', 35.55)
        new_plan = self.workflow.plan(current)
        self.assertEqual(new_plan['id'], self.workflow.plan(current)['id'])

    def test_modified_extraction_and_foreign_manifest_are_rejected(self):
        context = self.context('a', 35.55)
        station = context['basin']['station']
        self.assertEqual(self.points.accepted(station), Path(station['manifest']))
        fake = deepcopy(station)
        fake['manifest'] = str(self.root / 'outside.json')
        with self.assertRaisesRegex(ValueError, 'belongs to another workbench'):
            self.points.accepted(fake)
        saved = json.loads(Path(station['manifest']).read_text())
        saved['handoff']['snapped_outlet']['longitude'] += .01
        write_private(Path(station['manifest']), saved)
        with self.assertRaisesRegex(ValueError, 'changed'):
            self.points.accepted(station)

    def test_separate_data_root_accepts_original_job_artifacts_without_widening_paths(self):
        historical = self.context('a', 35.55, legacy_d8=True)['basin']['station']
        historical_path = Path(historical['manifest'])
        original_bytes = historical_path.read_bytes()
        self.store.data_cache = self.root/'data-cache'
        self.points = PointBasins(self.store, self.settings)
        current = self.context('b', 35.56)['basin']['station']
        self.assertEqual(self.points.root, self.store.data_cache/'stations')
        for station in (historical, current):
            self.assertEqual(self.points.accepted(station), Path(station['manifest']))
        self.assertEqual(historical_path.read_bytes(), original_bytes)

        foreign_paths = [root/('c'*32)/'attempt/basin/manifest.json'
                         for root in (self.store.cache/'stations', self.points.root)]
        foreign_paths.append(self.store.data_cache/'outside/manifest.json')
        for path in foreign_paths:
            path.parent.mkdir(parents=True)
            path.write_bytes(original_bytes)
            fake = dict(historical, manifest=str(path), manifest_sha256=manifest_identity(path))
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, 'belongs to another workbench'):
                self.points.accepted(fake)
        historical_path.write_bytes(original_bytes+b'\n')
        with self.assertRaisesRegex(ValueError, 'changed'):
            self.points.accepted(historical)

    def test_saved_configuration_cannot_move_or_drop_point(self):
        context = self.context('a', 35.55)
        context['draft']['basin']['station']['outlet']['longitude'] += .01
        with self.assertRaisesRegex(ValueError, 'configured outlet differs from the station outlet'):
            contract(context)
        context['draft']['basin'].pop('station')
        with self.assertRaisesRegex(ValueError, 'configured outlet differs from the station outlet'):
            contract(context)

    def test_station_input_accepts_scalars_but_no_paths_or_nonfinite_values(self):
        valid = dict(longitude=35., latitude=9., name='位置甲', snap_radius_m=300, minimum_channel_area_km2=1)
        self.assertEqual(selection(valid)['name'], '位置甲')
        for value in (dict(valid, manifest='/tmp/fake'), dict(valid, latitude=float('nan')),
                      dict(valid, snap_radius_m=True), dict(valid, minimum_channel_area_km2=0),
                      dict(valid, name='x\n[source]')):
            with self.assertRaises(ValueError):
                selection(value)


class GrdcTests(unittest.TestCase):
    def test_viewport_clusters_and_never_exposes_observation_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'stations.csv'
            path.write_text('grdc_no,station_name,river_name,country,longitude,latitude,catchment_area_km2,daily_path\n'
                '1,Alpha,River,Country,35.5,9.2,100,/private/observations.txt\n'
                '2,Beta,River,Country,35.51,9.21,,/private/other.txt\n'
                '3,Gamma,River,Country,-110,40,999,/private/third.txt\n')
            layer = GrdcLayer(path)
            points = layer.viewport([35, 9, 36, 10], 8)
            self.assertEqual(len(points['features']), 2)
            self.assertIsNone(points['features'][1]['properties']['area_km2'])
            self.assertNotIn('/private', json.dumps(points))
            small = layer.viewport([35, 9, 36, 10], 3)
            self.assertEqual(small['features'][0]['properties']['count'], 2)
            self.assertEqual(layer.viewport([1, 1, 2, 2], 8)['features'], [])


if __name__ == '__main__':
    unittest.main()
