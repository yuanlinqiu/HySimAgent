"""Exercise generated calibration INIs and command dispatch without launching models."""
import configparser
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from backend.calibration_workflow import run_point_calibration, resumable, resume
from backend.calibration_support import _sha


class PointCalibrationWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        task = self.root/'task'; task.mkdir()
        self.source = self.root/'daily.csv'
        self.source.write_text('year,month,day,discharge_m3_s\n2000,1,1,1\n2000,1,2,2\n')
        manifest = self.root/'delineation.json'; manifest.write_text('{}')
        wrapper = task/'stages/routing/work/manifest.json'; wrapper.parent.mkdir(parents=True); wrapper.write_text('{}')
        self.value = dict(observation_source='custom', observation_path=str(self.source), grdc_station_id='',
            calibration_start='2000-01-01', calibration_end='2000-01-02',
            validation_start='', validation_end='', minimum_valid_fraction=.6, max_evaluations=50)
        self.record = dict(task_dir=str(task), output_dir=str(self.root), calibration_python='/fixture/calibration/python',
            station=dict(id='point_fixture', manifest=str(manifest), manifest_sha256=_sha(manifest),
                         outlet=dict(longitude=1, latitude=2)),
            observation=dict(source='custom', path=str(self.source), sha256=_sha(self.source)),
            contract=dict(calibration=self.value))
        self.request = dict(runtime=dict(python='/fixture/rvic/python', metsim_python='/fixture/metsim/python',
            vic_binary='/fixture/vic'), execution_policy={'checks':'full'}, period=dict(start='1999-01-01', end='2000-01-02'),
            profiles={}, comid='17042505', templates=dict(vic_global='/fixture/global', convolution='/fixture/convolution', metsim='/fixture/metsim'),
            forcing={'mode':'run'}, resources=dict(threads=1, max_task_gb=20,max_file_gb=5,max_log_mb=64,min_free_gb=10,
                command_timeout_seconds=7200,max_task_seconds=86400,check_interval_seconds=5))
        self.upstream = dict(routing=dict(domain='/fixture/domain', routing='/fixture/routing',stations='/fixture/stations',
            uh_box='/fixture/uh',parameters_template='/fixture/parameters',parameter_file='/fixture/rvic',config='/fixture/routing.ini'),
            parameters=dict(domain='/fixture/vicdomain',parameters='/fixture/vicparameters'), forcing=dict(prefix='/fixture/forcing'))
        self.state = dict(stages={name: {'status':'complete','artifacts':{}} for name in ('routing','parameters','meteorology','forcing')})

    def tearDown(self):
        self.tmp.cleanup()

    def test_custom_point_dispatches_preflight_optimize_independent_validation_in_order(self):
        self.record['station'].update(outlet_mode='point', extraction_mode='d8')
        self.value.update(algorithm='cmaes', candidate_workers=3, model_threads=2)
        calls=[]
        def collect(request, name, stage):
            return dict(outputs={'run_dir':str(stage/'work'),'best_simulation':'/fixture/best'},
                        manifest=str(stage/'config.ini'), files=[str(stage/'config.ini')])
        with patch('backend.calibration_workflow.command', side_effect=lambda r,s,label,argv,*a: calls.append((label,argv))), \
             patch('backend.point_workflow.recovery_files', return_value=[Path(self.record['task_dir'])/'request.json']), \
             patch('backend.calibration_workflow.adapters.collect', side_effect=collect):
            result = run_point_calibration(self.record, self.request, self.state, self.upstream, 0, None)
        self.assertEqual([item[0] for item in calls], ['preflight','optimize','validate'])
        self.assertTrue(all(item[1][0] == self.record['calibration_python'] for item in calls))
        stage=Path(self.record['task_dir'])/'stages/calibration'
        cp=configparser.ConfigParser(interpolation=None); cp.read(stage/'config.ini')
        self.assertEqual(cp['calibration']['observation_source'], 'custom_d8')
        self.assertEqual(cp['calibration']['station_id'], 'point_fixture')
        self.assertEqual(cp['optimizer']['max_evaluations'], '50')
        self.assertEqual(cp['optimizer']['algorithm'], 'cmaes')
        self.assertEqual(cp['optimizer'].getint('candidate_workers'), 3)
        self.assertEqual(cp['storage']['archive_dir'], str(self.root/'archive'))
        self.assertEqual(cp['observations']['validation_start'], '')
        sim=configparser.ConfigParser(interpolation=None); sim.read(stage/'simulation.ini')
        self.assertEqual(sim['forcing']['mode'], 'reuse')
        self.assertEqual(sim['runtime'].getint('threads'), 2)
        self.assertEqual(sim['vic']['domain'], '/fixture/vicdomain')
        self.assertEqual(sim['rvic']['domain'], '/fixture/domain')
        self.assertEqual(sim['rvic'].get('domain_scope', 'full'), 'full')
        self.assertEqual(sim['rvic']['parameter_file'], '/fixture/rvic')
        binding=json.loads((stage/'station-observations.json').read_text())
        self.assertEqual(binding['kind'], 'custom_d8_observations')
        self.assertEqual(binding['station_id'], self.record['station']['id'])
        self.assertEqual(binding['delineation']['sha256'], self.record['station']['manifest_sha256'])
        self.assertEqual(binding['observations']['sha256'], _sha(self.source))
        self.assertEqual(binding['observations']['day_timezone'], 'unknown')
        self.assertEqual(binding['observations']['model_day_timezone'], 'UTC')
        self.assertEqual(binding['observations']['day_alignment'], 'source_calendar_date_no_timezone_shift')
        self.assertEqual(self.state['stages']['calibration']['status'], 'complete')
        (stage/'work').mkdir()
        (stage/'work/manifest.json').write_text('{}')
        self.assertTrue(resumable(self.record, verify=True)[0])
        request_path = Path(self.record['task_dir'])/'request.json'
        saved = json.loads(request_path.read_text())
        saved['runtime']['calibration_python'] = '/unexpected/python'
        request_path.write_text(json.dumps(saved))
        with patch('backend.calibration_workflow.command') as command:
            with self.assertRaisesRegex(ValueError, 'have changed'):
                resume(self.record)
            command.assert_not_called()

    def test_changed_csv_stops_before_any_model_or_profile_generation(self):
        self.source.write_text('changed')
        with patch('backend.calibration_workflow.command') as command:
            with self.assertRaisesRegex(ValueError, 'changed'):
                run_point_calibration(self.record, self.request, self.state, self.upstream, 0, None)
            command.assert_not_called()
        self.assertFalse((Path(self.record['task_dir'])/'stages/calibration').exists())

    def test_custom_merit_configuration_keeps_parent_vic_and_station_rvic_domains(self):
        self.upstream['routing']['rvic_domain'] = '/fixture/station-subset/domain.nc'
        with patch('backend.calibration_workflow.command'), \
             patch('backend.point_workflow.recovery_files', return_value=[]), \
             patch('backend.calibration_workflow.adapters.collect', return_value={
                 'outputs': {}, 'manifest': '/fixture/calibration', 'files': []}):
            run_point_calibration(self.record, self.request, self.state, self.upstream, 0, None)
        stage = Path(self.record['task_dir'])/'stages/calibration'
        sim = configparser.ConfigParser(interpolation=None)
        sim.read(stage/'simulation.ini')
        self.assertEqual(sim['vic']['domain'], '/fixture/vicdomain')
        self.assertEqual(sim['rvic']['domain'], '/fixture/station-subset/domain.nc')
        self.assertEqual(sim['rvic']['domain_scope'], 'subset')
        self.assertEqual(sim['rvic']['parameter_file'], '/fixture/rvic')

    def test_grdc_cannot_move_an_accepted_point_outlet(self):
        from copy import deepcopy
        self.record['station'].update(outlet_mode='point', extraction_mode='d8', grdc_station_id='123')
        accepted = deepcopy(self.record['station'])
        self.record['contract']['calibration'].update(observation_source='grdc', grdc_station_id='123')
        self.record['observation'].update(source='grdc', catalog=str(self.source),
            catalog_sha256=_sha(self.source), data_root=str(self.root))
        calls = []
        with patch('backend.calibration_workflow.adapters.commands', side_effect=lambda request, name, stage: [(name, ['/fixture/command'])]), \
             patch('backend.calibration_workflow.command', side_effect=lambda request, stage, label, *args: calls.append(label)), \
             patch('backend.calibration_workflow.adapters.collect', side_effect=lambda request, name, stage: dict(
                 outputs={'run_dir':str(stage/'work')}, manifest=str(stage/'config.ini'), files=[str(stage/'config.ini')])), \
             patch('backend.calibration_workflow.adapters.selected_station', return_value={'snap': {'selected': {'longitude':1.01, 'latitude':2}}}):
            with self.assertRaisesRegex(ValueError, 'outlet will not be moved automatically'):
                run_point_calibration(self.record, self.request, self.state, self.upstream, 0, None)
        self.assertEqual(calls, ['grdc'])
        self.assertEqual(self.record['station'], accepted)
        self.assertNotIn('station_routing', self.state['stages'])
        self.assertFalse((Path(self.record['task_dir'])/'stages/calibration').exists())

    def test_grdc_or_station_routing_failure_marks_exact_failed_stage(self):
        from copy import deepcopy
        for failed in ('grdc', 'station_routing'):
            with self.subTest(failed=failed):
                record = deepcopy(self.record)
                task = self.root/failed; task.mkdir()
                record['task_dir'] = str(task)
                record['contract']['calibration'].update(observation_source='grdc', grdc_station_id='123')
                record['observation'].update(source='grdc', catalog=str(self.source),
                    catalog_sha256=_sha(self.source), data_root=str(self.root))
                request, state, upstream = deepcopy(self.request), deepcopy(self.state), deepcopy(self.upstream)
                def commands(request, name, stage):
                    yield name, ['/fixture/command']
                def command(request, stage, label, argv, *args):
                    if label == failed:
                        raise ValueError('fixture stage failure')
                def collect(request, name, stage):
                    return dict(outputs={'run_dir':str(stage/'work')}, manifest=str(stage/'config.ini'),
                                files=[str(stage/'config.ini')])
                with patch('backend.calibration_workflow.adapters.commands', side_effect=commands), \
                     patch('backend.calibration_workflow.command', side_effect=command), \
                     patch('backend.calibration_workflow.adapters.collect', side_effect=collect), \
                     patch('backend.calibration_workflow.adapters.selected_station', return_value={'snap':{'selected':record['station']['outlet']}}):
                    with self.assertRaisesRegex(ValueError, 'fixture stage failure'):
                        run_point_calibration(record, request, state, upstream, 0, None)
                saved = json.loads((task/'state.json').read_text())
                self.assertEqual(saved['failed_stage'], failed)
                self.assertEqual(saved['stages'][failed]['status'], 'failed')
                self.assertIn('finished', saved['stages'][failed])
                self.assertNotIn('calibration', saved['stages'])
