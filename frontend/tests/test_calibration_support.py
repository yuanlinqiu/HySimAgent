from copy import deepcopy
import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from backend.calibration_support import (
    calibration_profile, calibration_scheme, check_observations, normalize_calibration, normalize_path,
    prepare_grdc_request, require_observations, verify_observation,
)
from backend.codex_bridge import write_private
from backend.workflow import BasinWorkflow, contract, read
from tests.test_workflow import Store


class CalibrationSupportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.csv = self.root/'daily.csv'
        self.csv.write_text('year,month,day,discharge_m3_s\n2000,1,1,0\n2000,1,2,3\n2000,1,3,\n2000,1,4,5\n')
        self.value = dict(observation_source='custom', observation_path=str(self.csv), grdc_station_id='',
            calibration_start='2000-01-01', calibration_end='2000-01-03',
            validation_start='2000-01-04', validation_end='2000-01-04', minimum_valid_fraction=.6,
            max_evaluations=50)
        self.period = dict(start='1999-01-01', end='2000-01-04')
        self.station = {'id': 'point_fixture'}

    def tearDown(self):
        self.tmp.cleanup()

    def test_dates_zero_and_missing_are_preserved_and_validation_is_separate(self):
        result = check_observations(self.value, self.period, station=self.station)
        self.assertEqual(result['status'], 'ready', result)
        self.assertEqual(result['coverage']['calibration']['valid'], 2)
        self.assertEqual(result['coverage']['calibration']['total'], 3)
        self.assertEqual(result['coverage']['validation']['valid'], 1)
        self.assertNotIn('records', result)
        self.assertEqual(result['observation']['day_timezone'], 'unknown')
        self.assertEqual(result['metadata']['day_boundary_status'], 'unverified')

    def test_day_convention_is_evidence_only_and_never_shifts_daily_values(self):
        for zone, expected in [('UTC', 'UTC'), ('Etc/UTC', 'UTC'), ('unknown', 'unknown'),
                               ('America/Sao_Paulo', 'unknown')]:
            with self.subTest(zone=zone):
                draft = normalize_calibration(dict(self.value, day_timezone=zone), self.period)
                result = check_observations(draft, self.period, station=self.station)
                self.assertEqual(result['status'], 'ready', result)
                self.assertEqual(result['observation']['day_timezone'], expected)
                self.assertEqual(result['metadata']['source_day_timezone'], zone)
                self.assertEqual(result['metadata']['day_alignment'], 'source_calendar_date_no_timezone_shift')
                self.assertEqual(result['coverage']['calibration']['valid'], 2)

    def test_invalid_csv_returns_blocked_not_unhandled_error(self):
        for contents in ('date,q\n2000-01-01,1\n', 'year,month,day,discharge_m3_s\n2000,1,1,-1\n',
                         'year,month,day,discharge_m3_s\n2000,1,1,1\n2000,1,1,2\n'):
            with self.subTest(contents=contents):
                self.csv.write_text(contents)
                self.assertEqual(check_observations(self.value, self.period, station=self.station)['status'], 'blocked')

    def test_missing_file_unbound_station_and_excess_size_block(self):
        self.assertEqual(check_observations(self.value, self.period)['status'], 'blocked')
        with patch('backend.calibration_support.MAX_OBSERVATION_BYTES', 1):
            self.assertEqual(check_observations(self.value, self.period, station=self.station)['status'], 'blocked')
        self.csv.unlink()
        self.assertEqual(check_observations(self.value, self.period, station=self.station)['status'], 'blocked')

    def test_bound_grdc_station_cannot_be_replaced_by_custom_csv_or_another_station(self):
        station = dict(self.station, grdc_station_id='123')
        self.assertEqual(check_observations(self.value, self.period, station=station)['status'], 'blocked')
        value = dict(self.value, observation_source='grdc', observation_path='', grdc_station_id='456')
        result = check_observations(value, self.period, station=station)
        self.assertEqual(result['status'], 'blocked')
        self.assertIn('linked to a GRDC station', result['items'][0]['detail'])

    def test_calibration_coverage_and_variable_values_are_required(self):
        value = dict(self.value, minimum_valid_fraction=.667)
        result = check_observations(value, self.period, station=self.station)
        self.assertEqual(result['status'], 'blocked')
        self.assertIn('0.667', result['items'][0]['detail'])
        self.csv.write_text('year,month,day,discharge_m3_s\n2000,1,1,5\n2000,1,2,5\n2000,1,4,100\n')
        self.assertEqual(check_observations(self.value, self.period, station=self.station)['status'], 'blocked')

    def test_warmup_overlap_and_budget_are_rejected(self):
        invalid = [dict(self.value, validation_start='2000-01-03'),
                   dict(self.value, max_evaluations=0),
                   dict(self.value, algorithm='sceua', max_evaluations=38),
                   dict(self.value, algorithm='unknown'),
                   dict(self.value, validation_end='')]
        for value in invalid:
            with self.assertRaises(ValueError):
                normalize_calibration(value, self.period)
        with self.assertRaises(ValueError):
            normalize_calibration(self.value, dict(start='1999-01-02', end='2000-01-04'))

    def test_cmaes_candidate_budget_independent_of_population(self):
        for budget in (1, 3, 9, 50):
            with self.subTest(budget=budget):
                value = normalize_calibration(dict(self.value, algorithm='cmaes', max_evaluations=budget), self.period)
                optimizer = calibration_profile(value, self.root/'output')['optimizer']
                self.assertEqual(optimizer.getint('max_evaluations'), budget)
                self.assertEqual(calibration_scheme()['initial_population_size'], 9)

    def test_parameter_overrides_are_explicit_and_preserve_the_default_scheme(self):
        defaults = calibration_scheme()
        self.assertEqual(defaults['algorithm'], 'cmaes')
        self.assertEqual(defaults['initial_population_size'], 9)
        self.assertEqual(defaults['parameters']['D2'], {'lower': .05, 'upper': 1.})
        self.assertNotIn('D1', defaults['parameters'])
        overrides = {'D2': {'upper': .9}, 'D1': {'enabled': True}}
        value = normalize_calibration(dict(self.value, parameter_overrides=overrides), self.period)
        profile = calibration_profile(value, self.root/'output')
        self.assertEqual(profile['optimizer']['algorithm'], 'cmaes')
        self.assertEqual(profile['parameter:D2'].getfloat('upper'), .9)
        self.assertTrue(profile['parameter:D1'].getboolean('enabled'))
        self.assertEqual(calibration_scheme(), defaults)
        with self.assertRaisesRegex(ValueError, '45 to 100000'):
            normalize_calibration(dict(value, algorithm='sceua', max_evaluations=39), self.period)
        for changes in ({'Ds': {'upper': 1.1}}, {'D2': {'lower': .95, 'upper': .9}},
                        {'D3': {'enabled': 'false'}}, {'unknown': {'enabled': True}}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                normalize_calibration(dict(value, parameter_overrides=changes), self.period)

    def test_source_changes_invalidate_saved_plan(self):
        target = dict(calibration=self.value, period=self.period, station=self.station)
        info = require_observations(target, {})
        verify_observation(info)
        self.csv.write_text(self.csv.read_text()+'2000,1,5,9\n')
        with self.assertRaisesRegex(ValueError, 'changed'):
            verify_observation(info)

    def test_windows_paths_and_leap_year_warmup(self):
        self.assertEqual(normalize_path('E:\\data\\daily.csv'), '/mnt/e/data/daily.csv')
        value = dict(self.value, calibration_start='2000-02-29', calibration_end='2000-03-01',
                     validation_start='', validation_end='')
        normalize_calibration(value, dict(start='1999-02-28', end='2000-03-01'))
        with self.assertRaises(ValueError):
            normalize_calibration(value, dict(start='1999-03-01', end='2000-03-01'))

    def test_grdc_original_daily_source_requires_matching_identity(self):
        root = self.root/'grdc'; (root/'index').mkdir(parents=True)
        source = root/'raw.txt'
        source.write_text('# GRDC-No.: 123\n# Data Set Content: MEAN DAILY DISCHARGE (Q)\n'
            '# Unit of measure: m3/s\n# missing values are indicated by -999\n'
            'YYYY-MM-DD; hh:mm; Value\n2000-01-01; --:--; 0\n2000-01-02; --:--; 3\n')
        catalog = root/'index/stations.csv'
        catalog.write_text('grdc_no,daily_path,station_name,metadata_conflict\n123,raw.txt,Test,0\n')
        value = dict(self.value, observation_source='grdc', observation_path='', grdc_station_id='123')
        settings = dict(grdc_stations=str(catalog))
        result = check_observations(value, self.period, settings)
        self.assertEqual(result['status'], 'ready', result)
        source.write_text(source.read_text().replace('GRDC-No.: 123', 'GRDC-No.: 456'))
        self.assertEqual(check_observations(value, self.period, settings)['status'], 'blocked')

    def test_plan_checks_observations_before_vector_preparation(self):
        settings = self.root/'workflow.json'
        write_private(settings, dict(enabled=True, input_preparation={}, vicglobal_regions={}, output_root=str(self.root/'output')))
        workflow = BasinWorkflow(Store(), self.root/'cache', settings)
        context = dict(basin={'comid': 17048521}, draft=dict(basin={'comid': 17048521},
                       period=self.period, purpose='calibration', calibration=self.value))
        with patch.object(workflow.store, 'upstream') as upstream:
            with self.assertRaisesRegex(ValueError, 'extracted custom station'):
                workflow.plan(context)
            upstream.assert_not_called()

    def test_contract_preserves_calibration_without_three_year_engineering_limit(self):
        context = dict(basin={'comid': 17048521}, draft=dict(basin={'comid': 17048521},
                       period=dict(start='1990-01-01', end='2000-01-04'), purpose='calibration', calibration=self.value))
        self.assertEqual(contract(context)['purpose'], 'calibration')

    def test_grdc_request_uses_dedicated_profiles_and_full_calibration_contract(self):
        request = self.root/'request.json'; registry = self.root/'registry.json'
        generated = self.root/'generated'; generated.mkdir()
        write_private(registry, dict(schema_version=2, runtime={'python':'/fixture/model-python'},
            basins={'17048521': {'routing':'/fixture/routing.ini'}}, data_versions={}))
        original = registry.read_bytes()
        write_private(request, dict(task='simulate', registry=str(registry), period=self.period,
            time_policy={'purpose':'engineering'}, execution_policy={'checks':'inputs_once'}))
        record = dict(config=str(generated/'input-prep.json'), output_dir=str(self.root/'output'),
            calibration_python='/fixture/calibration-python',
            observation=dict(catalog='/fixture/stations.csv',catalog_sha256='a'*64,data_root='/fixture'),
            contract=dict(comid=17048521, period=self.period, calibration=dict(self.value,
                observation_source='grdc', observation_path='',grdc_station_id='123',
                algorithm='sceua', candidate_workers=3, model_threads=2)))
        path = prepare_grdc_request(record, request)
        result = read(path); new_registry = read(result['registry'])
        self.assertEqual(registry.read_bytes(), original)
        self.assertEqual(result['task'], 'calibrate')
        self.assertEqual(result['execution_policy'], {'checks':'full'})
        self.assertEqual(result['calibration']['missing_observations'], 'block')
        self.assertEqual(result['calibration']['candidate_workers'], 3)
        self.assertEqual(result['calibration']['model_threads'], 2)
        self.assertEqual(result['time_policy']['warmup']['end'], '1999-12-31')
        self.assertEqual(new_registry['runtime']['calibration_python'], '/fixture/calibration-python')
        import configparser
        cp = configparser.ConfigParser(interpolation=None); cp.read(new_registry['basins']['17048521']['calibration'])
        self.assertEqual(cp['optimizer']['max_evaluations'], '50')
        self.assertEqual(cp['optimizer']['algorithm'], 'sceua')
        self.assertEqual(cp['optimizer'].getint('candidate_workers'), 3)
        self.assertNotIn('observations', cp)
