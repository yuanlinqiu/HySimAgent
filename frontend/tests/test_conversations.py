"""Record isolation, saved configuration, restoration and guarded result cleanup."""
from copy import deepcopy
import json
import os
import http.client
from http.server import ThreadingHTTPServer
from pathlib import Path
import tempfile
import time
import threading
import unittest

from backend.tests.vicglobal_fixture import MODEL_DOMAIN, write_region
from unittest.mock import patch

from backend.codex_bridge import BridgeError, write_private
from conversations import Conversations, RecordWorkflow
from server import App, Handler
from .test_codex_bridge import mock_provider
from .test_workflow import Store
from backend.spatial import SpatialService
from backend.workflow import BasinWorkflow, read


class ConversationTests(unittest.TestCase):
    def test_current_conversation_analysis_download_verifies_the_file(self):
        job, other = self.keys[:2]
        owner=self.app.chat
        aid='e'*32
        out=self.root/'analyses'/aid
        out.mkdir(parents=True)
        report=out/'analysis.json'
        report.write_text('{"status":"completed"}')
        file=out/'values.csv'
        file.write_text('value\\n12\\n')
        links=owner.analysis_links(job,dict(analysis_id=aid,report_path=str(report),
                                  outputs={'values.csv':{'path':str(file)}}))
        self.assertEqual(links['values.csv'],f'/api/analysis-files/{job}/{aid}/values.csv')
        self.assertEqual(owner.analysis_download(job,aid,'values.csv'),file)
        with self.assertRaises(ValueError): owner.analysis_download(other,aid,'values.csv')
        file.write_text('changed')
        with self.assertRaises(ValueError): owner.analysis_download(job,aid,'values.csv')

    def test_quoted_scientific_outputs_are_scoped_to_the_conversation_and_current_file(self):
        from scripts.diagnostics.catalog import fingerprint, sha256
        owner = self.app.chat
        key, other = self.keys
        archive = self.root/'runs'
        self.app.workflow.archive_root = archive
        rid = 'c'*32
        folder = archive/('d'*32)/'wb_1_example'/'archive'/'outputs'
        folder.mkdir(parents=True)
        figure = folder/'hydrograph.png'
        figure.write_bytes(b'test-figure')
        stat = figure.stat()
        aid = 'a123'
        catalog = dict(run_id=rid, identity={}, artifacts={aid:dict(id=aid, module='analysis', roles=['analysis.files'],
            status='archived', path=str(figure), resolved_path=str(figure), stat=dict(size=stat.st_size,mtime_ns=stat.st_mtime_ns),
            recorded_fingerprint={'sha256':sha256(figure)})})
        catalog['version'] = fingerprint(catalog)
        index = self.root/'index.json'
        meta = self.root/'runs-index'/'science.json'
        ticket_catalog = index.parent/'runs'/rid/(catalog['version']+'.json')
        for item in (meta,ticket_catalog):
            write_private(item,catalog)
        write_private(index,{'runs':{rid:{'path':str(meta)}}})
        msg = dict(role='assistant',status='completed',text=f'过程线 `{figure}`，`{archive.parent}/experiments/reference.json`')
        with patch('scripts.diagnostics.catalog.settings',return_value={'catalog':str(index)}):
            self.assertEqual(owner.display_messages(key,[msg]),[msg])
            rendered = owner.display_messages(key,[dict(role='user',text=f'请查看 Run {rid}'),msg])[-1]
            self.assertEqual(rendered['text'],msg['text'])
            self.assertIn('experiments/reference.json',rendered['display_text'])
            url = rendered['display_text'].split('`')[1]
            _,_,_,job,token,name = url.split('/')
            self.assertEqual(job,key)
            self.assertEqual(owner.analysis_download(key,token,name),figure)
            with self.assertRaises(ValueError):
                owner.analysis_download(other,token,name)
            figure.write_bytes(b'changed-figure')
            with self.assertRaises(ValueError):
                owner.analysis_download(key,token,name)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='vic-records-')
        self.root = Path(self.temp.name)
        self.provider = mock_provider()
        self.api = self.root/'codex.local.toml'
        self.api.write_text(f'base_url="http://127.0.0.1:{self.provider.server_port}/v1"\n'
                            'api_key="local-fixture-secret"\nmodel="gpt-5.3-codex"\n'
                            f'codex_executable="{os.environ.get("VIC_TEST_CODEX", "")}"\n')
        self.settings = self.root/'workflow.local.json'
        write_private(self.settings, dict(enabled=True, output_root=str(self.root/'outputs'),
            vicglobal_sources=write_region(self.root), input_preparation=dict(request={},
            sources={'hydro': {'area_provenance': 'official', 'upstream_area': '/fixture/upa.tif'}, 'vicglobal': {}})))
        self.app = App.__new__(App)
        self.app.jobs = {}
        self.app.job_root = self.root/'jobs'
        self.app.job_root.mkdir()
        store = Store()
        store.cache = self.root/'cache'
        self.app.workflow = BasinWorkflow(store, store.cache, self.settings)
        self.app.spatial = SpatialService(self.app.workflow.store, self.settings,
                                          evidence_root=self.root/'spatial')
        self.keys = ['a'*32, 'b'*32]
        for index, key in enumerate(self.keys):
            comid = 17042505 + index
            self.app.jobs[key] = dict(id=key, comid=comid, status='completed', result={'report': dict(
                comid=comid, polygon_area_km2=305.3, merged_unit_catchments=7,
                **MODEL_DOMAIN, scope='upstream', validation='not_run')})
        self.sessions = Conversations(self.app, self.root, self.api, self.root/'.codex')
        self.app.chat = self.sessions

    def tearDown(self):
        self.sessions.close()
        self.provider.shutdown()
        self.provider.server_close()
        self.temp.cleanup()

    def configure(self, key):
        value = dict(task_name='测试', basin={'comid': self.app.jobs[key]['comid'], 'selection_job_id': key},
            period={'start': '2000-01-01', 'end': '2000-12-31'}, purpose='engineering')
        return self.sessions.save_configuration(key, value, 0)

    def test_run_tools_use_only_runs_registered_to_this_extraction(self):
        key, other = self.keys
        self.app.jobs[other]['comid'] = self.app.jobs[key]['comid']
        self.configure(key)
        run_id = self.app.workflow.plan(self.sessions.context(key, 1))['id']
        self.sessions.attach_run(key, run_id)
        context = self.sessions.context(key, 1)
        self.assertEqual(context['registered_run_ids'], [run_id])
        self.assertEqual(self.sessions.context(other, 0)['registered_run_ids'], [])
        owner = RecordWorkflow(self.sessions, key)
        foreign = RecordWorkflow(self.sessions, other)
        parameter = dict(run_id=run_id, parameter='depth')
        settings = dict(run_id=run_id, component='vic', file_id='fixture')
        with patch('run_details.parameter_summary') as summary, patch('run_configuration.configuration_view') as view:
            self.assertIs(owner.call('basin_parameter_summary', parameter, context), summary.return_value)
            self.assertIs(owner.call('basin_run_configuration', settings, context), view.return_value)
            for tool, args in [('basin_parameter_summary', parameter), ('basin_run_configuration', settings),
                               ('basin_run_summary', {'run_id': run_id}), ('basin_simulation_start', {'run_id': run_id}),
                               ('basin_simulation_status', {'run_id': run_id})]:
                with self.subTest(tool=tool), self.assertRaisesRegex(BridgeError, 'belongs to a different extraction record'):
                    foreign.call(tool, args, {'job_id': other})
            summary.assert_called_once_with(self.app, run_id, 'depth')
            view.assert_called_once_with(self.app, **settings)
        self.assertEqual(self.sessions.workflow_calls, {})

    def test_web_plans_for_different_extractions_keep_distinct_tasks(self):
        first, second = self.keys
        self.app.jobs[second] = dict(deepcopy(self.app.jobs[first]), id=second)
        archive = self.root/'archive'
        self.app.workflow = BasinWorkflow(self.app.workflow.store, self.root/'cache', self.settings, archive_root=archive)
        for key in self.keys:
            self.configure(key)
        plans = []
        for key, message in ((first, 'test first task'), (second, 'test second task')):
            owner = RecordWorkflow(self.sessions, key)
            context = dict(self.sessions.context(key, 1),
                           _task_archive_request=dict(id=key, role='user', text=message))
            plan = owner.call('basin_simulation_plan', {}, context)
            repeated = owner.call('basin_simulation_plan', {}, context)
            self.assertEqual(repeated['id'], plan['id'])
            directory = self.app.workflow.task_directory(plan['logical_task_id'])
            request = read(directory/'task.json')['request']
            self.assertEqual((request['job_id'], request['message']['text']), (key, message))
            plans.append(plan)
        self.assertNotEqual(plans[0]['id'], plans[1]['id'])
        self.assertNotEqual(plans[0]['logical_task_id'], plans[1]['logical_task_id'])
        self.assertEqual(self.sessions.runs(first), [plans[0]['id']])
        self.assertEqual(self.sessions.runs(second), [plans[1]['id']])

    def test_historical_d8_web_records_are_read_only_and_cannot_register_a_new_task(self):
        key = self.keys[0]
        saved = self.configure(key)
        self.app.jobs[key]['result']['report'].update(scope='custom_station_d8', extraction_mode='d8')
        with self.assertRaisesRegex(BridgeError, 'delineating again with MERIT'):
            self.sessions.save_configuration(key, saved['configuration'], 1)
        self.assertEqual(self.sessions.configuration(key), saved)
        archive = self.root/'archive'
        self.app.workflow = BasinWorkflow(self.app.workflow.store, self.root/'cache', self.settings, archive_root=archive)
        owner = RecordWorkflow(self.sessions, key)
        with self.assertRaisesRegex(ValueError, 'MERIT'):
            owner.call('basin_simulation_plan', {}, self.sessions.context(key, 1))
        self.assertFalse((self.sessions.directory(key)/'archive_tasks').exists())
        self.assertFalse(archive.exists())

    def test_web_failed_planning_keeps_the_registered_request(self):
        key = self.keys[0]
        archive = self.root/'archive'
        self.app.workflow = BasinWorkflow(self.app.workflow.store, self.root/'cache', self.settings, archive_root=archive)
        self.configure(key)
        owner = RecordWorkflow(self.sessions, key)
        trigger = dict(id=key, role='user', text='Fixture with unavailable inputs')
        context = dict(self.sessions.context(key, 1), _task_archive_request=trigger)
        with patch.object(self.app.workflow, 'plan', side_effect=ValueError('missing frozen input')):
            with self.assertRaisesRegex(ValueError, 'missing frozen input'):
                owner.call('basin_simulation_plan', {}, context)
        owner.archive_turn(trigger, [], {'status':'failed'})
        task_id = read(self.sessions.directory(key)/'archive_tasks/1.json')['logical_task_id']
        task = self.app.workflow.task_directory(task_id)
        self.assertEqual(read(task/'task.json')['request']['message'], trigger)
        self.assertEqual(read(task/'agent/web/turns'/f'{key}.json')['status'], 'failed')

    def test_archive_owns_only_explicit_task_turn(self):
        key = self.keys[0]
        archive = self.root/'runs'
        self.app.workflow = BasinWorkflow(self.app.workflow.store, self.root/'cache', self.settings, archive_root=archive)
        self.configure(key)
        owner = RecordWorkflow(self.sessions, key)
        first = dict(id='1'*32, role='user', text='The task request')
        context = dict(self.sessions.context(key, 1), _task_archive_request=first)
        plan = owner.call('basin_simulation_plan', {}, context)
        record = read(self.app.workflow.record_path(plan['id']))
        first_dir = archive/record['logical_task_id']/'agent/web'
        request = read(first_dir/'requests'/f"{first['id']}.json")
        self.assertEqual(request['request'], first)
        log = self.root/'event.jsonl'
        log.write_text(json.dumps({'kind': 'text', 'text': '<think>hidden</think>visible'})+'\n')
        replies = [{'id': 'reply', 'role': 'assistant', 'text': 'only this turn'}]
        owner.archive_turn(first, replies, {'status': 'completed'}, log)
        saved = read(first_dir/'turns'/f"{first['id']}.json")
        self.assertEqual(saved['replies'], replies)
        self.assertEqual(saved['events'][0]['text'], 'visible')

        unrelated = dict(first, id='2'*32, text='general chat')
        owner.archive_turn(unrelated, replies, {'status': 'completed'})
        self.assertFalse((first_dir/'turns'/f"{unrelated['id']}.json").exists())

        second_id = self.app.workflow.register_task()
        second = self.app.workflow.plan(self.sessions.context(key, 1), logical_task_id=second_id)
        self.sessions.attach_run(key, second['id'])
        mixed = dict(first, id='3'*32, text='request for two tasks')
        context = dict(self.sessions.context(key, 1), _task_archive_request=mixed)
        for run_id in (plan['id'], second['id']):
            owner.call('basin_simulation_status', {'run_id': run_id}, context)
        owner.archive_turn(mixed, replies, {'status': 'completed'})
        self.assertFalse((first_dir/'turns'/f"{mixed['id']}.json").exists())
        self.assertFalse((archive/second_id/'agent/web/turns'/f"{mixed['id']}.json").exists())

    def test_turn_about_migrated_run_uses_historical_task_binding(self):
        key = self.keys[0]
        self.configure(key)
        workflow = self.app.workflow
        plan = workflow.plan(self.sessions.context(key, 1))
        self.sessions.attach_run(key, plan['id'])
        self.app.workflow = BasinWorkflow(workflow.store, self.root/'cache', self.settings,
                                          archive_root=self.root/'runs')
        task_id = self.app.workflow.register_task()
        trigger = dict(id='4'*32, role='user', text='已迁移任务的结果')
        context = dict(self.sessions.context(key, 1), _task_archive_request=trigger)
        owner = RecordWorkflow(self.sessions, key)
        with patch.object(self.app.workflow, 'status', return_value={
            'status': 'completed', 'logical_task_id': task_id,
        }):
            owner.call('basin_simulation_status', {'run_id': plan['id']}, context)
        owner.archive_turn(trigger, [], {'status': 'completed'})
        evidence = self.app.workflow.task_directory(task_id)/'agent/web/turns'/f"{trigger['id']}.json"
        self.assertEqual(read(evidence)['run_ids'], [plan['id']])

    def complete(self, bridge):
        deadline = time.monotonic() + 20
        while bridge.status == 'running' and time.monotonic() < deadline:
            bridge.wait_events(bridge.cursor, .1)
        state = bridge.snapshot()
        self.assertEqual(state['status'], 'ready', state['error'])
        self.assertFalse(state['error'])
        return state

    def test_current_run_matching_checks_settings_contract_and_ambiguity_without_reading_products(self):
        key, other = self.keys
        self.configure(key)
        self.assertEqual(self.sessions.context(key, 1)['run_context']['match_status'], 'no_match')
        first = self.app.workflow.plan(self.sessions.context(key, 1))['id']
        self.sessions.attach_run(key, first)
        def match():
            return self.sessions.context(key, 1)['run_context']
        with patch('run_details.parameter_summary', side_effect=AssertionError('unexpected product read')):
            self.assertEqual(match()['matched_run_id'], first)
            config = read(self.settings)
            write_private(self.settings, dict(config, enabled=False))
            self.assertEqual(match()['match_status'], 'no_match')
            write_private(self.settings, config)
            path = self.app.workflow.record_path(first)
            record = read(path)
            second = 'd'*32
            copy = path.parent.parent / second / path.name
            write_private(copy, dict(record, id=second))
            self.sessions.attach_run(key, second)
            self.assertEqual((match()['match_status'], match()['matched_run_id']), ('ambiguous', None))
            write_private(copy, dict(record, id=second, status='cleared'))
            self.assertEqual(match()['matched_run_id'], first)
            write_private(copy, dict(record, id=first))
            self.assertEqual(match()['match_status'], 'unavailable')
        self.assertEqual(self.sessions.context(other, 0)['run_context']['match_status'], 'no_configuration')
        write_private(copy, dict(record, id=second, status='cleared'))
        changed = deepcopy(self.sessions.configuration(key)['configuration'])
        changed['period']['start'] = '2000-02-01'
        self.sessions.save_configuration(key, changed, 1)
        new_context = self.sessions.context(key, 2)
        self.assertEqual(new_context['run_context']['match_status'], 'no_match')
        history = RecordWorkflow(self.sessions, key).call('basin_simulation_status', {'run_id': first}, new_context)
        self.assertEqual(history['contract']['period']['start'], '2000-01-01')

    def test_run_ownership_requires_explicit_binding_and_matching_station(self):
        key = self.keys[0]
        self.configure(key)
        rid = self.app.workflow.plan(self.sessions.context(key, 1))['id']
        index = self.sessions.directory(key)/'runs.json'
        restarted = Conversations(self.app, self.root, self.api, self.sessions.runtime)
        self.addCleanup(restarted.close)
        self.assertFalse(index.exists())
        self.assertEqual(restarted.runs(key), [])
        path = self.app.workflow.record_path(rid)
        record = read(path)
        record['contract']['station'] = {'id': 'exact-station', 'outlet_mode': 'point'}
        write_private(path, record)
        write_private(index, [rid])
        self.sessions._check_run_ownership()
        self.assertEqual(self.sessions.runs(key), [])
        self.assertEqual(read(index), [rid])

    @unittest.skipUnless(os.environ.get('VIC_TEST_CODEX'), 'set VIC_TEST_CODEX for native CLI integration')
    def test_record_switch_and_process_restart_restore_the_same_threads(self):
        a, b = self.keys
        self.configure(a)
        first = self.sessions.get(a)
        self.sessions.connect(a)
        self.sessions.send(a, '只属于流域甲的消息', 1)
        a_state = self.complete(first)
        self.sessions.connect(b)
        second = self.sessions.get(b)
        self.sessions.send(b, '只属于流域乙的消息', 0)
        b_state = self.complete(second)
        self.assertNotEqual(a_state['thread_id'], b_state['thread_id'])
        self.assertNotIn('流域甲', json.dumps(b_state['messages'], ensure_ascii=False))
        self.assertNotIn('流域乙', json.dumps(a_state['messages'], ensure_ascii=False))
        self.sessions.close()
        self.sessions = Conversations(self.app, self.root, self.api, self.root/'.codex')
        self.app.chat = self.sessions
        restored = self.sessions.connect(a)
        self.assertEqual(restored['thread_id'], a_state['thread_id'])
        self.assertEqual(restored['messages'], a_state['messages'])
        self.assertEqual(self.sessions.configuration(a)['revision'], 1)
        self.assertIsNone(self.sessions.configuration(b)['configuration'])
        with self.assertRaises(BridgeError):
            self.sessions.get(a).connect(new=True)

    @unittest.skipUnless(os.environ.get('VIC_TEST_CODEX'), 'set VIC_TEST_CODEX for native CLI integration')
    def test_short_request_uses_saved_config_and_fixed_tool_chain(self):
        key = self.keys[0]
        self.configure(key)
        plan = self.app.workflow.plan(self.sessions.context(key, 1))
        self.provider.sequence = [('workbench_context', {'section': 'run'}), ('basin_simulation_plan', {}),
            ('basin_simulation_start', {'run_id': plan['id']}),
            ('basin_simulation_status', {'run_id': plan['id']})]
        self.provider.reply = '运行完成。\n\n| 项目 | 内容 |\n| --- | --- |\n| 状态 | completed |\n| 时段 | 2000 年 |'
        def finish(run_id):
            path = self.app.workflow.record_path(run_id)
            value = read(path); value['status'] = 'completed'; write_private(path, value)
            return self.app.workflow.status(run_id)
        self.sessions.connect(key)
        with patch.object(self.app.workflow, 'start', side_effect=finish) as launch, \
                patch('run_details.readiness', return_value={'status': 'ready', 'items': []}):
            self.sessions.send(key, '按当前配置开始模拟', 1)
            state = self.complete(self.sessions.get(key))
            launch.assert_called_once_with(plan['id'])
        self.assertEqual(self.sessions.runs(key), [plan['id']])
        self.assertEqual(state['messages'][0]['text'], '按当前配置开始模拟')
        self.assertIn('| 项目 | 内容 |', state['messages'][-1]['text'])
        self.assertNotIn('2000-12-31', json.dumps(self.provider.requests[0]['body']))
        payload = json.dumps(self.provider.requests[1]['body'], ensure_ascii=False)
        self.assertIn('2000-12-31', payload)
        self.assertIn(key, payload)
        self.assertNotIn('local-fixture-secret', json.dumps(state))

    @unittest.skipUnless(os.environ.get('VIC_TEST_CODEX'), 'set VIC_TEST_CODEX for native CLI integration')
    def test_configuration_revisions_and_wrong_record_are_rejected(self):
        key, other = self.keys
        saved = self.configure(key)
        with self.assertRaisesRegex(BridgeError, 'does not match'):
            self.sessions.save_configuration(other, saved['configuration'], 0)
        with self.assertRaisesRegex(BridgeError, 'another window'):
            self.sessions.save_configuration(key, saved['configuration'], 0)
        self.sessions.connect(key)
        with self.assertRaisesRegex(BridgeError, 'settings have changed'):
            self.sessions.send(key, '开始', 0)
        self.assertEqual(self.sessions.get(key).messages, [])
        self.assertFalse(self.provider.requests)

    def test_new_extraction_does_not_evict_saved_record_configurations(self):
        key = self.keys[0]
        self.configure(key)
        for index in range(38):
            record_id = f'{index:032x}'
            self.app.jobs[record_id] = dict(id=record_id, comid=17042505,
                                            status='completed', created=index)
        for job in self.app.jobs.values():
            job.setdefault('created', 0)
        before = set(self.app.jobs)
        self.app.jobs_lock = threading.Lock()
        with patch.object(self.app, 'executor', create=True) as executor:
            submitted = self.app.submit(17042506)
            executor.submit.assert_called_once_with(self.app.run_job, submitted, 17042506)
        self.assertEqual(set(self.app.jobs), before | {submitted})
        self.assertEqual(self.sessions.configuration(key)['revision'], 1)

    @unittest.skipUnless(os.environ.get('VIC_TEST_CODEX'), 'set VIC_TEST_CODEX for native CLI integration')
    def test_delete_undo_retains_configuration_chat_and_model_outputs(self):
        key = self.keys[0]
        self.configure(key)
        bridge = self.sessions.get(key)
        self.sessions.connect(key)
        self.sessions.send(key, '保留我的对话', 1)
        before = self.complete(bridge)
        run = self.app.workflow.plan(self.sessions.context(key, 1))
        write_private(self.sessions.directory(key)/'runs.json', [run['id']])
        output = Path(run['output_dir']); output.mkdir(parents=True)
        (output/'result.txt').write_text('model-result')
        self.sessions.archive(key)
        self.assertTrue(self.app.jobs[key]['archived'])
        self.assertEqual((output/'result.txt').read_text(), 'model-result')
        with self.assertRaises(BridgeError): self.sessions.send(key, '旧页面提交', 1)
        self.sessions.restore(key)
        after = self.sessions.connect(key)
        self.assertEqual(after['thread_id'], before['thread_id'])
        self.assertEqual(after['messages'], before['messages'])
        self.assertEqual(self.sessions.configuration(key)['revision'], 1)

    def test_busy_or_shared_record_blocks_purge(self):
        key, other = self.keys
        self.configure(key)
        bridge = self.sessions.get(key)
        bridge.status = 'running'
        with self.assertRaisesRegex(BridgeError, 'Wait for the current response'): self.sessions.archive(key)
        bridge.status = 'disconnected'
        run = self.app.workflow.plan(self.sessions.context(key, 1))
        for record in (key, other): write_private(self.sessions.directory(record)/'runs.json', [run['id']])
        preview = self.sessions.deletion_preview(key)
        self.assertFalse(preview['can_clear'])
        with self.assertRaisesRegex(BridgeError, 'other extraction records'):
            self.sessions.archive(key, True, preview['token'])
        self.assertFalse(self.app.jobs[key].get('archived'))

    def test_cleanup_requires_current_preview_and_preserves_sources(self):
        key = self.keys[0]
        self.configure(key)
        run = self.app.workflow.plan(self.sessions.context(key, 1))
        write_private(self.sessions.directory(key)/'runs.json', [run['id']])
        output = Path(run['output_dir']); output.mkdir(parents=True)
        source = self.root/'shared-source'; source.mkdir(); (source/'raw.nc').write_bytes(b'source')
        (output/'linked-input').symlink_to(source, target_is_directory=True)
        (output/'result.nc').write_bytes(b'result')
        with self.assertRaisesRegex(BridgeError, 'have changed'): self.sessions.archive(key, True, 'outdated')
        self.assertTrue(output.exists())
        preview = self.sessions.deletion_preview(key)
        self.sessions.archive(key, True, preview['token'])
        self.assertFalse(output.exists())
        self.assertEqual((source/'raw.nc').read_bytes(), b'source')
        self.assertEqual(self.app.workflow.status(run['id'])['status'], 'cleared')
        self.sessions.restore(key)
        next_plan = self.app.workflow.plan(self.sessions.context(key, 1))
        self.assertNotEqual(next_plan['id'], run['id'])

    def test_http_delete_restore_and_cleanup_are_record_scoped(self):
        key, other = self.keys
        self.configure(key)
        run = self.app.workflow.plan(self.sessions.context(key, 1))
        write_private(self.sessions.directory(key)/'runs.json', [run['id']])
        output = Path(run['output_dir']); output.mkdir(parents=True)
        (output/'result.txt').write_text('fixture only')
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler); server.app = self.app
        threading.Thread(target=server.serve_forever, daemon=True).start()
        def request(method, path, value=None):
            connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
            connection.request(method, path, json.dumps(value) if value is not None else None,
                               {'Content-Type': 'application/json'})
            response = connection.getresponse(); data = json.loads(response.read()); connection.close()
            return response.status, data
        try:
            prefix = '/api/jobs/' + key
            self.assertEqual(request('POST', prefix + '/delete', {'clear_results': False})[0], 200)
            self.assertEqual(request('GET', prefix)[0], 404)
            self.assertEqual([x['id'] for x in request('GET', '/api/jobs')[1]], [other])
            self.assertTrue(output.exists())
            self.assertEqual(request('POST', prefix + '/restore', {})[0], 200)
            self.assertEqual(request('GET', prefix + '/configuration')[1]['revision'], 1)
            preview = request('GET', prefix + '/deletion')[1]
            self.assertEqual(request('POST', prefix + '/delete', {'clear_results': True, 'token': 'bad'})[0], 400)
            self.assertEqual(request('POST', prefix + '/delete', {'clear_results': True, 'token': preview['token']})[0], 200)
            self.assertFalse(output.exists())
            self.assertEqual(self.app.workflow.status(run['id'])['status'], 'cleared')
        finally:
            server.shutdown(); server.server_close()


if __name__ == '__main__':
    unittest.main(verbosity=2)
