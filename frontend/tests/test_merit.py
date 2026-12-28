"""Synthetic MERIT selection, cache integrity and history persistence checks."""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import server  # Set interpreter-specific PROJ/GDAL data before importing geospatial libraries.
import prepare_cache
import numpy as np
from pyogrio.raw import write
import shapely
from shapely.geometry import LineString, box

from backend.merit import MeritStore, QueryError, assemble_vectors
from rvic_route_prep.basin_inputs import project


class MeritTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='vic-ui-test-')
        self.root = Path(self.temp.name)
        self.source = self.root/'source'
        self.source.mkdir()
        self.ids = np.array([10000001, 10000002, 10000003], dtype=np.int64)
        self.polygons = [box(i*.1, 0, (i+1)*.1, .1) for i in range(3)]
        self.area = project(shapely.union_all(self.polygons[:2]), 4326, 8857).area / 1e6
        self.config = dict(merit_root=str(self.source), crs_if_missing='EPSG:4326',
            missing_crs_reason='Synthetic WGS84 fixture', max_upstream_units=100)
        self.write_sources()

    def tearDown(self):
        self.temp.cleanup()

    def write_sources(self, wrong_downstream=False, area_scale=1, downstream=None):
        zero = np.zeros(3, dtype=np.int64)
        if downstream is None:
            downstream = (10000003 if wrong_downstream else 10000002, 10000003, 0)
        down = np.array(downstream, dtype=np.int64)
        lines = [LineString([(i*.1+.025, .05), (i*.1+.075, .05)]) for i in range(3)]
        write(self.source/'riv_pfaf_10_fixture.shp', shapely.to_wkb(lines),
            field_data=[self.ids, down, np.array([0, 10000001, 10000002], dtype=np.int64), zero, zero, zero,
                        np.array([self.area/2, self.area, self.area*1.5])*area_scale],
            fields=['COMID', 'NextDownID', 'up1', 'up2', 'up3', 'up4', 'uparea'],
            geometry_type='LineString', crs='EPSG:4326', driver='ESRI Shapefile')
        write(self.source/'cat_pfaf_10_fixture.shp', shapely.to_wkb(self.polygons),
            field_data=[self.ids], fields=['COMID'], geometry_type='Polygon', crs='EPSG:4326', driver='ESRI Shapefile')

    def store(self):
        return MeritStore(self.config, self.root/'cache')

    def test_web_entrypoint_uses_selected_archive_registration(self):
        spatial = self.root/'spatial.json'
        spatial.write_text(json.dumps(dict(self.config, data_cache_root=str(self.root/'data-cache'))))
        registry = self.root/'registration.json'
        registry.write_text(json.dumps(dict(schema_version=1, spatial_config=spatial.name,
                                            workflow_config='workflow.json', task_archive_root='batch/runs')))
        with patch.object(server, 'ROOT', self.root), patch('server.signal.signal'), \
             patch('server.sys.argv', ['server.py', '--registration', str(registry)]), \
             patch('server.ThreadingHTTPServer') as http:
            server.main()
        app = http.return_value.app
        self.assertEqual(app.workflow.archive_root, self.root/'batch/runs')
        self.assertEqual(app.workflow.config_path, self.root/'workflow.json')
        self.assertEqual(app.store.cache, self.root/'.cache')

    def test_web_and_cli_keep_entrypoint_caches_when_registered_cache_disabled(self):
        from backend import run_cli
        storage = self.root/'config/tasks/storage.local.json'
        storage.parent.mkdir(parents=True)
        storage.write_text(json.dumps(dict(schema_version=1, storage_root='/unavailable', cache_dir='../bad')))
        spatial = self.root/'spatial.json'
        spatial.write_text(json.dumps(dict(self.config, display_cache_root=str(self.root/'maps'),
                                          use_registered_data_cache=False)))
        registry = self.root/'registration.json'
        registry.write_text(json.dumps(dict(schema_version=1, spatial_config=spatial.name,
                                            workflow_config='workflow.json', control_root='native')))
        with patch.object(server, 'ROOT', self.root), patch.object(server, 'PROJECT', self.root), \
             patch('server.signal.signal'), patch('server.ThreadingHTTPServer') as http, \
             patch('server.sys.argv', ['server.py', '--registration', str(registry)]):
            server.main()
            web = http.return_value.app.store
        args = run_cli.parser().parse_args(['--registration', str(registry), 'capabilities'])
        with patch.object(run_cli, 'PROJECT', self.root):
            caps = run_cli.dispatch(args)['registration']
            native = run_cli._spatial(*run_cli._settings(args)).store
        self.assertEqual(web.data_cache, self.root/'.cache')
        self.assertEqual(native.data_cache, self.root/'native')
        self.assertEqual(caps['data_cache_root'], str(native.data_cache))
        self.assertEqual(web.display_cache, self.root/'maps')
        self.assertEqual(native.display_cache, web.display_cache)
        self.assertNotIn('data_cache_root', caps['path_errors'])

    def test_switching_archives_preserves_run_indexes_jobs_and_chat(self):
        from backend.tests.vicglobal_fixture import MODEL_DOMAIN, write_region
        from backend.workflow import ArchiveIndexError

        cache = self.root/'web'
        registration = self.root/'registration.json'
        workflow = self.root/'workflow.json'
        workflow.write_text(json.dumps(dict(enabled=True, output_root=str(self.root/'outputs'),
            vicglobal_sources=write_region(self.root), input_preparation=dict(request={},
            sources={'hydro': {'area_provenance': 'official', 'upstream_area': '/fixture/upa.tif'}}))))
        context = dict(basin=dict(comid=10000002, **MODEL_DOMAIN), draft=dict(basin=dict(comid=10000002),
                       purpose='engineering', period=dict(start='2000-01-01', end='2000-01-02')))

        def open_app(archive):
            registration.write_text(json.dumps(dict(schema_version=1, task_archive_root=archive,
                                                     control_root='native', workflow_config=workflow.name)))
            app = server.App(self.config, cache, registration=registration)
            self.addCleanup(app.executor.shutdown)
            self.addCleanup(app.chat.close)
            return app

        first = open_app('a')
        run_a = first.workflow.plan(context)['id']
        with patch.object(first.executor, 'submit'):
            key = first.submit(10000002)
        self.assertEqual(first.workflow.root, cache/'workflows')
        # Simulate an upgrade where the first restart selects a different archive.
        (cache/'web-archive.json').unlink()
        second = open_app('b')
        self.assertEqual(second.jobs, {})
        self.assertNotEqual(first.chat.runtime, second.chat.runtime)
        self.assertEqual(first.store.data_cache, second.store.data_cache)
        run_b = second.workflow.plan(context)['id']
        self.assertNotEqual(run_a, run_b)
        self.assertEqual(open_app(None).jobs, {})
        restored = open_app('a')
        restored.executor.shutdown(wait=True)
        self.assertEqual(restored.jobs[key]['status'], 'completed')
        self.assertEqual(restored.chat.runtime, first.chat.runtime)
        self.assertEqual(restored.workflow.plan(context)['id'], run_a)
        self.assertEqual(open_app('b').workflow.plan(context)['id'], run_b)
        self.assertFalse((self.root/'native').exists())
        # A corrupt index in the current archive must still block planning.
        (first.workflow.root/run_a/'archive.json').write_text('{}')
        with self.assertRaises(ArchiveIndexError):
            open_app('a').workflow.plan(context)

    def test_catalog_drift_invalidates_prior_merit_candidates(self):
        from backend import run_cli
        catalog = self.root/'sources.json'
        sources = dict(spatial=self.config, sources={'hydro': {'direction': 'dir-a'}},
                       data_versions={'routing': 'routing-v1'})
        catalog.write_text(json.dumps(sources))
        spatial, workflow = self.root/'spatial.json', self.root/'workflow.json'
        for config in (spatial, workflow):
            config.write_text(json.dumps(dict(data_sources_profile=catalog.name)))
        with patch.object(run_cli, 'PROJECT', self.root):
            service = run_cli._spatial(self.root/'control', spatial, workflow)
        candidates = service.candidates(dict(extraction_mode='merit', outlet_mode='reach', comid=10000002))
        saved = candidates['candidate_set_id']
        sources['sources']['hydro']['direction'] = 'dir-b'
        catalog.write_text(json.dumps(sources))
        with self.assertRaisesRegex(QueryError, 'modelling registration changed'):
            service.prepare(saved)
        sources['spatial']['merit_root'] = str(self.root/'other-merit')
        catalog.write_text(json.dumps(sources))
        with self.assertRaisesRegex(QueryError, 'Restart the workbench'):
            service.locate(.05, .05)

    def test_capabilities_reports_invalid_cache_paths_and_store_rejects_them(self):
        from backend import run_cli
        spatial = self.root/'spatial.json'
        workflow = self.root/'workflow.json'
        workflow.write_text(json.dumps(dict(output_root=str(self.root/'output'))))
        control = self.root/'control'
        caches = dict(data_cache_root=str(self.root/'data-cache'), display_cache_root=str(self.root/'display-cache'))
        for key, other in (('data_cache_root', 'display_cache_root'), ('display_cache_root', 'data_cache_root')):
            for invalid in ('relative', '', False):
                with self.subTest(field=key, invalid=invalid):
                    config = dict(self.config, **caches)
                    config[key] = invalid
                    spatial.write_text(json.dumps(config))
                    with patch.object(run_cli, 'PROJECT', self.root):
                        registration = run_cli._capabilities(control, spatial, workflow)['registration']
                    self.assertIsNone(registration[key])
                    self.assertEqual(registration[other], caches[other])
                    self.assertEqual(registration['output_root'], str(self.root/'output'))
                    self.assertEqual(set(registration['path_errors']), {key})
                    self.assertIn(key, registration['path_errors'][key])
                    with self.assertRaisesRegex(QueryError, key):
                        MeritStore(config, control)
        spatial.write_text(json.dumps(dict(self.config, data_cache_root='relative')))
        with patch.object(run_cli, 'PROJECT', self.root):
            registration = run_cli._capabilities(control, spatial, workflow)['registration']
        self.assertIsNone(registration['display_cache_root'])
        self.assertIn('data_cache_root', registration['path_errors']['display_cache_root'])
        self.assertFalse(control.exists())

    def test_nonterminal_upstream_excludes_downstream(self):
        result = self.store().upstream(10000002)
        self.assertEqual(result['report']['upstream_comids'], [10000001, 10000002])
        exact = shapely.geometry.shape(result['exact']['features'][0]['geometry'])
        self.assertTrue(exact.equals(shapely.union_all(self.polygons[:2])))
        self.assertFalse(exact.intersects(box(.21, .01, .29, .09)))
        self.assertAlmostEqual(result['report']['polygon_area_km2'], self.area, places=6)

    def test_topology_is_loaded_once_per_partition_per_extraction(self):
        store = self.store()
        with patch.object(store, 'topology', wraps=store.topology) as lookup:
            store.upstream(10000003)
        self.assertEqual(lookup.call_count, 1,
            'A basin traversal must not repeat remote source checks for every river')

    def test_exact_snapshot_and_completed_result_cache(self):
        store = self.store()
        local = store.exact_partition('10', lambda *args, **kwargs: None)
        for key in ('rivers', 'catchments'):
            for suffix in ('.shp', '.shx', '.dbf', '.prj', '.cpg'):
                original = Path(store.pairs['10'][key]).with_suffix(suffix)
                if original.exists():
                    self.assertEqual(original.read_bytes(), Path(local[key]).with_suffix(suffix).read_bytes())
        first = store.upstream(10000002)
        with patch('backend.merit.assemble_vectors', side_effect=AssertionError('Cached result must skip assembly')):
            second = store.upstream(10000002)
        self.assertTrue(second['report']['cache_hit'])
        self.assertTrue(shapely.geometry.shape(first['exact']['features'][0]['geometry']).equals_exact(
            shapely.geometry.shape(second['exact']['features'][0]['geometry']), 0))
        self.assertEqual(first['exact']['features'][0]['properties'], second['exact']['features'][0]['properties'])
        self.write_sources()
        with patch('backend.merit.assemble_vectors', wraps=assemble_vectors) as assembly:
            refreshed = store.upstream(10000002)
        self.assertEqual(assembly.call_count, 1)
        self.assertFalse(refreshed['report']['cache_hit'])

    def test_completed_job_survives_service_restart(self):
        for mode, config, control, data, display, fallback in self.cache_layouts():
            with self.subTest(mode=mode):
                app = server.App(config, control, data_cache_default=fallback)
                self.assertEqual(app.stations.root, data/'stations')
                key = app.submit(10000002)
                app.executor.shutdown(wait=True)
                self.assertEqual(app.jobs[key]['status'], 'completed')
                self.assertTrue((control/'jobs'/f'{key}.json.gz').is_file())
                for other in {data, display} - {control}:
                    self.assertFalse((other/'jobs').exists())
                restored = server.App(config, control, data_cache_default=fallback)
                try:
                    self.assertEqual(restored.jobs[key]['result']['report']['comid'], 10000002)
                    self.assertEqual(restored.jobs[key]['result']['exact'],
                                     json.loads(json.dumps(app.jobs[key]['result']['exact'])))
                finally:
                    restored.executor.shutdown(wait=True)

    def test_nearest_uses_original_reach(self):
        result = self.store().locate(.05, .05)
        self.assertEqual(result['candidates'][0]['comid'], 10000001)
        self.assertLess(result['candidates'][0]['distance_m'], 1)

    def test_scientific_search_keeps_exact_candidates_beyond_display_three(self):
        ids = np.arange(10000001, 10000007, dtype=np.int64)
        lines = [LineString([(.04, y), (.06, y)]) for y in (.001, .002, .003, .004, .005, .06)]
        write(self.source/'riv_pfaf_10_fixture.shp', shapely.to_wkb(lines),
              field_data=[ids, np.zeros(6, dtype=np.int64), np.array([100, np.nan, 102, 103, 104, 105])],
              fields=['COMID', 'NextDownID', 'uparea'], geometry_type='LineString',
              crs='EPSG:4326', driver='ESRI Shapefile')
        store = self.store()
        full = store.locate(.05, 0, all_candidates=True)
        self.assertEqual([row['comid'] for row in full['candidates']], ids[:5].tolist())
        self.assertIsNone(full['candidates'][1]['uparea_km2'])
        self.assertEqual(full['candidate_count'], 5)
        preview = store.locate(.05, 0, preferred_comid=int(ids[4]))
        self.assertEqual([row['comid'] for row in preview['candidates']], ids[[0, 1, 4]].tolist())
        self.assertTrue(preview['preferred_found'])

    def test_same_merit_path_keeps_nearest_through_noneligible_reach(self):
        a, b, c = self.ids.tolist()
        candidates = [dict(comid=a, uparea_km2=100, distance_m=22),
                      dict(comid=b, uparea_km2=111, distance_m=8),
                      dict(comid=c, uparea_km2=90, distance_m=21)]
        result = self.store().reach_shortlist(candidates, 100)
        self.assertTrue(result['topology_complete'])
        self.assertEqual(result['groups'], [dict(representative=candidates[2], backups=[candidates[0]])])
        self.assertEqual(result['downstream_candidates'][a], dict(comid=c, reach_steps=2))
        self.assertEqual(result['excluded'][0]['area_filter'], 'outside_vector_area_tolerance')
        self.assertEqual(set(result['topology_sources']), {'10'})
        candidates[2]['distance_m'] = 22
        result = self.store().reach_shortlist(candidates, 100)
        self.assertEqual(result['groups'], [dict(representative=candidates[0], backups=[candidates[2]])])
        self.assertTrue(result['distance_tie'])
        self.assertFalse(result['rank_tie'])
        candidates[2]['uparea_km2'] = 100
        self.assertTrue(self.store().reach_shortlist(candidates, 100)['rank_tie'])

    def test_shared_downstream_does_not_merge_merit_tributaries(self):
        self.write_sources(wrong_downstream=True)
        a, b, c = self.ids.tolist()
        candidates = [dict(comid=a, uparea_km2=100, distance_m=12),
                      dict(comid=b, uparea_km2=100, distance_m=9),
                      dict(comid=c, uparea_km2=110, distance_m=3)]
        result = self.store().reach_shortlist(candidates, 100)
        self.assertTrue(result['topology_complete'])
        self.assertEqual([group['representative']['comid'] for group in result['groups']], [b, a])
        self.assertEqual(result['shared'], [candidates[2]])

    def test_missing_or_cyclic_merit_paths_cannot_establish_unique_route(self):
        a, b, c = self.ids.tolist()
        candidates = [dict(comid=a, uparea_km2=100, distance_m=12),
                      dict(comid=b, uparea_km2=100, distance_m=9)]
        for downstream, reason in (((b, 10009999, 0), 'missing_reach'),
                                    ((b, 11000001, 0), 'missing_partition'),
                                    ((b, c, a), 'cycle')):
            with self.subTest(reason=reason):
                self.write_sources(downstream=downstream)
                result = self.store().reach_shortlist(candidates, 100)
                self.assertFalse(result['topology_complete'])
                self.assertIn(reason, {problem['reason'] for problem in result['topology_problems']})

    def test_queries_do_not_modify_source(self):
        before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.source.iterdir()}
        store = self.store()
        data = store.map_data((-.01, -.01, .31, .11), 11, True)
        self.assertEqual(len(data['rivers']['features']), 3)
        self.assertEqual(len(data['units']['features']), 3)
        store.upstream(10000002)
        after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.source.iterdir()}
        self.assertEqual(before, after)

    def test_declared_missing_crs_applies_to_all_vector_reads(self):
        for path in self.source.glob('*.prj'):
            path.unlink()
        before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.source.iterdir()}
        store = self.store()
        data = store.map_data((-.01, -.01, .31, .11), 11, True)
        self.assertEqual(len(data['rivers']['features']), 3)
        self.assertEqual(len(data['units']['features']), 3)
        self.assertEqual(store.locate(.05, .05)['candidates'][0]['comid'], 10000001)
        self.assertEqual(store.upstream(10000002)['report']['upstream_comids'], [10000001, 10000002])
        after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.source.iterdir()}
        self.assertEqual(before, after)

    def test_missing_crs_requires_an_explicit_declaration(self):
        (self.source/'riv_pfaf_10_fixture.prj').unlink()
        self.config['crs_if_missing'] = None
        with self.assertRaisesRegex(QueryError, 'crs_if_missing'):
            self.store().map_data((-.01, -.01, .31, .11), 11, False)

    def test_resource_limit_stops_extraction(self):
        self.config['max_upstream_units'] = 1
        with self.assertRaisesRegex(QueryError, 'upstream catchments'):
            self.store().upstream(10000002)

    def test_interactive_extraction_skips_reverse_link_acceptance(self):
        self.write_sources(wrong_downstream=True)
        result = self.store().upstream(10000002)
        self.assertEqual(result['report']['upstream_comids'], [10000001, 10000002])
        self.assertEqual(result['report']['validation'], 'not_run')
        sources = dict(partitions=[self.store().pairs['10']], maximum_area_relative_error=.01)
        with self.assertRaisesRegex(Exception, 'Inconsistent upstream'):
            assemble_vectors(10000002, sources)

    def test_interactive_extraction_skips_area_acceptance(self):
        self.write_sources(area_scale=10)
        result = self.store().upstream(10000002)
        self.assertAlmostEqual(result['report']['polygon_area_km2'], self.area, places=6)
        self.assertEqual(result['report']['geometry_acceptance'], 'not_evaluated')
        self.assertNotIn('area_relative_error', result['report'])
        self.assertNotIn('invalid_source_units', result['report'])
        sources = dict(partitions=[self.store().pairs['10']], maximum_area_relative_error=.01)
        with self.assertRaisesRegex(Exception, 'area disagreement'):
            assemble_vectors(10000002, sources)

    def add_us_source(self):
        ids = np.array([73000001], dtype=np.int64)
        write(self.source/'riv_pfaf_73_fixture.shp',
            shapely.to_wkb([LineString([(-100, 35), (-95, 36), (-90, 35)])]),
            field_data=[ids, np.array([0], dtype=np.int64), np.array([500000.0])],
            fields=['COMID', 'NextDownID', 'uparea'],
            geometry_type='LineString', crs='EPSG:4326', driver='ESRI Shapefile')
        write(self.source/'cat_pfaf_73_fixture.shp', shapely.to_wkb([box(-100, 34, -90, 37)]),
            field_data=[ids], fields=['COMID'], geometry_type='Polygon',
            crs='EPSG:4326', driver='ESRI Shapefile')

    def test_us_overview_shows_major_rivers(self):
        self.add_us_source()
        data = self.store().map_data((-125, 24, -66, 50), 4, False)
        self.assertEqual([f['properties']['COMID'] for f in data['rivers']['features']], [73000001])

    def test_prepared_overview_avoids_partition_reads(self):
        self.add_us_source()
        store = self.store()
        store.prepare_overview()
        with patch.object(store, 'db', side_effect=AssertionError('No per-partition read at overview zoom')):
            with patch.object(store, 'source_files', side_effect=AssertionError('No NAS metadata on viewport queries')):
                data = store.map_data((-125, 24, -66, 50), 4, False)
        self.assertEqual(len(data['rivers']['features']), 1)

    def test_display_databases_close_connections_before_publication(self):
        self.add_us_source()
        store = self.store()
        connections, published = [], []
        real_connect, real_replace = sqlite3.connect, Path.replace

        def connect(*args, **kwargs):
            connection = real_connect(*args, **kwargs)
            connections.append(connection)
            self.addCleanup(connection.close)
            return connection

        def replace(source, target):
            if source.suffix == '.building' and Path(target).suffix == '.sqlite':
                for connection in connections:
                    with self.assertRaises(sqlite3.ProgrammingError):
                        connection.execute('SELECT 1')
                published.append(Path(target))
            return real_replace(source, target)

        with patch('backend.merit.sqlite3.connect', side_effect=connect), patch.object(Path, 'replace', replace):
            overview = store.prepare_overview()
        self.assertTrue(connections)
        self.assertEqual(len(published), len(store.pairs) + 1)
        self.assertEqual(published[-1], overview)
        self.assertTrue(all(path.is_file() for path in published))
        self.assertEqual(len(store.overview_rows((-125, 24, -66, 50), 5000, 10)), 1)

    def test_display_cache_root_requires_absolute_path_and_null_uses_data_cache(self):
        for value in ('relative/cache', '', ' ', False, 1, {}):
            with self.subTest(value=value):
                self.config['display_cache_root'] = value
                with self.assertRaisesRegex(QueryError, 'display_cache_root'):
                    self.store()
        self.config.update(display_cache_root=None, data_cache_root=str(self.root/'data-cache'))
        store = self.store()
        self.assertEqual(store.display_cache, store.data_cache)

    def cache_layouts(self):
        for mode in ('default', 'registered', 'data', 'display'):
            control = self.root/mode/'control'
            data = control if mode == 'default' else self.root/mode/'data'
            display = data if mode != 'display' else self.root/mode/'display'
            config = dict(self.config)
            if mode in ('data', 'display'):
                config['data_cache_root'] = str(data)
            if display != data:
                config['display_cache_root'] = str(display)
            fallback = {'registered': data, 'data': self.root/'unused'}.get(mode)
            yield mode, config, control, data, display, fallback

    def test_published_maps_and_basin_cache_follow_configured_roots(self):
        self.add_us_source()
        for mode, config, control, data, display, fallback in self.cache_layouts():
            with self.subTest(mode=mode):
                prepare_cache.prepare(config, control, data_cache_default=fallback)
                store = MeritStore(config, control, data_cache_default=fallback)
                self.assertFalse((self.root/'unused').exists())
                self.assertEqual((store.cache, store.data_cache, store.display_cache),
                                 (control, data, display))
                for name in ('preparation.json', 'preparation.lock', 'display-manifest.json'):
                    self.assertTrue((display/name).is_file())
                    for other in {control, data} - {display}:
                        self.assertFalse((other/name).exists())
                self.assertEqual(len(list(display.glob('rivers-*.sqlite'))), 2)
                self.assertEqual(len(list(display.glob('overview-*.sqlite'))), 1)
                for other in {control, data} - {display}:
                    self.assertFalse(list(other.glob('*.sqlite')))
                with patch.object(store, 'source_files', side_effect=AssertionError('No source checks for published maps')):
                    for zoom in (3, 4, 7, 10):
                        self.assertEqual(len(store.map_data((-125, 24, -66, 50), zoom, False)['rivers']['features']), 1)
                first = store.upstream(10000002)
                with patch('backend.merit.assemble_vectors', side_effect=AssertionError('Reuse the precise basin cache')):
                    second = MeritStore(config, control, data_cache_default=fallback).upstream(10000002)
                self.assertTrue(second['report']['cache_hit'])
                self.assertEqual(json.loads(json.dumps(first['exact'])), second['exact'])
                self.assertTrue((data/'basins/10000002.json.gz').is_file())
                self.assertTrue(list((data/'exact-vectors').glob('*/receipt.json')))
                for other in {control, display} - {data}:
                    self.assertFalse((other/'basins').exists())
                    self.assertFalse((other/'exact-vectors').exists())


class CacheIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='vic-cache-check-')
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'rivers.sqlite'
        with closing(sqlite3.connect(self.path)) as connection, connection:
            connection.execute('CREATE TABLE reaches(comid INTEGER PRIMARY KEY, area REAL)')
            connection.executemany('INSERT INTO reaches VALUES(?, ?)', [(1, 10), (2, 20), (3, 30)])
        self.connections = []
        self.real_connect = sqlite3.connect

    def connect(self, *args, **kwargs):
        connection = self.real_connect(*args, **kwargs)
        self.connections.append(connection)
        self.addCleanup(connection.close)
        return connection

    def assert_closed(self):
        self.assertTrue(self.connections)
        for connection in self.connections:
            with self.assertRaises(sqlite3.ProgrammingError):
                connection.execute('SELECT 1')

    def test_snapshot_at_limit_retains_count_and_closes_connection(self):
        original = self.path.read_bytes()
        with patch.object(prepare_cache, 'MEMORY_CHECK_LIMIT', len(original)), \
                patch('prepare_cache.sqlite3.connect', side_effect=self.connect) as connect:
            self.assertEqual(prepare_cache.check_database(self.path), (3, len(original)))
        connect.assert_called_once_with(':memory:', uri=False)
        self.assert_closed()
        self.assertEqual(self.path.read_bytes(), original)

    def test_over_limit_falls_back_to_read_only_disk_and_closes_connection(self):
        size = self.path.stat().st_size
        with patch.object(prepare_cache, 'MEMORY_CHECK_LIMIT', size - 1), \
                patch('prepare_cache.sqlite3.connect', side_effect=self.connect) as connect, \
                patch.object(Path, 'open', side_effect=AssertionError('No large in-memory snapshot')):
            self.assertEqual(prepare_cache.check_database(self.path), (3, size))
        connect.assert_called_once_with(f'file:{self.path}?mode=ro', uri=True)
        self.assert_closed()

    def test_corrupt_snapshot_is_rejected_and_connection_closed(self):
        data = bytearray(self.path.read_bytes())
        data[:16] = b'not a database!!'
        self.path.write_bytes(data)
        with patch('prepare_cache.sqlite3.connect', side_effect=self.connect):
            with self.assertRaises(sqlite3.DatabaseError):
                prepare_cache.check_database(self.path)
        self.assert_closed()

    def test_changed_source_is_rejected_and_connection_closed(self):
        before = self.path.stat()

        def connect(*args, **kwargs):
            connection = self.connect(*args, **kwargs)
            os.utime(self.path, ns=(before.st_atime_ns, before.st_mtime_ns + 1_000_000))
            return connection

        with patch('prepare_cache.sqlite3.connect', side_effect=connect):
            with self.assertRaisesRegex(RuntimeError, 'Cache changed during integrity check'):
                prepare_cache.check_database(self.path)
        self.assert_closed()


if __name__ == '__main__':
    unittest.main(verbosity=2)
