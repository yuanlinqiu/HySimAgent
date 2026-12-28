"""Region hints, model-domain geometry and masks must agree before planning."""
from pathlib import Path
import tempfile
import unittest

from backend.tests.vicglobal_fixture import write_region
from backend.vicglobal import model_report, select_source


class VicglobalSelectionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.settings = dict(vicglobal_sources={}, vicglobal_regions={'53': 'west'})

    def region(self, name, columns):
        rows = [columns] * 4
        self.settings['vicglobal_sources'].update(write_region(self.root, name, lon=range(7), lat=range(4), mask=rows))

    def basin(self, lon):
        return dict(geographic_bounds=[lon-.1, 1.2, lon+.1, 1.8], model_interior_point=[lon, 1.5])

    def test_one_partition_can_use_either_source_or_be_ambiguous(self):
        self.region('west', [1, 1, 1, 0, 0, 0, 0])
        self.region('east', [0, 0, 0, 0, 1, 1, 1])
        for lon, region in [(1, 'west'), (5, 'east')]:
            e = select_source(self.settings, 53000001, self.basin(lon))
            self.assertEqual(e['region'], region)
            self.assertEqual(e['files']['params']['name'], region+'_params.nc')
            self.assertGreater(e['probes'][0]['active_cells'], 0)
        with self.assertRaisesRegex(ValueError, 'Multiple VICGlobal regions'):
            select_source(self.settings, 53000001, self.basin(3))

    def test_both_interior_and_outlet_need_support(self):
        self.region('west', [1, 1, 1, 0, 0, 0, 0])
        report = self.basin(1)
        report.update(geographic_bounds=[.5, 1, 5.5, 2], station={'outlet': {'longitude': 5, 'latitude': 1.5}})
        with self.assertRaisesRegex(ValueError, 'local active-cell mask'):
            select_source(self.settings, 53000001, report)

    def test_parent_may_exceed_source_even_when_station_fits(self):
        self.region('west', [1]*7)
        report = self.basin(1)
        report['station_geographic_bounds'] = report['geographic_bounds']
        report['geographic_bounds'] = [-3, 1.2, 1.1, 2]
        with self.assertRaisesRegex(ValueError, 'covers the complete modelling extent'):
            select_source(self.settings, 53000001, report)
        report['geographic_bounds'] = report['station_geographic_bounds']
        self.assertEqual(select_source(self.settings, 53000001, report)['region'], 'west')

    def test_longitude_wrap_is_checked_per_basin(self):
        self.region('west', [1]*7)
        for bounds in [[179, 1, -179, 2], [179, 1, 181, 2], [-179, 1, 179, 2]]:
            with self.subTest(bounds=bounds), self.assertRaisesRegex(ValueError, '180°'):
                select_source(self.settings, 35000001, dict(geographic_bounds=bounds))
        self.assertEqual(select_source(self.settings, 35000001, self.basin(1))['region'], 'west')

    def test_missing_probe_and_missing_registration_block(self):
        self.region('east', [1]*7)
        with self.assertRaisesRegex(ValueError, 'interior basin reference point'):
            select_source(self.settings, 61000001, dict(geographic_bounds=[0, 0, 1, 1]))
        with self.assertRaisesRegex(ValueError, 'Register the regional VICGlobal source directories'):
            select_source({}, 61000001, self.basin(1))
        with self.assertRaisesRegex(ValueError, 'reference point or confirmed outlet against the modelling extent'):
            select_source(self.settings, 61000001, dict(self.basin(1), model_interior_point=[4, 1.5]))

    def test_zero_mask_and_mismatched_parameter_coordinates_block(self):
        from netCDF4 import Dataset
        self.region('east', [0]*7)
        with self.assertRaisesRegex(ValueError, 'local active-cell mask'):
            select_source(self.settings, 61000001, self.basin(1))
        self.region('west', [1]*7)
        with Dataset(self.root/'west/west_params.nc', 'a') as ds:
            ds['lon'][:] = [x + .01 for x in range(7)]
        with self.assertRaisesRegex(ValueError, 'inconsistent grid coordinates'):
            select_source(self.settings, 61000001, self.basin(1))

    def test_reference_point_is_inside_a_concave_polygon(self):
        from shapely.geometry import Polygon, Point, mapping
        polygon = Polygon([(0,0),(5,0),(5,1),(1,1),(1,5),(0,5)])
        report = model_report({'report': {}, 'boundary': {'features': [{'geometry': mapping(polygon)}]}})
        self.assertTrue(polygon.contains(Point(report['model_interior_point'])))
