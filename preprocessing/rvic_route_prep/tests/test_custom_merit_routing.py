"""Whole-pixel custom station routing, independent of GRDC records."""
import configparser
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import shutil
from types import SimpleNamespace
from unittest.mock import patch

from netCDF4 import Dataset, chartostring
import numpy as np
import rasterio
import tempfile
import unittest
from pyproj import CRS, Geod
from rasterio.transform import from_origin
from shapely.geometry import box

from rvic_route_prep.basin_inputs import BasinInputs, native_pixel_domain, project
from rvic_route_prep.native_graph import build_native_graph
from rvic_route_prep.vector_outlet import upstream_domain
from rvic_route_prep.custom_merit_routing import build_custom_station_parameters, partition_domain
from rvic_route_prep.fixed_config import load_fixed_config
from rvic_route_prep.fixed_pipeline import build_fixed
from rvic_route_prep.utils import BuildError, _sha256

from test_grdc_station_parameters import make_parent
from test_custom_merit import station_fixture
from rvic_route_prep.custom_merit import prepare_station_selection


def _exercise_offset_native_grid_conserves_whole_pixels_and_subset_area():
    transform = from_origin(.0037, 44.2037, .003, .003)
    inputs = SimpleNamespace(crs=CRS.from_epsg(4326), polygon_geographic=box(.02, 44.04, .18, 44.19))
    config = SimpleNamespace(resolution=.1, edge_origin_lon=0., edge_origin_lat=0.)
    parent_mask = np.zeros((65, 65), bool)
    parent_mask[5:54, 5:54] = True
    station_mask = parent_mask.copy()
    station_mask[25:] = False
    parent = native_pixel_domain(inputs, config, parent_mask, transform)
    station, remainder, report = partition_domain(inputs, config, parent, parent_mask, station_mask, transform)
    assert np.all((parent['frac'] >= 0) & (parent['frac'] <= 1))
    assert np.all(station['frac'] <= parent['frac'])
    np.testing.assert_allclose(station['frac']+remainder, parent['frac'], rtol=1e-15)
    geod = Geod(ellps='WGS84')
    expected = 0.
    for row in range(5, 54):
        south = transform.f-(row+1)*.003
        expected += 49*abs(geod.polygon_area_perimeter(
            [0, .003, .003, 0], [south, south, south+.003, south+.003])[0])
    assert np.isclose(np.sum(parent['area']*parent['frac']), expected, rtol=1e-10)
    assert abs(report['area_partition_relative_error']) < 1e-12
    station_mask[60, 60] = True
    with unittest.TestCase().assertRaisesRegex(BuildError, 'native contributing pixels extend beyond'):
        partition_domain(inputs, config, parent, parent_mask, station_mask, transform)


def parent_fixture(tmp_path):
    interpreter = os.environ.get('RVIC_TEST_PYTHON')
    if not interpreter:
        raise unittest.SkipTest('Set RVIC_TEST_PYTHON for real RVIC generation and impulse validation')
    parent, transform, area = make_parent(tmp_path, interpreter)
    settings = configparser.ConfigParser(interpolation=None)
    settings.read(parent.config_path)
    lon, lat = transform*(47.5, 47.5)
    settings['outlet'] = dict(mode='native_pixel', longitude=str(lon), latitude=str(lat),
                               boundary_mode='published_polygon')
    settings['grid'] = dict(area_method='whole_native_pixels')
    settings['validation'] = dict(recheck_products='false')
    with parent.config_path.open('w') as stream:
        settings.write(stream)
    parent = load_fixed_config(parent.config_path)
    build_fixed(parent)
    assert not (parent.run_dir/'reports/validation_report.json').exists()
    return parent, transform, area


def original_source(parent):
    return dict(dataset=parent.dataset, version=parent.source_version, direction=str(parent.direction),
        direction_pattern=parent.direction_pattern, upstream_area=str(parent.upstream_area),
        upstream_area_pattern=parent.upstream_area_pattern, area_units=parent.area_units,
        encoding=parent.encoding, upstream_area_provenance='official')


def _exercise_custom_station_uses_parent_native_area_mapping_and_single_outlet(parent_fixture, tmp_path, row):
    parent, transform, area = parent_fixture
    before = {path: _sha256(path) for path in parent.run_dir.rglob('*') if path.is_file()}
    lon, lat = transform*(47.5, row+.5)
    outlet_lon, outlet_lat = transform*(47.5, 47.5)
    selection = dict(status='selected', station_source='custom', station_id='user_gauge', comid='1',
        accepted_station=dict(longitude=lon, latitude=lat, upstream_area_km2=float(area[row, 47]),
                              original_d8_code=4 if row < 47 else 0),
        domain_outlet=dict(longitude=outlet_lon, latitude=outlet_lat),
        observations=dict(path=str(tmp_path/'flow.csv'), day_timezone='UTC'),
        resolved_request={'source': original_source(parent)})
    selection_path = tmp_path/'selection.json'
    selection_path.write_text(json.dumps(selection))
    # Selection acceptance has separate real-raster tests; exercise routing from
    # that immutable contract without fabricating any GRDC catalog or spatial run.
    with patch('rvic_route_prep.custom_merit_routing._selection', return_value=selection):
        result = build_custom_station_parameters(parent.config_path, selection_path, tmp_path/'station')
    assert result['status'] == 'parameters_validated'
    assert result['station_source'] == 'custom'
    assert result['domain_scope'] == 'subset'
    assert result['rvic_validation']['outlets'] == 1
    assert abs(result['rvic_validation']['impulse_relative_volume_error']) < 1e-7
    assert result['partition']['station_area_km2'] <= result['partition']['parent_area_km2']
    with Dataset(result['parameter_file']) as parameter:
        assert chartostring(parameter['outlet_name'][:]).tolist() == ['CUSTOM_user_gauge_OUTLET']
        assert not any(name.startswith('grdc') for name in parameter.ncattrs())
    with Dataset(result['comparison_domain']) as station, Dataset(parent.run_dir/'outputs/domain.nc') as domain:
        for name in ('lat', 'lon', 'area'):
            np.testing.assert_array_equal(station[name][:], domain[name][:])
        assert np.all(station['frac'][:] <= domain['frac'][:])
    assert {path: _sha256(path) for path in before} == before


def _exercise_parent_outside_station_is_rejected_and_attempt_retained(parent_fixture, tmp_path):
    parent, transform, area = parent_fixture
    lon, lat = transform*(48.5, 47.5)
    outlet_lon, outlet_lat = transform*(47.5, 47.5)
    selection = dict(status='selected', station_source='custom', station_id='outside', comid='1',
        accepted_station=dict(longitude=lon, latitude=lat, upstream_area_km2=float(area[47, 48]),
                              original_d8_code=0),
        domain_outlet=dict(longitude=outlet_lon, latitude=outlet_lat), observations={},
        resolved_request={'source': original_source(parent)})
    selection_path = tmp_path/'selection.json'
    selection_path.write_text(json.dumps(selection))
    attempt = tmp_path/'failed'
    with patch('rvic_route_prep.custom_merit_routing._selection', return_value=selection):
        with unittest.TestCase().assertRaisesRegex(BuildError, 'native contributing pixels extend beyond'):
            build_custom_station_parameters(parent.config_path, selection_path, attempt)
    assert json.loads((attempt/'manifest.json').read_text())['status'] == 'failed'


class NativePixelAreaTests(unittest.TestCase):
    def test_offset_mapping(self):
        _exercise_offset_native_grid_conserves_whole_pixels_and_subset_area()

    def test_fingerprint_binds_area_method(self):
        with tempfile.TemporaryDirectory() as folder:
            parent, _, _ = make_parent(Path(folder), '/explicit/rvic/python')
            self.assertNotEqual(replace(parent, area_method='whole_native_pixels').fingerprint(),
                                parent.fingerprint())



def _single_pixel_routing_fixture(longitude, latitude):
    # Use the real graph-building entrypoint to check edge pixels; replace raster reads only, not area statistics or mapping.
    dx = 1 / 1200
    transform = from_origin(longitude - 2.5 * dx, latitude + 2.5 * dx, dx, dx)
    west, north = transform * (2, 2)
    east, south = transform * (3, 3)
    polygon = box(west, south, east, north)
    crs = CRS.from_epsg(4326)
    inputs = BasinInputs(polygon, crs, project(polygon, crs, 8857), polygon,
                         [], [], crs, (dx, dx), polygon.bounds, (5, 5), {})
    config = SimpleNamespace(area_method='whole_native_pixels', resolution=.1, edge_origin_lon=0.,
        edge_origin_lat=0., outlet_mode='native_pixel', outlet_boundary_mode='exact_footprint',
        outlet_longitude=longitude, outlet_latitude=latitude, boundary_nodata_policy='error',
        maximum_boundary_nodata_fraction=1e-5, minimum_polygon_iou=.999999,
        maximum_area_error=.01, minimum_uparea_ratio=.95, maximum_uparea_ratio=1.05,
        max_unrepresented_fraction=0.)
    direction = np.zeros((5, 5), dtype=np.uint8)
    direction[2, 2] = 4
    area_km2 = abs(Geod(ellps='WGS84').polygon_area_perimeter(
        [west, east, east, west], [south, south, north, north])[0]) / 1e6
    native = (direction, np.full((5, 5), area_km2), np.ones((5, 5), bool),
              np.ones((5, 5), bool), transform)
    return inputs, config, native


class NativePixelGraphOwnershipTests(unittest.TestCase):
    def test_edge_and_near_edge_pixels_share_domain_and_graph_cell(self):
        cases = [(-70.7, -38.8), (-70.7, -38.80083333333333),
                 (-70.70083333333333, -38.8), (70.7, -38.8),
                 (-70.7, 38.8), (70.7, 38.8),
                 (-70.7 - 1e-6, -38.8 - 1e-6), (-70.7 + 1e-6, -38.8 + 1e-6)]
        for longitude, latitude in cases:
            with self.subTest(longitude=longitude, latitude=latitude):
                inputs, config, native = _single_pixel_routing_fixture(longitude, latitude)
                domain = {}
                with patch('rvic_route_prep.native_graph.read_native', return_value=native):
                    result = build_native_graph(inputs, domain, config)
                active = np.flatnonzero(domain['mask'])
                self.assertEqual(active.size, 1)
                self.assertEqual(result.routing_report['root'], int(active[0]))
                self.assertEqual(result.routing_report['outlets'], 1)
                self.assertEqual(result.routing_report['cycles'], 0)
                self.assertEqual(result.routing_report['native_pixel_fragment_links'], [])
                self.assertEqual(result.routing_report['excluded_area_fraction'], 0.)
                self.assertEqual(int(result.native_artifacts['mask'].sum()), 1)
                self.assertAlmostEqual(result.routing_report['root_accumulated_area_km2'],
                                       result.routing_report['grid_fractional_area_km2'], places=12)

    def test_native_pixel_outside_domain_mask_is_still_rejected(self):
        inputs, config, native = _single_pixel_routing_fixture(-70.7, -38.8)
        def remove_supported_cell(*args):
            domain, footprint, area = upstream_domain(*args)
            domain['mask'][:] = False
            return domain, footprint, area
        with patch('rvic_route_prep.native_graph.read_native', return_value=native), \
                patch('rvic_route_prep.vector_outlet.upstream_domain', side_effect=remove_supported_cell):
            with self.assertRaisesRegex(BuildError, 'Boundary/target-cell mismatch:.*D8-only='):
                build_native_graph(inputs, {}, config)

    def test_native_pixel_outside_coordinate_extent_is_still_rejected(self):
        inputs, config, native = _single_pixel_routing_fixture(-70.7, -38.8)
        def move_coordinate_extent(*args):
            domain, footprint, area = upstream_domain(*args)
            domain['lon'] += 1.
            return domain, footprint, area
        with patch('rvic_route_prep.native_graph.read_native', return_value=native), \
                patch('rvic_route_prep.vector_outlet.upstream_domain', side_effect=move_coordinate_extent):
            with self.assertRaisesRegex(BuildError, 'Native basin extends outside polygon-derived geographic extent'):
                build_native_graph(inputs, {}, config)


@unittest.skipUnless(os.environ.get('RVIC_TEST_PYTHON'), 'Set RVIC_TEST_PYTHON for real RVIC generation')
class CustomStationRoutingTests(unittest.TestCase):
    def test_real_selection_to_parent_and_station_parameters(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            station_config, sources = station_fixture(root/'sources')
            selected = prepare_station_selection(station_config, sources, root/'selection')
            (root/'uh.csv').write_text('time,UHBOX\n0,1\n86400,0\n')
            source = selected['resolved_request']['source']
            outlet = selected['domain_outlet']
            config = root/'parent.ini'
            config.write_text(f'''[case]
id = parent
run_id = selected
output_root = {root / 'builds'}
[basin]
path = {selected['outputs']['boundary']}
id_field = COMID
id = {selected['comid']}
[source]
dataset = merit_hydro
version = {source['version']}
direction = {source['direction']}
upstream_area = {source['upstream_area']}
encoding = arcgis
area_units = km2
[outlet]
mode = native_pixel
longitude = {outlet['longitude']}
latitude = {outlet['latitude']}
boundary_mode = published_polygon
[grid]
area_method = whole_native_pixels
[build]
buffer_m = 4000
plots = false
[validation]
recheck_products = true
[rvic]
uh_box = {root / 'uh.csv'}
command = {os.environ['RVIC_TEST_PYTHON']}
''')
            parent = load_fixed_config(config)
            self.assertEqual(build_fixed(parent)['status'], 'validated')
            result = build_custom_station_parameters(config, root/'selection/manifest.json', root/'parameters')
            self.assertEqual(result['status'], 'parameters_validated')
            self.assertEqual(result['snapped_station'], selected['accepted_station'])
            self.assertEqual(result['outlet_name'], 'CUSTOM_LOCAL_0007_OUTLET')
            self.assertGreater(result['partition']['remainder_area_km2'], 0)
            self.assertLess(abs(result['rvic_validation']['impulse_relative_volume_error']), 1e-7)
            workflow = Path(__file__).resolve().parents[3]/'scripts/workflow'
            subprocess.run([os.environ['RVIC_TEST_PYTHON'], '-c',
                'import sys; sys.path.insert(0, sys.argv[1]); from checks import routing_domain; '
                'routing_domain(sys.argv[2], sys.argv[3], "subset")', str(workflow),
                str(parent.run_dir/'outputs/domain.nc'), result['comparison_domain']],
                check=True, capture_output=True, text=True)

    def test_upstream_station(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            _exercise_custom_station_uses_parent_native_area_mapping_and_single_outlet(parent_fixture(root), root, 46)

    def test_same_pixel_station(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            _exercise_custom_station_uses_parent_native_area_mapping_and_single_outlet(parent_fixture(root), root, 47)

    def test_real_outside_pixel_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            _exercise_parent_outside_station_is_rejected_and_attempt_retained(parent_fixture(root), root)

    def test_swapped_upstream_d8_source_is_rejected_even_when_station_sample_matches(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            original, transform, area = parent_fixture(root)
            lon, lat = transform*(47.5, 46.5)
            outlet_lon, outlet_lat = transform*(47.5, 47.5)
            selected = dict(status='selected', station_source='custom', station_id='gauge', comid='1',
                accepted_station=dict(longitude=lon, latitude=lat, upstream_area_km2=float(area[46, 47]),
                                      original_d8_code=4),
                domain_outlet=dict(longitude=outlet_lon, latitude=outlet_lat), observations={},
                resolved_request={'source': original_source(original)})
            selection_path = root/'selection.json'
            selection_path.write_text(json.dumps(selected))
            swapped = root/'different_direction.tif'
            shutil.copyfile(original.direction, swapped)
            with rasterio.open(swapped, 'r+') as changed:
                values = changed.read(1)
                self.assertEqual(values[46, 47], selected['accepted_station']['original_d8_code'])
                self.assertEqual(values[16, 16], 1)
                values[16, 16] = 0
                changed.write(values, 1)
            settings = configparser.ConfigParser(interpolation=None)
            settings.read(original.config_path)
            settings['case']['run_id'] = 'different_upstream_source'
            settings['source']['direction'] = str(swapped)
            config_path = root/'different_parent.ini'
            with config_path.open('w') as stream:
                settings.write(stream)
            parent = load_fixed_config(config_path)
            self.assertEqual(build_fixed(parent)['status'], 'built')
            attempt = root/'rejected_station'
            with patch('rvic_route_prep.custom_merit_routing._selection', return_value=selected):
                with self.assertRaisesRegex(BuildError, 'no proven association'):
                    build_custom_station_parameters(config_path, selection_path, attempt)
            self.assertEqual(json.loads((attempt/'manifest.json').read_text())['status'], 'failed')

if __name__ == '__main__':
    unittest.main()
