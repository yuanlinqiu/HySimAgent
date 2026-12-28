"""Verify D8 station search coverage and native window budgets."""
from pathlib import Path
import json
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import uuid

import server  # Initialize the checkout's GIS runtime before spatial imports.
import numpy as np
import pyflwdir
import rasterio
from rasterio import Affine
from shapely.geometry import LineString, box, mapping

from backend.codex_bridge import write_private
from backend.merit import QueryError
from backend.stations import PointBasins
from backend.spatial import SpatialService
from rvic_route_prep.custom_snapping import select_snap_candidate


class ReachExtractionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='vic-extraction-modes-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.transform = Affine(.01, 0, .695, 0, -.01, 2.305)
        self.direction = np.zeros((61, 61), dtype=np.uint8)
        self.direction[30, 15:46] = 1
        flow = pyflwdir.from_array(self.direction, ftype='d8', transform=self.transform, latlon=True)
        self.area = flow.upstream_area(unit='km2').astype(np.float64)
        # The area immediately downstream is unknown, while its direction is
        # known. It is outside this outlet's accepted upstream catchment.
        self.area[30, 46] = -9999.
        self.outlet = self.coordinate(30, 45)
        self.geometry = box(.845, 1.995, 1.155, 2.005)
        self.store = SimpleNamespace(cache=self.root/'cache', config={},
            upstream=self.parent)
        settings = self.root/'workflow.json'
        write_private(settings, dict(input_preparation=dict(sources={'hydro':{'area_provenance':'official'}},
            data_versions={'routing':'synthetic-single-reach-v1'},
            preparation={'max_native_pixels':10000, 'buffer_m':10000})))
        self.points = PointBasins(self.store, settings)

    def coordinate(self, row, column):
        return list(self.transform * (column+.5, row+.5))

    def parent(self, comid, progress):
        coordinates = [self.coordinate(30, 15), self.outlet]
        def collection(geometry):
            return dict(type='FeatureCollection', features=[dict(type='Feature',
                properties={'COMID':comid}, geometry=mapping(geometry))])
        geometry = collection(self.geometry)
        reach = collection(LineString(coordinates))
        return dict(exact=geometry, boundary=geometry, network=reach, reach=reach,
            report=dict(comid=comid, upstream_comids=[comid],
                polygon_area_km2=float(self.area[30, 45]), merged_unit_catchments=1,
                geographic_bounds=list(self.geometry.bounds)))

    def write_native(self, native, hydro, output):
        output.mkdir(parents=True)
        for name, data, nodata in (('direction', self.direction, 247), ('upstream_area', self.area, -9999.)):
            with rasterio.open(output/f'{name}.tif', 'w', driver='GTiff', width=61, height=61,
                               count=1, dtype=data.dtype, crs='EPSG:4326',
                               transform=self.transform, nodata=nodata) as dataset:
                dataset.write(data, 1)
        return {}

    def snap_window(self):
        layers = {key:[dict(path=f'/synthetic/{key}.tif', transform=list(self.transform)[:6],
                           width=61, height=61)] for key in ('direction', 'upstream_area')}
        return dict(direction=self.direction, area=self.area,
                    valid=np.ones(self.direction.shape, dtype=bool), area_valid=self.area > 0,
                    transform=self.transform, metadata={'layers':layers})

    def snap(self, window, radius=1):
        return select_snap_candidate(window,
            dict(station_id='reach', longitude=self.outlet[0], latitude=self.outlet[1], drainage_area_km2=None),
            dict(snap_radius_m=radius, minimum_channel_area_km2=.001,
                 maximum_snap_area_relative_error=.1, ambiguity_distance_m=100))

    def test_missing_nonincoming_area_inside_search_circle_still_requires_review(self):
        window = self.snap_window()
        window['area_valid'][29, 45] = False
        result = self.snap(window, radius=1200)
        self.assertEqual(result['status'], 'needs_review')
        self.assertIn('incomplete_snap_search_data', result['review_reasons'])
        self.assertIsNone(result['selected'])

    def test_new_service_refuses_d8_before_extraction(self):
        service = SpatialService(self.store, self.points.config_path)
        point = dict(longitude=1., latitude=2., name='station',
                     snap_radius_m=1000, minimum_channel_area_km2=1)
        with patch.object(service.stations, 'extract') as extract:
            with self.assertRaisesRegex(QueryError, 'support MERIT basin delineation only'):
                service.extract(uuid.uuid4().hex, 17042505, point, lambda _:None, 'd8', 'point')
            extract.assert_not_called()

    def test_station_window_budget_explains_size_and_modeling_choices(self):
        source = self.root / 'source'
        self.write_native(None, None, source)
        settings = json.loads(self.points.config_path.read_text())
        config = settings['input_preparation']
        config['sources']['hydro'].update(direction=str(source/'direction.tif'),
                                          upstream_area=str(source/'upstream_area.tif'))
        point = dict(longitude=self.outlet[0], latitude=self.outlet[1], name='station',
                     minimum_channel_area_km2=1, snap_radius_m=1000)
        self.store.locate = Mock(return_value=dict(candidates=[dict(comid=17042505,
            snapped=self.outlet, reach=self.parent(17042505, None)['reach']['features'][0])]))
        for pixels, memory, exceeded in [(10, 6, 'pixel'), (10000, .000001, 'memory'), (10, .000001, 'pixel and memory')]:
            with self.subTest(pixels=pixels, memory=memory):
                config['preparation'].update(buffer_m=1, max_native_pixels=pixels, max_memory_gb=memory)
                write_private(self.points.config_path, settings)
                with patch('rvic_route_prep.merit_input_prep._read_layer',
                           side_effect=AssertionError('oversized array read')), self.assertRaises(QueryError) as caught:
                    self.points.extract(uuid.uuid4().hex, 17042505, point, lambda _:None)
                for label in ('native window', 'pixels', 'GiB', 'selected point', 'Reach outlet'):
                    self.assertIn(label, str(caught.exception))
                self.assertIn(f'exceeds the {exceeded} budget', str(caught.exception))
