"""Reference areas constrain snapping and remain available for footprint comparison."""
import configparser
from copy import deepcopy
import csv
import http.client
from http.server import ThreadingHTTPServer
import json
import math
from pathlib import Path
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import server  # Configure this checkout's GIS runtime before spatial imports.
import numpy as np
from rasterio import Affine
from shapely.geometry import LineString, box, mapping

from backend.codex_bridge import write_private
from backend.merit import MeritStore, QueryError
from backend.stations import (DEFAULTS, grdc_area_report, manifest_identity, reference_area_comparison,
                              selected_reach_check, selection)


class ReferenceAreaTests(unittest.TestCase):
    def setUp(self):
        self.point = dict(longitude=1., latitude=2., name='参考站', snap_radius_m=300,
                          minimum_channel_area_km2=1)

    def test_optional_reference_requires_a_finite_positive_number(self):
        self.assertNotIn('reference_area_km2', selection(self.point))
        self.assertEqual(selection(dict(self.point, reference_area_km2=100))['reference_area_km2'], 100.)
        for value in (None, '', '100', True, False, 0, -1, float('nan'), float('inf'), -float('inf'), 10**400):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'reference upstream area'):
                selection(dict(self.point, reference_area_km2=value))

    def test_larger_and_smaller_footprints_warn_against_reference_denominator(self):
        for native, difference in ((130, .3), (70, .3)):
            with self.subTest(native=native):
                result = reference_area_comparison(100., native)
                self.assertEqual(result['status'], 'warning')
                self.assertEqual(result['relative_difference'], difference)
                self.assertEqual(result['warning_threshold'], .1)

    def test_exact_ten_percent_and_small_differences_do_not_warn(self):
        for native in (1.1, .9, 1., 1.05, .95):
            with self.subTest(native=native):
                result = reference_area_comparison(1., native)
                self.assertEqual(result['status'], 'consistent')
        for native in (1.1000000001, .8999999999):
            with self.subTest(native=native):
                self.assertEqual(reference_area_comparison(1., native)['status'], 'warning')

    def test_extreme_finite_reference_keeps_warning_json_serializable(self):
        tiny = math.nextafter(0., 1.)
        normalized = selection(dict(self.point, reference_area_km2=tiny))
        result = reference_area_comparison(normalized['reference_area_km2'], 100.)
        self.assertEqual(result['status'], 'warning')
        self.assertIsNone(result['relative_difference'])
        self.assertTrue(result['relative_difference_overflow'])
        json.dumps(result, allow_nan=False)

    def test_grdc_threshold_uses_catalogue_area_and_preserves_station_identity(self):
        station = dict(id='point_'+'a'*32, grdc_station_id='123', reference_area_km2=999.)
        for native, status in ((1.1, 'consistent'), (.9, 'consistent'),
                               (1.1000000001, 'warning'), (.8999999999, 'warning')):
            with self.subTest(native=native):
                report = dict(station=station, polygon_area_km2=native)
                result = grdc_area_report(report, 1.)
                self.assertIs(result['station'], station)
                self.assertNotIn('reference_area_comparison', report)
                self.assertEqual(result['reference_area_comparison']['reference_area_km2'], 1.)
                self.assertEqual(result['reference_area_comparison']['source'], 'grdc')
                self.assertEqual(result['reference_area_comparison']['status'], status)

    def test_grdc_compares_station_footprint_not_complete_model_domain(self):
        report = dict(scope='merit_unit_upstream', polygon_area_km2=500., station_area_km2=100.)
        result = grdc_area_report(report, 100.)
        self.assertEqual(result['reference_area_comparison']['delineated_area_km2'], 100.)
        self.assertEqual(result['reference_area_comparison']['status'], 'consistent')
        self.assertEqual(result['polygon_area_km2'], 500.)


class ReferenceAreaExtractionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='vic-reference-area-')
        self.root = Path(self.temp.name)
        self.cache = self.root/'cache'; self.cache.mkdir()
        self.settings = self.root/'workflow.json'
        write_private(self.settings, dict(input_preparation=dict(sources={'hydro':{'area_provenance':'official'}},
            data_versions={'routing':'fixture'}, preparation={'max_native_pixels':1000})))
        self.point = dict(longitude=1., latitude=2., name='参考站', snap_radius_m=300,
                          minimum_channel_area_km2=1)
        self.geometry = dict(type='FeatureCollection', features=[dict(type='Feature',
            properties={}, geometry=mapping(box(.9, 1.9, 1.1, 2.1)))])
        self.station_geometry = dict(type='FeatureCollection', features=[dict(type='Feature',
            properties={}, geometry=mapping(box(.99, 1.99, 1.01, 2.01)))])
        self.window = dict(direction=np.ones((5, 9), dtype=np.uint8), valid=np.ones((5, 9), dtype=bool),
            area_valid=np.ones((5, 9), dtype=bool), area=np.full((5, 9), 999.),
            transform=Affine(.001, 0, .9975, 0, -.001, 2.0025))
        self.window['direction'][:, -1] = 0
        self.outlet = dict(longitude=1., latitude=2., upstream_area_km2=100.)
        self.final_area = 105.
        self.delineation_calls = 0
        self.reach_latitudes = {17042506: 2.001}
        self.store = SimpleNamespace(cache=self.cache, config={}, lock=threading.Lock(),
            locate=lambda *args, **kwargs: {'candidates':[self.candidate(17042505, 2.)]},
            upstream=self.parent_result, review_rivers=lambda bounds: [],
            reach_confluence=lambda comid: None, topology=Mock(side_effect=KeyError))
        self.store.reach_shortlist = lambda rows, reference_area_km2: MeritStore.reach_shortlist(
            self.store, rows, reference_area_km2=reference_area_km2)
        self.apps = []
        self.station_configs = []
        self.http_servers = []

    def candidate(self, comid, latitude):
        return dict(comid=comid, snapped=[1., latitude], uparea_km2=100.,
            distance_m=abs(latitude-2.)*111195, reach=dict(type='Feature',
            properties={'COMID':comid}, geometry=mapping(LineString([(.998, latitude), (1.005, latitude)]))))

    def parent_result(self, comid, *args):
        geometry = deepcopy(self.geometry)
        geometry['features'][0]['properties']['COMID'] = comid
        reach = dict(type='FeatureCollection', features=[self.candidate(comid, self.reach_latitudes.get(comid, 2.))['reach']])
        return json.loads(json.dumps(dict(exact=geometry, boundary=geometry, network=reach, reach=reach,
            report=dict(comid=comid, upstream_comids=[comid, 17040000], cache_hit=False,
                        polygon_area_km2=500., merged_unit_catchments=2, geographic_bounds=[.9,1.9,1.1,2.1]))))

    def tearDown(self):
        for http in self.http_servers:
            http.shutdown()
            http.server_close()
        for app in self.apps:
            app.executor.shutdown(wait=True)
            app.chat.close()
        self.temp.cleanup()

    def app(self):
        with patch('server.MeritStore', return_value=self.store):
            app = server.App(self.store.config, self.cache, shared_config=self.root/'absent.toml', workflow_config=self.settings)
        self.apps.append(app)
        return app

    def catalogue(self, area=100., duplicate=False):
        catalog = self.root/'stations.csv'
        self.store.config['grdc_stations'] = str(catalog)
        with catalog.open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['grdc_no','station_name','river_name','country','longitude','latitude','catchment_area_km2'])
            row = ['123','Fixture','River','Country',1.,2.,area]
            writer.writerow(row)
            if duplicate:
                writer.writerow(row)
        return catalog

    def start_http(self, app):
        http = ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
        http.app = app
        self.http_servers.append(http)
        threading.Thread(target=http.serve_forever, daemon=True).start()
        return http

    def request(self, web_server, path, method='GET', value=None):
        conn = http.client.HTTPConnection('127.0.0.1', web_server.server_port, timeout=5)
        conn.request(method, path, json.dumps(value) if value is not None else None,
                     {'Content-Type':'application/json'})
        response = conn.getresponse()
        result = response.status, json.loads(response.read())
        conn.close()
        return result

    def check_station(self, config, output, snap):
        cp = configparser.ConfigParser(interpolation=None); cp.read(config)
        self.station_configs.append({section:dict(cp[section]) for section in cp.sections()})
        checked = dict(status='snapped', request={'delineation': {
            'minimum_channel_area_km2': cp['delineation'].getfloat('minimum_channel_area_km2')}},
            handoff={'snapped_outlet':dict(self.outlet)}, snapping={})
        if 'selected_reach_origin' in cp['delineation']:
            feature, = json.loads(Path(cp['delineation']['selected_reach']).read_text())['features']
            candidate = dict(reach=feature, comid=feature['properties']['COMID'],
                             snapped=[cp['station'].getfloat(axis) for axis in ('longitude', 'latitude')])
            try:
                with patch('rvic_route_prep.custom_snap_raster.load_study_window', return_value=self.window):
                    proof = selected_reach_check(checked, candidate)
            except QueryError as error:
                if 'not on the D8 channel chain for the selected COMID' not in str(error):
                    raise
                return dict(status='unmatched', snapping={'reason':'no_channel_pixel_on_selected_reach'})
            checked['snapping']['selected_reach_check'] = proof
        return checked

    def delineate(self, check_manifest, output):
        self.delineation_calls += 1
        output.mkdir(parents=True)
        cp = configparser.ConfigParser(interpolation=None)
        cp.read(check_manifest.parent.parent/'station.ini')
        geometry = output/'basin.geojson'; write_private(geometry, self.station_geometry)
        result = dict(status='delineated', request={'source': dict(cp['source'])}, handoff=dict(station_id=cp['station']['id'],
            snapped_outlet=dict(self.outlet), basin_geometry=str(geometry)),
            delineation=dict(area_comparison={'native_basin_area_km2':self.final_area},retained_pixels=13))
        write_private(output/'manifest.json', result)
        return result

    def extract(self, point, comid=17042505, expected_status='completed', **modes):
        app = self.app()
        with patch('rvic_route_prep.merit_input_prep.plan_native', return_value={'bounds':[0,1,2,3]}), \
             patch('rvic_route_prep.merit_input_prep.write_native', return_value={}), \
             patch('rvic_route_prep.custom_basin.delineate_custom_basin', side_effect=self.delineate), \
             patch('rvic_route_prep.custom_station.check_custom_station', side_effect=self.check_station):
            key = app.submit(comid, point, **modes)
            app.executor.shutdown(wait=True)
        self.assertEqual(app.jobs[key]['status'], expected_status, app.jobs[key].get('error'))
        return app, key

    def test_final_area_warning_blocks_new_extraction_and_survives_restart(self):
        self.final_area = 130.
        app, key = self.extract(dict(self.point, reference_area_km2=100.), expected_status='failed')
        job = app.jobs[key]
        self.assertIn('station drainage area', job['error'])
        self.assertNotIn('result', job)
        review = app.spatial._record(job['spatial_review_id'], 'review.json')
        self.assertEqual(review['spatial_release']['status'], 'needs_recheck')
        comparison = review['native_attempts'][0]['reference_area_comparison']
        self.assertEqual(comparison, dict(reference_area_km2=100.,delineated_area_km2=130.,
            relative_difference=.3,warning_threshold=.1,status='warning'))
        self.assertEqual(self.station_configs[0]['station'], dict(id='point_'+key,name='参考站',
            longitude='1.0',latitude='2.0',crs='EPSG:4326',drainage_area_km2='100.0'))
        self.assertEqual(self.station_configs[0]['delineation']['maximum_snap_area_relative_error'], '0.1')
        self.assertNotIn('reference_area_km2', json.dumps(self.station_configs))
        self.assertEqual(self.app().jobs[key], job)

    def test_point_boundary_is_complete_selected_unit_parent_with_separate_station_footprint(self):
        app, key = self.extract(self.point)
        result = app.jobs[key]['result']
        parent = self.parent_result(17042505)
        report = result['report']
        for field in ('boundary', 'exact', 'network', 'reach'):
            self.assertEqual(result[field], parent[field])
        self.assertEqual(result['station_boundary'], json.loads(json.dumps(self.station_geometry)))
        self.assertNotEqual(result['exact'], result['station_boundary'])
        self.assertEqual(report['scope'], 'merit_unit_upstream')
        self.assertEqual(report['polygon_area_km2'], 500.)
        self.assertEqual(report['station_area_km2'], self.final_area)
        self.assertEqual(report['merged_unit_catchments'], 2)
        self.assertEqual(report['upstream_comids'], [17042505, 17040000])
        domain = report['station']['model_domain']
        self.assertEqual(domain['comid'], 17042505)
        geometry = json.loads(Path(domain['geometry']).read_text())
        self.assertEqual(geometry.pop('model_domain')['upstream_comids'], report['upstream_comids'])
        self.assertEqual(geometry, parent['exact'])
        self.assertNotIn('upstream_comids', domain)
        self.assertEqual(json.loads(Path(domain['reach']).read_text()), parent['reach'])
        self.assertEqual(self.app().jobs[key]['result'], result)

    def test_completed_historical_d8_point_restores_its_original_footprint(self):
        app = self.app()
        key = 'd' * 32
        manifest = app.stations.root/key/'old-attempt'/'basin'/'manifest.json'
        station_id = 'point_' + key
        write_private(manifest, dict(status='delineated',
            handoff=dict(station_id=station_id, snapped_outlet=self.outlet)))
        station = dict(id=station_id, name=self.point['name'], requested=[1., 2.], outlet=self.outlet,
                       manifest=str(manifest), manifest_sha256=manifest_identity(manifest),
                       extraction_mode='d8', outlet_mode='point')
        footprint = json.loads(json.dumps(self.station_geometry))
        report = dict(scope='custom_station_d8', polygon_area_km2=130., outlet_mode='point',
                      extraction_mode='d8', station=station, native_cell_count=13, merged_unit_catchments=None)
        app.jobs[key] = dict(id=key, comid=17042505, status='completed', extraction_mode='d8',
                             outlet_mode='point', point=self.point, created=0.,
                             result=dict(report=report, exact=footprint, boundary=footprint))
        app.save_job(key)
        restored = self.app()
        self.assertEqual(restored.jobs[key], app.jobs[key])
        self.assertNotIn('model_domain', restored.jobs[key]['result']['report']['station'])
        with self.assertRaisesRegex(ValueError, 'official MERIT Hydro'):
            restored.stations.accepted(station)
        http = self.start_http(restored)
        self.assertEqual(self.request(http, f'/api/jobs/{key}/boundary.geojson'), (200, footprint))
        self.assertEqual(self.request(http, f'/api/jobs/{key}/report.json'), (200, report))
        self.assertEqual(self.station_configs, [])

    def test_merit_reach_records_modes_without_mutating_the_cached_parent(self):
        app = self.app()
        parent = self.parent_result(17042505)
        with patch.object(self.store, 'upstream', return_value=parent):
            key = app.submit(17042505, extraction_mode='merit', outlet_mode='reach')
            app.executor.shutdown(wait=True)
        self.assertEqual(app.jobs[key]['status'], 'completed')
        self.assertEqual(app.jobs[key]['result']['report']['outlet_mode'], 'reach')
        self.assertNotIn('outlet_mode', parent['report'])
        self.assertNotIn('station', app.jobs[key]['result']['report'])

    def test_invalid_mode_or_outlet_payload_is_rejected_before_queueing(self):
        app = self.app()
        for point, modes in ((self.point, {'outlet_mode':'reach'}), (None, {'outlet_mode':'point'}),
                             (self.point, {'extraction_mode':'unknown'}), (None, {'outlet_mode':'unknown'})):
            with self.subTest(point=point, modes=modes), self.assertRaises(ValueError):
                app.submit(17042505, point, **modes)
        self.assertFalse(app.jobs)

    def test_http_accepts_and_persists_both_merit_outlet_modes(self):
        for extraction_mode, outlet_mode in (('merit', 'point'), ('merit', 'reach')):
            with self.subTest(extraction=extraction_mode, outlet=outlet_mode):
                app = self.app()
                http = self.start_http(app)
                payload = dict(comid=17042505, extraction_mode=extraction_mode, outlet_mode=outlet_mode)
                if outlet_mode == 'point':
                    payload['point'] = self.point
                with patch('rvic_route_prep.merit_input_prep.plan_native', return_value={'bounds':[0,1,2,3]}), \
                     patch('rvic_route_prep.merit_input_prep.write_native', return_value={}), \
                     patch('rvic_route_prep.custom_basin.delineate_custom_basin', side_effect=self.delineate), \
                     patch('rvic_route_prep.custom_station.check_custom_station', side_effect=self.check_station):
                    status, response = self.request(http, '/api/delineate', method='POST', value=payload)
                    self.assertEqual(status, 202, response)
                    app.executor.shutdown(wait=True)
                key = response['job_id']
                self.assertEqual(app.jobs[key]['status'], 'completed', app.jobs[key].get('error'))
                status, report = self.request(http, f'/api/jobs/{key}/report.json')
                self.assertEqual(status, 200)
                self.assertEqual((report['extraction_mode'], report['outlet_mode']),
                                 (extraction_mode, outlet_mode))
                restored = self.app().jobs[key]
                self.assertEqual((restored['extraction_mode'], restored['outlet_mode']),
                                 (extraction_mode, outlet_mode))
                if outlet_mode == 'reach':
                    self.assertNotIn('station', report)
                else:
                    self.assertEqual((report['station']['extraction_mode'], report['station']['outlet_mode']),
                                     (extraction_mode, outlet_mode))
                    self.assertIn('model_domain', report['station'])
                    app.stations.accepted(report['station'])

    def test_http_rejects_new_d8_before_saving_or_dispatching_a_job(self):
        app = self.app()
        http = self.start_http(app)
        for outlet in (dict(outlet_mode='point', point=self.point), dict(outlet_mode='reach'), {}):
            with self.subTest(outlet=outlet), \
                 patch.object(app, 'save_job', wraps=app.save_job) as save, \
                 patch.object(app.executor, 'submit') as dispatch:
                status, response = self.request(http, '/api/delineate', method='POST',
                    value=dict(comid=17042505, extraction_mode='d8', **outlet))
                self.assertEqual(status, 400, response)
                self.assertIn('New tasks support MERIT', response['error'])
                self.assertFalse(app.jobs)
                self.assertEqual(list(app.job_root.glob('*.json.gz')), [])
                save.assert_not_called()
                dispatch.assert_not_called()

    def test_snap_outside_selected_parent_stops_before_delineation(self):
        self.geometry['features'][0]['geometry'] = mapping(box(.999, 1.999, 1.001, 2.001))
        self.outlet['longitude'] = 1.002
        app, key = self.extract(self.point, expected_status='failed')
        self.assertIn('lies outside the selected MERIT modelling basin', app.jobs[key]['error'])
        self.assertEqual(self.delineation_calls, 0)

    def test_model_domain_identity_rejects_changed_cross_attempt_or_cross_comid_geometry(self):
        app, key = self.extract(self.point)
        station = app.jobs[key]['result']['report']['station']
        for mutate, message in (
                (lambda value: value['model_domain'].update(comid=17042506), 'does not match'),
                (lambda value: value['model_domain'].update(geometry=str(self.root/'other.geojson')), 'belongs to a different station extraction')):
            forged = deepcopy(station)
            mutate(forged)
            with self.assertRaisesRegex(ValueError, message):
                app.stations.accepted(forged)
        domain_path = Path(station['model_domain']['geometry'])
        domain_path.write_text('{}')
        with self.assertRaisesRegex(ValueError, 'outputs have changed'):
            app.stations.accepted(station)

    def test_omitted_reference_does_not_add_fields_to_station_or_history(self):
        _, key = self.extract(self.point)
        restored = self.app()
        saved = restored.jobs[key]
        self.assertNotIn('reference_area_km2', saved['point'])
        self.assertNotIn('reference_area_km2', saved['result']['report']['station'])
        self.assertNotIn('reference_area_comparison', saved['result']['report'])
        self.assertNotIn('drainage_area_km2', self.station_configs[0]['station'])

    def test_grdc_extraction_uses_registered_area_and_drops_client_reference(self):
        self.catalogue()
        point = dict(self.point, grdc_station_id='123', reference_area_km2=999.)
        self.assertNotIn('reference_area_km2', selection(point))
        self.assertNotIn('reference_area_km2', selection(dict(point, reference_area_km2='invalid')))
        app, key = self.extract(point)
        report = app.jobs[key]['result']['report']
        self.assertEqual(report['grdc_registered_area_km2'], 100.)
        self.assertEqual(report['reference_area_comparison'], dict(reference_area_km2=100.,
            delineated_area_km2=105.,relative_difference=.05,warning_threshold=.1,status='consistent',source='grdc'))
        self.assertNotIn('reference_area_km2', app.jobs[key]['point'])
        self.assertNotIn('reference_area_km2', report['station'])
        self.assertNotIn('reported_area_km2', self.station_configs[0]['station'])
        self.assertEqual(self.station_configs[0]['station']['drainage_area_km2'], '100.0')
        self.assertEqual(app.stations.accepted(report['station']), Path(report['station']['manifest']))
        self.assertEqual(self.app().jobs[key]['result']['report'], report)

    def test_grdc_missing_registered_area_does_not_block_extraction_or_use_custom_value(self):
        self.catalogue(area='')
        app, key = self.extract(dict(self.point, grdc_station_id='123', reference_area_km2=100.))
        report = app.jobs[key]['result']['report']
        self.assertIsNone(report['grdc_registered_area_km2'])
        self.assertNotIn('reference_area_comparison', report)
        self.assertNotIn('reference_area_km2', report['station'])
        self.assertNotIn('drainage_area_km2', self.station_configs[0]['station'])

    def test_grdc_http_views_refresh_area_without_changing_saved_records_or_configuration(self):
        self.catalogue()
        app, key = self.extract(dict(self.point, grdc_station_id='123'))
        station = deepcopy(app.jobs[key]['result']['report']['station'])
        configuration = dict(task_name='GRDC 记录',purpose='engineering',
            basin=dict(selection_job_id=key,comid=17042505,station=station),
            period={'start':'2000-01-01','end':'2000-01-03'})
        saved = app.chat.save_configuration(key, configuration, 0)
        paths = [app.job_root/f'{key}.json.gz', Path(station['manifest']),
                 app.chat.directory(key)/'configuration.json']
        original_files = {path:path.read_bytes() for path in paths}
        original_job = deepcopy(app.jobs[key])
        http = self.start_http(app)
        # Change the CSV size as well as its value so a coarse filesystem timestamp still invalidates the cache.
        self.catalogue(area='105.00')
        for path, unwrap in ((f'/api/jobs/{key}', lambda value:value['result']['report']),
                             (f'/api/jobs/{key}/report.json', lambda value:value),
                             ('/api/jobs', lambda value:value[0]['result']['report'])):
            status, value = self.request(http, path)
            self.assertEqual(status, 200)
            received = unwrap(value)
            self.assertEqual(received['station'], station)
            self.assertEqual(received['grdc_registered_area_km2'], 105.)
            self.assertEqual(received['reference_area_comparison']['status'], 'consistent')
            self.assertEqual(received['reference_area_comparison']['relative_difference'], 0.)
            self.assertEqual(received['reference_area_comparison']['source'], 'grdc')
        self.assertEqual(self.request(http, f'/api/jobs/{key}/boundary.geojson'), (200, original_job['result']['exact']))
        self.assertEqual(self.request(http, f'/api/jobs/{key}/configuration'), (200, saved))
        self.assertEqual(app.jobs[key], original_job)
        self.assertEqual({path:path.read_bytes() for path in paths}, original_files)
        status, resaved = self.request(http, f'/api/jobs/{key}/configuration', 'POST',
            dict(configuration=saved['configuration'],revision=saved['revision']))
        self.assertEqual(status, 200)
        self.assertEqual(resaved['configuration']['basin']['station'], station)

    def test_grdc_manual_second_candidate_controls_reference_and_native_chain(self):
        self.assertEqual(DEFAULTS['snap_radius_m'], 5000)
        self.catalogue()
        selected = self.candidate(17042506, 2.001)
        self.store.locate = Mock(return_value={'candidates':[self.candidate(17042505, 2.), selected]})
        self.outlet['latitude'] = 2.001
        app, key = self.extract(dict(self.point, grdc_station_id='123'), comid=17042506)
        self.store.locate.assert_called_once_with(1., 2., all_candidates=True, preferred_comid=17042506)
        report = app.jobs[key]['result']['report']
        station = report['station']
        self.assertEqual(station['requested'], [1., 2.])
        self.assertEqual(station['vector_snapped'], [1., 2.001])
        self.assertEqual(station['outlet']['latitude'], 2.001)
        self.assertEqual(station['settings']['snap_radius_m'], 300.)
        self.assertEqual(self.station_configs[0]['station']['latitude'], '2.001')
        self.assertEqual(self.station_configs[0]['station']['drainage_area_km2'], '100.0')
        self.assertEqual(report['selected_reach_check']['comid'], 17042506)
        self.assertEqual(report['selected_reach_check']['status'], 'passed')
        self.assertEqual(report['selected_reach_check']['outlet_pixel'], [1, 2])
        self.assertEqual(report['reference_area_comparison']['status'], 'consistent')
        self.assertEqual(app.stations.accepted(station), Path(station['manifest']))

    def test_grdc_neighbouring_branch_cannot_override_manually_selected_reach(self):
        self.catalogue()
        self.store.locate = Mock(return_value={'candidates':[
            self.candidate(17042505, 2.), self.candidate(17042506, 2.001)]})
        app, key = self.extract(dict(self.point, grdc_station_id='123'),
                                comid=17042506, expected_status='failed')
        self.assertIn('selected MERIT reach has no acceptable native outlet', app.jobs[key]['error'])
        self.assertEqual(self.delineation_calls, 0)

    def test_grdc_radius_is_measured_from_original_station_before_delineation(self):
        self.catalogue()
        candidate = self.candidate(17042505, 2.)
        candidate['snapped'] = [1.02, 2.]
        self.store.locate = Mock(return_value={'candidates':[candidate]})
        app, key = self.extract(dict(self.point, grdc_station_id='123'), expected_status='failed')
        self.assertIn('vector snap point on the reach is outside the station snap radius', app.jobs[key]['error'])
        self.assertEqual(self.station_configs, [])
        candidate['snapped'] = [1.002, 2.]
        self.outlet['longitude'] = 1.004
        app, key = self.extract(dict(self.point, grdc_station_id='123'), expected_status='failed')
        self.assertIn('final native-grid outlet is outside the station snap radius', app.jobs[key]['error'])
        self.assertEqual(self.delineation_calls, 0)

    def test_custom_reference_keeps_true_origin_and_uses_selected_reach(self):
        self.reach_latitudes[17042505] = 2.001
        candidate = self.candidate(17042505, 2.001)
        candidate['snapped'] = [1.002, 2.001]
        self.outlet.update(longitude=1.002, latitude=2.001)
        self.store.locate = Mock(return_value={'candidates':[candidate]})
        app, key = self.extract(dict(self.point, reference_area_km2=100.))
        self.assertEqual(self.station_configs[0]['station']['longitude'], '1.002')
        self.assertEqual(self.station_configs[0]['station']['latitude'], '2.001')
        self.assertEqual(self.station_configs[0]['station']['drainage_area_km2'], '100.0')
        self.assertEqual(self.station_configs[0]['delineation']['selected_reach_origin'], '1.0,2.0')
        report = app.jobs[key]['result']['report']
        self.assertEqual(report['station']['requested'], [1., 2.])
        self.assertEqual(report['selected_reach_check']['status'], 'passed')
        self.assertEqual(report['selected_reach_check']['comid'], 17042505)

    def test_grdc_http_views_exclude_comparison_when_catalogue_area_is_unavailable(self):
        catalog = self.catalogue()
        app, key = self.extract(dict(self.point, grdc_station_id='123'))
        report = app.jobs[key]['result']['report']
        original_job = deepcopy(app.jobs[key])
        http = self.start_http(app)
        for area in ('', None, 'invalid', 'nan', 'inf', 0, -1, 'missing-catalogue', 'duplicate'):
            with self.subTest(area=area):
                if area == 'missing-catalogue':
                    catalog.unlink()
                else:
                    self.catalogue(area=100. if area == 'duplicate' else area, duplicate=area == 'duplicate')
                for path, unwrap in ((f'/api/jobs/{key}', lambda value:value['result']['report']),
                                     (f'/api/jobs/{key}/report.json', lambda value:value)):
                    status, value = self.request(http, path)
                    self.assertEqual(status, 200)
                    received = unwrap(value)
                    self.assertIsNone(received['grdc_registered_area_km2'])
                    self.assertNotIn('reference_area_comparison', received)
                    self.assertEqual(received['station'], report['station'])
        self.assertEqual(app.jobs[key], original_job)
