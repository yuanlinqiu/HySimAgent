from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from matplotlib.collections import LineCollection
from matplotlib.figure import Figure
from matplotlib.text import Annotation
from shapely.geometry import LineString, box, mapping

from backend.spatial_map import RIVER_INSIDE, RIVER_OUTSIDE, plot_review


def layer(*geometries):
    return {'features': [{'geometry': mapping(geometry)} for geometry in geometries]}


class SpatialReviewMapTests(unittest.TestCase):
    def setUp(self):
        self.parent = layer(box(-1, -1, 1, 1))
        self.station = layer(box(-.5, -.5, .5, .5))
        self.selected = layer(LineString([(-.4, .1), (.2, -.1)]))
        self.candidates = [
            {'candidate_id': 'reach-10', 'comid': 10, 'vector_snapped': [.05, .02], 'vector_upstream_area_km2': 10200.5},
            {'candidate_id': 'reach-20', 'comid': 20, 'vector_snapped': [.05, .03], 'vector_upstream_area_km2': 201907.2},
        ]
        self.native = [
            {'candidate_id': 'D1', 'longitude': .05, 'latitude': .02},
            {'candidate_id': 'D2', 'longitude': .052, 'latitude': .021, 'distance_m': 1085.0,
             'upstream_area_km2': 279.9},
            {'candidate_id': 'D3', 'longitude': .053, 'latitude': .024, 'upstream_area_km2': 274.5},
        ]
        self.bounds = []
        self.figures = []

    def rivers(self, bounds):
        self.bounds.append(bounds)
        frame = box(*bounds)
        return [line.intersection(frame) for line in
                (LineString([(-2, 0), (2, 0)]), LineString([(-2, .019), (2, .019)]),
                 LineString([(-2, 1.05), (2, 1.05)]))]

    def draw(self, **options):
        original = Figure.savefig

        def capture(figure, path):
            self.figures.append(figure)
            original(figure, path)

        parameters = dict(parent_boundary=self.parent, station_boundary=self.station,
                          selection={'requested': [-.02, .015]}, candidates=self.candidates,
                          candidate_id='reach-10', reaches={}, selected_reach=self.selected,
                          river_loader=self.rivers)
        with TemporaryDirectory() as directory, patch.object(Figure, 'savefig', capture):
            output = Path(directory) / 'review.png'
            plot_review(output, **(parameters | options))
            self.assertEqual(output.read_bytes()[:8], b'\x89PNG\r\n\x1a\n')
        return self.figures[-1]

    def test_two_viewports_and_no_collision_at_dense_native_candidates(self):
        overview, detail, key = self.draw(native_candidates=self.native).axes
        self.assertEqual(len(self.bounds), 2)
        map_bounds, detail_bounds = self.bounds
        self.assertGreater(map_bounds[2] - map_bounds[0], detail_bounds[2] - detail_bounds[0])
        self.assertLessEqual(map_bounds[0], -1)
        self.assertGreaterEqual(map_bounds[3], 1)
        layers = [artist for artist in overview.collections if isinstance(artist, LineCollection)]
        self.assertEqual(len(layers), 3)
        self.assertGreater(sum(len(artist.get_segments()) for artist in layers[:-1]), 2)
        self.assertEqual(len(overview.patches), 4)
        self.assertEqual([label.get_text() for label in overview.texts], ['Detail'])
        annotations = [label for label in detail.texts if isinstance(label, Annotation)]
        values = [label.get_text() for label in annotations]
        self.assertIn('R1\nD1', values)
        self.assertIn('D2', values)
        self.assertIn('D3', values)
        self.assertIn('WGS84\n0.02000° W, 0.01500° N', values)
        key_text = [item.get_text() for item in key.texts]
        self.assertIn('COMID 10\nMERIT upstream: 10,200.5 km²', key_text)
        self.assertIn('COMID 20\nMERIT upstream: 201,907.2 km²', key_text)
        self.assertIn('Official UPA: 279.9 km²\nDistance: 1,085.0 m', key_text)
        self.assertIn('Official UPA: 274.5 km²', key_text)
        renderer = detail.figure.canvas.get_renderer()
        labels = [a.get_bbox_patch().get_window_extent(renderer) for a in annotations]
        self.assertFalse(any(a.overlaps(b) for index, a in enumerate(labels) for b in labels[index + 1:]))

    def test_detail_rivers_remain_visible_in_the_same_viewport(self):
        branch = LineString([(-.2, .020), (.2, .020)])

        def rivers_in_view(bounds):
            self.bounds.append(bounds)
            return [branch.intersection(box(*bounds))]

        overview, detail, _ = self.draw(parent_boundary=layer(box(-.08, .017, .038, .028)),
                                        river_loader=rivers_in_view).axes
        for got, expected in zip(self.bounds[1], (-.034, .012, .064, .033)):
            self.assertAlmostEqual(got, expected)
        left = [item for item in overview.collections if isinstance(item, LineCollection)]
        right = [item for item in detail.collections if isinstance(item, LineCollection)]
        self.assertEqual(len(right), 3)
        self.assertGreaterEqual(right[0].get_linewidths()[0], 1.1)
        self.assertGreaterEqual(right[1].get_linewidths()[0], 1.2)
        self.assertGreater(right[0].get_linewidths()[0], left[0].get_linewidths()[0])
        self.assertGreater(right[1].get_linewidths()[0], left[1].get_linewidths()[0])
        parts = [LineString(line) for item in right[:2] for line in item.get_segments()]
        self.assertAlmostEqual(sum(line.length for line in parts), branch.intersection(box(*self.bounds[1])).length)

    def test_confirmed_outlet_shares_location_and_grdc_station_is_labelled(self):
        point = {'longitude': .05, 'latitude': .02, 'upstream_area_km2': 3412.5}
        grdc = {'properties': {'grdc_no': '3275800', 'name': 'PASO DE LOS INDIOS'}}
        _, detail, key = self.draw(native_candidates=self.native, native_outlet=point,
                                   selected_native_id='D1', grdc_station=grdc, reference_area_km2=3364).axes
        annotations = {label.get_text(): label.xy for label in detail.texts}
        self.assertEqual(annotations['GRDC 3275800\nPASO DE LOS INDIOS'], (-.02, .015))
        self.assertEqual(annotations['R1\nD1'], (.05, .02))
        values = [item.get_text() for item in key.texts]
        self.assertIn('Reference: 3,364.0 km²', values)
        self.assertIn('Official UPA: 3,412.5 km²', values)
        self.assertFalse(any('delineated' in value for value in values))

    def test_outlet_pending_in_review_figures(self):
        merit_key = self.draw(proposed=True, station_boundary=None).axes[-1]
        values = [item.get_text() for item in merit_key.texts]
        self.assertIn('D8 outlet pending', values)
        self.assertFalse(any('Official UPA:' in value for value in values))
        native_key = self.draw(native_candidates=self.native, station_boundary=None).axes[-1]
        self.assertIn('D8 outlet pending', [item.get_text() for item in native_key.texts])

    def test_comid_only_without_candidate_points(self):
        candidates = [{'candidate_id': 'reach-10', 'comid': 10, 'vector_snapped': None}]
        _, detail, key = self.draw(candidates=candidates, selection={'requested': None}).axes
        self.assertEqual(detail.get_title(loc='left'), 'Selected reach')
        self.assertFalse(detail.texts)
        self.assertFalse(key.texts)
