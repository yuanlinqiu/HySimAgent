"""Independent station observations, native reach selection and upstream assembly."""
import configparser
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pyflwdir
from pyogrio.raw import write
import rasterio
from rasterio.transform import from_origin
import shapely
from shapely.geometry import LineString, box

from rvic_route_prep.basin_inputs import project
from rvic_route_prep.custom_merit import (prepare_station_selection, validate_station_entry,
                                         verify_station_selection)
from rvic_route_prep.custom_station import check_custom_station, load_custom_station_config
from rvic_route_prep.utils import BuildError


def station_fixture(root, resolution=.02):
    """Create local synthetic sources with a multi-cell 0.1-degree parent domain."""
    fixture = CustomMeritTests()
    fixture.fixture_root = Path(root)
    fixture.fixture_resolution = resolution
    fixture.setUp()
    return fixture.config, fixture.sources


class CustomMeritTests(unittest.TestCase):
    def setUp(self):
        if hasattr(self, 'fixture_root'):
            self.root = self.fixture_root
            self.root.mkdir(parents=True, exist_ok=True)
        else:
            temporary = tempfile.TemporaryDirectory(prefix='custom_merit_')
            self.addCleanup(temporary.cleanup)
            self.root = Path(temporary.name)
        resolution = getattr(self, 'fixture_resolution', .01)
        self.transform = from_origin(90, 31, resolution, resolution)
        self.direction = np.zeros((32, 32), dtype='uint8')
        self.direction[3:26, 15] = 4
        self.direction[26, 15] = 0
        self.direction[3:14, 12:15] = 1
        self.direction[3:14, 16:19] = 16
        self.direction[14, 4:15] = 1
        self.write_rasters()
        self.rivers = self.root / 'rivers.geojson'
        self.catchments = self.root / 'catchments.geojson'
        self.polygons = [self.rectangle(3, 12, 8, 19), self.rectangle(8, 12, 14, 19),
                         self.rectangle(14, 4, 15, 12), self.rectangle(14, 12, 27, 19)]
        self.ids = np.array([10, 20, 30, 40], dtype='int64')
        self.downstream = np.array([20, 40, 40, 0], dtype='int64')
        self.up1 = np.array([0, 10, 0, 20], dtype='int64')
        self.up2 = np.array([0, 0, 0, 30], dtype='int64')
        self.lines = [LineString([self.center(3, 15), self.center(8, 15)]),
                      LineString([self.center(8, 15), self.center(14, 15)]),
                      LineString([self.center(14, 4), self.center(14, 15)]),
                      LineString([self.center(14, 15), self.center(26, 15)])]
        self.write_vectors()
        self.sources = dict(partitions=[dict(rivers=str(self.rivers), catchments=str(self.catchments))],
                            maximum_area_relative_error=.01)
        (self.root / 'discharge.csv').write_text(
            'year,month,day,discharge_m3_s\n2000,1,1,0\n2000,1,2,\n2000,1,3,12.5\n')
        lon, lat = self.center(10, 15)
        self.config = self.root / 'station.ini'
        self.config.write_text(f'''[station]
id = LOCAL_0007
longitude = {lon}
latitude = {lat}
crs = EPSG:4326
drainage_area_km2 = {self.area[10, 15]}

[observations]
path = discharge.csv
format = csv_ymd
day_timezone = UTC

[source]
dataset = merit_hydro
version = synthetic-fixture-v1
direction = direction.tif
upstream_area = upstream_area.tif
encoding = arcgis
area_units = km2
upstream_area_provenance = official

[delineation]
method = merit_hydro_d8
study_bounds = 90,{31 - 32 * resolution},{90 + 32 * resolution},31
snap_radius_m = 100
snap_policy = review_candidates
max_native_pixels = 2000
maximum_snap_area_relative_error = 0.01
''')

    def center(self, row, col):
        return self.transform * (col + .5, row + .5)

    def rectangle(self, r0, c0, r1, c1):
        west, north = self.transform * (c0, r0)
        east, south = self.transform * (c1, r1)
        return box(west, south, east, north)

    def write_rasters(self):
        flow = pyflwdir.from_array(self.direction, ftype='d8', transform=self.transform, latlon=True)
        self.area = flow.upstream_area(unit='km2').astype('float32')
        for name, values, nodata in [('direction.tif', self.direction, 247),
                                     ('upstream_area.tif', self.area, -9999.)]:
            with rasterio.open(self.root / name, 'w', driver='GTiff', width=32, height=32, count=1,
                dtype=values.dtype, crs='EPSG:4326', transform=self.transform, nodata=nodata) as dataset:
                dataset.write(values, 1)

    def write_vectors(self):
        self.rivers.unlink(missing_ok=True)
        self.catchments.unlink(missing_ok=True)
        areas = np.array([project(poly, 4326, 8857).area / 1e6 for poly in self.polygons])
        published = np.array([areas[0], areas[0] + areas[1], areas[2], areas.sum()])
        write(self.catchments, shapely.to_wkb(self.polygons), [self.ids], fields=['COMID'],
              driver='GeoJSON', geometry_type='Polygon', crs='EPSG:4326')
        arrays = [self.ids, self.downstream, self.up1, self.up2, np.zeros(4, dtype='int64'),
                  np.zeros(4, dtype='int64'), published]
        write(self.rivers, shapely.to_wkb(self.lines), arrays,
              fields=['COMID', 'NextDownID', 'up1', 'up2', 'up3', 'up4', 'uparea'],
              driver='GeoJSON', geometry_type='LineString', crs='EPSG:4326')

    def update_config(self, section, key, value):
        parser = configparser.ConfigParser(interpolation=None)
        parser.read(self.config)
        if value is None:
            parser.remove_option(section, key)
        else:
            parser[section][key] = value
        with self.config.open('w') as stream:
            parser.write(stream)

    def test_fixed_csv_defaults_keep_zero_and_blank_missing_days(self):
        request = load_custom_station_config(self.config)
        self.assertEqual(request['observations']['start'], '2000-01-01')
        self.assertEqual(request['observations']['end'], '2000-01-03')
        report = check_custom_station(self.config)
        self.assertEqual(report['observations']['coverage']['valid_days'], 2)
        self.assertEqual(report['observations']['coverage']['missing_reasons'], {'blank_discharge': 1})
        self.assertEqual(report['observations']['metadata']['station_id'], 'LOCAL_0007')

    def test_observations_and_reported_area_are_required_for_merit_entry(self):
        self.update_config('station', 'drainage_area_km2', None)
        with self.assertRaisesRegex(BuildError, 'positive station.drainage_area_km2'):
            validate_station_entry(self.config)

    def test_missing_or_all_blank_observations_fail_before_spatial_selection(self):
        (self.root / 'discharge.csv').write_text('year,month,day,discharge_m3_s\n2000,1,1,\n')
        with self.assertRaisesRegex(BuildError, 'at least one valid'):
            validate_station_entry(self.config)
        parser = configparser.ConfigParser(interpolation=None)
        parser.read(self.config)
        parser.remove_section('observations')
        with self.config.open('w') as stream:
            parser.write(stream)
        with self.assertRaisesRegex(BuildError, 'requires its own observations'):
            validate_station_entry(self.config)

    def test_selection_assembles_complete_upstream_and_retains_actual_station(self):
        output = self.root / 'selection'
        report = prepare_station_selection(self.config, self.sources, output)
        self.assertEqual(report['status'], 'selected')
        self.assertEqual(report['comid'], 20)
        self.assertEqual(report['assembly']['upstream_comids'], [10, 20])
        self.assertEqual(report['station_id'], 'LOCAL_0007')
        self.assertEqual(report['accepted_station']['source_pixels']['direction']['row'], 10)
        self.assertEqual(report['domain_outlet']['source_pixels']['direction']['row'], 13)
        self.assertEqual(report['domain_outlet']['source_pixels']['direction']['col'], 15)
        self.assertEqual(report['observations']['path'], str(self.root / 'discharge.csv'))
        self.assertEqual(verify_station_selection(output / 'manifest.json'), report)
        self.assertEqual(report, json.loads((output / 'manifest.json').read_text()))
        polygon = shapely.geometry.shape(json.loads(Path(report['outputs']['boundary']).read_text())['features'][0]['geometry'])
        self.assertTrue(polygon.equals(shapely.union_all(self.polygons[:2])))

    def test_confluence_predecessor_follows_diagonal_D8_not_row_arithmetic(self):
        self.direction[12, 15] = 8
        self.direction[13, 14] = 2
        self.direction[13, 15] = 0
        self.write_rasters()
        report = prepare_station_selection(self.config, self.sources, self.root / 'selection')
        pixel = report['domain_outlet']['source_pixels']['direction']
        self.assertEqual((pixel['row'], pixel['col']), (13, 14))

    def test_containment_alone_cannot_accept_unconnected_station(self):
        self.direction[10, 13] = 0
        self.write_rasters()
        lon, lat = self.center(10, 13)
        for key, value in [('longitude', lon), ('latitude', lat), ('drainage_area_km2', self.area[10, 13])]:
            self.update_config('station', key, str(value))
        output = self.root / 'selection'
        with self.assertRaisesRegex(BuildError, 'needs review'):
            prepare_station_selection(self.config, self.sources, output)
        saved = json.loads((output / 'manifest.json').read_text())
        self.assertEqual(saved['status'], 'needs_review')
        self.assertIn('does not drain', saved['comid_selection']['candidates'][0]['reason'])

    def test_reversed_reach_coordinate_order_preserves_selection(self):
        self.lines = [LineString(list(line.coords)[::-1]) for line in self.lines]
        self.write_vectors()
        report = prepare_station_selection(self.config, self.sources, self.root / 'selection')
        self.assertEqual(report['comid'], 20)
        self.assertEqual(report['domain_outlet']['source_pixels']['direction']['row'], 13)

    def test_missing_downstream_partition_retains_failed_candidate_evidence(self):
        self.downstream[1] = 999
        self.write_vectors()
        output = self.root / 'selection'
        with self.assertRaisesRegex(BuildError, 'needs review'):
            prepare_station_selection(self.config, self.sources, output)
        saved = json.loads((output / 'manifest.json').read_text())
        self.assertIn('Missing downstream MERIT COMID 999', saved['comid_selection']['candidates'][0]['reason'])

    def test_existing_attempt_and_changed_observations_are_rejected(self):
        output = self.root / 'selection'
        prepare_station_selection(self.config, self.sources, output)
        before = (output / 'manifest.json').read_bytes()
        with self.assertRaises(FileExistsError):
            prepare_station_selection(self.config, self.sources, output)
        self.assertEqual((output / 'manifest.json').read_bytes(), before)
        with (self.root / 'discharge.csv').open('a') as stream:
            stream.write('2000,1,4,2\n')
        with self.assertRaisesRegex(BuildError, 'content changed'):
            verify_station_selection(output / 'manifest.json')

    def test_station_selection_requires_official_upstream_area(self):
        for provenance, area, expected in [
                ('official', None, 'Missing .*upstream_area'),
                ('derived', 'upstream_area.tif', 'upstream_area_provenance.*official')]:
            with self.subTest(provenance=provenance):
                self.update_config('source', 'upstream_area_provenance', provenance)
                self.update_config('source', 'upstream_area', area)
                output = self.root / provenance
                with self.assertRaisesRegex(ValueError, expected):
                    prepare_station_selection(self.config, self.sources, output)
                self.assertEqual(json.loads((output / 'manifest.json').read_text())['status'], 'failed')

    def test_selection_requires_spatial_observation_and_evidence_implementation_fingerprints(self):
        output = self.root / 'selection'
        report = prepare_station_selection(self.config, self.sources, output)
        expected = {'custom_merit.py', 'merit_input_prep.py', 'basin_inputs.py',
                    'custom_station.py', 'custom_observations.py', 'station_csv.py',
                    'custom_snapping.py', 'custom_snap_raster.py',
                    'grdc_spatial.py', 'config.py', 'utils.py'}
        self.assertEqual(set(report['implementation']), expected)
        manifest = output / 'manifest.json'
        checksum = report['implementation'].pop('station_csv.py')
        manifest.write_text(json.dumps(report))
        with self.assertRaisesRegex(BuildError, 'fingerprint coverage is incomplete'):
            verify_station_selection(manifest)
        report['implementation']['station_csv.py'] = '0' * len(checksum)
        manifest.write_text(json.dumps(report))
        with self.assertRaisesRegex(BuildError, 'implementation changed: station_csv.py'):
            verify_station_selection(manifest)

    def test_terminal_unit_keeps_its_actual_D8_terminal_pixel(self):
        lon, lat = self.center(20, 15)
        for key, value in [('longitude', lon), ('latitude', lat), ('drainage_area_km2', self.area[20, 15])]:
            self.update_config('station', key, str(value))
        report = prepare_station_selection(self.config, self.sources, self.root / 'selection')
        self.assertEqual(report['comid'], 40)
        self.assertEqual(report['assembly']['upstream_comids'], [10, 20, 30, 40])
        self.assertEqual(report['domain_outlet']['source_pixels']['direction']['row'], 26)


if __name__ == '__main__':
    unittest.main()
