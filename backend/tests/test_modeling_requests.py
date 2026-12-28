"""Regression checks for explicit confirmation and web/native planning parity."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from backend.calibration_support import (calibration_capabilities, calibration_profile, normalize_calibration,
                                         workbench_candidate_parallelism)
from backend.modeling_requests import ModelingRequests, check_draft
from backend.run_cli import dispatch, main, parser
from backend.tests.vicglobal_fixture import MODEL_DOMAIN, write_region
from backend.workbench_config import normalize_configuration
from backend.workbench_registration import load_registration
from backend.workflow import BasinWorkflow, fingerprint, read


class SpatialFixture:
    def __init__(self):
        self.config = {}
        self.store = self
        self.report = {**MODEL_DOMAIN, 'comid': 17000001, 'upstream_comids': [17000001]}
        self.evidence_id = 'b'*32
        self.evidence_digest = 'sealed-figure-and-outlet'

    def upstream(self, comid):
        return {'report': self.report}

    def exact_partition(self, code, progress):
        return {'rivers': f'river-{code}', 'catchments': f'catchment-{code}'}

    def candidates(self, space):
        return {'candidate_set_id': 'a'*32, 'candidates': [{'candidate_id': 'reach-17000001'}]}

    def prepare(self, candidate_set_id, candidate_id):
        return {'evidence_id': self.evidence_id, 'evidence_digest': self.evidence_digest}

    def evidence(self, evidence_id):
        if evidence_id != self.evidence_id:
            raise ValueError('Wrong evidence ID')
        return {'report': self.report, 'evidence_digest': self.evidence_digest}


class ModelingRequestsTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.requests = ModelingRequests(self.root/'native')
        self.spatial = SpatialFixture()
        self.settings = dict(enabled=True, output_root=str(self.root/'results'), vicglobal_sources=write_region(self.root),
            input_preparation=dict(request={}, sources={'hydro': {'area_provenance': 'official', 'upstream_area': '/fixture/upa.tif'}}))
        self.workflow_path = self.root/'workflow.json'
        self.workflow_path.write_text(json.dumps(self.settings))
        self.values = dict(task_name='Test basin', purpose='engineering', period={'start': '2000-01-01', 'end': '2000-01-02'},
                          space={'extraction_mode': 'merit', 'outlet_mode': 'reach', 'comid': 17000001})

    def state(self):
        state = self.requests.draft(self.values)
        candidates = self.requests.candidates(state, self.spatial)
        self.requests.prepare(state, self.spatial, candidates['candidate_set_id'], 'reach-17000001')
        return state

    def confirm(self, state, **kwargs):
        arguments = dict(draft_digest=state['draft_digest'], evidence_id=self.spatial.evidence_id,
                         evidence_digest=self.spatial.evidence_digest, authorization='用户已确认', settings=self.settings)
        return self.requests.confirm(state, self.spatial, **dict(arguments, **kwargs))

    def test_native_capabilities_and_new_draft_exclude_evaluation(self):
        from backend.run_cli import _capabilities

        result = _capabilities(self.root/'native', self.root/'spatial.json', self.workflow_path)
        self.assertEqual(result['purposes'], ('engineering', 'calibration'))
        self.assertEqual(result['extraction_modes'], ('merit',))
        self.assertNotIn('evaluation', result['fields'])
        self.assertNotIn('glaciers', result)
        with self.assertRaisesRegex(ValueError, 'option has been removed'):
            self.requests.draft(dict(self.values, purpose='evaluation', evaluation={'config': '/fixture/evaluation.json'}))

    def test_native_capabilities_reports_storage_errors_and_keeps_archive_precedence(self):
        registry = self.root/'registration.json'
        spatial = self.root/'spatial.json'
        cache = self.root/'cache'
        spatial.write_text(json.dumps(dict(data_cache_root=str(cache))))
        settings = dict(schema_version=1, control_root='control', spatial_config=spatial.name,
                        workflow_config=self.workflow_path.name)
        args = parser().parse_args(['--registration', str(registry), 'capabilities'])
        invalid_workflow = dict(self.settings, output_root='   ')
        for archive, workflow, error_field, expected_output in (
            (22, self.settings, 'task_archive_root', None),
            (None, invalid_workflow, 'output_root', None),
            ('archives', invalid_workflow, None, str(self.root/'archives')),
        ):
            with self.subTest(archive=archive, error_field=error_field):
                registry.write_text(json.dumps(dict(settings, task_archive_root=archive)))
                self.workflow_path.write_text(json.dumps(workflow))
                registration = dispatch(args)['registration']
                self.assertTrue(registration['workflow_enabled'])
                self.assertEqual(registration['output_root'], expected_output)
                self.assertEqual(registration['data_cache_root'], str(cache))
                self.assertEqual(registration['display_cache_root'], str(cache))
                self.assertEqual(set(registration['path_errors']), {error_field} if error_field else set())
                if error_field:
                    self.assertIn(error_field, registration['path_errors'][error_field])
                if error_field == 'task_archive_root':
                    status = parser().parse_args(['--registration', str(registry), 'status', '--run-id', 'a'*32])
                    with self.assertRaisesRegex(ValueError, error_field):
                        dispatch(status)
        self.assertFalse(cache.exists())
        self.assertFalse((self.root/'control').exists())

    def test_native_draft_rejects_new_d8_model_domain(self):
        values = dict(self.values, space={'extraction_mode': 'd8', 'outlet_mode': 'point'})
        path = self.root/'point.json'
        path.write_text(json.dumps(values))
        args = parser().parse_args(['--runtime', str(self.root/'native'), 'draft', '--input', str(path)])
        with self.assertRaisesRegex(ValueError, 'MERIT'):
            dispatch(args)
        self.assertFalse(list(self.requests.root.glob('drafts/*.json')))

    def test_historical_d8_spatial_record_cannot_create_new_plan(self):
        workflow = BasinWorkflow(self.spatial, self.root/'web', self.workflow_path)
        stations = ({'extraction_mode': 'd8'}, {'manifest': 'historical-basin.json'})
        for station in stations:
            with self.subTest(station=station):
                basin = dict(self.spatial.report, station=station)
                draft = dict(self.values, basin=dict(comid=basin['comid'], station=station))
                with self.assertRaisesRegex(ValueError, 'MERIT'):
                    workflow.plan(dict(basin=basin, draft=draft))
        self.assertEqual(list(workflow._record_paths()), [])

    def test_final_station_area_warning_requires_new_spatial_review(self):
        state = self.state()
        self.spatial.report['reference_area_comparison'] = dict(status='warning')
        with self.assertRaisesRegex(ValueError, 'station drainage area'):
            self.confirm(state)
        workflow = BasinWorkflow(self.spatial, self.root/'web', self.workflow_path)
        draft = dict(self.values, basin={'comid': self.spatial.report['comid']})
        with self.assertRaisesRegex(ValueError, 'station drainage area'):
            workflow.plan(dict(basin=self.spatial.report, draft=draft))
        self.assertEqual(list(workflow._record_paths()), [])

    def test_manual_choice_requires_explicit_spatial_authorization(self):
        state = self.state()
        self.spatial.report['spatial_release'] = {'status': 'needs_confirmation'}
        with self.assertRaisesRegex(ValueError, 'user confirmed this reach and outlet'):
            self.confirm(state)
        saved = self.confirm(state, spatial_authorization='接受图中这条河段及站点出口')
        self.assertEqual(saved['spatial_authorization'], '接受图中这条河段及站点出口')

    def test_conflicted_grdc_identity_is_not_a_verified_area(self):
        from backend.station_reference import station_reference

        catalogue = self.root/'grdc.csv'
        headers = 'grdc_no,station_name,river_name,country,longitude,latitude,catchment_area_km2,metadata_conflict'
        row = '123,Fixture,River,Country,1,2,100,'
        point = {'longitude': 1., 'latitude': 2., 'grdc_station_id': '123'}
        settings = {'grdc_stations': str(catalogue)}
        catalogue.write_text(headers+'\n'+row+'0\n')
        good = station_reference(point, settings)
        catalogue.write_text(headers+'\n'+row+'1\n')
        conflicted = station_reference(point, settings)
        self.assertTrue(good['verified'])
        self.assertFalse(conflicted['verified'])
        self.assertNotEqual(conflicted['source_digest'], good['source_digest'])

    def test_trial_period_is_validated_in_both_configuration_paths(self):
        basin = {'comid': self.spatial.report['comid']}
        for end, message in [('2000-01-01', 'at least two days'), ('2005-01-01', 'limited to three years')]:
            period = dict(self.values['period'], end=end)
            values = dict(self.values, period=period)
            with self.subTest(end=end):
                with self.assertRaisesRegex(ValueError, message):
                    self.requests.draft(values)
                with self.assertRaisesRegex(ValueError, message):
                    normalize_configuration(dict(values, basin=basin), basin)

    def test_grdc_draft_uses_default_snapping_settings(self):
        values = dict(self.values, space=dict(extraction_mode='merit', outlet_mode='point',
                      grdc_station_id='4208971', name='OUTLET OF BLACK LAKE'))
        draft = self.requests.draft(values)
        effective = dict(values['space'], snap_radius_m=5000, minimum_channel_area_km2=1)
        self.assertEqual(draft['missing'], [])
        self.assertEqual(self.requests.get(draft['draft_id'])['values']['space'], effective)
        self.assertNotIn('snap_radius_m', values['space'])
        self.assertNotIn('minimum_channel_area_km2', values['space'])
        with patch.object(self.spatial, 'candidates', wraps=self.spatial.candidates) as candidates:
            self.requests.candidates(draft, self.spatial)
            candidates.assert_called_once_with(effective)

        override = dict(values, space=dict(values['space'], snap_radius_m=1250))
        revised = self.requests.draft(override, draft_id=draft['draft_id'], previous_revision=draft['revision'])
        expected = dict(effective, snap_radius_m=1250)
        self.assertEqual(revised['values']['space'], expected)
        self.assertEqual(revised['changes']['space'], {'from': effective, 'to': expected})
        self.assertEqual(read(self.requests.root/'history'/draft['draft_id']/'1.json')['values']['space'], effective)

    def test_editable_fields_are_missing_until_explicit(self):
        point = dict(self.values, space={'extraction_mode': 'merit', 'outlet_mode': 'point',
                     'longitude': 12.0, 'latitude': -18.0})
        missing, _ = check_draft(point)
        self.assertIn('space.reference_area_km2', missing)
        self.assertIn('space.snap_radius_m', missing)
        point['space'].update(name='', reference_area_km2=None, minimum_channel_area_km2=1, snap_radius_m=1000)
        self.assertEqual(check_draft(point), ([], []))

    def test_calibration_draft_selects_algorithm_and_validates_its_population_budget(self):
        draft = dict(self.values, purpose='calibration', period={'start': '2000-01-01', 'end': '2002-12-31'},
                     calibration=dict(observation_source='grdc', grdc_station_id='1234567',
                                      calibration_start='2001-01-01', calibration_end='2002-12-31',
                                      validation_start='', validation_end='', minimum_valid_fraction=.6,
                                      max_evaluations=9))
        self.assertEqual(check_draft(draft), ([], []))
        options = calibration_capabilities()
        self.assertEqual(options['algorithm'], 'cmaes')
        self.assertEqual(options['algorithms']['cmaes']['initial_population_size'], 9)
        self.assertEqual(options['algorithms']['sceua']['initial_population_size'], 39)
        for algorithm, minimum in (('cmaes', 1), ('sceua', 39)):
            self.assertEqual(options['algorithms'][algorithm]['minimum_evaluations'], minimum)
            draft['calibration'].update(algorithm=algorithm, max_evaluations=minimum-1)
            with self.assertRaisesRegex(ValueError, str(minimum)):
                check_draft(draft)
            draft['calibration']['max_evaluations'] = minimum
            self.assertEqual(check_draft(draft), ([], []))
            normalized = normalize_calibration(draft['calibration'], draft['period'])
            self.assertEqual(normalized['algorithm'], algorithm)
            profile = calibration_profile(normalized, self.root)
            self.assertEqual(profile['optimizer']['algorithm'], algorithm)
            self.assertEqual(profile['optimizer'].getint('max_evaluations'), minimum)

    def test_candidate_resources_follow_the_same_configuration_for_both_algorithms(self):
        period = {'start': '2000-01-01', 'end': '2002-12-31'}
        draft = dict(observation_source='grdc', grdc_station_id='1234567', calibration_start='2001-01-01',
                     calibration_end='2002-12-31', max_evaluations=50, candidate_workers=4, max_total_cores=8)
        settings = dict(input_preparation={'request': {'resources': {'threads': 2}}})
        for algorithm in ('cmaes', 'sceua'):
            calibration = normalize_calibration(dict(draft, algorithm=algorithm), period)
            self.assertEqual(workbench_candidate_parallelism(calibration, settings), dict(
                candidate_workers=4, model_threads=2, max_total_cores=8, available_cpu_threads=None,
                effective_candidate_workers=4))
            calibration = normalize_calibration(dict(draft, algorithm=algorithm, model_threads=3), period)
            self.assertEqual(workbench_candidate_parallelism(calibration, settings), dict(
                candidate_workers=4, model_threads=3, max_total_cores=8, available_cpu_threads=None,
                effective_candidate_workers=2))
            profile = calibration_profile(calibration, self.root)['optimizer']
            self.assertEqual(profile.getint('candidate_workers'), 4)
            self.assertEqual(profile.getint('max_total_cores'), 8)
            self.assertNotIn('model_threads', profile)
        with self.assertRaisesRegex(ValueError, 'One VIC candidate'):
            normalize_calibration(dict(draft, model_threads=9), period)
        for key, value in [('candidate_workers', True), ('candidate_workers', None), ('model_threads', 1.5),
                           ('max_total_cores', 0)]:
            with self.subTest(key=key, value=value), self.assertRaisesRegex(ValueError, key):
                normalize_calibration(dict(draft, **{key: value}), period)

    def test_confirmation_matches_exact_spatial_and_draft_version(self):
        state = self.state()
        with self.assertRaisesRegex(ValueError, 'draft has not been confirmed'):
            self.requests.confirmed(state, 'unused')
        with self.assertRaisesRegex(ValueError, 'spatial evidence digest'):
            self.confirm(state, evidence_digest='wrong')
        with self.assertRaisesRegex(ValueError, 'user explicitly confirmed'):
            self.confirm(state, authorization=' ')
        confirmed = self.confirm(state)
        self.assertEqual(self.confirm(state), confirmed)
        new_values = deepcopy(self.values)
        new_values['space']['comid'] = 17000002
        new = self.requests.draft(new_values, draft_id=state['draft_id'], previous_revision=1)
        self.assertEqual(new['changes']['space']['from']['comid'], self.values['space']['comid'])
        with self.assertRaisesRegex(ValueError, 'draft has changed'):
            self.requests.get(state['draft_id'], 1)
        with self.assertRaisesRegex(ValueError, 'spatial settings'):
            self.confirm(new)
        self.assertTrue(self.requests.confirmed_path(state).is_file())

    def test_new_submission_rejects_budget_text_reused_for_spatial_approval(self):
        for manual in (False, True):
            with self.subTest(manual=manual):
                self.assert_distinct_budget_confirmation(manual)

    def assert_distinct_budget_confirmation(self, manual):
        state = self.state()
        budget_text = '批准 50 次搜索，总墙钟时间 24 小时。'
        if manual:
            self.spatial.report['spatial_release'] = {'status': 'needs_confirmation'}
            confirmation = self.confirm(state, spatial_authorization=budget_text)
        else:
            confirmation = self.confirm(state, authorization=budget_text)
        common = ['--runtime', str(self.root/'native'), '--workflow-config', str(self.workflow_path)]
        budget_path = self.root/'budget.json'
        budget = dict(started_utc='2026-11-18T09:49:27Z', max_wall_seconds=86400,
                      authorization='  批准  50 次搜索，总墙钟时间 24 小时。  ')
        budget_path.write_text(json.dumps(budget), encoding='utf-8')
        plan_args = parser().parse_args(common + ['plan', '--draft-id', state['draft_id'], '--revision', '1',
            '--configuration-digest', confirmation['configuration_digest']])
        with patch('backend.run_cli._spatial', return_value=self.spatial), \
                patch.object(BasinWorkflow, 'start', return_value={'submitted': True}) as start:
            plan = dispatch(plan_args)
            submit = parser().parse_args(common + ['submit', '--receipt-id', plan['receipt_id'],
                '--plan-digest', plan['plan_digest'], '--idempotency-key', 'space-and-budget', '--budget', str(budget_path)])
            with self.assertRaisesRegex(ValueError, 'Spatial confirmation and total time-limit authorization'):
                dispatch(submit)
            start.assert_not_called()
            run = BasinWorkflow(None, self.root/'native', self.workflow_path)
            self.assertEqual(read(run.record_path(plan['run_id']))['status'], 'planned')
            budget['authorization'] = '同意对已确认的配置设置 24 小时墙钟上限。'
            budget_path.write_text(json.dumps(budget), encoding='utf-8')
            dispatch(submit)
            start.assert_called_once()

    def test_legacy_fixed_field_preserves_confirmation_and_plan(self):
        state = self.state()
        confirmation = self.confirm(state)
        self.assertNotIn('glaciers', confirmation['configuration'])
        del confirmation['configuration_digest']
        confirmation['configuration']['glaciers'] = False
        confirmation['configuration_digest'] = fingerprint(confirmation)
        path = self.requests.confirmed_path(state)
        path.write_text(json.dumps(confirmation))
        before = path.read_bytes()
        self.assertEqual(self.confirm(state), confirmation)
        self.assertEqual(path.read_bytes(), before)

        args = parser().parse_args(['--runtime', str(self.root/'native'), '--workflow-config', str(self.workflow_path),
            'plan', '--draft-id', state['draft_id'], '--revision', '1', '--configuration-digest', confirmation['configuration_digest']])
        with patch('backend.run_cli._spatial', return_value=self.spatial):
            first = dispatch(args)
            run_path = BasinWorkflow(None, self.root/'native', self.workflow_path).record_path(first['run_id'])
            record = read(run_path)
            self.assertNotIn('glaciers', record['model_settings'])
            record['model_settings']['glaciers'] = False
            run_path.write_text(json.dumps(record))
            reused = dispatch(args)
        self.assertEqual(reused['run_id'], first['run_id'])
        self.assertEqual(reused['fixed_settings'], first['fixed_settings'])
        self.assertNotIn('glaciers', reused['fixed_settings'])
        self.assertEqual(read(run_path), record)

    def test_shared_plan_uses_same_science_and_input_sources_as_web(self):
        state = self.state()
        confirmation = self.confirm(state)
        args = parser().parse_args(['--runtime', str(self.root/'native'), '--workflow-config', str(self.workflow_path),
            'plan', '--draft-id', state['draft_id'], '--revision', '1', '--configuration-digest', confirmation['configuration_digest']])
        with patch('backend.run_cli._spatial', return_value=self.spatial):
            plan = dispatch(args)
        self.assertEqual(plan['status'], 'planned')
        self.assertEqual(self.requests.submission(plan['receipt_id'], plan['plan_digest'])[0]['run_id'], plan['run_id'])
        web = BasinWorkflow(self.spatial, self.root/'web', self.workflow_path)
        basin = {'comid': self.spatial.report['comid'], **MODEL_DOMAIN}
        web_result = web.plan(dict(basin=basin, draft=normalize_configuration(dict(self.values, basin=basin), basin)))
        self.assertEqual(plan['contract'], web_result['contract'])
        self.assertEqual(plan['readiness']['vicglobal_selection'], web_result['readiness']['vicglobal_selection'])
        native = BasinWorkflow(self.spatial, self.root/'native', self.workflow_path)
        results = []
        for workflow, run_id in ((web, web_result['id']), (native, plan['run_id'])):
            plan_input = read(read(workflow.record_path(run_id))['config'])
            del plan_input['output_dir']
            for key in ('task_id', 'output_root'):
                del plan_input['request'][key]
            results.append(plan_input)
        self.assertEqual(*results)

    def test_cli_and_batch_archive_before_numerical_plan(self):
        archive = self.root/'runs'
        native = self.root/'native'
        path = self.root/'input.json'
        path.write_text(json.dumps(self.values), encoding='utf-8')
        common = ['--runtime', str(native), '--workflow-config', str(self.workflow_path)]
        with patch('backend.run_cli.load_archive_root', return_value=archive), \
                patch('backend.run_cli._spatial', return_value=self.spatial):
            registered = dispatch(parser().parse_args(common + ['register-task', '--request', 'raw request']))
            identity = registered['logical_task_id']
            task = Path(registered['task_dir'])
            self.assertEqual(task, archive/identity)
            self.assertEqual(read(task/'task.json')['request']['text'], 'raw request')
            draft_args = ['draft', '--input', str(path), '--logical-task-id', identity]
            other_runtime = ['--runtime', str(self.root/'other'), '--workflow-config', str(self.workflow_path)]
            with self.assertRaisesRegex(ValueError, 'registered_tasks'):
                dispatch(parser().parse_args(other_runtime + draft_args))
            draft = dispatch(parser().parse_args(common + draft_args))
            self.assertEqual(draft['logical_task_id'], identity)
            self.assertEqual(draft['draft_id'], identity)
            self.assertEqual(read(task/'requirements/drafts/1.json'), draft)
            with self.assertRaisesRegex(ValueError, 'task already has a draft'):
                dispatch(parser().parse_args(common + draft_args))
            revised = dispatch(parser().parse_args(common + ['draft', '--input', str(path),
                                                               '--draft-id', identity, '--revision', '1']))
            self.assertEqual(read(task/'requirements/drafts/2.json'), revised)
            self.requests.prepare(revised, self.spatial, self.requests.candidates(revised, self.spatial)['candidate_set_id'], 'reach-17000001')
            confirmation = dispatch(parser().parse_args(common + ['confirm', '--draft-id', identity, '--revision', '2',
                '--draft-digest', revised['draft_digest'], '--evidence-id', self.spatial.evidence_id,
                '--evidence-digest', self.spatial.evidence_digest, '--authorization', 'fixture authorization']))
            self.assertTrue((task/'requirements/confirmed/2.json').is_file())
            plan = dispatch(parser().parse_args(common + ['plan', '--draft-id', identity, '--revision', '2',
                '--configuration-digest', confirmation['configuration_digest']]))
            self.assertEqual(plan['logical_task_id'], identity)
            self.assertTrue(Path(plan['output_dir']).is_relative_to(task))
            self.assertTrue((task/'requirements/plans'/f"{plan['receipt_id']}.json").is_file())
            standalone = dispatch(parser().parse_args(common + ['draft', '--input', str(path)]))
            self.assertNotEqual(standalone['logical_task_id'], identity)
            self.assertTrue((archive/standalone['logical_task_id']/'requirements/drafts/1.json').is_file())

    def test_published_schema_covers_partial_drafts_and_calibration_options(self):
        from backend.calibration_support import CALIBRATION_RESOURCE_FIELDS
        from backend.modeling_request_schema import DRAFT_VALUES_SCHEMA
        from backend.run_cli import _capabilities

        result = _capabilities(self.root/'native', self.root/'spatial.json', self.workflow_path)
        schema = DRAFT_VALUES_SCHEMA
        groups = schema['properties']
        self.assertEqual(set(groups), {'task_name', 'purpose', 'space', 'period', 'calibration'})
        self.assertEqual(groups['purpose']['enum'], list(result['purposes']))
        self.assertEqual(set(groups['period']['properties']), {'start', 'end'})
        spatial = groups['space']['properties']
        calibration = groups['calibration']['properties']
        for name in ('space', 'calibration'):
            self.assertEqual(set(groups[name]['properties']), set(result['fields'][name]))
        for section in (schema, groups['space'], groups['period'], groups['calibration']):
            self.assertFalse(section['additionalProperties'])
            self.assertFalse(section.get('required'))
        self.assertEqual(set(spatial['reference_area_km2']['type']), {'number', 'null'})
        self.assertEqual(spatial['grdc_station_id']['type'], 'string')
        self.assertEqual(set(calibration['validation_start']['type']), {'string', 'null'})
        self.assertTrue(set(CALIBRATION_RESOURCE_FIELDS) <= calibration.keys())
        overrides = calibration['parameter_overrides']['additionalProperties']
        self.assertEqual(set(overrides['properties']), {'enabled', 'lower', 'upper'})

    def test_empty_draft_cli_preserves_record_and_partial_save(self):
        input_path = self.root/'draft.json'
        cli = ['--runtime', str(self.root/'native'), 'draft', '--input', str(input_path)]
        for value in ({}, {'period': {}, 'space': {}, 'calibration': {}}):
            with self.subTest(value=value):
                input_path.write_text(json.dumps(value))
                output = StringIO()
                with redirect_stdout(output):
                    self.assertEqual(main(cli), 2)
                response = json.loads(output.getvalue())
                self.assertEqual(response['status'], 'blocked')
                self.assertEqual(response['code'], 'empty_draft')
                self.assertIs(response['saved'], False)
                self.assertIn('no draft was saved', response['detail'])
                self.assertEqual(list(self.requests.root.iterdir()), [])

        archive = Mock()
        with self.assertRaisesRegex(ValueError, 'no draft was saved'):
            ModelingRequests(self.root/'native', archive=archive).draft({})
        archive.register_task.assert_not_called()
        partial = {'space': {'grdc_station_id': '01234'}}
        saved = self.requests.draft(partial)
        self.assertEqual(saved['values'], partial)
        self.assertIn('space.outlet_mode', saved['missing'])
        draft_id = saved['draft_id']
        before = {path: path.read_bytes() for path in self.requests.root.rglob('*.json')}
        input_path.write_text('{}')
        with redirect_stdout(StringIO()):
            self.assertEqual(main(cli + ['--draft-id', draft_id, '--revision', '1']), 2)
        self.assertEqual({path: path.read_bytes() for path in self.requests.root.rglob('*.json')}, before)
        self.assertEqual(self.requests.get(draft_id), saved)
        with self.assertRaisesRegex(ValueError, 'period.*begins.*start'):
            self.requests.draft({'period': {'begins': '2000-01-01'}}, draft_id=draft_id, previous_revision=1)
        self.assertEqual(self.requests.get(draft_id), saved)

    def test_strict_json_and_draft_revision(self):
        path = self.root/'input.json'
        path.write_text('{"space": {}, "space": {}}')
        args = parser().parse_args(['--runtime', str(self.root/'native'), 'draft', '--input', str(path)])
        with self.assertRaisesRegex(ValueError, 'Duplicate JSON key'):
            dispatch(args)
        state = self.requests.draft({'task_name': '已知任务名'})
        with self.assertRaisesRegex(ValueError, 'current revision number'):
            self.requests.draft(self.values, draft_id=state['draft_id'])

    def test_registration_defaults_and_explicit_overrides(self):
        project = self.root/'installation'
        folder = project/'config/tasks'
        folder.mkdir(parents=True)
        spatial = folder/'workbench-spatial.local.json'
        self.assertEqual(load_registration(project)[1:], (spatial, folder/'workbench-workflow.local.json'))
        registry = folder/'workbench-execution.local.json'
        workflow = folder/'my-workflow.local.json'
        registry.write_text(json.dumps({'schema_version': 1, 'workflow_config': workflow.name}), encoding='utf-8-sig')
        self.assertEqual(load_registration(project)[1:], (spatial, workflow))
        self.assertEqual(load_registration(project, workflow_config=self.workflow_path)[2], self.workflow_path)
