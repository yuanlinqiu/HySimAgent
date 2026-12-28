"""A user-selected GRDC reach must own the accepted native outlet."""
from copy import deepcopy
import unittest
from unittest.mock import patch

import server  # Set this checkout's GIS runtime before importing spatial libraries.
import numpy as np
from rasterio import Affine
from shapely.geometry import LineString, mapping

from backend.stations import selected_reach_check, snap_failure_message
from rvic_route_prep.custom_snapping import snap_selected_reach
from rvic_route_prep.utils import BuildError


class SelectedReachTests(unittest.TestCase):
    def setUp(self):
        direction = np.ones((5, 7), dtype=np.uint8)
        direction[:, -1] = 0
        self.window = dict(direction=direction, valid=np.ones(direction.shape, dtype=bool),
                           area=np.ones(direction.shape), area_valid=np.ones(direction.shape, dtype=bool),
                           transform=Affine(.001, 0, 1., 0, -.001, 2.))
        self.outlet = dict(longitude=1.0035, latitude=1.9975)
        self.checked = dict(request={'source':'prepared local native', 'delineation':{'minimum_channel_area_km2':1.}},
                            handoff={'snapped_outlet':self.outlet})
        self.candidate = dict(comid=17042352, snapped=[1.0035, 1.9975], reach=dict(
            type='Feature', properties={'COMID':17042352},
            geometry=mapping(LineString([(1.0015, 1.9975), (1.0055, 1.9975)]))))

    def verify(self, candidate=None):
        with patch('rvic_route_prep.custom_snap_raster.load_study_window', return_value=self.window) as load:
            result = selected_reach_check(self.checked, candidate or self.candidate)
        load.assert_called_once_with(self.checked['request'])
        return result

    def test_native_outlet_stays_at_selected_station_in_either_vector_orientation(self):
        for coordinates in ([(1.0015, 1.9975), (1.0055, 1.9975)],
                            [(1.0055, 1.9975), (1.0015, 1.9975)]):
            with self.subTest(coordinates=coordinates):
                self.candidate['reach']['geometry'] = mapping(LineString(coordinates))
                result = self.verify()
                self.assertEqual(result['status'], 'passed')
                self.assertEqual(result['chain_pixels'], 5)
                self.assertEqual(result['upstream_pixel'], [2, 1])
                self.assertEqual(result['downstream_pixel'], [2, 5])
                self.assertEqual(result['outlet_pixel'], [2, 3])
                self.assertEqual(self.outlet, dict(longitude=1.0035, latitude=1.9975))

    def test_parallel_branch_is_rejected_even_inside_the_same_study_window(self):
        self.outlet['latitude'] = 1.9965
        with self.assertRaisesRegex(ValueError, 'not on the D8 channel chain for the selected COMID'):
            self.verify()

    def test_tributary_that_later_joins_selected_reach_is_not_the_reach(self):
        self.outlet['latitude'] = 1.9985
        self.window['direction'][1, 3] = 4
        with self.assertRaisesRegex(ValueError, 'not on the D8 channel chain for the selected COMID'):
            self.verify()

    def test_disconnected_or_cyclic_endpoints_fail_closed(self):
        for code in (0, 16):
            with self.subTest(code=code):
                self.window['direction'][2, 4] = code
                with self.assertRaisesRegex(ValueError, 'do not identify a single continuous native D8 channel'):
                    self.verify()
        self.window['direction'][2, 4] = 1
        self.window['direction'][2, 5] = 64
        self.window['direction'][1, 2:6] = 16
        self.window['direction'][1, 1] = 4
        with self.assertRaisesRegex(ValueError, 'do not identify a single continuous native D8 channel'):
            self.verify()

    def test_shared_confluence_endpoint_rejects_external_channel_but_allows_hillslope(self):
        self.outlet['longitude'] = 1.0055
        self.window['direction'][1, 5] = 4
        self.window['area'][1, 5] = 70.
        with self.assertRaisesRegex(ValueError, 'another channel joins the downstream endpoint'):
            self.verify()
        self.window['area'][1, 5] = .1
        result = self.verify()
        self.assertEqual(result['downstream_endpoint_check'], 'no_other_channel_inflow')

    def test_terminal_endpoint_without_external_channel_is_accepted(self):
        self.outlet['longitude'] = 1.0055
        self.window['direction'][2, 5] = 0
        result = self.verify()
        self.assertEqual(result['outlet_pixel'], result['downstream_pixel'])
        self.assertEqual(result['downstream_endpoint_check'], 'no_other_channel_inflow')

    def test_incomplete_downstream_endpoint_neighbourhood_is_rejected(self):
        self.outlet['longitude'] = 1.0055
        self.window['area_valid'][1, 5] = False
        with self.assertRaisesRegex(ValueError, 'native cells around the downstream endpoint are incomplete'):
            self.verify()

    def test_missing_endpoint_or_incomplete_chain_fails_closed(self):
        self.window['valid'][2, 1] = False
        with self.assertRaisesRegex(ValueError, 'within this native window'):
            self.verify()
        self.window['valid'][2, 1] = True
        self.window['valid'][2, 4] = False
        with self.assertRaisesRegex(ValueError, 'do not identify a single continuous native D8 channel'):
            self.verify()
        self.window['valid'][2, 4] = True
        candidate = deepcopy(self.candidate)
        candidate['reach']['geometry'] = mapping(LineString([(0.99, 1.9975), (1.0055, 1.9975)]))
        with self.assertRaisesRegex(ValueError, 'within this native window'):
            self.verify(candidate)

    def test_same_endpoint_pixel_or_noncentre_outlet_is_rejected(self):
        candidate = deepcopy(self.candidate)
        candidate['reach']['geometry'] = mapping(LineString([(1.0011, 1.9975), (1.0019, 1.9975)]))
        with self.assertRaisesRegex(ValueError, 'same native cell'):
            self.verify(candidate)
        self.outlet['longitude'] += .0001
        with self.assertRaisesRegex(ValueError, 'must be at a native cell centre'):
            self.verify()

    def test_reach_identity_mismatch_is_rejected(self):
        self.candidate['reach']['properties']['COMID'] += 1
        with self.assertRaisesRegex(ValueError, 'lacks its full source geometry or COMID'):
            self.verify()

    def test_snap_failure_translates_reason_and_reports_candidate_reference_distances(self):
        result = snap_failure_message(dict(status='needs_review', snapping=dict(
            reason='ambiguous_nearby_channels', candidates=[dict(distance_m=534.29,upstream_area_km2=329.53)])))
        self.assertIn('Several native channels are at similar distances', result)
        self.assertIn('Distance from the snap reference point 534.3 m', result)
        self.assertIn('329.53 km²', result)
        self.assertNotIn('needs_review', result)
        result = snap_failure_message(dict(status='unmatched', snapping=dict(reason='no_channel_pixel_within_radius')))
        self.assertIn('No native channel cell within the snap radius meets the minimum channel area', result)



class SelectedReachConfluenceTests(unittest.TestCase):
    def setUp(self):
        shape = (7, 7)
        transform = Affine(.001, 0, 1., 0, -.001, 2.)
        tile = dict(path='native', transform=list(transform)[:6], width=shape[1], height=shape[0])
        self.window = dict(direction=np.zeros(shape, dtype=np.uint8), valid=np.ones(shape, dtype=bool),
            area=np.ones(shape), area_valid=np.ones(shape, dtype=bool), transform=transform,
            metadata=dict(layers={'direction':[tile], 'upstream_area':[tile]}))
        self.window['direction'][3, 1:5] = 1
        self.window['direction'][2, 4] = 4
        self.window['area'][3, 1:5] = [1., 2., 3., 8.]
        self.reach = self.feature(11, (3, 1), (3, 4))
        self.topology = dict(next_comid=13, downstream=self.feature(13, (3, 4), (3, 5)),
                             tributaries=[self.feature(12, (2, 4), (3, 4))])
        self.origin = self.coordinate(3, 4)
        self.station = dict(longitude=self.origin[0], latitude=self.origin[1], drainage_area_km2=3.)
        self.policy = dict(snap_radius_m=500., minimum_channel_area_km2=.01, maximum_snap_area_relative_error=.1)

    def coordinate(self, row, col):
        return self.window['transform'] * (col+.5, row+.5)

    def feature(self, comid, *pixels):
        return dict(type='Feature', properties={'COMID':comid},
                    geometry=mapping(LineString([self.coordinate(*pixel) for pixel in pixels])))

    def snap(self):
        return snap_selected_reach(self.window, self.station, self.policy, self.reach, 11,
                                   self.origin, confluence=self.topology)

    def test_proven_shared_cell_can_lack_area_but_direct_predecessor_is_used(self):
        self.window['area_valid'][3, 4] = False
        self.window['area_valid'][2, 4] = False
        result = self.snap()
        self.assertEqual(result['status'], 'snapped')
        self.assertEqual(result['selected']['window_pixel'], [3, 3])
        proof = result['selected_reach_check']
        self.assertEqual(proof['downstream_endpoint_check'], 'upstream_predecessor_of_shared_confluence')
        self.assertEqual(proof['independent_incoming_pixels'], [[2, 4]])
        self.assertEqual(proof['tributary_comids'], [12])

    def test_other_missing_eligible_areas_are_never_skipped(self):
        self.window['area_valid'][3, 4] = False
        for col in (2, 3):
            with self.subTest(col=col):
                self.window['area_valid'][3, col] = False
                with self.assertRaisesRegex(BuildError, 'lacks native upstream area'):
                    self.snap()
                self.window['area_valid'][3, col] = True

    def test_shared_cell_without_matching_d8_edge_is_not_excluded(self):
        self.window['area_valid'][3, 4] = False
        self.window['direction'][2, 4] = 1
        with self.assertRaisesRegex(BuildError, 'does not have a unique, independent native D8 inflow edge'):
            self.snap()

    def test_ordinary_upslope_area_increase_cannot_trigger_retreat(self):
        self.topology['tributaries'] = []
        self.station['drainage_area_km2'] = 8.
        result = self.snap()
        self.assertEqual(result['selected']['window_pixel'], [3, 4])
        self.assertEqual(result['selected_reach_check']['downstream_endpoint_check'], 'no_other_channel_inflow')
        self.window['area_valid'][3, 4] = False
        with self.assertRaisesRegex(BuildError, 'lacks native upstream area'):
            self.snap()

    def test_previous_pixel_must_pass_area_gate_without_jumping_upstream(self):
        self.window['area_valid'][3, 4] = False
        self.station['drainage_area_km2'] = 2.
        result = self.snap()
        self.assertEqual(result['status'], 'unmatched')
        self.assertEqual(result['reason'], 'no_area_compatible_channel_pixel')
        self.assertEqual(result['closest_area_candidate']['window_pixel'], [3, 3])
