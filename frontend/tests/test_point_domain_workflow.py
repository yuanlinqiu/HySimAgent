"""Web prepared inputs retain the parent domain and route a station subset."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.point_workflow import apply_point_routing, routing_outputs, prepare_profiles, PROJECT
from request import ini, write_ini


class PointDomainWorkflowTests(unittest.TestCase):
    def test_mswep_point_profiles_keep_native_source_and_metsim_contract(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = json.loads((PROJECT/'config/tasks/mswep-mswx-daily.source.example.json').read_text())['sources']['mswep_mswx']
            source['root'] = str(root/'weather')
            config = json.loads((PROJECT/'config/tasks/input-prep.example.json').read_text())
            config['sources'].pop('era5land')
            config['sources']['mswep_mswx'] = source
            config['sources']['vicglobal'] = dict(root=str(root/'vicglobal'), region='africa')
            config['data_versions'].pop('era5land')
            config['data_versions'].update(mswep='V280-fixed', mswx='V100-fixed')
            original = ini(PROJECT/'config/metsim/metsim.ini')
            original['source']['StationNote'] = 'preserve my metadata'
            original['source']['NAME'] = original['source'].pop('name')
            original['metsim']['chunks_lon'] = '7'
            source_template = root/'custom.ini'
            write_ini(source_template, original)
            config['model_templates'] = dict(metsim=str(source_template))
            with patch('rvic_route_prep.merit_input_prep.plan_dem', return_value={'tiles': []}):
                prepared, templates = prepare_profiles(config, root/'prepared', None)
            met = prepared['meteorology']
            self.assertEqual(met['source']['dataset'], 'mswep_mswx')
            self.assertEqual(met['source']['gap_fill'], 'error')
            self.assertEqual(met['source']['precipitation_mode'], 'daily_total')
            self.assertEqual(met['source']['tp_file_pattern'], source['tp_file_pattern'])
            self.assertEqual(met['source']['day_boundary_hour'], '0')
            self.assertEqual(met['source']['allow_metadata_override'], 'false')
            self.assertEqual(met['validation']['coordinate_tolerance_deg'], '3e-5')
            self.assertEqual(met['build']['state_days'], '90')
            self.assertEqual(met['domain']['elevation_pattern'], '*.vrt')
            self.assertEqual(ini(source_template), original)
            actual = ini(templates['metsim'])
            del original['source']['NAME']
            original['source']['name'] = 'MSWEP V2.8 + MSWX V1.0'
            original['paths']['daily_file_template'] = 'mswep_mswx_metsim_daily_{year}.nc'
            self.assertEqual(actual, original)

    def test_full_model_domain_and_station_routing_are_separate(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            child = root/'station'
            parent = root/'parent'
            child.mkdir()
            parent.mkdir()
            (child/'manifest.json').write_text(json.dumps({'rvic': {'artifacts': {'rvic/parameters.cfg': 'hash'}}}))
            handoff = dict(domain=str(root/'subset.nc'), routing_manifest=str(child/'manifest.json'),
                routing_config=str(child/'routing.ini'), rvic_parameters=str(root/'mapped-parameters.nc'),
                model_domain=str(parent/'outputs/domain.nc'), model_routing_config=str(parent/'routing.ini'),
                model_routing_manifest=str(parent/'manifest.json'))
            upstream = {'routing': routing_outputs({'status': 'parameters_validated', 'handoff': handoff})}
            self.assertEqual(upstream['routing']['domain'], handoff['model_domain'])
            self.assertEqual(upstream['routing']['config'], handoff['model_routing_config'])
            settings = {'vic': {'domain': handoff['model_domain']}, 'rvic': {'domain': handoff['model_domain']}}
            apply_point_routing(settings, upstream)
            self.assertEqual(settings['vic']['domain'], handoff['model_domain'])
            self.assertEqual(settings['rvic'], {'domain': handoff['domain'], 'domain_scope': 'subset'})
            # Explicit GRDC station-routing output is already bound by the shared
            # orchestration adapter and must not be overwritten by this fallback.
            upstream['station_routing'] = {'domain': 'grdc.nc'}
            settings['rvic']['domain'] = 'grdc.nc'
            apply_point_routing(settings, upstream)
            self.assertEqual(settings['rvic']['domain'], 'grdc.nc')


if __name__ == '__main__':
    unittest.main()
