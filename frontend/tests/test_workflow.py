"""Fixed workflow contracts, duplicate protection and process recovery."""
from copy import deepcopy
import json
import os
from pathlib import Path
from types import SimpleNamespace
import tempfile
import threading
import time
import unittest

from backend.tests.vicglobal_fixture import MODEL_DOMAIN, write_region
from unittest.mock import patch

from backend.codex_bridge import write_private
from backend.merit import signature
from backend.spatial import report_proof
from backend.workflow import BasinWorkflow, command_result, contract, read, run_worker, worker_environment


class Store:
    config = {'crs_if_missing': 'EPSG:4326', 'missing_crs_reason': 'Fixture CRS'}
    def upstream(self, comid):
        return {'report': {'upstream_comids': [comid]}}
    def exact_partition(self, code, notify):
        return dict(rivers='/fixture/rivers.shp', catchments='/fixture/catchments.shp')


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.config = self.root/'workflow.local.json'
        write_private(self.config, dict(enabled=True, output_root=str(self.root/'outputs'),
            vicglobal_sources=write_region(self.root), input_preparation=dict(request={},
            sources={'hydro': {'area_provenance': 'official', 'upstream_area': '/fixture/upa.tif'}, 'vicglobal': {}})))
        self.workflow = BasinWorkflow(Store(), self.root/'cache', self.config)
        self.context = {'basin': {'comid': 17048521, **MODEL_DOMAIN}, 'draft': {'basin': {'comid': 17048521},
                        'period': {'start': '2000-01-01', 'end': '2001-12-31'}, 'purpose': 'engineering'}}

    def tearDown(self):
        self.tmp.cleanup()

    def test_regional_readiness_and_plan_share_the_verified_source(self):
        from run_details import readiness
        self.context['basin']['comid'] = self.context['draft']['basin']['comid'] = 65025569
        settings = read(self.config)
        settings['vicglobal_regions'] = {'65': 'africa'}
        settings['vicglobal_sources'] = write_region(self.root, 'samerica')
        write_private(self.config, settings)
        directory = self.root/'samerica'
        domain = directory/'samerica_domain.nc'
        domain.rename(directory/'saved.nc')
        app = SimpleNamespace(workflow=self.workflow, chat=SimpleNamespace(
            job=lambda _: {'comid': 65025569, 'result': {'report': self.context['basin']}}, configuration=lambda _: {}, runs=lambda _: []))
        regional = next(item for item in readiness(app, 'job')['items'] if item['label'] == 'Regional parameters')
        self.assertIn('samerica_domain.nc', regional['detail'])
        (directory/'saved.nc').rename(domain)
        preview = readiness(app, 'job')['vicglobal_selection']
        plan = self.workflow.plan(self.context)
        record = read(self.workflow.record_path(plan['id']))
        self.assertEqual(preview, plan['readiness']['vicglobal_selection'])
        self.assertEqual(preview, record['vicglobal_selection'])
        self.assertEqual(read(record['config'])['sources']['vicglobal'], {'root': str(directory), 'region': 'samerica'})
        previous = domain.stat()
        os.utime(domain, ns=(previous.st_atime_ns, previous.st_mtime_ns + 1_000_000_000))
        with self.assertRaisesRegex(ValueError, 'VICGlobal'):
            self.workflow._check_new_attempt_inputs(record)

    def test_calibration_plan_uses_resolved_checkout_environments(self):
        envs = self.root/'registered'
        project = self.root/'worktree'
        project.mkdir()
        (project/'.venv').symlink_to(envs)
        def interpreter(prefix):
            (prefix/'conda-meta').mkdir(parents=True)
            (prefix/'bin').mkdir()
            path = prefix/'bin/python'
            path.touch(mode=0o700)
            return path
        registered = interpreter(envs/'calibration')
        outside = interpreter(self.root/'external')
        (envs/'external-link').symlink_to(outside.parent.parent)
        settings = read(self.config)
        self.context['draft'].update(purpose='calibration', calibration=dict(
            observation_source='grdc', grdc_station_id='123',
            calibration_start='2001-01-01', calibration_end='2001-12-31'))
        with patch('backend.workflow.PROJECT', project), \
                patch('backend.calibration_support.require_observations', return_value={}), \
                patch.object(self.workflow.store, 'upstream', side_effect=RuntimeError('reached preparation')):
            write_private(self.config, dict(settings, calibration_python=str(registered)))
            with self.assertRaisesRegex(RuntimeError, 'reached preparation'):
                self.workflow.plan(self.context)
            write_private(self.config, dict(settings, calibration_python=str(project/'.venv/external-link/bin/python')))
            with self.assertRaisesRegex(ValueError, 'Conda'):
                self.workflow.plan(self.context)

    def test_plan_is_idempotent_and_seals_existing_entrypoint_contract(self):
        plan = self.workflow.call('basin_simulation_plan', {}, self.context)
        self.assertEqual(plan['id'], self.workflow.plan(self.context)['id'])
        saved = read(self.workflow.record_path(plan['id']))
        config = read(saved['config'])
        self.assertEqual(config['request']['basin'], {'comid': 17048521})
        self.assertEqual(config['request']['forcing'], {'mode': 'run'})
        self.assertEqual(config['request']['time_policy'], {'purpose': 'engineering', 'warmup': None, 'evaluation': None})
        self.assertEqual(config['sources']['vicglobal']['region'], 'africa')
        self.assertFalse(Path(plan['output_dir']).exists())

    def test_saved_spatial_source_drift_blocks_web_and_native_plans_and_submissions(self):
        partition = self.root/'merit.shp'
        partition.write_bytes(b'local source snapshot')
        report = dict(self.context['basin'], upstream_comids=[17048521], source_fingerprint=signature([partition]))
        web = dict(self.context, _spatial_proof=report_proof(report))
        native = dict(self.context, basin=report)
        with patch.object(self.workflow.store, 'source_files', return_value=[partition], create=True), \
             patch.object(self.workflow.store, 'upstream', return_value={'report': report}), \
             patch.object(self.workflow, '_launch') as launch:
            web_plan = self.workflow.plan(web)
            native_plan = self.workflow.plan(native)
            self.assertEqual(web_plan['id'], native_plan['id'])
            saved = read(self.workflow.record_path(web_plan['id']))
            self.assertEqual(saved['spatial_proof'], report_proof(report))

            partition.write_bytes(b'changed source length outside the accepted snapshot')
            for context in (web, native):
                with self.assertRaisesRegex(ValueError, 'source partition changed'):
                    self.workflow.plan(context)
            for via_host in (True, False):
                with self.assertRaisesRegex(ValueError, 'source partition changed'):
                    self.workflow.start(web_plan['id'], via_host=via_host)
            launch.assert_not_called()

    def test_concurrent_plans_publish_one_record_after_parallel_preparation(self):
        barrier = threading.Barrier(2)
        planned, errors = [], []
        upstream = self.workflow.store.upstream
        def concurrent_upstream(comid):
            barrier.wait(timeout=3)
            return upstream(comid)
        def plan():
            try:
                planned.append(self.workflow.plan(self.context))
            except Exception as error:
                errors.append(error)
        with patch.object(self.workflow.store, 'upstream', side_effect=concurrent_upstream):
            threads = [threading.Thread(target=plan) for _ in range(2)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(5)
        self.assertFalse(errors)
        self.assertEqual(len(planned), 2)
        self.assertEqual(planned[0]['id'], planned[1]['id'])
        self.assertEqual(len(list(self.workflow.root.glob('*/record.json'))), 1)

    def test_registration_change_during_preparation_cannot_publish_stale_plan(self):
        upstream = self.workflow.store.upstream
        def changed_registration(comid):
            settings = read(self.config)
            settings['output_root'] = str(self.root/'changed-output')
            write_private(self.config, settings)
            return upstream(comid)
        with patch.object(self.workflow.store, 'upstream', side_effect=changed_registration):
            with self.assertRaisesRegex(ValueError, 'local data registration changed during planning'):
                self.workflow.plan(self.context)
        self.assertEqual(list(self.workflow.root.glob('*/record.json')), [])

    def test_rejects_paths_commands_context_switch_and_wrong_dates(self):
        plan = self.workflow.plan(self.context)
        for args in ({'command': 'touch anything'}, {'run_id': plan['id'], 'path': '/tmp'}, {'run_id': '../../etc/passwd'}):
            with self.assertRaises(ValueError):
                self.workflow.call('basin_simulation_start', args, self.context)
        changed = deepcopy(self.context)
        changed['basin']['comid'] = 17039807
        with self.assertRaises(ValueError):
            self.workflow.call('basin_simulation_start', {'run_id': plan['id']}, changed)
        for period in ({'start': '2000-01-01', 'end': '1999-01-01'},
                       {'start': '2000-01-01', 'end': '2000-01-01'},
                       {'start': '2000-01-01', 'end': '2010-01-01'}):
            changed = deepcopy(self.context)
            changed['draft']['period'] = period
            with self.assertRaises(ValueError):
                contract(changed)

    def test_changed_settings_or_generated_configuration_cannot_start(self):
        plan = self.workflow.plan(self.context)
        record = read(self.workflow.record_path(plan['id']))
        config = read(record['config'])
        config['request']['period']['start'] = '2001-01-01'
        write_private(Path(record['config']), config)
        with self.assertRaisesRegex(ValueError, 'preparation settings have changed'):
            self.workflow.start(plan['id'])
        settings = read(self.config)
        settings['enabled'] = False
        write_private(self.config, settings)
        with self.assertRaisesRegex(ValueError, 'local data registration has changed'):
            self.workflow.start(plan['id'])

    def test_case_grid_limit_blocks_plan_and_submit_but_keeps_extraction(self):
        from run_details import readiness
        grids = {}
        self.workflow.store.config = dict(self.workflow.store.config, example_single_axis_grids=grids)
        app = SimpleNamespace(workflow=self.workflow, config=self.workflow.store.config, chat=SimpleNamespace(
            job=lambda _: {'comid': 17048521, 'result': {'report': self.context['basin']}},
            configuration=lambda _: {}, runs=lambda _: []))
        plan = self.workflow.plan(self.context)
        for shape in ([1, 2], [2, 1], [1, 1]):
            grids['17048521'] = shape
            self.assertEqual(readiness(app, 'job')['status'], 'blocked')
            with self.assertRaisesRegex(ValueError, 'two rows and two columns'):
                self.workflow.plan(self.context)
            with self.assertRaisesRegex(ValueError, 'two rows and two columns'):
                self.workflow.start(plan['id'])
        self.assertEqual(self.workflow.status(plan['id'])['status'], 'planned')
        grids.clear()
        self.assertNotEqual(readiness(app, 'job')['status'], 'blocked')

    def test_readiness_blocks_plan_and_first_submit(self):
        settings = read(self.config)
        settings['input_preparation']['sources']['era5land'] = {'root': str(self.root/'met')}
        write_private(self.config, settings)
        blocked = ('blocked', '缺少所需气象时段', {})
        with patch('backend.workbench_readiness._weather', return_value=blocked):
            with self.assertRaisesRegex(ValueError, '缺少所需气象时段'):
                self.workflow.call('basin_simulation_plan', {}, self.context)
        self.assertEqual(list(self.workflow.root.glob('*/record.json')), [])
        with patch('backend.workbench_readiness._weather', return_value=('ready', '时段齐备', {})):
            plan = self.workflow.call('basin_simulation_plan', {}, self.context)
        with patch('backend.workbench_readiness._weather', return_value=blocked), \
                patch('backend.workflow.subprocess.Popen') as spawn:
            with self.assertRaisesRegex(ValueError, '缺少所需气象时段'):
                self.workflow.start(plan['id'])
        spawn.assert_not_called()
        self.assertEqual(self.workflow.status(plan['id'])['status'], 'planned')

    def test_start_twice_and_restart_reuses_exact_job(self):
        plan = self.workflow.plan(self.context)
        with patch('backend.workflow.subprocess.Popen') as launch:
            launch.return_value.pid = 123
            self.workflow.start(plan['id'])
            self.workflow.start(plan['id'])
            self.assertEqual(launch.call_count, 1)
            command = launch.call_args.args[0]
            self.assertEqual(command[-2], '--worker')
            self.assertNotIn('shell', launch.call_args.kwargs)
            self.assertNotIn('VIC_CODEX_API_KEY', launch.call_args.kwargs['env'])
        restored = BasinWorkflow(Store(), self.root/'cache', self.config)
        self.assertEqual(restored.plan(self.context)['id'], plan['id'])

    def test_dead_worker_is_interrupted_without_retry(self):
        plan = self.workflow.plan(self.context)
        path = self.workflow.record_path(plan['id'])
        record = read(path)
        record.update(status='preparing', started=time.time()-100, pid=99999999)
        write_private(path, record)
        with patch('backend.workflow.subprocess.Popen') as launch:
            self.assertEqual(self.workflow.start(plan['id'])['status'], 'interrupted')
            launch.assert_not_called()

    def test_worker_environment_does_not_inherit_provider_key(self):
        with patch.dict('os.environ', {'VIC_CODEX_API_KEY':'private', 'HTTP_PROXY':'private'}):
            env = worker_environment(self.root)
        self.assertNotIn('VIC_CODEX_API_KEY', env)
        self.assertNotIn('HTTP_PROXY', env)

    def test_calibration_status_requires_the_saved_grdc_station(self):
        plan = self.workflow.plan(self.context)
        path = self.workflow.record_path(plan['id'])
        record = read(path)
        calibration = dict(observation_source='grdc', observation_path='', grdc_station_id='123',
            calibration_start='2001-01-01', calibration_end='2001-12-31', validation_start='',
            validation_end='', minimum_valid_fraction=.6, max_evaluations=50)
        context = deepcopy(self.context)
        context['draft'].update(purpose='calibration', calibration=calibration)
        record['contract'] = contract(context)
        write_private(path, record)
        status = self.workflow.call('basin_simulation_status', {'run_id':plan['id']}, context)
        self.assertEqual(status['id'], plan['id'])
        context['draft']['calibration']['grdc_station_id'] = '456'
        with self.assertRaisesRegex(ValueError, 'does not match'):
            self.workflow.call('basin_simulation_status', {'run_id':plan['id']}, context)

    def test_worker_accepts_cli_progress_before_final_json(self):
        settings = read(self.config)
        settings['input_preparation']['runtime'] = {'routing_python': '/fixture/python', 'python': '/fixture/python'}
        settings['input_preparation']['request']['resources'] = {'command_timeout_seconds': 1, 'max_task_seconds': 1}
        write_private(self.config, settings)
        plan = self.workflow.plan(self.context)
        manifest = self.root/'prepared.json'
        write_private(manifest, {'status': 'prepared', 'handoff': {'request': '/fixture/request.json'}})
        task = Path(plan['task_dir'])
        task.mkdir(parents=True)
        write_private(task/'state.json', {'status': 'complete'})
        replies = iter([
            json.dumps({'manifest': str(manifest)}),
            json.dumps({'status': 'valid', 'request_digest': 'fixture-digest'}),
            '[run] routing: /fixture\n[run] simulation: /fixture\n' + json.dumps({'status': 'complete', 'task_dir': str(task)}, indent=2),
        ])
        def launch(command, *, stdout, **kwargs):
            stdout.write(next(replies))
            stdout.flush()
            return SimpleNamespace(wait=lambda **kw: 0)
        with patch('backend.workflow.subprocess.Popen', side_effect=launch):
            run_worker(self.workflow.record_path(plan['id']))
        result = self.workflow.status(plan['id'])
        self.assertEqual(result['status'], 'completed', result.get('error'))
        self.assertEqual(result['results']['status'], 'complete')

    def test_cli_without_a_complete_terminal_result_is_rejected(self):
        output = self.root/'command.txt'
        for text in ('[run] simulation: /fixture\n', '[run] simulation\n{"status":',
                     '{"status":"complete"}\ntrailing output', '[]'):
            output.write_text(text)
            with self.assertRaises(ValueError):
                command_result(output)

    def test_point_and_resume_completion_recheck_observations(self):
        from backend.calibration_support import _sha
        settings = read(self.config)
        settings['input_preparation']['runtime'] = {'routing_python': '/fixture/python', 'python': '/fixture/python'}
        settings['input_preparation']['request']['resources'] = {'command_timeout_seconds': 1, 'max_task_seconds': 1}
        write_private(self.config, settings)
        plan = self.workflow.plan(self.context)
        path = self.workflow.record_path(plan['id'])
        original = read(path)
        task = Path(plan['task_dir']); task.mkdir(parents=True)
        write_private(task/'state.json', {'status': 'complete'})
        source = self.root/'observations.csv'
        for mode in ('point', 'resume'):
            with self.subTest(mode=mode):
                source.write_text('original observations')
                record = deepcopy(original)
                record['observation'] = dict(path=str(source), sha256=_sha(source))
                if mode == 'point':
                    record['station'] = {'id': 'point_fixture'}
                else:
                    record['resume_requested'] = True
                write_private(path, record)
                def launch(command, *, stdout, **kwargs):
                    source.write_text('changed during execution')
                    stdout.write(json.dumps({'status':'complete'})); stdout.flush()
                    return SimpleNamespace(wait=lambda **kw: 0)
                with patch('backend.workflow.subprocess.Popen', side_effect=launch):
                    run_worker(path)
                final = read(path)
                self.assertEqual(final['status'], 'failed')
                self.assertIn('discharge file changed', final['error'])

    def test_cleanup_rejects_external_directory_and_symlink(self):
        plan = self.workflow.plan(self.context)
        record_path = self.workflow.record_path(plan['id'])
        record = read(record_path)
        source = self.root/'source'; source.mkdir(); (source/'raw.txt').write_text('keep')
        record['output_dir'] = str(source)
        write_private(record_path, record)
        with self.assertRaisesRegex(ValueError, 'Results cannot be accessed or cleared'):
            self.workflow.clear_results([plan['id']])
        record['output_dir'] = plan['output_dir']; write_private(record_path, record)
        output = Path(plan['output_dir']); output.parent.mkdir()
        output.symlink_to(source, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'Results cannot be accessed or cleared'):
            self.workflow.clear_results([plan['id']])
        self.assertEqual((source/'raw.txt').read_text(), 'keep')

    def test_cleanup_refuses_running_worker(self):
        plan = self.workflow.plan(self.context)
        path = self.workflow.record_path(plan['id'])
        record = read(path); record.update(status='queued', started=time.time())
        write_private(path, record)
        with self.assertRaisesRegex(ValueError, 'model run'):
            self.workflow.clear_results([plan['id']])

    def test_output_root_change_allows_cleanup_of_original_bound_directory(self):
        plan = self.workflow.plan(self.context)
        output = Path(plan['output_dir'])
        output.mkdir(parents=True)
        (output/'original.txt').write_text('old result')
        settings = read(self.config)
        settings['output_root'] = str(self.root/'new-outputs')
        write_private(self.config, settings)
        unrelated = Path(settings['output_root'])/output.name
        unrelated.mkdir(parents=True)
        (unrelated/'keep.txt').write_text('different result')
        self.workflow.clear_results([plan['id']])
        self.assertFalse(output.exists())
        self.assertEqual((unrelated/'keep.txt').read_text(), 'different result')

    def test_changed_preparation_cannot_redirect_historic_cleanup(self):
        plan = self.workflow.plan(self.context)
        record = read(self.workflow.record_path(plan['id']))
        output = Path(plan['output_dir'])
        output.mkdir(parents=True)
        (output/'keep.txt').write_text('original')
        config = read(record['config'])
        config['output_dir'] = str(self.root/'elsewhere'/output.name/'inputs')
        write_private(Path(record['config']), config)
        settings = read(self.config)
        settings['output_root'] = str(self.root/'new-output')
        write_private(self.config, settings)
        with self.assertRaisesRegex(ValueError, 'preparation settings have changed'):
            self.workflow.clear_results([plan['id']])
        self.assertEqual((output/'keep.txt').read_text(), 'original')

    def test_failed_cleanup_is_recorded_and_can_be_retried(self):
        plan = self.workflow.plan(self.context)
        target = Path(plan['output_dir']); target.mkdir(parents=True)
        (target/'result.txt').write_text('result')
        with patch('backend.workflow.shutil.rmtree', side_effect=PermissionError('fixture locked')):
            with self.assertRaisesRegex(ValueError, 'Some results could not be cleared'):
                self.workflow.clear_results([plan['id']])
        self.assertEqual(self.workflow.status(plan['id'])['status'], 'cleanup_failed')
        self.workflow.clear_results([plan['id']])
        self.assertEqual(self.workflow.status(plan['id'])['status'], 'cleared')
        self.assertFalse(target.exists())


if __name__ == '__main__':
    unittest.main()
