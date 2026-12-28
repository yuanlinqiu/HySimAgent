"""Supplemental gauge reads retain coverage, topology and parent-pixel contracts."""
from dataclasses import replace
import json
import os
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pyflwdir
from pyproj import CRS
import rasterio
from rasterio.transform import from_origin

from rvic_route_prep.basin_inputs import inventory_basin, read_native
from rvic_route_prep.fixed_config import load_fixed_config
from rvic_route_prep.fixed_pipeline import build_fixed
from rvic_route_prep.grdc_spatial import NativeNetwork, SpatialPolicy
from rvic_route_prep.grdc_workflow import (check_stations, open_network, snap_station,
                                         verified_spatial_run)
from rvic_route_prep.utils import BuildError, _sha256, native_window_bytes


def fixture(root):
    """A complete D8 catchment with a small parent read buffer and wider sources."""
    transform = from_origin(0, .32, .01, .01)
    direction = np.zeros((32, 32), dtype=np.uint8)
    direction[8:24, 8:23] = 1
    direction[8:23, 23] = 4
    flow = pyflwdir.from_array(direction, ftype='d8', transform=transform, latlon=True)
    area = flow.upstream_area(unit='km2').astype(np.float32)
    for name, values, nodata in (('dir.tif', direction, 247), ('area.tif', area, -9999)):
        with rasterio.open(root/name, 'w', driver='GTiff', width=32, height=32,
                           count=1, dtype=values.dtype, crs='EPSG:4326',
                           transform=transform, nodata=nodata) as destination:
            destination.write(values, 1)
    feature = dict(type='Feature', properties={'global_id': 42}, geometry=dict(type='Polygon',
                   coordinates=[[[.08, .08], [.24, .08], [.24, .24], [.08, .24], [.08, .08]]]))
    (root/'basin.geojson').write_text(json.dumps(dict(type='FeatureCollection', features=[feature])))
    path = root/'case.ini'
    path.write_text('''[case]
id = synthetic
run_id = run1
output_root = outputs
[basin]
path = basin.geojson
id_field = global_id
id = 42
[source]
dataset = synthetic_d8
direction = dir.tif
upstream_area = area.tif
encoding = arcgis
area_units = km2
[build]
buffer_m = 300
plots = false
''')
    return path


class SearchWindowTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='grdc-search-window-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.path = fixture(self.root)
        self.config = load_fixed_config(self.path)

    def network(self, config=None):
        config = config or self.config
        inputs = inventory_basin(config)
        return NativeNetwork(*read_native(inputs, config), inputs.crs)

    def test_fixed_basin_skips_distant_incomplete_merit_area_tiles(self):
        folder = self.root/'upa_3arcsec'/'tiles'
        far = folder/'upa_s30e120'/'s20e145_upa.tif'
        far.parent.mkdir(parents=True)
        far.write_bytes(b'incomplete download')
        local = folder/'local_upa.tif'
        (self.root/'area.tif').rename(local)
        config = replace(self.config, dataset='merit_hydro', upstream_area=folder,
                         upstream_area_pattern='**/*_upa.tif')
        inputs = inventory_basin(config)
        self.assertEqual(inputs.area_files, [local])
        _, area, _, valid, _ = read_native(inputs, config)
        self.assertTrue(np.any(valid & (area > 0)))

    def set_area(self, row, column, value):
        with rasterio.open(self.root/'area.tif', 'r+') as destination:
            values = destination.read(1)
            values[row, column] = value
            destination.write(values, 1)

    def spatial_config(self, lon, lat, area, radius, *, temporal=False):
        (self.root/'stations.csv').write_text(
            'grdc_no,latitude,longitude,catchment_area_km2,daily_path\n'
            f'12345,{lat},{lon},{area},daily.txt\n')
        text = ('[case]\noutput_dir = check\n[routing]\nconfig = case.ini\n'
                '[grdc]\nstations = stations.csv\nstation_ids = 12345\n'
                f'[spatial]\nsnap_radius_m = {radius}\n')
        if temporal:
            text += ('[temporal]\ndata_root = .\ncalibration_start = 2000-01-01\n'
                     'calibration_end = 2000-01-02\n')
            (self.root/'daily.txt').write_text(
                '# GRDC-No.: 12345\n# Data Set Content: MEAN DAILY DISCHARGE (Q)\n'
                '# Unit of measure: m3/s\n# missing values are indicated by -999\n'
                'YYYY-MM-DD;hh:mm;Value\n2000-01-01;--:--;1\n2000-01-02;--:--;2\n')
        path = self.root/'spatial.ini'
        path.write_text(text)
        return path

    def test_snap_reads_full_search_window_without_changing_parent_or_saved_pixel_basis(self):
        build_fixed(self.config)
        parent_files = {str(path): _sha256(path) for path in self.config.run_dir.rglob('*')
                        if path.is_file()}
        _, network, outlet, _ = open_network(self.config)
        lon, lat = network.coordinates(outlet)
        area = float(network.area[outlet])
        self.assertEqual(network.snap(lon, lat, area, SpatialPolicy(snap_radius_m=1000))['reason'],
                         'snap_window_outside_source_coverage')
        state = check_stations(self.spatial_config(lon, lat, area, 1000))
        self.assertEqual(state['spatial_status_counts'], {'upstream_routing_candidate': 1})
        _, stations = verified_spatial_run(self.root/'check')
        selected = stations[0]['snap']['selected']
        self.assertEqual(selected['pixel'], list(outlet))
        self.assertEqual((selected['longitude'], selected['latitude']), (lon, lat))
        self.assertEqual(network.relationship(tuple(selected['pixel']), outlet,
                                             SpatialPolicy())['relation'], 'same_pixel')
        self.assertEqual(parent_files,
                         {str(path): _sha256(path) for path in self.config.run_dir.rglob('*')
                          if path.is_file()})

    def test_missing_registered_source_coverage_still_blocks_and_keeps_temporal_result(self):
        build_fixed(self.config)
        _, network, outlet, _ = open_network(self.config)
        lon, lat = network.coordinates(outlet)
        area = float(network.area[outlet])
        state = check_stations(self.spatial_config(lon, lat, area, 20000, temporal=True))
        self.assertEqual(state['status'], 'complete')
        station = json.loads((self.root/'check/stations.json').read_text())['stations'][0]
        self.assertEqual(station['spatial_status'], 'needs_review')
        self.assertEqual(station['reason'], 'snap_window_outside_source_coverage')
        self.assertIn('do not cover', station['snap']['detail'])
        self.assertIn('full station search radius', station['snap']['detail'])
        self.assertEqual(station['temporal_suitability'], 'supported')
        self.assertFalse(station['spatial_temporal_eligible'])
        self.assertEqual(state['policy']['snap_radius_m'], 20000)

    def test_auxiliary_candidate_outside_parent_is_not_used_as_an_array_index(self):
        self.set_area(26, 26, 9000)
        network = self.network()
        with rasterio.open(self.root/'area.tif') as source:
            lon, lat = source.transform*(26.5, 26.5)
        policy = SpatialPolicy(snap_radius_m=1000)
        snap, records = snap_station(self.config, network, lon, lat, 9000, policy)
        self.assertEqual(snap['status'], 'needs_review')
        self.assertEqual(snap['reason'], 'snapped_station_outside_parent_window')
        self.assertFalse(network.inside(tuple(snap['selected']['pixel'])))
        self.assertEqual(snap['selected']['pixel'], list(network.pixel(lon, lat)))
        self.assertTrue(records)

    def test_combined_parent_and_search_pixel_budget_is_enforced(self):
        network = self.network()
        lon, lat = .235, .085
        area = float(network.area[network.pixel(lon, lat)])
        config = replace(self.config, max_native_pixels=int(np.prod(network.shape)))
        with self.assertRaisesRegex(BuildError, 'parent and station search windows.*max_native_pixels'):
            snap_station(config, network, lon, lat, area, SpatialPolicy(snap_radius_m=1000))

    def test_combined_windows_respect_memory_even_below_pixel_limit(self):
        network = self.network()
        lon, lat = .235, .085
        area = float(network.area[network.pixel(lon, lat)])
        memory = int(np.prod(network.shape)) * 120 / 1024**3
        config = replace(self.config, max_memory_gb=memory)
        with self.assertRaisesRegex(BuildError, 'parent and station search windows.*max_memory_gb'):
            snap_station(config, network, lon, lat, area, SpatialPolicy(snap_radius_m=1000))

    def test_native_budget_boundaries_without_allocating_large_arrays(self):
        self.assertEqual(native_window_bytes(49_787_898, 150_000_000, 16), 49_787_898 * 120)
        last = 16 * 1024**3 // 120
        self.assertEqual(native_window_bytes(last, 150_000_000, 16), last * 120)
        with self.assertRaisesRegex(BuildError, 'max_memory_gb'):
            native_window_bytes(last + 1, 150_000_000, 16)
        with self.assertRaisesRegex(BuildError, 'max_native_pixels'):
            native_window_bytes(150_000_001, 150_000_000, 32)

    def test_ambiguous_channels_in_auxiliary_window_still_require_review(self):
        self.set_area(23, 23, 1000)
        self.set_area(23, 25, 1000)
        network = self.network()
        snap, _ = snap_station(self.config, network, .245, .085, 1000,
                               SpatialPolicy(snap_radius_m=2000))
        self.assertIn('search_window', snap)
        self.assertEqual(snap['status'], 'needs_review')
        self.assertEqual(snap['reason'], 'ambiguous_nearby_channels')
        self.assertEqual(snap['candidate_groups'], 2)
        for candidate in snap['candidates']:
            self.assertEqual(candidate['pixel'],
                             list(network.pixel(candidate['longitude'], candidate['latitude'])))

    def test_extra_registered_tile_is_fingerprinted_and_later_change_is_rejected(self):
        # The parent ends at longitude .25; the eastern tile is read only for
        # the station search and must still become a protected input.
        for name in ('dir', 'area'):
            folder = self.root/name
            folder.mkdir()
            with rasterio.open(self.root/(name+'.tif')) as source:
                values, profile = source.read(1), source.profile
            for index, (start, end) in enumerate(((0, 25), (25, 32))):
                target = folder/f'{index}.tif'
                transform = profile['transform'] * rasterio.Affine.translation(start, 0)
                with rasterio.open(target, 'w', **dict(profile, width=end-start,
                                                       transform=transform)) as destination:
                    destination.write(values[:, start:end], 1)
        self.path.write_text(self.path.read_text().replace('direction = dir.tif', 'direction = dir')
                             .replace('upstream_area = area.tif', 'upstream_area = area'))
        config = load_fixed_config(self.path)
        build_fixed(config)
        _, network, outlet, parent_records = open_network(config)
        extra = (self.root/'area/1.tif').resolve()
        self.assertNotIn(str(extra), {record['path'] for record in parent_records})
        lon, lat = network.coordinates(outlet)
        state = check_stations(self.spatial_config(lon, lat, float(network.area[outlet]), 1000))
        self.assertEqual(state['spatial_status_counts'], {'upstream_routing_candidate': 1})
        self.assertIn(str(extra), {record['path'] for record in state['inputs']})
        verified_spatial_run(self.root/'check')
        before = extra.stat()
        os.utime(extra, ns=(before.st_atime_ns, before.st_mtime_ns+1000000))
        with self.assertRaisesRegex(BuildError, 'Input changed'):
            verified_spatial_run(self.root/'check')

    def test_projected_search_window_preserves_parent_indices_after_alignment(self):
        transform = from_origin(0, 40000, 1000, 1000)
        direction = np.zeros((40, 40), dtype=np.uint8)
        area = np.ones((40, 40), dtype=np.float32)
        area[28, 24] = 1000
        for name, values, nodata in (('projected_dir.tif', direction, 247),
                                     ('projected_area.tif', area, -9999)):
            with rasterio.open(self.root/name, 'w', driver='GTiff', width=40, height=40,
                               count=1, dtype=values.dtype, crs='EPSG:8857',
                               transform=transform, nodata=nodata) as destination:
                destination.write(values, 1)
        config = replace(self.config, direction=self.root/'projected_dir.tif',
                         upstream_area=self.root/'projected_area.tif')
        parent_transform = transform * rasterio.Affine.translation(21, 25)
        network = NativeNetwork(direction[25:32, 21:28], area[25:32, 21:28],
                                np.ones((7, 7), bool), np.ones((7, 7), bool),
                                parent_transform, CRS.from_epsg(8857))
        lon, lat = network.coordinates((3, 3))
        policy = SpatialPolicy(snap_radius_m=2000)
        self.assertEqual(network.snap(lon, lat, 1000, policy)['reason'],
                         'snap_window_outside_source_coverage')
        snap, records = snap_station(config, network, lon, lat, 1000, policy)
        self.assertEqual(snap['status'], 'snapped', snap)
        self.assertEqual(snap['selected']['pixel'], [3, 3])
        self.assertEqual(snap['search_window']['source_crs'], 'EPSG:8857')
        self.assertTrue(records)


if __name__ == '__main__':
    unittest.main()
