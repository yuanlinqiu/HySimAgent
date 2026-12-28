"""Historical evaluation compatibility and retired workbench entry checks."""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

from backend.tests.vicglobal_fixture import MODEL_DOMAIN
from unittest.mock import patch

from backend.codex_bridge import write_private
from conversations import Conversations, RecordWorkflow
from backend.evaluation_support import (check_evaluation, configuration, normalize_evaluation,
                                require_evaluation, time_policy)
from server import App
from backend.workflow import BasinWorkflow, fingerprint, read, run_worker
from .test_workflow import Store


class EvaluationSupportTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.csv = self.root/'daily.csv'
        self.csv.write_text('date,discharge_m3_s\n2001-01-01,0\n2001-01-02,2\n')
        self.path = self.root/'evaluation.json'
        self.config = dict(schema_version=1, station=dict(id='manual-gauge', source='custom',
            outlet='merit17048521_OUTLET', observations='daily.csv', format='csv_date', units='m3/s',
            day_timezone='UTC'), periods=[dict(name='evaluation', start='2001-01-01', end='2001-01-04')])
        write_private(self.path, self.config)
        self.period = dict(start='2000-01-01', end='2002-12-31')
        self.value = {'config': str(self.path)}
        self.context = dict(basin={'comid': 17048521, **MODEL_DOMAIN}, draft=dict(basin={'comid': 17048521},
            period=self.period, purpose='evaluation', evaluation=self.value))
        self.settings = self.root/'workflow.json'
        write_private(self.settings, dict(enabled=True, output_root=str(self.root/'output')))
        self.workflow = BasinWorkflow(Store(), self.root/'cache', self.settings)

    def historical_record(self, status='planned'):
        run_id = 'e'*32
        path = self.workflow.root/run_id/'record.json'
        path.parent.mkdir()
        config = path.parent/'input-prep.json'
        target = dict(comid=17048521, period=self.period, purpose='evaluation', evaluation=self.value)
        evidence = require_evaluation(target)
        prep = dict(runtime={'python': '/fixture/python', 'routing_python': '/fixture/python'},
                    request=dict(task='simulate', time_policy=evidence['time_policy'],
                                 analysis={'evaluation_config': str(self.path)},
                                 resources={'command_timeout_seconds': 1, 'max_task_seconds': 1}))
        write_private(config, prep)
        write_private(path, dict(id=run_id, key='historical-evaluation', status=status, stage=status,
            contract=target, config=str(config), config_hash=fingerprint(prep), evaluation=evidence,
            settings_path=str(self.settings), settings_hash=fingerprint(read(self.settings)),
            task_dir=str(self.root/'task'), output_dir=str(self.root/'output')))
        return path

    def test_configuration_resolves_observations_and_enforces_calendar_warmup(self):
        normalized = configuration(self.value, self.period, 17048521)
        self.assertEqual(normalized['station']['observations'], str(self.csv))
        policy = time_policy(normalized, self.period)
        self.assertEqual(policy['warmup'], dict(start='2000-01-01', end='2000-12-31'))
        self.assertEqual(policy['evaluation'], dict(start='2001-01-01', end='2001-01-04'))
        with self.assertRaisesRegex(ValueError, 'calendar year'):
            normalize_evaluation(self.value, dict(start='2000-01-02', end='2002-12-31'), 17048521)
        for value in ({'config': 'relative.json'}, {'config': str(self.path), 'metrics': ['nse']}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalize_evaluation(value, self.period, 17048521)

    def test_wrong_outlet_or_bound_grdc_station_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'exactly match'):
            normalize_evaluation(self.value, self.period, 999)
        self.config['station'].update(source='grdc', id='12345', outlet='point-a_OUTLET')
        write_private(self.path, self.config)
        station = dict(id='point-a', grdc_station_id='12345')
        normalize_evaluation(self.value, self.period, 17048521, station)
        with self.assertRaisesRegex(ValueError, 'GRDC'):
            normalize_evaluation(self.value, self.period, 17048521, dict(station, grdc_station_id='999'))
        with self.assertRaisesRegex(ValueError, 'independent station'):
            normalize_evaluation(self.value, self.period, 17048521, {'id': 'point-a'})
        self.config['station'].update(source='custom', id='point-a')
        write_private(self.path, self.config)
        normalize_evaluation(self.value, self.period, 17048521, {'id': 'point-a'})
        self.config['station']['outlet'] = 'CUSTOM_point-a_OUTLET'
        write_private(self.path, self.config)
        with self.assertRaisesRegex(ValueError, 'exactly match'):
            normalize_evaluation(self.value, self.period, 17048521, {'id': 'point-a'})

    def test_low_coverage_is_reported_and_invalid_source_format_blocks(self):
        result = check_evaluation(self.value, self.period, 17048521)
        self.assertEqual(result['status'], 'ready')
        self.assertEqual(result['coverage']['evaluation'], dict(valid=2, total=4, fraction=.5))
        self.assertIn('has not been separately verified', result['items'][-1]['detail'])
        self.csv.write_text('date,discharge_m3_s\n2001-01-01,-1\n')
        self.assertEqual(check_evaluation(self.value, self.period, 17048521)['status'], 'blocked')

    def test_new_workbench_plan_rejects_evaluation_before_reading_sources(self):
        with patch.object(self.workflow.store, 'upstream') as upstream:
            with self.assertRaisesRegex(ValueError, 'separate simulation and observation evaluation option has been removed'):
                self.workflow.plan(self.context)
            upstream.assert_not_called()
        self.assertEqual(list(self.workflow.root.glob('*/record.json')), [])

    def test_historical_plan_is_readable_but_cannot_be_started_or_retried(self):
        path = self.historical_record()
        run_id = path.parent.name
        with patch.object(self.workflow, '_launch') as launch:
            with self.assertRaisesRegex(ValueError, 'separate simulation and observation evaluation option has been removed'):
                self.workflow.start(run_id)
            launch.assert_not_called()
        self.assertEqual(self.workflow.status(run_id)['contract']['purpose'], 'evaluation')
        record = dict(read(path), status='failed')
        write_private(path, record)
        self.assertFalse(self.workflow.status(run_id)['can_retry'])
        with self.assertRaisesRegex(ValueError, 'separate simulation and observation evaluation option has been removed'):
            self.workflow.retry(run_id)
        self.assertEqual(read(path), record)

    def test_historical_run_can_resume_with_unchanged_inputs(self):
        path = self.historical_record('failed')
        run_id = path.parent.name
        record = read(path)
        task_dir = Path(record['task_dir'])
        task_dir.mkdir()
        request = task_dir/'request.json'
        request.touch()
        write_private(task_dir/'state.json', {'request': str(request), 'status': 'failed'})
        self.assertTrue(self.workflow.status(run_id)['can_resume'])
        with patch.object(self.workflow, '_launch') as launch:
            self.workflow.resume(run_id)
            launch.assert_called_once_with(path, record, resume=True, via_host=False)
            self.csv.write_text(self.csv.read_text()+'2001-01-03,3\n')
            with self.assertRaisesRegex(ValueError, 'changed'):
                self.workflow.resume(run_id)

    def test_worker_checks_sources_before_and_after_commands(self):
        path = self.historical_record()
        original = read(path)
        self.csv.write_text(self.csv.read_text()+'\n')
        with patch('backend.workflow.subprocess.Popen') as launch:
            run_worker(path)
            launch.assert_not_called()
        self.assertIn('changed', read(path)['error'])
        self.csv.write_text(self.csv.read_text().rstrip()+'\n')
        write_private(path, original)
        def launch(command, *, stdout, **kwargs):
            self.csv.write_text(self.csv.read_text()+'2001-01-03,3\n')
            stdout.write(json.dumps({'status': 'complete'})); stdout.flush()
            return SimpleNamespace(wait=lambda **kw: 0)
        with patch('backend.workflow.subprocess.Popen', side_effect=launch):
            run_worker(path)
        self.assertIn('changed', read(path)['error'])

    def test_point_config_uses_its_own_station_contract_and_recovery_sources(self):
        from backend.point_workflow import read_point_config, recovery_files
        self.config['station'].update(id='point-a', outlet='point-a_OUTLET')
        write_private(self.path, self.config)
        target = dict(comid=17048521, period=self.period, purpose='evaluation',
                      evaluation=self.value, station={'id': 'point-a'})
        info = require_evaluation(target)
        prep = dict(request=dict(time_policy=info['time_policy'], analysis={'evaluation_config': str(self.path)}))
        prep_path = self.root/'preparation.json'
        write_private(prep_path, prep)
        manifest = self.root/'delineation.json'
        write_private(manifest, {'artifacts': {}})
        record = dict(config=str(prep_path), contract=target, evaluation=info,
                      station=dict(id='point-a', manifest=str(manifest)), task_dir=str(self.root/'task'))
        with patch('backend.point_workflow.read_config', side_effect=lambda path, content: deepcopy(content)) as reader:
            resolved = read_point_config(record)
        self.assertNotIn('analysis', reader.call_args.kwargs['content']['request'])
        self.assertEqual(resolved['request']['analysis'], prep['request']['analysis'])
        state = dict(stages={name: {'artifacts': []} for name in ('routing', 'parameters', 'meteorology', 'forcing')})
        with patch('backend.point_workflow.source_files', return_value=[]):
            paths = set(map(str, recovery_files(record, state, {'runtime': {}})))
        self.assertTrue({str(self.path), str(self.csv)} <= paths)

    def test_web_rejects_new_evaluation_but_reads_historical_run(self):
        app = App.__new__(App)
        key = 'a'*32
        app.jobs = {key: dict(id=key, comid=17048521, status='completed', result={'report': dict(
            comid=17048521, polygon_area_km2=1, merged_unit_catchments=1,
            scope='upstream', **MODEL_DOMAIN)})}
        app.job_root = self.root/'jobs'; app.job_root.mkdir()
        app.workflow = self.workflow
        sessions = Conversations(app, self.root, self.root/'absent.toml', self.root/'chat')
        self.addCleanup(sessions.close)
        app.chat = sessions
        value = deepcopy(self.context['draft'])
        value.update(task_name='评价', basin=dict(comid=17048521, selection_job_id=key))
        with self.assertRaisesRegex(ValueError, 'separate simulation and observation evaluation option has been removed'):
            sessions.save_configuration(key, value, 0)
        historical = self.historical_record('completed')
        run_id = historical.parent.name
        sessions.attach_run(key, run_id)
        saved = dict(revision=1, configuration=value)
        write_private(sessions.directory(key)/'configuration.json', saved)
        self.assertEqual(sessions.configuration(key), saved)
        context = sessions.context(key, 1)
        self.assertEqual(context['run_context']['runs'][0]['purpose'], 'evaluation')
        self.assertNotIn('evaluation', context['draft'])
        calls = RecordWorkflow(sessions, key)
        self.assertEqual(calls.call('basin_simulation_status', {'run_id': run_id}, context)['status'], 'completed')
        with self.assertRaisesRegex(ValueError, 'separate simulation and observation evaluation option has been removed'):
            calls.call('basin_simulation_plan', {}, context)


if __name__ == '__main__':
    unittest.main()
