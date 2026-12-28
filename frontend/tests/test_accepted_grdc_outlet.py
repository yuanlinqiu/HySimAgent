"""An explicit web GRDC selection survives the ordinary spatial-check CLI."""
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid

import numpy as np
from pyproj import CRS
from rasterio import Affine

from backend.calibration_support import grdc_profile, _sha
from rvic_route_prep.grdc_spatial import NativeNetwork, SpatialPolicy
from rvic_route_prep.grdc_workflow import check_stations, verified_spatial_run
from rvic_route_prep.utils import BuildError
from tests import test_station_area_snapping as extraction


class AcceptedGrdcOutletTests(unittest.TestCase):
    def setUp(self):
        self.fixture = extraction.StationAreaSnappingTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        f = self.fixture
        # Both channels match the catalogue area, but the user selects the
        # second channel rather than the one nearest the catalogue coordinate.
        f.direction[15, 2:25] = 1
        f.update_area()
        f.reference = float(f.area[17, 15])
        f.catalogue(f.reference)
        self.station = f.extract(grdc_station_id='123')['report']['station']
        self.catalog = Path(f.store.config['grdc_stations'])
        self.info = dict(catalog=str(self.catalog), catalog_sha256=_sha(self.catalog),
                         data_root=str(f.root), station_id='123')
        self.value = dict(grdc_station_id='123', calibration_start='2000-01-01',
            calibration_end='2000-01-03', validation_start='', validation_end='', minimum_valid_fraction=.6)
        direction = np.pad(f.direction, 100)
        area = np.pad(f.area, 100, constant_values=1.)
        self.network = NativeNetwork(direction, area, np.ones(direction.shape, bool),
            np.ones(area.shape, bool), f.transform * Affine.translation(-100, -100), CRS.from_epsg(4326))
        self.outlet = self.network.pixel(**{k: self.station['outlet'][v]
            for k, v in [('lon', 'longitude'), ('lat', 'latitude')]})
        self.config = SimpleNamespace(config_path=f.root/'parent.ini', run_id='parent', run_dir=f.root/'parent',
            case_id='synthetic', source_version='synthetic-two-channels-v1', encoding='arcgis', boundary_id='17042505',
            boundary=Path(self.station['model_domain']['geometry']),
            outlet_reach=Path(self.station['model_domain']['reach']))
        source = json.loads(Path(self.station['manifest']).read_text())['request']['source']
        self.config.direction = Path(source['direction'])
        self.config.upstream_area = Path(source['upstream_area'])
        self.config.area_units = source['area_units']
        for key in ('direction_pattern', 'upstream_area_pattern'):
            setattr(self.config, key, source.get(key, '**/*.tif'))

    def settings(self, name, bound=True):
        output = self.fixture.root/name
        profile = grdc_profile(self.value, self.info, station=self.station if bound else None,
                               accepted_outlet_path=self.fixture.root/(name+'-outlet.json'))
        path = self.fixture.root/(name+'.ini')
        with path.open('w') as stream:
            profile.write(stream)
        return dict(path=path, routing=self.config, policy=SpatialPolicy(), temporal=None,
            catalog=self.catalog, station_ids=['123'], output_dir=output,
            accepted_outlet=Path(profile['grdc']['accepted_outlet']) if bound else None)

    def check(self, settings):
        with patch('rvic_route_prep.grdc_workflow.load_spatial_config', return_value=settings), \
             patch('rvic_route_prep.grdc_workflow.open_network', return_value=(
                 SimpleNamespace(metadata={}), self.network, self.outlet, [])):
            result = check_stations(settings['path'])
        return result, verified_spatial_run(settings['output_dir'])[1][0]

    def test_explicit_selected_channel_is_kept_but_default_still_snaps_from_catalogue(self):
        _, default = self.check(self.settings('default', bound=False))
        self.assertAlmostEqual(default['snap']['selected']['latitude'], 2.)
        state, selected = self.check(self.settings('accepted'))
        self.assertEqual(selected['spatial_status'], 'upstream_routing_candidate')
        self.assertEqual(selected['snap']['selection'], 'accepted_native_outlet')
        self.assertAlmostEqual(selected['snap']['selected']['latitude'], 1.998)
        self.assertEqual(selected['catalog_record']['latitude'], '2.0')
        self.assertTrue(any(record['path'] == self.station['manifest'] for record in state['inputs']))

    def test_changed_delineation_is_rejected(self):
        settings = self.settings('changed')
        path = Path(self.station['manifest'])
        path.write_text(path.read_text()+' ')
        with self.assertRaisesRegex(BuildError, 'changed'):
            self.check(settings)

    def test_other_station_and_changed_reach_are_rejected(self):
        settings = self.settings('identity')
        binding = settings['accepted_outlet']
        value = json.loads(binding.read_text())
        value['grdc_station_id'] = '456'
        binding.write_text(json.dumps(value))
        with self.assertRaisesRegex(BuildError, 'different GRDC station'):
            self.check(settings)
        settings = self.settings('reach')
        self.config.outlet_reach.write_text('changed')
        with self.assertRaisesRegex(BuildError, 'changed'):
            self.check(settings)

    def test_area_and_source_checks_are_not_bypassed(self):
        settings = self.settings('area')
        self.catalog.write_text(self.catalog.read_text().replace(str(self.fixture.reference), '10'))
        binding = settings['accepted_outlet']
        value = json.loads(binding.read_text())
        value['catalog']['sha256'] = _sha(self.catalog)
        binding.write_text(json.dumps(value))
        with self.assertRaisesRegex(BuildError, 'reported-area tolerance'):
            self.check(settings)

    def test_source_pixel_changes_are_rejected(self):
        self.network.direction[self.outlet] = 4
        with self.assertRaisesRegex(BuildError, 'source values differ'):
            self.check(self.settings('source'))

    def test_same_source_directory_with_changed_selection_pattern_is_rejected(self):
        self.config.direction_pattern = 'other-*.tif'
        with self.assertRaisesRegex(BuildError, 'Parent native sources differ'):
            self.check(self.settings('source-pattern'))

    def test_unbound_exact_point_uses_grdc_radius_instead_of_technical_one_metre_lock(self):
        f = self.fixture
        self.station = f.extract(longitude=1., latitude=f.coordinate(17)[1], snap_radius_m=1.)['report']['station']
        source = json.loads(Path(self.station['manifest']).read_text())['request']['source']
        self.config.direction, self.config.upstream_area = Path(source['direction']), Path(source['upstream_area'])
        self.config.boundary = Path(self.station['model_domain']['geometry'])
        self.config.outlet_reach = Path(self.station['model_domain']['reach'])
        _, selected = self.check(self.settings('unbound-point'))
        self.assertEqual(selected['spatial_status'], 'upstream_routing_candidate')
        self.assertGreater(selected['snap']['selected']['distance_m'], 200)

    def test_binding_changes_after_check_invalidate_station_routing_handoff(self):
        settings = self.settings('immutable')
        self.check(settings)
        settings['accepted_outlet'].write_text('{}')
        with self.assertRaisesRegex(BuildError, 'Input changed'):
            verified_spatial_run(settings['output_dir'])

    def test_parent_relationship_gate_is_still_enforced(self):
        self.outlet = (115, 115)  # The other branch is not a valid parent.
        _, selected = self.check(self.settings('wrong-parent'))
        self.assertNotEqual(selected['spatial_status'], 'upstream_routing_candidate')

    @unittest.skipUnless(os.environ.get('RVIC_TEST_PYTHON'), 'Set RVIC_TEST_PYTHON for synthetic RVIC parameters')
    def test_real_cli_check_and_station_routing_keep_selected_channel(self):
        from shapely.geometry import box, mapping
        from rvic_route_prep.fixed_config import load_fixed_config
        from rvic_route_prep.fixed_pipeline import build_fixed
        from backend.stations import write_ini
        import adapters
        import request as tasks

        f = self.fixture
        # Scale the small network to span two 0.1-degree RVIC columns while
        # retaining the deliberately misplaced catalogue coordinate.
        f.transform = Affine(.01, 0, .845, 0, -.01, 2.155)
        f.bounds = [.845, 1.845, 1.155, 2.155]
        f.point['snap_radius_m'] = 5000.
        f.update_area()
        f.reference = float(f.area[17, 15])
        f.catalogue(f.reference)
        f.candidate = f.reach(17)
        geometry = dict(type='FeatureCollection', features=[dict(type='Feature',
            properties={'COMID':17042505}, geometry=mapping(box(*f.bounds)))])
        f.store.upstream = lambda comid, progress: dict(exact=geometry, boundary=geometry,
            network={'features':[]}, reach=dict(type='FeatureCollection', features=[f.candidate['reach']]),
            report=dict(comid=comid, upstream_comids=[comid], polygon_area_km2=1000.,
                merged_unit_catchments=1, geographic_bounds=f.bounds))
        with patch('rvic_route_prep.merit_input_prep.plan_native', return_value={'bounds':f.bounds}), \
             patch('rvic_route_prep.merit_input_prep.write_native', side_effect=f.write_native):
            station = f.points.extract(uuid.uuid4().hex, 17042505, dict(f.point, grdc_station_id='123'),
                lambda _: None, extraction_mode='d8')['report']['station']
        accepted = json.loads(Path(station['manifest']).read_text())
        native = Path(station['manifest']).parent
        parent_ini = f.root/'cli-parent.ini'
        uh = f.root/'unit-hydrograph.csv'
        uh.write_text('time,UHBOX\n0,1\n86400,0\n')
        write_ini(parent_ini, dict(case=dict(id=station['id'], run_id='parent', output_root=str(f.root/'build')),
            basin=dict(path=accepted['handoff']['basin_geometry'], id_field='station_id', id=station['id']),
            source=dict(dataset='merit_hydro', version=accepted['request']['source']['version'],
                direction=str(native/'native_direction.tif'), upstream_area=str(native/'native_upstream_area.tif'),
                encoding='arcgis', area_units='km2'),
            outlet=dict(mode='native_pixel', longitude=station['outlet']['longitude'], latitude=station['outlet']['latitude']),
            build=dict(buffer_m=1000, plots='false'), rvic=dict(command=os.environ['RVIC_TEST_PYTHON'], uh_box=str(uh)),
            validation=dict(maximum_unrepresented_fraction=0)))
        parent = load_fixed_config(parent_ini)
        build_fixed(parent)
        lines = self.catalog.read_text().splitlines()
        self.catalog.write_text(lines[0]+',daily_path\n'+lines[1]+',daily.txt\n')
        (f.root/'daily.txt').write_text('# GRDC-No.: 123\n# Data Set Content: MEAN DAILY DISCHARGE (Q)\n'
            '# Unit of measure: m3/s\n# missing values are indicated by -999\nYYYY-MM-DD; hh:mm; Value\n'
            '2000-01-01; --:--; 1\n2000-01-02; --:--; 2\n2000-01-03; --:--; 3\n')
        info = dict(self.info, catalog_sha256=_sha(self.catalog))
        profile = grdc_profile(self.value, info, station=station, accepted_outlet_path=f.root/'cli-outlet.json')
        request = dict(task='calibrate', comid='17042505',
            calibration={'station_id':'123', 'missing_observations':'block'},
            time_policy={'calibration':{'start':'2000-01-01','end':'2000-01-03'},'validation':None},
            profiles={'grdc':{name:dict(profile[name]) for name in profile.sections()}},
            runtime={'routing_python':sys.executable}, execution_policy={'checks':'full'})
        upstream = {'routing':{'config':str(parent_ini), 'parameter_file':'unused-parent-kernel'}}
        for stage in ('grdc', 'station_routing'):
            attempt = f.root/('cli-'+stage)
            attempt.mkdir()
            tasks.write_ini(attempt/'config.ini', tasks.configs(request, stage, attempt, upstream))
            for _, argv in adapters.commands(request, stage, attempt):
                completed = subprocess.run(argv, capture_output=True, text=True, timeout=120)
                self.assertEqual(completed.returncode, 0, completed.stdout+completed.stderr)
            upstream[stage] = adapters.collect(request, stage, attempt)['outputs']
        checked = verified_spatial_run(Path(upstream['grdc']['run_dir']))[1][0]
        self.assertTrue(checked['spatial_temporal_eligible'])
        self.assertEqual(checked['temporal_suitability'], 'supported')
        report = json.loads((Path(upstream['station_routing']['station_parameters'])/'manifest.json').read_text())
        self.assertEqual(report['status'], 'parameters_validated')
        self.assertEqual(report['rvic_validation']['status'], 'passed')
        self.assertAlmostEqual(report['snapped_station']['latitude'], station['outlet']['latitude'])
        self.assertAlmostEqual(report['snapped_station']['latitude'], 1.98)


if __name__ == '__main__':
    unittest.main()
