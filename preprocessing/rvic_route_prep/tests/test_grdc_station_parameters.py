"""Observed gauges keep their native footprint even within one 0.1-degree cell.

Run with the routing Conda interpreter and RVIC_TEST_PYTHON set to the separate
RVIC interpreter to include real parameter-generation and impulse checks.
"""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from netCDF4 import Dataset, chartostring
import numpy as np
import pyflwdir
from pyproj import CRS
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import box, mapping

from rvic_route_prep.fixed_config import load_fixed_config
from rvic_route_prep.fixed_pipeline import build_fixed
from rvic_route_prep.grdc_parameters import build_station_parameters
from rvic_route_prep.grdc_spatial import NativeNetwork, SpatialPolicy
from rvic_route_prep.grdc_workflow import check_stations, load_spatial_config
from rvic_route_prep.parameters import run_parameters
from rvic_route_prep.utils import BuildError, _sha256


class StationRelationshipTests(unittest.TestCase):
    def setUp(self):
        direction = np.zeros((5, 9), np.uint8)
        direction[2, 1:8] = 1
        area = np.ones(direction.shape)
        area[2, 1:9] = np.arange(1000., 1008.)
        self.network = NativeNetwork(direction, area, np.ones(direction.shape, bool),
            np.ones(direction.shape, bool), from_origin(0, .01, .001, .001), CRS.from_epsg(4326))

    def test_nearby_same_cell_and_same_pixel_gauges_always_target_the_station(self):
        for pixel in ((2, 3), (2, 4)):
            with self.subTest(pixel=pixel):
                report = self.network.relationship(pixel, (2, 4), SpatialPolicy())
                self.assertEqual(report['spatial_status'], 'upstream_routing_candidate')
                self.assertEqual(report['comparison_target'], 'snapped_station')

    def test_nearby_downstream_gauge_is_not_an_equivalent_outlet(self):
        report = self.network.relationship((2, 5), (2, 4), SpatialPolicy())
        self.assertLess(report['distance_m'], 200)
        self.assertLess(report['incremental_area_fraction'], .005)
        self.assertEqual(report['spatial_status'], 'unsupported')
        self.assertEqual(report['reason'], 'station_downstream_of_parent_domain')


def make_parent(root, interpreter, recheck_products=True):
    transform = from_origin(0, .20125, .0025, .0025)
    direction = np.zeros((64, 64), np.uint8)
    direction[16:48, 16:47] = 1
    direction[16:47, 47] = 4
    flow = pyflwdir.from_array(direction, ftype='d8', transform=transform, latlon=True)
    area = flow.upstream_area(unit='km2').astype(np.float32)
    for name, data, nodata in [('dir.tif', direction, 247), ('area.tif', area, -9999)]:
        with rasterio.open(root/name, 'w', driver='GTiff', height=64, width=64, count=1,
                           crs='EPSG:4326', transform=transform, dtype=data.dtype, nodata=nodata) as d:
            d.write(data, 1)
    boundary = box(.04, .08125, .12, .16125)
    (root/'basin.geojson').write_text(json.dumps({'type': 'FeatureCollection', 'features': [
        {'type': 'Feature', 'properties': {'id': 1}, 'geometry': mapping(boundary)}]}))
    (root/'reach.geojson').write_text(json.dumps({'type': 'FeatureCollection', 'features': [
        {'type': 'Feature', 'properties': {'id': 1}, 'geometry': {'type': 'LineString',
         'coordinates': [transform*(47.5, 46.5), transform*(47.5, 47.5)]}}]}))
    (root/'uh.csv').write_text('time,UHBOX\n0,1\n86400,0\n')
    path = root/'parent.ini'
    path.write_text(f'''[case]
id = parent
run_id = initial
output_root = builds
[basin]
path = basin.geojson
id_field = id
id = 1
[source]
dataset = synthetic_d8
direction = dir.tif
upstream_area = area.tif
encoding = arcgis
area_units = km2
[outlet]
mode = vector_reach
reach = reach.geojson
id_field = id
id = 1
search_radius_m = 1000
ambiguity_iou_margin = 0.000001
[build]
buffer_m = 1500
plots = false
[rvic]
uh_box = uh.csv
command = {interpreter}
[validation]
recheck_products = {str(recheck_products).lower()}
''')
    return load_fixed_config(path), transform, area


class ParentRoutingFixture:
    recheck_products = True

    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.parent, cls.transform, cls.area = make_parent(cls.root, os.environ['RVIC_TEST_PYTHON'], cls.recheck_products)
        build_fixed(cls.parent)
        cls.parent_report = run_parameters(cls.parent)
        cls.parent_hashes = {p: _sha256(p) for p in cls.parent.run_dir.rglob('*') if p.is_file()}


@unittest.skipUnless(os.environ.get('RVIC_TEST_PYTHON'), 'Set RVIC_TEST_PYTHON for real RVIC generation')
class StationParameterIntegrationTests(ParentRoutingFixture, unittest.TestCase):
    def build_station(self, row, snap_radius_m=500):
        lon, lat = self.transform*(47.5, row+.5)
        catalog = self.root/f'stations_{row}.csv'
        catalog.write_text('grdc_no,latitude,longitude,catchment_area_km2\n'
                           f'12345,{lat},{lon},{self.area[row, 47]}\n')
        path = self.root/f'check_{row}.ini'
        path.write_text(f'[case]\noutput_dir = check_{row}\n[routing]\nconfig = parent.ini\n'
                        f'[grdc]\nstations = {catalog.name}\n[spatial]\nsnap_radius_m = {snap_radius_m}\n')
        state = check_stations(path)
        self.assertEqual(state['spatial_status_counts'], {'upstream_routing_candidate': 1})
        check = self.root/f'check_{row}'
        station = json.loads((check/'stations.json').read_text())['stations'][0]
        self.assertEqual(station['comparison_target'], 'snapped_station')
        result = build_station_parameters(check, '12345', self.root/f'parameters_{row}')
        self.assertEqual(result['status'], 'parameters_validated')
        self.assertEqual(result['rvic_validation']['outlets'], 1)
        self.assertAlmostEqual(result['rvic_validation']['impulse_relative_volume_error'], 0, places=7)
        child = Path(result['station_build'])
        native = json.loads((child/'outputs/routing_diagnostics.json').read_text())
        np.testing.assert_allclose([native['outlet_lon'], native['outlet_lat']], [lon, lat], atol=1e-9)
        with Dataset(result['parameter_file']) as p:
            self.assertEqual(chartostring(p['outlet_name'][:]).tolist(), ['GRDC_12345_OUTLET'])
            np.testing.assert_array_equal(p['source2outlet_ind'][:], 0)
        self.assertEqual({p: _sha256(p) for p in self.parent_hashes}, self.parent_hashes)
        return result

    def test_same_native_pixel_still_uses_only_the_observed_station(self):
        result = self.build_station(47)
        self.assertAlmostEqual(result['partition']['transfer_area_fraction'], 0, places=8)

    def test_nearby_gauge_in_same_coarse_cell_retains_its_smaller_catchment(self):
        result = self.build_station(46)
        with Dataset(result['parameter_file']) as s, Dataset(self.parent_report['parameter_file']) as p:
            for axis in ('lon', 'lat'):
                np.testing.assert_allclose(s['outlet_'+axis][:], p['outlet_'+axis][:], atol=1e-9)
            self.assertLess(float(s['outlet_upstream_area'][0]), float(p['outlet_upstream_area'][0]))
        self.assertGreater(result['partition']['transfer_area_fraction'], .02)
        self.assertLess(result['partition']['transfer_area_fraction'], .05)

    def test_upstream_station_uses_its_own_fractional_sources(self):
        result = self.build_station(44)
        self.assertGreater(result['partition']['transfer_area_fraction'], .05)
        self.assertLess(result['partition']['transfer_area_fraction'], .1)

    def test_auxiliary_search_window_preserves_station_parameter_pixel_binding(self):
        # The parent buffer is 1500 m. A 3000 m snap search needs a separate
        # source window; downstream parameter generation must still use the
        # saved indices in the original parent window.
        result = self.build_station(45, snap_radius_m=3000)
        check = json.loads((self.root/'check_45/stations.json').read_text())['stations'][0]
        self.assertIn('search_window', check['snap'])
        self.assertEqual(result['snapped_station'], check['snap']['selected'])

    def test_unrecognized_spatial_configuration_is_rejected(self):
        path = self.root/'invalid.ini'
        path.write_text('[case]\noutput_dir = unused\n[routing]\nconfig = parent.ini\n'
                        '[grdc]\nstations = unused.csv\n[spatial]\nunknown_setting = 0.01\n')
        with self.assertRaisesRegex(BuildError, 'Unknown spatial settings'):
            load_spatial_config(path)


@unittest.skipUnless(os.environ.get('RVIC_TEST_PYTHON'), 'Set RVIC_TEST_PYTHON for real RVIC generation')
class InputsOnceStationParameterIntegrationTests(ParentRoutingFixture, unittest.TestCase):
    recheck_products = False

    def test_unified_adapters_execute_spatial_check_and_station_routing(self):
        root = Path(__file__).resolve().parents[3]
        sys.path.insert(0, str(root / 'scripts/orchestration'))
        import adapters
        import request as tasks
        lon, lat = self.transform * (47.5, 46.5)
        catalog = self.root / 'adapter-stations.csv'
        catalog.write_text('grdc_no,latitude,longitude,catchment_area_km2\n'
                           f'12345,{lat},{lon},{self.area[46, 47]}\n')
        request = dict(task='simulate', comid='1', station={'source': 'grdc', 'station_id': '12345'},
            profiles={'grdc': {'grdc': {'stations': str(catalog)}, 'spatial': {'snap_radius_m': '500'}}},
            runtime={'routing_python': sys.executable}, execution_policy={'checks': 'inputs_once'})
        upstream = {'routing': {'config': str(self.parent.config_path),
                                'parameter_file': self.parent_report['parameter_file']}}
        for stage in ('grdc', 'station_routing'):
            attempt = self.root / ('adapter-' + stage)
            attempt.mkdir()
            tasks.write_ini(attempt / 'config.ini', tasks.configs(request, stage, attempt, upstream))
            for _, argv in adapters.commands(request, stage, attempt):
                result = subprocess.run(argv, capture_output=True, text=True, timeout=120)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            upstream[stage] = adapters.collect(request, stage, attempt)['outputs']
        self.assertEqual(upstream['grdc']['eligible'], 'true')
        self.assertNotEqual(upstream['station_routing']['parameter_file'], self.parent_report['parameter_file'])
        with Dataset(upstream['station_routing']['parameter_file']) as parameters:
            self.assertEqual(chartostring(parameters['outlet_name'][:]).tolist(), ['GRDC_12345_OUTLET'])
        self.assertFalse((Path(upstream['grdc']['run_dir']) / 'observations').exists())
        self.assertFalse((self.parent.run_dir / 'reports/validation_report.json').exists())
        self.assertEqual({p: _sha256(p) for p in self.parent_hashes}, self.parent_hashes)

    def test_inputs_once_parent_rejects_missing_completion_evidence(self):
        from rvic_route_prep.grdc_workflow import open_network
        path = self.parent.run_dir / 'reports/build_report.json'
        original = path.read_bytes()
        try:
            path.unlink()
            with self.assertRaisesRegex(BuildError, 'build_report.json'):
                open_network(self.parent)
        finally:
            path.write_bytes(original)


if __name__ == '__main__':
    unittest.main()
