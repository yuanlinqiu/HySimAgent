"""Linux process and timing regressions for the shared workflow lifecycle."""

from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from backend.codex_bridge import write_private
from backend.tests.vicglobal_fixture import MODEL_DOMAIN, write_region
from backend.workflow import BasinWorkflow, PROJECT, fingerprint, read, run_worker, submission_budget


class ManagedWorkflowTests(unittest.TestCase):
    def configured_workflow(self, root):
        comid = 17048521
        store = SimpleNamespace(config={}, upstream=Mock(return_value={'report': {'upstream_comids': [comid]}}),
                                exact_partition=Mock(return_value={'rivers': '/fixture/rivers.shp',
                                                                   'catchments': '/fixture/catchments.shp'}))
        template = root/'global_param.txt'
        template.write_bytes((PROJECT/'config/vic/global_param.txt').read_bytes())
        config = root/'settings.json'
        write_private(config, dict(enabled=True, output_root=str(root/'outputs'), vicglobal_sources=write_region(root),
            input_preparation=dict(request={}, sources={'hydro': {'area_provenance': 'official', 'upstream_area': '/fixture/upa.tif'}},
                                   model_templates={'vic_global': str(template)})))
        workflow = BasinWorkflow(store, root/'control', config)
        context = dict(basin={'comid': comid, **MODEL_DOMAIN}, draft=dict(basin={'comid': comid}, purpose='engineering',
                      period=dict(start='2000-01-01', end='2000-01-02')))
        return workflow, context, template

    def test_inline_settings_keep_historical_hash_and_catalog_change_blocks_start(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            workflow, context, _ = self.configured_workflow(root)
            inline = read(workflow.config_path)
            initial = workflow.plan(context)
            historical = read(workflow.record_path(initial['id']))
            self.assertEqual(historical['settings_hash'], fingerprint(inline))
            self.assertNotIn('source_registrations', historical)

            catalog = root/'inputs.json'
            catalog.write_text(json.dumps(dict(data_versions={'routing': 'first'})))
            write_private(workflow.config_path, dict(inline, data_sources_profile=catalog.name))
            planned = workflow.plan(context)
            record = read(workflow.record_path(planned['id']))
            import hashlib
            self.assertEqual(record['source_registrations'],
                             {str(catalog): hashlib.sha256(catalog.read_bytes()).hexdigest()})
            catalog.write_text(json.dumps(dict(data_versions={'routing': 'second'})))
            with patch.object(workflow, '_launch') as launch, self.assertRaisesRegex(ValueError, 'local data registration has changed'):
                workflow.start(planned['id'])
            launch.assert_not_called()

    def test_model_templates_bind_direct_and_host_start_and_worker_pickup(self):
        with tempfile.TemporaryDirectory() as temporary:
            workflow, context, template = self.configured_workflow(Path(temporary))
            planned = workflow.plan(context)
            run_id = planned['id']
            path = workflow.record_path(run_id)
            original = read(path)
            self.assertIn(str(template), original['model_fingerprints'])
            self.assertEqual(read(original['config'])['model_templates']['vic_global'], str(template))
            self.assertEqual(planned['plan_digest'], workflow.plan(context)['plan_digest'])

            with template.open('a') as stream:
                stream.write('\n# Changed after the plan\n')
            with patch.object(workflow, '_launch') as launch:
                for via_host in (False, True):
                    with self.subTest(via_host=via_host), self.assertRaisesRegex(ValueError, 'model template.*changed'):
                        workflow.start(run_id, via_host=via_host)
                launch.assert_not_called()

            # A host can pick up an already queued record after a template is changed.
            write_private(path, dict(original, status='queued', attempt='queued-fixture', started=time.time()))
            with patch('backend.workflow.subprocess.Popen') as worker, \
                 patch('backend.diagnostic_tools.publish_saved', return_value={}), \
                 patch('backend.expert_diagnostics.safe_auto', return_value={}):
                run_worker(path, expected_attempt='queued-fixture')
            worker.assert_not_called()
            self.assertEqual(workflow.status(run_id)['status'], 'failed')
            self.assertIn('model template', workflow.status(run_id)['error'])
            replacement = workflow.plan(context)
            self.assertNotEqual(replacement['id'], run_id)
            self.assertNotEqual(replacement['plan_digest'], planned['plan_digest'])

    def test_historical_d8_record_allows_resume_without_new_execution(self):
        with tempfile.TemporaryDirectory() as temporary:
            workflow, context, _ = self.configured_workflow(Path(temporary))
            planned = workflow.plan(context)
            path = workflow.record_path(planned['id'])
            record = read(path)
            record['station'] = {'extraction_mode': 'd8'}
            record['contract']['station'] = record['station']
            write_private(path, record)
            with patch.object(workflow, '_launch') as launch, \
                    patch.object(workflow, '_unchanged'), \
                    patch('backend.point_workflow.resumable', return_value=(True, 'resume saved attempt')):
                with self.assertRaisesRegex(ValueError, 'MERIT'):
                    workflow.start(planned['id'])
                self.assertEqual(workflow.status(planned['id'])['status'], 'planned')
                write_private(path, dict(record, status='failed', attempt='012345abcdef'))
                self.assertFalse(workflow.status(planned['id'])['can_retry'])
                with self.assertRaisesRegex(ValueError, 'MERIT'):
                    workflow.retry(planned['id'])
                launch.assert_not_called()
                self.assertTrue(workflow.status(planned['id'])['can_resume'])
                workflow.resume(planned['id'])
                self.assertEqual(launch.call_args.args[0], path)
                self.assertTrue(launch.call_args.kwargs['resume'])

    def test_new_attempt_requires_recorded_vicglobal_selection(self):
        with tempfile.TemporaryDirectory() as temporary:
            workflow, context, _ = self.configured_workflow(Path(temporary))
            run_id = workflow.plan(context)['id']
            path = workflow.record_path(run_id)
            saved = read(path)
            with patch.object(workflow, '_launch') as launch:
                for missing in ('readiness_report', 'vicglobal_selection'):
                    with self.subTest(missing=missing):
                        write_private(path, {key: value for key, value in saved.items() if key != missing})
                        with self.assertRaisesRegex(ValueError, 'VICGlobal source-selection evidence is missing.*Generate a new plan'):
                            workflow.start(run_id)
                launch.assert_not_called()

    def test_default_storage_change_applies_to_new_plans_and_keeps_original_retry_path(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            workflow, context, _ = self.configured_workflow(root)
            settings = read(workflow.config_path)
            del settings['output_root']
            write_private(workflow.config_path, settings)

            with patch('backend.workbench_registration.load_storage', return_value={'results_dir': root/'initial'}) as storage:
                initial = workflow.plan(context)
                self.assertEqual(Path(initial['output_dir']).parent, root/'initial/workbench')
                self.assertEqual(workflow.plan(context)['id'], initial['id'])
                storage.return_value = {'results_dir': root/'replacement'}
                changed = workflow.plan(context)
                self.assertNotEqual(changed['id'], initial['id'])
                self.assertEqual(Path(changed['output_dir']).parent, root/'replacement/workbench')

                initial_path = workflow.record_path(initial['id'])
                initial_record = read(initial_path)
                write_private(initial_path, dict(initial_record, status='failed'))
                storage.reset_mock()
                retry = workflow.retry(initial['id'])
                self.assertEqual(Path(retry['output_dir']).parent, root/'initial/workbench')
                storage.assert_not_called()

    def test_retry_retains_original_wall_budget_for_direct_and_host_start(self):
        with tempfile.TemporaryDirectory() as temporary:
            workflow, context, _ = self.configured_workflow(Path(temporary))
            planned = workflow.plan(context)
            original_path = workflow.record_path(planned['id'])
            original = read(original_path)
            requested = dict(started_utc=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                             max_wall_seconds=120, authorization='fixture')
            budget = submission_budget(requested)
            write_private(original_path, dict(original, status='failed', submission={'budget': budget}))
            retry = workflow.retry(planned['id'])
            sealed = read(workflow.record_path(retry['id']))
            self.assertEqual(retry['wall_deadline_utc'], budget['deadline_utc'])
            self.assertEqual(sealed['model_fingerprints'], original['model_fingerprints'])
            for via_host in (False, True):
                with self.subTest(via_host=via_host), patch.object(workflow, '_launch') as launch:
                    with self.assertRaisesRegex(ValueError, 'keep the original wall-clock deadline'):
                        workflow.start(retry['id'], budget=dict(requested, max_wall_seconds=121), via_host=via_host)
                    launch.assert_not_called()
                    workflow.start(retry['id'], via_host=via_host)
                    self.assertEqual(launch.call_args.args[1]['submission']['budget'], budget)
            with patch('backend.workflow.time.time', return_value=datetime.fromisoformat(budget['deadline_utc']).timestamp()+1):
                with self.assertRaisesRegex(ValueError, 'has reached its wall-clock time limit'):
                    workflow.start(retry['id'])

    def test_managed_resume_rejects_changed_accepted_product(self):
        from engine import fingerprints, guard_unchanged_resume

        with tempfile.TemporaryDirectory() as temporary:
            task = Path(temporary)
            config, product = task/'config.ini', task/'forcing.nc'
            config.write_text('frozen configuration')
            product.write_text('accepted data')
            signature = {'artifact_verification': 'sha256'}
            request_path = task/'request.json'
            request = {'task': 'simulate'}
            write_private(request_path, request)
            stage = dict(signature=signature, status='complete',
                         config_fingerprint=fingerprints([config], full=True),
                         artifacts=fingerprints([product], full=True))
            state = dict(request=str(request_path), stages={'forcing': stage})
            with patch('engine.stage_graph', return_value={'forcing': []}), \
                    patch('engine.signature', return_value=signature):
                guard_unchanged_resume(request, task, state)
                product.write_text('edited accepted data')
                with self.assertRaisesRegex(ValueError, 'accepted products changed'):
                    guard_unchanged_resume(request, task, state)

    def test_host_finishes_after_two_submission_clients_exit(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            workflow, context, _ = self.configured_workflow(root)
            settings_path = workflow.config_path
            run_id = workflow.plan(context)['id']
            record_path = workflow.record_path(run_id)
            record = read(record_path)
            config_path = Path(record['config'])
            task = Path(record['task_dir'])
            manifest_path = root/'manifest.json'
            runtime = root/'fixture-python'
            runtime.write_text(f"""#!{sys.executable}
import json
from pathlib import Path
import sys
import time

if '--prepare' in sys.argv:
    time.sleep(1)
    print(json.dumps({{'manifest': {str(manifest_path)!r}}}))
elif '--validate' in sys.argv:
    print(json.dumps({{'status': 'valid', 'request_digest': 'fixture'}}))
elif '--execute' in sys.argv:
    state = Path({str(task/'state.json')!r})
    state.parent.mkdir(parents=True)
    state.write_text(json.dumps({{'status': 'complete'}}))
    print(json.dumps({{'status': 'complete'}}))
else:
    raise RuntimeError(sys.argv)
""")
            runtime.chmod(0o700)
            write_private(manifest_path, dict(status='prepared', handoff={'request': '/fixture/request.json'}))
            config = read(config_path)
            config['runtime'] = {'routing_python': str(runtime), 'python': str(runtime)}
            config['request']['resources'] = {'command_timeout_seconds': 20, 'max_task_seconds': 30}
            write_private(config_path, config)
            record['config_hash'] = fingerprint(config)
            write_private(record_path, record)
            plan_digest = workflow.status(run_id)['plan_digest']
            bootstrap = ('from backend.workflow import BasinWorkflow; '
                         f'workflow = BasinWorkflow(None, {str(workflow.root.parent)!r}, {str(settings_path)!r}); ')
            host = subprocess.Popen([sys.executable, '-c', bootstrap+'workflow.serve(.05)'], cwd=PROJECT)
            try:
                wait_for(lambda: workflow.host_owner() is not None)
                budget = dict(started_utc=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                              max_wall_seconds=30, authorization='synthetic fixture')
                submit = bootstrap + f"""
import json
print(json.dumps(workflow.start(
    {run_id!r}, idempotency_key='same-key', budget={budget!r},
    via_host=True, expected_plan_digest={plan_digest!r})))
"""
                clients = [subprocess.Popen([sys.executable, '-c', submit], cwd=PROJECT,
                                           stdout=subprocess.PIPE, text=True) for _ in range(2)]
                receipts = [json.loads(client.communicate(timeout=10)[0]) for client in clients]
                self.assertEqual([client.returncode for client in clients], [0, 0])
                self.assertEqual(sum(value.get('idempotent', False) for value in receipts), 1)
                self.assertEqual(sum(value.get('submitted', False) for value in receipts), 1)
                with self.assertRaisesRegex(ValueError, 'submission key is linked to a different plan or budget'):
                    workflow.start(run_id, idempotency_key='same-key',
                                   budget=dict(budget, max_wall_seconds=31), via_host=True)

                def finished():
                    status = workflow.summary(run_id)
                    return status['status'] == 'completed' and not status['active_executor']

                wait_for(finished)
                self.assertEqual(len(list(record_path.parent.glob('attempts/*/dispatch.json'))), 1)
                self.assertEqual(workflow.result(run_id)['agent_delivery_status'], 'pending')
                delivered = workflow.mark_delivered(run_id, 'Fixture completed with its recorded state')
                self.assertEqual(delivered['agent_delivery_status'], 'delivered')
            finally:
                host.terminate()
                host.wait(timeout=5)

    def test_host_runs_ten_basins_and_cancels_only_the_selected_run(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            workflow, context, _ = self.configured_workflow(root)
            runtime = root/'fixture-python'
            runtime.write_text(f'''#!{sys.executable}
import json
import sys
import time
from pathlib import Path

if '--prepare' in sys.argv:
    config = Path(sys.argv[sys.argv.index('--config') + 1])
    request = json.loads(config.read_text())['request']
    request_path = config.with_name('fixture-request.json')
    request_path.write_text(json.dumps(request))
    manifest = config.with_name('fixture-manifest.json')
    manifest.write_text(json.dumps({{'status': 'prepared', 'handoff': {{'request': str(request_path)}}}}))
    print(json.dumps({{'manifest': str(manifest)}}))
elif '--validate' in sys.argv:
    print(json.dumps({{'status': 'valid', 'request_digest': 'fixture'}}))
elif '--execute' in sys.argv:
    request = json.loads(Path(sys.argv[sys.argv.index('--request') + 1]).read_text())
    task = Path(request['output_root']) / request['task_id']
    task.mkdir(parents=True)
    (task/'ready').touch()
    while not (task/'release').exists():
        time.sleep(.03)
    state = task/'.state.tmp'
    state.write_text(json.dumps({{'status': 'complete'}}))
    state.replace(task/'state.json')
    print(json.dumps({{'status': 'complete'}}))
else:
    raise RuntimeError(sys.argv)
''')
            runtime.chmod(0o700)
            settings = read(workflow.config_path)
            settings['input_preparation']['runtime'] = {'routing_python': str(runtime), 'python': str(runtime)}
            settings['input_preparation']['request']['resources'] = {
                'command_timeout_seconds': 30, 'max_task_seconds': 30}
            write_private(workflow.config_path, settings)
            plans = []
            workflow.store.upstream.side_effect = lambda comid: {'report': {'upstream_comids': [comid]}}
            for comid in range(context['basin']['comid'], context['basin']['comid'] + 12):
                context['basin']['comid'] = context['draft']['basin']['comid'] = comid
                plans.append(workflow.plan(context))
            self.assertEqual(len({row['task_dir'] for row in plans}), 12)

            bootstrap = ('from backend.workflow import BasinWorkflow; '
                         f'workflow = BasinWorkflow(None, {str(workflow.root.parent)!r}); ')
            host = subprocess.Popen([sys.executable, '-B', '-c', bootstrap+'workflow.serve(.03)'], cwd=PROJECT)
            started = []

            def submit(plan):
                run_id = plan['id']
                receipt = workflow.start(run_id, idempotency_key=run_id, via_host=True)
                started.append(plan)
                return receipt

            def ready(plan):
                return (Path(plan['task_dir'])/'ready').exists() and workflow.status(plan['id'])['can_cancel']

            def stopped(plan, status):
                row = workflow.status(plan['id'])
                return row['status'] == status and not row['active_executor']

            try:
                wait_for(lambda: workflow.host_owner() is not None)
                for plan in plans[:10]:
                    self.assertTrue(submit(plan)['submitted'])
                wait_for(lambda: all(ready(plan) for plan in started))
                self.assertEqual([workflow.status(plan['id'])['status'] for plan in started], ['running']*10)
                first, eleventh, delayed = plans[0], plans[10], plans[11]
                first_path = workflow.record_path(first['id'])
                self.assertTrue(workflow.start(first['id'], idempotency_key=first['id'], via_host=True)['idempotent'])
                self.assertEqual(len(list(first_path.parent.glob('attempts/*/dispatch.json'))), 1)
                with self.assertRaisesRegex(ValueError, 'task has not finished yet'):
                    workflow.resume(first['id'], via_host=True)
                with self.assertRaisesRegex(ValueError, 'new attempt cannot be created'):
                    workflow.retry(first['id'])
                with self.assertRaisesRegex(ValueError, 'basin concurrency limit has been reached \\(10\\)'):
                    submit(eleventh)
                self.assertEqual(workflow.status(eleventh['id'])['status'], 'planned')

                # An old worker arriving after its reservation expires must recheck the concurrency limit.
                delayed_path = workflow.record_path(delayed['id'])
                delayed_record = read(delayed_path)
                write_private(delayed_path, dict(delayed_record, status='queued', started=time.time()-20, attempt='delayed'))
                with patch('backend.workflow.subprocess.Popen') as launch:
                    run_worker(delayed_path, expected_attempt='delayed')
                    launch.assert_not_called()
                self.assertEqual(workflow.status(delayed['id'])['status'], 'interrupted')

                self.assertTrue(workflow.cancel(first['id'])['cancel_requested'])
                wait_for(lambda: stopped(first, 'cancelled'))
                self.assertTrue(all(ready(plan) for plan in started[1:]))
                self.assertTrue(submit(eleventh)['submitted'])
                wait_for(lambda: ready(eleventh))
                for plan in started[1:]:
                    self.assertFalse(workflow.status(plan['id'])['cancel_requested'])
                    (Path(plan['task_dir'])/'release').touch()
                wait_for(lambda: all(stopped(plan, 'completed') for plan in started[1:]))
            finally:
                try:
                    for plan in started:
                        if workflow.status(plan['id'])['can_cancel']:
                            workflow.cancel(plan['id'])
                    if started:
                        wait_for(lambda: all(not workflow.status(plan['id'])['active_executor'] for plan in started))
                finally:
                    host.terminate()
                    host.wait(timeout=5)

    def test_default_submission_freezes_deadline_for_replay_and_retry(self):
        with tempfile.TemporaryDirectory() as temporary:
            workflow, context, _ = self.configured_workflow(Path(temporary))
            settings = read(workflow.config_path)
            settings['input_preparation']['request']['resources'] = {'max_task_seconds': 40}
            write_private(workflow.config_path, settings)
            run_id = workflow.plan(context)['id']
            with patch.object(workflow, '_spawn'):
                submitted = workflow.start(run_id, idempotency_key='same')
                replay = workflow.start(run_id, idempotency_key='same')
            deadline = submitted['wall_deadline_utc']
            self.assertEqual(replay['wall_deadline_utc'], deadline)
            path = workflow.record_path(run_id)
            record = read(path)
            self.assertEqual(record['default_wall_budget']['max_wall_seconds'], 40)
            write_private(path, dict(record, status='failed'))
            self.assertEqual(workflow.retry(run_id)['wall_deadline_utc'], deadline)

    def test_numerical_commands_share_one_absolute_deadline(self):
        from budgets import TaskBudget, TaskWallTimeout
        from engine import command
        from request import DEFAULTS

        with tempfile.TemporaryDirectory() as temporary:
            task = Path(temporary)
            limits = dict(DEFAULTS, min_free_gb=.001, command_timeout_seconds=.01,
                          max_task_seconds=20, check_interval_seconds=.02)
            request = {'runtime': {'python': sys.executable}, 'resources': limits}
            budget = TaskBudget(request, task)
            save_env = "import os,time,pathlib,sys;time.sleep(.03);pathlib.Path(sys.argv[1]).write_text(os.environ['VIC_RUN_DEADLINE_EPOCH'])"
            with (task/'fixture.lock').open('a') as lock:
                for label in ('optimize', 'resume', 'validate'):
                    command(request, task, label, [sys.executable, '-c', save_env, str(task/label)],
                            lock.fileno(), budget)
                    self.assertEqual(float((task/label).read_text()), budget.deadline_epoch)
            restored = TaskBudget(request, task)
            self.assertEqual(restored.deadline_epoch, budget.deadline_epoch)
            with patch('budgets.time.time', return_value=budget.deadline_epoch+1):
                with self.assertRaises(TaskWallTimeout), patch('engine.subprocess.Popen') as launch:
                    command(request, task, 'validate', [sys.executable], -1, restored)
                launch.assert_not_called()
            with self.assertRaises(TaskWallTimeout), (task/'fixture.lock').open('a') as lock:
                command(request, task, 'validate', [sys.executable, '-c', 'import time; time.sleep(10)'],
                        lock.fileno(), TaskBudget(request, task, deadline_epoch=time.time()+.2))


def wait_for(predicate):
    deadline = time.monotonic() + 12
    while not predicate():
        if time.monotonic() >= deadline:
            raise AssertionError('Managed workflow did not reach the expected state')
        time.sleep(.05)
