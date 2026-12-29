"""Local input assembly, native routing execution and unified task handoff."""
import configparser
from copy import deepcopy
from datetime import date, timedelta
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import numpy as np
import pyflwdir
from pyogrio.raw import write
from pyogrio.raw import read as vector_read
import rasterio
from rasterio.shutil import copy as copy_raster
from rasterio.transform import from_origin
import shapely

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'scripts/orchestration'))
import prepare_inputs as prep
from rvic_route_prep.basin_inputs import project
from rvic_route_prep.merit_input_prep import assemble_vectors, plan_native, write_native, local_tile_inventory, dbf_integers
from rvic_route_prep.utils import BuildError


class InputPreparationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='merit_input_prep_')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.transform = from_origin(90., 31., .005, .005)
        self.direction = np.zeros((200, 200), dtype='uint8')
        self.direction[50:120, 70:100] = 1
        self.direction[50:120, 101:131] = 16
        self.direction[50:119, 100] = 4
        flow = pyflwdir.from_array(self.direction, ftype='d8', transform=self.transform, latlon=True)
        self.area = flow.upstream_area(unit='km2').astype('float32')
        self.write_raster('direction.tif', self.direction, 247)
        self.write_raster('area.tif', self.area, -9999.)
        self.rivers, self.catchments = self.root/'rivers.geojson', self.root/'catchments.geojson'
        self.ids = np.array([101, 202, 303])
        self.next = np.array([202, 303, 0])
        self.up1 = np.array([0, 101, 202])
        self.polygons = [shapely.geometry.box(90.35, 31.-end*.005, 90.655, 31.-start*.005)
                         for start, end in ((50, 70), (70, 90), (90, 120))]
        self.write_vectors()
        self.config = json.loads((ROOT/'config/tasks/input-prep.example.json').read_text())
        self.config['output_dir'] = str(self.root/'prepared')
        self.config['request'].update(task_id='synthetic_303', basin={'comid': 303},
            period={'start': '2000-01-01', 'end': '2000-01-02'}, output_root=str(self.root/'tasks'))
        self.config['preparation']['min_free_gb'] = .001
        self.config['request']['resources']['min_free_gb'] = .001
        self.config['sources']['merit_basins']['partitions'] = [dict(rivers=str(self.rivers), catchments=str(self.catchments))]
        self.config['sources']['hydro'].update(direction=str(self.root/'direction.tif'), upstream_area=str(self.root/'area.tif'))
        (self.root/'dem').mkdir(); self.write_raster('dem/tile.tif', np.ones((200, 200), dtype='float32')*100, -9999.)
        self.config['sources']['merit_dem'] = dict(root=str(self.root/'dem'), pattern='*.tif')
        (self.root/'vicglobal').mkdir()
        for name in ('eurasia_params.nc', 'eurasia_domain.nc'):
            (self.root/'vicglobal'/name).write_bytes(b'plan-only-source-placeholder')
        self.config['sources']['vicglobal']['root'] = str(self.root/'vicglobal')
        (self.root/'weather').mkdir()
        self.config['sources']['era5land']['root'] = str(self.root/'weather')
        for variable in ('tp', 't2m', 'u10', 'v10'):
            folder = self.root/'weather'/variable; folder.mkdir()
            for year, month in [(1999, m) for m in (10, 11, 12)] + [(2000, m) for m in range(1, 13)] + [(2001, 1)]:
                (folder/f'era5land_{variable}_{year:04d}{month:02d}.nc').write_bytes(b'plan-only-source-placeholder')
        prefixes = dict(routing_python='route-prep', parameters_python='vic-parameter-prep',
                        meteorology_python='met-forcing-prep', python='rvic', metsim_python='metsim')
        self.config['runtime'] = {key: str(ROOT/'.venv'/value/'bin/python') for key, value in prefixes.items()}
        # This executable is only checked for existence; no model execution is requested.
        self.config['runtime']['vic_binary'] = str(ROOT/'.venv/rvic/bin/python')
        self.config['data_versions'] = {key: 'synthetic-fixture-v1' for key in self.config['data_versions']}
        self.path = self.root/'input.local.json'
        self.write_config()

    def write_config(self):
        self.path.write_text(json.dumps(self.config))

    def write_raster(self, name, values, nodata):
        with rasterio.open(self.root/name, 'w', driver='GTiff', width=values.shape[1], height=values.shape[0],
            count=1, dtype=values.dtype, crs='EPSG:4326', transform=self.transform, nodata=nodata) as ds:
            ds.write(values, 1)

    def write_vectors(self):
        for p in (self.rivers, self.catchments):
            p.unlink(missing_ok=True)
        write(self.catchments, shapely.to_wkb(self.polygons), [self.ids], fields=['COMID'],
              driver='GeoJSON', geometry_type='Polygon', crs='EPSG:4326')
        lines = [shapely.geometry.LineString([(90.5025, 31.-(start+.5)*.005),
                    (90.5025, 31.-(end-.5)*.005)]) for start, end in ((50,70),(70,90),(90,120))]
        areas = np.cumsum([project(p, 4326, 8857).area/1e6 for p in self.polygons])
        arrays = [self.ids, self.next, self.up1, np.zeros(3, dtype='int64'),
                  np.zeros(3, dtype='int64'), np.zeros(3, dtype='int64'), areas]
        write(self.rivers, shapely.to_wkb(lines), arrays,
              fields=['COMID','NextDownID','up1','up2','up3','up4','uparea'],
              driver='GeoJSON', geometry_type='LineString', crs='EPSG:4326')

    def read(self):
        self.write_config()
        return prep.read_config(self.path)

    def cli(self, *args):
        return subprocess.run([str(ROOT/'.venv/route-prep/bin/python'), '-B',
            str(ROOT/'scripts/orchestration/prepare_inputs.py'), '--config', str(self.path), *args],
            capture_output=True, text=True, timeout=90)

    def test_read_only_plan_closes_upstream_without_a_historical_cache(self):
        result = self.cli('--plan')
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(result.stdout)
        self.assertEqual(plan['assembly']['upstream_comids'], [101,202,303])
        self.assertFalse((self.root/'prepared').exists())
        self.assertGreater(plan['native_window']['pixels'], 4270)

    def test_preparation_hands_off_grdc_simulation_without_daily_observations(self):
        profile = self.root / 'grdc.ini'
        profile.write_text('[grdc]\nstations = stations.csv\n')
        catalog = self.root / 'stations.csv'
        catalog.write_text('grdc_no,latitude,longitude,catchment_area_km2\n12345,30.5,90.5,100\n')
        self.config['request']['station'] = {'source': 'grdc', 'station_id': '12345'}
        self.config['grdc_profile'] = str(profile)
        self.config['data_versions']['grdc'] = 'synthetic-catalog-v1'
        self.write_config()
        result = self.cli('--prepare')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        response = json.loads(result.stdout)
        request = prep.normalize(response['request'])
        self.assertEqual(Path(request['templates']['metsim']).read_bytes(), prep.MODEL_FILES['metsim'].read_bytes())
        plan = prep.task_plan(request)
        self.assertEqual(plan['status'], 'planned')
        self.assertEqual(plan['routing_target']['station_id'], '12345')
        self.assertIn('station_routing', plan['stages'])
        self.assertNotIn('temporal', plan['stages']['grdc']['configuration_preview'])
        manifest = json.loads(Path(response['manifest']).read_text())
        recorded = {item['path'] for item in manifest['plan']['source_records']}
        self.assertIn(str(profile), recorded)
        self.assertIn(str(catalog), recorded)
        self.assertFalse((self.root / 'tasks').exists())

    def test_real_cli_prepares_official_inputs_and_validates_downstream_plan(self):
        original = hashlib.sha256((self.root/'direction.tif').read_bytes()).hexdigest()
        result = self.cli('--prepare')
        self.assertEqual(result.returncode, 0, result.stderr)
        response = json.loads(result.stdout)
        manifest = json.loads(Path(response['manifest']).read_text())
        self.assertEqual(manifest['status'], 'prepared')
        self.assertEqual(manifest['validation']['simulation_preflight'], 'not_executed')
        boundary = shapely.geometry.shape(json.loads((self.root/'prepared/boundary.geojson').read_text())['features'][0]['geometry'])
        self.assertTrue(boundary.equals(shapely.union_all(self.polygons)))
        validated = subprocess.run([str(ROOT/'.venv/rvic/bin/python'), '-B', str(ROOT/'scripts/orchestration/run_task.py'),
            '--request', response['request'], '--validate'], capture_output=True, text=True, timeout=30)
        self.assertEqual(validated.returncode, 0, validated.stdout+validated.stderr)
        normalized = json.loads(validated.stdout)
        self.assertEqual(normalized['request_digest'], response['request_digest'])
        self.assertIn(['parameters','meteorology'], normalized['plan']['execution_batches'])
        self.assertFalse((self.root/'tasks').exists())
        self.assertEqual(original, hashlib.sha256((self.root/'direction.tif').read_bytes()).hexdigest())
        snapshot = prep.read_config(self.root/'prepared/preparation.config.json')
        self.assertEqual(snapshot['request']['basin'], {'comid': 303})
        before = Path(response['manifest']).read_bytes()
        again = self.cli('--prepare')
        self.assertEqual(again.returncode, 2)
        self.assertEqual(before, Path(response['manifest']).read_bytes())

    def test_input_preparation_requires_an_explicit_official_upa(self):
        hydro = self.config['sources']['hydro']
        hydro['area_provenance'] = 'derived'
        with self.assertRaisesRegex(ValueError, 'area_provenance=official'):
            self.read()
        hydro.update(area_provenance='official', upstream_area=None)
        with self.assertRaisesRegex(ValueError, 'official MERIT Hydro upa'):
            self.read()
        self.assertFalse((self.root/'prepared').exists())

    def test_tagged_nonofficial_area_cannot_be_declared_official(self):
        for provenance in ('derived', 'D8 accumulated spherical pixel areas; NOT official MERIT upa', 'unknown'):
            with self.subTest(provenance=provenance):
                with rasterio.open(self.root/'area.tif', 'r+') as dataset:
                    dataset.update_tags(area_provenance=provenance)
                with self.assertRaisesRegex(BuildError, 'Expected official MERIT Hydro upa'):
                    prep.make_plan(self.read())

    def test_native_plan_and_write_require_the_official_source_before_reading(self):
        config = self.read()
        hydro = config['sources']['hydro']
        polygon = shapely.union_all(self.polygons)
        policy = config['preparation']
        plan = plan_native(polygon, hydro, policy)
        output = self.root/'native'
        for changes, error in (({'area_provenance': 'derived'}, 'area_provenance=official'),
                               ({'upstream_area': None}, 'official MERIT Hydro upa'),
                               ({'upstream_area': str(self.root/'missing.tif')}, 'official MERIT Hydro upa')):
            with self.subTest(changes=changes):
                source = dict(hydro, **changes)
                with patch('rvic_route_prep.merit_input_prep.local_tile_inventory', side_effect=AssertionError('must not inventory')):
                    with self.assertRaisesRegex(BuildError, error):
                        plan_native(polygon, source, policy)
                with patch('rvic_route_prep.merit_input_prep._read_layer', side_effect=AssertionError('must not read')):
                    with self.assertRaisesRegex(BuildError, error):
                        write_native(plan, source, output)
                self.assertFalse(output.exists())

    def test_daily_meteorology_preparation_and_unified_plan(self):
        weather = self.config['sources']['era5land']
        weather.update(temporal_mode='daily', precipitation_mode='daily_total',
                       file_pattern='{variable}_{year:04d}.nc',
                       tp_file_pattern='rain_{year:04d}.nc')
        for year in (1999, 2000):
            for variable in ('rain', 'tmin', 'tmax', 'wind'):
                (self.root/'weather'/f'{variable}_{year}.nc').write_bytes(b'plan-only-daily-placeholder')
        response = prep.prepare(self.read())
        normalized = prep.normalize(response['request'])
        self.assertEqual(normalized['profiles']['meteorology']['source']['temporal_mode'], 'daily')
        self.assertNotIn('endpoint', normalized['provenance']['meteorology_padding'])
        plan = prep.task_plan(normalized)
        sources = plan['stages']['meteorology']['sources']
        weather_paths = [str(p) for p in sources if 'weather' in str(p)]
        self.assertEqual(len(weather_paths), 8)
        self.assertFalse(any('2001' in p or 'u10' in p or 'v10' in p for p in weather_paths))

    def mswep_source(self):
        self.config['sources'].pop('era5land')
        example = json.loads((ROOT/'config/tasks/mswep-mswx-daily.source.example.json').read_text())
        self.config['sources']['mswep_mswx'] = dict(example['sources']['mswep_mswx'], root=str(self.root/'weather'))
        self.config['data_versions'].pop('era5land')
        self.config['data_versions'].update(mswep='MSWEP-V280-fixture', mswx='MSWX-V100-fixture')

    def test_mswep_mswx_preparation_and_unified_plan(self):
        self.mswep_source()
        start = date(2000, 1, 1) - timedelta(days=90)
        for role in ('tp', 'tmin', 'tmax', 'wind'):
            pattern = self.config['sources']['mswep_mswx'][role + '_file_pattern']
            folder = self.root/'weather'/Path(pattern).parent
            folder.mkdir(parents=True, exist_ok=True)
            for offset in range(90 + 366):
                day = start + timedelta(days=offset)
                (folder/day.strftime('%Y%j.nc')).touch()
        response = prep.prepare(self.read())
        normalized = prep.normalize(response['request'])
        source = normalized['profiles']['meteorology']['source']
        self.assertEqual(source['dataset'], 'mswep_mswx')
        self.assertEqual(source['temporal_mode'], 'daily')
        self.assertEqual(source['gap_fill'], 'error')
        self.assertEqual(normalized['data_versions']['mswep'], 'MSWEP-V280-fixture')
        self.assertEqual(normalized['data_versions']['mswx'], 'MSWX-V100-fixture')
        plan = prep.task_plan(normalized)
        self.assertEqual(plan['status'], 'planned')
        weather_paths = [p for p in plan['stages']['meteorology']['sources'] if 'weather' in str(p)]
        self.assertEqual(len(weather_paths), (90 + 366) * 4)
        self.assertTrue(any('2000060.nc' in p for p in weather_paths))
        self.assertFalse(any('2001' in p for p in weather_paths))
        template = prep.ini(normalized['templates']['metsim'])
        daily_template = template['paths']['daily_file_template']
        self.assertEqual(daily_template, 'mswep_mswx_metsim_daily_{year}.nc')
        self.assertEqual(plan['stages']['forcing']['configuration_preview']['forcing']['daily_template'], daily_template)
        self.assertEqual(template['source']['name'], 'MSWEP V2.8 + MSWX V1.0')
        manifest = json.loads((self.root/'prepared/manifest.json').read_text())
        paths = [r['path'] for r in manifest['plan']['source_records']]
        self.assertIn(str(prep.MSWEP_MSWX_PROFILE), paths)

    def test_annual_mswep_handoff_uses_two_roots_and_exact_state_and_forcing_years(self):
        self.mswep_source()
        self.config['sources']['mswep_mswx'] = dict(file_layout='yearly',
            root=str(self.root/'annual_rain'), mswx_root=str(self.root/'annual_weather'),
            file_pattern='MSWEP_Prec_{year:04d}.nc', time_reference='UTC', time_reference_source='fixture')
        paths = set()
        for year in (1999, 2000):
            paths.add(self.root/'annual_rain'/f'MSWEP_Prec_{year}.nc')
            for role in ('Tmin', 'Tmax', 'Wind'):
                paths.add(self.root/'annual_weather'/role/'Daily_ByYear'/f'MSWX_{role}_{year}.nc')
        for path in paths:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'plan-only placeholder')
        parsed = self.read()
        response = prep.prepare(parsed)
        normalized = prep.normalize(response['request'])
        source = normalized['profiles']['meteorology']['source']
        self.assertEqual(source['mswx_root'], str(self.root/'annual_weather'))
        from config_inspection import inspect_request
        inputs = inspect_request(response['request'], section='paths')['paths']['inputs']
        roots = {row['field']: row['path'] for row in inputs if row['profile'] == 'meteorology'}
        self.assertEqual((roots['source.root'], roots['source.mswx_root']),
                         (source['root'], source['mswx_root']))
        self.assertNotIn('tmin_file_pattern', source)
        plan = prep.task_plan(normalized)
        self.assertEqual(plan['status'], 'planned')
        registered = {Path(p) for p in plan['stages']['meteorology']['sources'] if 'annual_' in str(p)}
        self.assertEqual(registered, paths)
        alias = self.root/'weather-alias'
        alias.symlink_to(source['mswx_root'], target_is_directory=True)
        self.config['request']['output_root'] = str(alias/'tasks')
        with self.assertRaisesRegex(ValueError, 'read-only'):
            self.read()

    def test_mswep_mswx_rejects_ambiguous_source_and_incomplete_versions(self):
        original = deepcopy(self.config)
        self.mswep_source()
        self.config['sources']['era5land'] = original['sources']['era5land']
        with self.assertRaisesRegex(ValueError, 'exactly one meteorological source'):
            self.read()
        self.config['sources'].pop('era5land')
        self.config['data_versions'].pop('mswx')
        with self.assertRaisesRegex(ValueError, 'mswx'):
            self.read()

    def test_mswep_mswx_rejects_source_outputs_before_preparation(self):
        self.mswep_source()
        alias = self.root/'weather_alias'
        alias.symlink_to(self.root/'weather', target_is_directory=True)
        self.config['output_dir'] = str(alias/'prepared')
        with self.assertRaisesRegex(ValueError, 'read-only'):
            self.read()
        self.assertFalse((self.root/'weather/prepared').exists())
        self.config['output_dir'] = str(self.root/'prepared')
        shared = self.root/'shared'
        self.config['request']['output_root'] = str(shared/'VIC5-rvic/task-output')
        with patch.dict(os.environ, {'HYSIMAGENT_READONLY_ROOTS': str(shared)}):
            with self.assertRaisesRegex(ValueError, 'read-only'):
                self.read()

    def test_generated_inputs_run_actual_routing_build(self):
        prep.prepare(self.read())
        env = dict(os.environ, PROJ_DATA=str(ROOT/'.venv/route-prep/share/proj'),
                   GDAL_DATA=str(ROOT/'.venv/route-prep/share/gdal'))
        env.pop('PROJ_LIB', None)
        result = subprocess.run([str(ROOT/'.venv/route-prep/bin/python'), '-B', '-m', 'rvic_route_prep',
            'build', str(self.root/'prepared/routing.local.ini')], env=env,
            capture_output=True, text=True, timeout=90)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        manifest = json.loads((self.root/'prepared/routing_work/merit303/candidate/manifest.json').read_text())
        self.assertEqual(manifest['status'], 'validated')
        self.assertTrue((self.root/'prepared/routing_work/merit303/candidate/outputs/domain.nc').is_file())

    def test_coastal_mouth_preserves_the_supplied_upa(self):
        self.direction[120:, :] = 247
        self.write_raster('direction.tif', self.direction, 247)
        # Distinguish the supplied area from a value calculated along the fixture's D8.
        self.area[119, 100] = 129916.625
        self.write_raster('area.tif', self.area, -9999.)
        prep.prepare(self.read())
        with rasterio.open(self.root/'prepared/native/upstream_area.tif') as ds:
            row, col = ds.index(90.5025, 31.-119.5*.005)
            self.assertEqual(ds.read(1)[row, col], self.area[119, 100])
            self.assertEqual(ds.tags()['area_provenance'], 'official')

    def test_nonterminal_comid_selects_only_its_own_upstream_units(self):
        config = self.read(); config['request']['basin']['comid'] = 202
        plan, _, _ = prep.make_plan(config)
        self.assertEqual(plan['assembly']['upstream_comids'], [101,202])

    def test_invalid_units_are_recorded_only_when_direct_union_is_valid_and_area_conserved(self):
        w,s,e,n = self.polygons[0].bounds
        split = (w+e)/2
        self.polygons[0] = shapely.geometry.MultiPolygon([shapely.geometry.box(w,s,split,n),
                                                        shapely.geometry.box(split,s,e,n)])
        self.assertFalse(self.polygons[0].is_valid)
        self.write_vectors()
        plan, polygon, _ = prep.make_plan(self.read())
        self.assertTrue(polygon.is_valid)
        self.assertEqual(plan['assembly']['invalid_source_unit_polygons'], 1)
        self.assertEqual(plan['assembly']['invalid_source_units'][0]['comid'], 101)
        self.assertLess(abs(plan['assembly']['dissolution_area_relative_change']),1e-10)
        # Nonzero overlap cannot be accepted merely because the union is valid.
        self.polygons[1] = self.polygons[0]
        self.write_vectors()
        with self.assertRaisesRegex(BuildError,'Overlapping'):
            prep.make_plan(self.read())

    def test_missing_upstream_and_inconsistent_reverse_links_are_rejected(self):
        for up1 in (np.array([0,999,202]), np.array([0,0,202])):
            with self.subTest(up1=up1.tolist()):
                self.up1 = up1; self.write_vectors()
                with self.assertRaises(BuildError):
                    prep.make_plan(self.read())
        self.assertFalse((self.root/'prepared').exists())

    def test_duplicate_ids_and_cycle_fail(self):
        self.ids = np.array([101,101,303]); self.write_vectors()
        with self.assertRaisesRegex(BuildError, 'duplicate'):
            prep.make_plan(self.read())
        self.ids = np.array([101,202,303]); self.next = np.array([202,303,101]); self.up1=np.array([303,101,202])
        self.write_vectors()
        with self.assertRaisesRegex(BuildError, 'Cycle'):
            prep.make_plan(self.read())

    def test_budget_blocks_before_native_array_read(self):
        config = self.read(); config['preparation']['max_native_pixels']=100
        with patch('rvic_route_prep.merit_input_prep._read_layer', side_effect=AssertionError('must not read')):
            with self.assertRaisesRegex(BuildError, 'max_native_pixels'):
                prep.make_plan(config)

    def test_misaligned_area_and_missing_coverage_fail_in_plan(self):
        self.transform = from_origin(90.001,31.,.005,.005)
        self.write_raster('area.tif', self.area, -9999.)
        with self.assertRaisesRegex(BuildError, 'lattice'):
            prep.make_plan(self.read())
        self.transform = from_origin(90.,31.,.005,.005)
        self.write_raster('area.tif', self.area[:80,:80], -9999.)
        with self.assertRaisesRegex(BuildError, 'cover'):
            prep.make_plan(self.read())

    def test_unknown_profile_option_and_source_override_fail(self):
        for value in ({'build': {'hourly_cache_max_mbb': 1}}, {'source': {'root': '/elsewhere'}}):
            self.config['profile_overrides']['meteorology'] = value
            with self.assertRaisesRegex(ValueError, 'unknown fields'):
                prep.make_plan(self.read())

    def test_failed_native_build_retains_attempt_without_ready_handoff(self):
        self.direction[60,80] = 3; self.write_raster('direction.tif', self.direction, 247)
        with self.assertRaisesRegex(BuildError, 'D8 code'):
            prep.prepare(self.read())
        manifest = json.loads((self.root/'prepared/manifest.json').read_text())
        self.assertEqual(manifest['status'], 'failed')
        self.assertNotIn('handoff', manifest)

    def test_generated_profiles_freeze_options_and_do_not_copy_regional_originals(self):
        result = prep.prepare(self.read())
        cp = configparser.ConfigParser(interpolation=None); cp.read(self.root/'prepared/meteorology.local.ini')
        self.assertEqual(cp['build']['hourly_cache_max_mb'], '1024')
        self.assertEqual(cp['build']['year_workers'], '2')
        self.assertEqual(cp['source']['gap_fill_max_fraction'], '0.01')
        self.assertNotIn('domain', cp['paths'])
        self.assertEqual(Path(cp['paths']['elevation_root']), self.root/'prepared/dem_index')
        index = self.root/'prepared/dem_index/tile.vrt'
        self.assertFalse(index.is_symlink())
        self.assertLess(index.stat().st_size, 4096)
        with rasterio.open(index) as indexed, rasterio.open(self.root/'dem/tile.tif') as source:
            self.assertEqual(indexed.transform, source.transform)
            self.assertEqual(indexed.crs, source.crs)
            self.assertEqual(indexed.nodata, source.nodata)
            np.testing.assert_array_equal(indexed.read(), source.read())
        from request import normalize, source_files
        normalized = normalize(Path(result['request']))
        for stage in ('parameters', 'meteorology'):
            self.assertIn(str(self.root/'dem/tile.tif'),
                          list(map(str, source_files(normalized, stage))))
        self.assertFalse(list((self.root/'prepared').rglob('*_params.nc')))
        self.assertTrue((self.root/'prepared/templates/UH_all.txt').is_file())
        self.assertEqual(json.loads(Path(result['request']).read_text())['period'], self.config['request']['period'])

    def test_standard_tile_selection_never_opens_far_rasters_and_verifies_near_headers(self):
        for suffix in ('tif', 'vrt'):
            with self.subTest(suffix=suffix):
                folder = self.root/f'native_tiles_{suffix}'; folder.mkdir()
                # An unreadable distant file must not be opened or fingerprinted.
                (folder/f's80w170_dir.{suffix}').write_bytes(b'not a raster')
                near = folder/f'n30e090_dir.{suffix}'
                source = near if suffix == 'tif' else self.root/'native_source.tif'
                with rasterio.open(source, 'w', driver='GTiff', height=6000, width=6000,
                    count=1, dtype='uint8', nodata=247, crs='EPSG:4326',
                    transform=from_origin(90,35,1/1200,1/1200), sparse_ok=True, tiled=True):
                    pass
                if suffix == 'vrt':
                    copy_raster(source, near, driver='VRT')
                headers = local_tile_inventory(folder, f'*.{suffix}', (90.1,30.1,90.2,30.2))
                self.assertEqual([h['path'] for h in headers], [str(near)])
                near.unlink()
                if suffix == 'tif':
                    self.write_raster(str(near.relative_to(self.root)), self.direction, 247)
                else:
                    self.write_raster('wrong_native_source.tif', self.direction, 247)
                    copy_raster(self.root/'wrong_native_source.tif', near, driver='VRT')
                with self.assertRaisesRegex(BuildError, 'name and raster geometry'):
                    local_tile_inventory(folder, f'*.{suffix}', (90.1,30.1,90.2,30.2))

    def test_backing_dem_change_invalidates_stage_signatures_with_unchanged_vrt(self):
        from engine import signature
        result = prep.prepare(self.read())
        request = prep.normalize(result['request'])
        upstream = {'routing': {'artifacts': {}, 'accepted_digest': 'synthetic-routing',
                               'outputs': {'domain': str(self.root/'domain.nc')}}}
        before = {stage: signature(request, stage, upstream)
                  for stage in ('parameters', 'meteorology')}
        index = self.root/'prepared/dem_index/tile.vrt'
        unchanged_index = index.read_bytes()
        source = self.root/'dem/tile.tif'
        original_stat = source.stat()
        with rasterio.open(source, 'r+') as dataset:
            dataset.write(np.full((200, 200), 200, dtype='float32'), 1)
        self.assertEqual(source.stat().st_size, original_stat.st_size)
        os.utime(source, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))
        for stage in before:
            with self.subTest(stage=stage):
                after = signature(request, stage, upstream)
                self.assertNotEqual(before[stage]['sources'][str(source)],
                                    after['sources'][str(source)])
                self.assertNotEqual(prep.digest(before[stage]), prep.digest(after))
        self.assertEqual(index.read_bytes(), unchanged_index)

    def test_bulk_dbf_topology_matches_vector_reader_and_rejects_deleted_records(self):
        pair = {}
        for kind, source in [('rivers',self.rivers),('catchments',self.catchments)]:
            meta, _, geometries, data = vector_read(source)
            target = source.with_suffix('.shp')
            write(target, geometries, data, fields=meta['fields'], crs='EPSG:4326',
                  driver='ESRI Shapefile', geometry_type='LineString' if kind=='rivers' else 'Polygon')
            pair[kind] = str(target)
        self.config['sources']['merit_basins']['partitions'] = [pair]
        plan, _, _ = prep.make_plan(self.read())
        self.assertEqual(plan['assembly']['upstream_comids'], [101,202,303])
        dbf = Path(pair['rivers']).with_suffix('.dbf')
        fields = ['COMID','NextDownID','up1','up2','up3','up4']
        _, _, _, expected = vector_read(pair['rivers'], columns=fields, read_geometry=False)
        for actual, wanted in zip(dbf_integers(dbf,fields).values(),expected):
            np.testing.assert_array_equal(actual,wanted)
        payload = bytearray(dbf.read_bytes()); header = int.from_bytes(payload[8:10],'little')
        payload[header] = ord('*'); dbf.write_bytes(payload)
        with self.assertRaisesRegex(BuildError,'Deleted'):
            prep.make_plan(self.read())


class NativeFootprintCoverageTests(unittest.TestCase):
    """Missing corners are allowed only outside the actual buffered domain and its one-pixel protective boundary."""
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='native_footprint_')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.origin = (-52., -28.)
        self.step = .01
        for layer in ('direction', 'upstream_area'):
            (self.root/layer).mkdir()
        self.source = dict(direction=str(self.root/'direction'), direction_pattern='*.tif',
            upstream_area=str(self.root/'upstream_area'), upstream_area_pattern='*.tif',
            area_units='km2', area_provenance='official', version='synthetic-native-v1')
        self.policy = dict(buffer_m=500, max_native_pixels=100000, max_memory_gb=1)
        self.polygon = shapely.geometry.Polygon([
            (-51.96,-28.04), (-51.64,-28.04), (-51.64,-28.12),
            (-51.88,-28.12), (-51.88,-28.36), (-51.96,-28.36)])
        self.tiles()

    def tile(self, layer, row, col, size=20, *, x_shift=0):
        values = np.full((size, size), 1 if layer == 'direction' else 10,
                         dtype='uint8' if layer == 'direction' else 'float32')
        path = self.root/layer/f'{row}_{col}.tif'
        transform = from_origin(self.origin[0] + col*size*self.step + x_shift,
                                self.origin[1] - row*size*self.step, self.step, self.step)
        with rasterio.open(path, 'w', driver='GTiff', width=size, height=size, count=1,
                           dtype=values.dtype, crs='EPSG:4326', transform=transform,
                           nodata=247 if layer == 'direction' else -9999.) as ds:
            ds.write(values, 1)
            if layer == 'upstream_area':
                ds.update_tags(area_provenance='official')
        return path

    def tiles(self, missing=('direction', 'upstream_area'), *, grid=2, size=20, absent=(1, 1)):
        for layer in ('direction', 'upstream_area'):
            for old in (self.root/layer).glob('*.tif'):
                old.unlink()
            for row in range(grid):
                for col in range(grid):
                    if layer in missing and (row, col) == absent:
                        continue
                    self.tile(layer, row, col, size)

    def test_corner_gap_outside_buffer_stays_nodata(self):
        plan = plan_native(self.polygon, self.source, self.policy)
        coverage = plan['source_coverage']
        self.assertEqual(coverage['halo_native_pixels'], 1)
        self.assertEqual(len(coverage['required_geometry_sha256']), 64)
        output = self.root/'native'
        result = write_native(plan, self.source, output)
        self.assertTrue(result['no_resampling'])
        for layer, filename, nodata in [('direction', 'direction.tif', 247),
                                       ('upstream_area', 'upstream_area.tif', -9999.)]:
            covered = sum(item['destination_window'][2]*item['destination_window'][3]
                          for item in plan['layers'][layer])
            missing = coverage['layers'][layer]['uncovered_window_pixels']
            self.assertGreater(missing, 0)
            self.assertEqual(covered + missing, plan['pixels'])
            with rasterio.open(output/filename) as ds:
                values = ds.read(1)
                self.assertEqual(ds.nodata, nodata)
                self.assertEqual(int((values == nodata).sum()), missing)
                self.assertEqual(ds.transform, rasterio.Affine(*plan['transform']))
                self.assertEqual(ds.tags()['no_resampling'], 'true')
                self.assertEqual(ds.tags()['area_provenance'], 'official')
            self.assertTrue(all('data_sha256' in item for item in result['layers'][layer]))

    def test_required_interior_missing_direction_or_area_still_fails(self):
        polygon = shapely.geometry.box(-51.96, -28.26, -51.74, -28.04)
        for layer in ('direction', 'upstream_area'):
            with self.subTest(layer=layer):
                self.tiles(missing=(layer,), grid=3, size=10)
                with self.assertRaisesRegex(BuildError, 'cover'):
                    plan_native(polygon, self.source, dict(self.policy, buffer_m=0))

    def test_missing_touching_buffer_or_one_pixel_halo_still_fails(self):
        for east in (-51.8, -51.805, -51.81):
            for layer in ('direction', 'upstream_area'):
                with self.subTest(east=east, layer=layer):
                    self.tiles(missing=(layer,))
                    polygon = shapely.geometry.box(-51.96, -28.36, east, -28.04)
                    with self.assertRaisesRegex(BuildError, 'cover'):
                        plan_native(polygon, self.source, dict(self.policy, buffer_m=0))

    def test_complete_coverage_and_existing_lattice_overlap_budget_guards(self):
        self.tiles(missing=())
        plan = plan_native(self.polygon, self.source, self.policy)
        self.assertTrue(all(item['uncovered_window_pixels'] == 0
                            for item in plan['source_coverage']['layers'].values()))
        for policy in (dict(self.policy, max_native_pixels=10),
                       dict(self.policy, max_memory_gb=1e-9)):
            with self.subTest(policy=policy), self.assertRaises(BuildError):
                plan_native(self.polygon, self.source, policy)
        self.tile('upstream_area', 1, 1, x_shift=.001)
        with self.assertRaisesRegex(BuildError, 'lattice'):
            plan_native(self.polygon, self.source, self.policy)
        self.tile('upstream_area', 1, 1)
        duplicate = self.root/'direction/duplicate.tif'
        duplicate.write_bytes((self.root/'direction/0_0.tif').read_bytes())
        with self.assertRaisesRegex(BuildError, 'Overlapping'):
            plan_native(self.polygon, self.source, self.policy)

    def test_default_snapping_selection_remains_full_rectangle(self):
        from rvic_route_prep.custom_snap_raster import _inventory, _select
        headers = _inventory(sorted((self.root/'direction').glob('*.tif')))
        transform = from_origin(-52., -28., .01, .01)
        with self.assertRaisesRegex(BuildError, 'complete snapping window'):
            _select(headers, transform, (-52., -28.4, -51.6, -28.), (40, 40), 'direction')


if __name__ == '__main__':
    unittest.main()
