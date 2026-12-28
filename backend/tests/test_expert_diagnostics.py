"""Contract tests use frozen tiny evidence and mock native events, never paid APIs."""
import json
import http.server
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts/orchestration'))
from backend import expert_diagnostics as expert
from backend.harness_config import Settings
from backend.harness_storage import write_record
from backend.task_archive import TaskArchive
from backend.chat_harness_adapters import prepare_chat, Events


class InstalledSkillsTests(unittest.TestCase):
    def test_routed_skills_exist_in_the_product_checkout(self):
        project = Path(__file__).resolve().parents[2]
        routing = (project / '.agents/prompts/README.md').read_text()
        for name in ('basin-modeling', 'model-run-diagnostics', 'hydrological-knowledge'):
            with self.subTest(name=name):
                folder = project / '.agents/skills' / name
                self.assertIn(f'../skills/{name}/SKILL.md', routing)
                self.assertIn(f'name: {name}', (folder / 'SKILL.md').read_text().splitlines())
                self.assertIn(f'${name}', (folder / 'agents/openai.yaml').read_text())
        self.assertEqual(expert.SKILL, Path('.agents/skills/hydrological-knowledge'))
        self.assertTrue((project / expert.SKILL / 'references/parameters/depth.md').is_file())


class ExpertTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)
        self.patch = patch.object(expert, 'PROJECT', self.project)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        skill = self.project / expert.SKILL
        (skill / 'references').mkdir(parents=True)
        (skill / 'SKILL.md').write_text('Read references/mechanism.md for interpretation only.')
        (skill / 'references/mechanism.md').write_text('Source-qualified mechanism, not proof of a current cause.')
        (skill / 'installation.json').write_text(json.dumps({'release': 'test'}))
        config = self.project / 'config/harness'
        config.mkdir(parents=True)
        self.config = config / 'launcher.local.json'
        self.profile_file = config / 'provider.local.toml'
        self.profile_file.write_text('model = "mock-model"\nbase_url = "http://127.0.0.1:1/v1"\napi_key = "unit-test-key-not-real"\n')
        profiles = {name: dict(harness=name, config_file=str(self.profile_file), executable='/usr/bin/true',
                              protocol='anthropic' if name == 'claude' else 'responses')
                    for name in ('codex', 'claude', 'opencode', 'deepseek')}
        self.config.write_text(json.dumps(dict(schema_version=1, output_root=str(self.project / 'jobs'),
            python=sys.executable, profiles=profiles, default_profile='codex', harness_timeout_seconds=5)))
        self.settings = Settings(self.project, self.config)
        self.manager = expert.ExpertDiagnostics(self.project, self.settings)
        self.bound = expert.binding(self.settings, 'codex')
        self.record = dict(id='a'*32, status='completed', not_evaluated=['hydrological accuracy', 'spin-up adequacy'])

    def start(self, name='codex', **kwargs):
        return self.manager.start(self.record, 'workflow', 'Explain the supplied evidence.',
            expert.binding(self.settings, name), 'conversation-a', request_id='request-1', launch=False, **kwargs)

    def clean_python(self, *arguments):
        environment = dict(os.environ, PYTHONNOUSERSITE='1')
        for name in ('PYTHONPATH', 'PYTHONHOME'):
            environment.pop(name, None)
        completed = subprocess.run(
            [sys.executable, '-B', *arguments],
            cwd=Path(__file__).resolve().parents[2], env=environment,
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=15)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        return completed

    def test_source_index_supports_discovery_paging_and_audits_actual_reads(self):
        source = self.project/'preprocessing/forcing/sources.py'
        source.parent.mkdir(parents=True)
        source.write_text('# source body')
        result = self.start()
        directory = self.manager.root()/result['id']
        broker = expert.ExpertTools(directory)
        self.addCleanup(broker.close)
        args = dict(kind='source', path='index', prefix='preprocessing/')
        value = broker.call('expert_read', args, {})
        self.assertEqual(json.loads(value['text']), ['preprocessing/forcing/sources.py'])
        page = broker.call('expert_read', dict(args, offset=2, max_chars=5), {})
        self.assertEqual(page['text'], value['text'][2:7])
        self.assertTrue(page['truncated'])
        self.assertFalse((directory/'source/preprocessing/forcing/sources.py').exists())
        content = broker.call('expert_read', dict(kind='source', path='preprocessing/forcing/sources.py'), {})
        self.assertEqual(content['text'], '# source body')
        reads = [json.loads(line) for line in (directory/'reads.jsonl').read_text().splitlines()]
        self.assertEqual([item['path'] for item in reads], ['index', 'index', 'preprocessing/forcing/sources.py'])
        with self.assertRaises(ValueError):
            broker.call('expert_read', dict(kind='source', path='preprocessing/forcing/sources.py', prefix='x'), {})

    def test_normal_run_never_resolves_api_or_starts_process(self):
        with patch.object(expert, 'Settings', side_effect=AssertionError('No API lookup')), patch.object(expert.subprocess, 'Popen', side_effect=AssertionError('No process')):
            result = expert.safe_auto(self.project, self.record, 'workflow')
        self.assertEqual(result['status'], 'not_triggered')
        self.assertEqual(result['hydrological_adequacy'], 'not_evaluated')
        self.assertFalse((self.project / 'jobs').exists())

    def test_operational_unknown_and_candidate_errors_do_not_trigger(self):
        for error in ('Permission denied', 'No such file or directory', 'MPI launch failed', 'unclassified error'):
            result = expert.decision(expert.snapshot_evidence(dict(self.record, error=error), 'workflow'))
            self.assertFalse(result['trigger'])
            self.assertEqual(result['disposition'], 'unclassified' if error == 'unclassified error' else 'recovery_required')
        self.record['results'] = {'candidates': [{'error': 'physical constraint invalid'}]}
        self.assertFalse(expert.decision(expert.snapshot_evidence(self.record, 'workflow'))['trigger'])

    def test_physical_failure_once_per_run_across_attempts(self):
        self.record.update(error='RVIC subset fraction exceeds VIC basin fraction or is nonpositive', status='failed')
        first = self.start(automatic=True)
        self.record['attempt'] = 'second'
        second = self.start(automatic=True)
        self.assertEqual(first['id'], second['id'])
        self.assertEqual(first['status'], 'queued')
        self.assertEqual(len(list(self.manager.root().glob('*/record.json'))), 1)

    def test_explicit_question_is_idempotent_but_new_request_is_separate(self):
        first, second = self.start(), self.start()
        self.assertEqual(first['id'], second['id'])
        third = self.manager.start(self.record, 'workflow', 'Explain the supplied evidence.', self.bound,
                                  'conversation-a', request_id='request-2', launch=False)
        self.assertNotEqual(first['id'], third['id'])

    def test_cross_conversation_and_cross_run_reads_rejected(self):
        value = self.start()
        with self.assertRaises(ValueError):
            self.manager.status(value['id'], 'conversation-b')
        broker = expert.ExpertTools(self.manager.root() / value['id'])
        self.addCleanup(broker.close)
        self.assertEqual([row['name'] for row in broker.tools], ['expert_read','diagnostic_catalog','diagnostic_read','diagnostic_compute','diagnostic_reference'])
        for path in ('../record.json', '/etc/passwd', 'other_run.json'):
            with self.assertRaises(ValueError):
                broker.call('expert_read', {'kind': 'evidence', 'path': path}, {})
        with self.assertRaises(ValueError):
            broker.call('basin_simulation_start', {}, {})
        with self.assertRaises(ValueError):
            broker.call('expert_read', {'kind': 'knowledge', 'path': '../record.json'}, {})

    def test_frozen_package_and_evidence_are_independent_of_live_changes(self):
        value = self.start()
        (self.project / expert.SKILL / 'SKILL.md').write_text('CHANGED LIVE')
        broker = expert.ExpertTools(self.manager.root() / value['id'])
        self.addCleanup(broker.close)
        result = broker.call('expert_read', {'kind': 'knowledge', 'path': 'SKILL.md'}, {})
        self.assertNotIn('CHANGED LIVE', result['text'])
        self.assertEqual(result['path'], 'SKILL.md')

    def test_profile_change_blocks_without_fallback(self):
        self.profile_file.write_text(self.profile_file.read_text().replace('mock-model', 'different-model'))
        value = self.manager.start(self.record, 'workflow', 'Explain.', self.bound, 'conversation-a', launch=False)
        self.assertEqual(value['status'], 'blocked')
        self.assertIn('changed', value['error'])

    def test_accepted_adapters_receive_only_declared_scientific_tools(self):
        for name in ('codex', 'claude', 'opencode', 'deepseek'):
            with self.subTest(harness=name):
                value = self.start(name)
                directory = self.manager.root() / value['id']
                broker = expert.ExpertTools(directory)
                try:
                    control = directory / name
                    control.mkdir()
                    _, profile = self.settings.profile(name)
                    plan = prepare_chat(profile, self.project, control, 'Read-only diagnosis.', broker, sys.executable)
                    files = '\n'.join(p.read_text() for p in control.rglob('*') if p.is_file())
                    self.assertNotIn('unit-test-key-not-real', files)
                    self.assertNotIn('basin_simulation_start', files)
                    self.assertIn('expert_read', json.dumps(broker.tools) if name in ('codex','deepseek') else files + json.dumps(plan['argv']))
                    if name == 'codex':
                        self.assertIn('shell_tool = false', files)
                        self.assertIn('sandbox_mode = "read-only"', files)
                        self.assertIn('project_doc_max_bytes = 0', files)
                        self.assertNotIn('[mcp_servers.', files)
                        self.assertTrue(any(value.endswith('/codex_expert.py') for value in plan['argv']))
                    if name == 'deepseek':
                        from backend.chat_harness_adapters import DSH_DISABLED
                        self.assertEqual([tool['name'] for tool in broker.tools], ['expert_read','diagnostic_catalog','diagnostic_read','diagnostic_compute','diagnostic_reference'])
                        self.assertIn('"mode": "read-only"', files)
                        self.assertIn('"policy": "never"', files)
                        for tool in DSH_DISABLED:
                            self.assertIn(json.dumps({'id':tool, 'disabled':True}), files)
                    if name == 'claude':
                        self.assertIn('mcp__vic__expert_read', plan['argv'])
                    if name == 'opencode':
                        config = json.loads(plan['env']['OPENCODE_CONFIG_CONTENT'])
                        allowed = {'vic_' + tool['name']: 'allow' for tool in broker.tools}
                        self.assertEqual(config['permission'], {'*': 'deny', **allowed})
                        self.assertNotIn('permissions', config)
                    self.assertEqual(plan['env']['VIC_HARNESS_API_KEY'], 'unit-test-key-not-real')
                finally:
                    broker.close()

    def mock_runner(self, harness, valid=True, execution='exited'):
        def run(plan, directory, stop, timeout, log_mb):
            # Use the live broker itself, just as a native MCP client does.
            from backend.chat_mcp import broker_call
            control = directory / 'control'
            if harness == 'codex':
                args = plan['argv']
            elif harness == 'claude':
                config = json.loads(next(control.glob('*mcp*.json')).read_text())
                args = config['mcpServers']['vic']['args']
            elif harness == 'opencode':
                config = json.loads((control/'opencode.json').read_text())
                args = config['mcp']['vic']['command']
            else:
                raise AssertionError('Use the native localhost fixture for this harness')
            socket = args[args.index('--socket')+1]
            if valid:
                for kind, path in [('knowledge','SKILL.md'), ('knowledge','references/mechanism.md'), ('evidence','run.json')]:
                    broker_call(socket, plan['env']['VIC_CHAT_TOOL_TOKEN'], 'expert_read', {'kind':kind,'path':path})
            report = {'codex': 'infilt 描述产流分配；缺少本轮产物，不足以判断当前值。',
                      'claude': '### 参数解释\n土层厚度影响储水容量。\n\n### 依据\n缺少本地证据，不足以判断偏差原因。',
                      'opencode': '现有证据不足以判断径流偏差。请先核对可比观测。'}[harness]
            report += '\n[knowledge:references/mechanism.md] [evidence:run.json]'
            if harness == 'codex':
                events = [{'type':'item.completed','item':{'type':'agent_message','id':'a','text':report}},
                          {'type':'turn.completed','usage':{'input_tokens':12,'output_tokens':3,'cached_input_tokens':2}}]
            elif harness == 'claude':
                events = [{'type':'result','subtype':'success','is_error':False,'result':report,'usage':{'input_tokens':12,'output_tokens':3}}]
            elif harness == 'opencode':
                events = [{'type':'text','part':{'id':'a','text':report}},
                          {'type':'step_finish','part':{'reason':'stop','tokens':{'input':12,'output':3}}}]
            else:
                events = [{'type':'final','reason':{'kind':'completed'},'text':report,'usage':{'inputTokens':12,'outputTokens':3}}]
            (directory/'stdout.jsonl').write_text('\n'.join(json.dumps(event,ensure_ascii=False) for event in events))
            return {'execution_status':execution,'exit_code':0}
        return run

    def test_mocked_read_and_citation_trail_for_three_adapters(self):
        for name in ('codex','claude','opencode'):
            with self.subTest(harness=name):
                # Separate parent identity ensures separate jobs for the same question.
                self.record['id'] = expert.digest(name.encode())[:32]
                result = self.start(name)
                expert.work(self.manager.root()/result['id'], self.mock_runner(name))
                result = self.manager.status(result['id'], 'conversation-a', True)
                self.assertEqual(result['status'], 'complete', result)
                self.assertTrue(result['usage']['available'])
                self.assertIsNone(result['actual_cost'])
                self.assertEqual(result['diagnostic_quality'], 'not_evaluated')
                self.assertIn('不足以判断', result['report_text'])

    def sealed_record(self, directory, output, comid=42):
        config_path = directory / 'input-prep.json'
        config = dict(output_dir=str(output/'inputs'), request=dict(
            task_id=output.name, output_root=str(output/'tasks'), basin={'comid':comid}))
        write_record(config_path, config)
        self.record.update(config=str(config_path), config_hash=expert.fingerprint(config),
                           contract={'comid':comid}, output_dir=str(output),
                           task_dir=str(output/'tasks'/output.name), attempt='000000000001')
        write_record(directory/'record.json', self.record)

    def test_task_archive_keeps_only_report_usage_and_filtered_reads(self):
        archive = TaskArchive(self.project/'runs')
        task = archive.reserve()
        run_id = self.record['id']
        record_dir = archive.control_directory(task.name, run_id)
        output = task / f'wb_42_{run_id[:12]}'
        self.record.update(logical_task_id=task.name, archive_root=str(archive.root))
        self.sealed_record(record_dir, output)
        started = self.start()
        directory = self.manager.root()/started['id']
        target = task/'diagnostics'/run_id/started['id']
        self.assertEqual(expert.read(target/'status.json')['status'], 'queued')

        def run(plan, directory, stop, timeout, log_mb):
            (directory/'control'/'credentials').write_text('private fake key')
            execution = self.mock_runner('codex')(plan, directory, stop, timeout, log_mb)
            with (directory/'reads.jsonl').open('a') as stream:
                stream.write(json.dumps(dict(kind='source', path='index',
                                             arguments={'authorization':'private fake key'}))+'\n')
            return execution

        expert.work(directory, run)
        result = self.manager.status(started['id'], 'conversation-a', True)
        self.assertEqual(result['status'], 'complete')
        self.assertEqual(set(result['archive_evidence']), {'status', 'report.md', 'usage.json', 'reads.jsonl'})
        self.assertEqual(set(p.name for p in target.iterdir()), {'status.json', 'report.md', 'usage.json', 'reads.jsonl'})
        self.assertEqual((target/'report.md').read_text(), result['report_text'])
        self.assertEqual(result['report'], str(target/'report.md'))
        self.assertEqual(result['usage']['path'], str(target/'usage.json'))
        self.assertEqual(expert.read(target/'usage.json')['records'][0]['raw']['input_tokens'], 12)
        receipt = expert.read(target/'status.json')
        self.assertEqual(receipt['parent_run_id'], run_id)
        self.assertEqual(receipt['attempt'], self.record['attempt'])
        self.assertNotIn('private fake key', (target/'reads.jsonl').read_text())
        self.assertNotIn('arguments', (target/'reads.jsonl').read_text())

    def test_relocated_catalog_and_expert_find_archived_products_with_no_legacy_output(self):
        from backend.diagnostic_tools import publish, relocated_catalog_path, selected_record
        archive = TaskArchive(self.project/'runs')
        task = archive.reserve()
        run_id = self.record['id']
        original = self.project/'former_results'/f'wb_42_{run_id[:12]}'
        legacy_control = self.project/'workflows'/run_id
        self.sealed_record(legacy_control, original)
        publish(self.record, project=self.project)
        output = task/original.name
        write_record(legacy_control/'legacy-archive.json', dict(
            schema_version=1, run_id=run_id, logical_task_id=task.name, source_output=str(original),
            config_hash=self.record['config_hash'], attempt=self.record['attempt']))
        task_dir = Path(self.record['task_dir'])
        former_report = task_dir/'analysis'/'report.json'
        report = output/former_report.relative_to(original)
        write_record(report, {'quality': 'sample report'})
        write_record(output/task_dir.relative_to(original)/'state.json', dict(
            status='complete', stages={'analysis': {'status': 'complete', 'outputs': {
                'report':str(former_report), 'run_dir':str(former_report.parent)}}}))

        workflow = SimpleNamespace(archive_root=archive.root, record_path=lambda _: legacy_control/'record.json')
        context = {'registered_run_ids':[run_id], 'basin':{'comid':42}}
        with self.assertRaises(ValueError):
            selected_record(workflow, run_id, dict(context, registered_run_ids=[]))
        selected = selected_record(workflow, run_id, context)
        self.assertFalse(original.exists())
        self.assertIsNone(relocated_catalog_path(run_id, output, project=self.project))
        catalog, published = publish(selected, project=self.project)
        self.assertIn(str(report), [row['path'] for row in catalog['artifacts'].values()])
        self.assertEqual(relocated_catalog_path(run_id, output, project=self.project), published)
        evidence = expert.snapshot_evidence(selected, 'workflow')
        self.assertIn(str(report), [row['source'] for row in evidence['files'].values()])
        self.assertEqual(expert.bound_task_archive(selected), dict(root=str(archive.root), logical_task_id=task.name))

    def test_claimed_citations_without_reads_are_incomplete(self):
        result = self.start()
        expert.work(self.manager.root()/result['id'], self.mock_runner('codex', valid=False))
        self.assertEqual(self.manager.status(result['id'])['status'], 'incomplete')

    def test_timeout_preserves_usage_and_partial_report(self):
        result = self.start()
        expert.work(self.manager.root()/result['id'], self.mock_runner('codex', execution='timeout'))
        result = self.manager.status(result['id'])
        self.assertEqual(result['status'], 'failed')
        self.assertTrue(result['usage']['available'])
        self.assertTrue(result['report'])

    def test_cancel_and_restart_never_start_another_inference(self):
        result = self.start()
        self.assertTrue(self.manager.cancel(result['id'],'conversation-a')['cancellation_requested'])
        directory = self.manager.root()/result['id']
        state = json.loads((directory/'record.json').read_text())
        state.update(status='running', owner={'pid':99999999,'start_ticks':'invalid','boot_id':'invalid'})
        (directory/'record.json').write_text(json.dumps(state))
        with patch.object(expert.subprocess,'Popen',side_effect=AssertionError('No restart')):
            self.assertEqual(self.manager.status(result['id'])['status'],'interrupted')
        self.assertEqual(json.loads((directory/'record.json').read_text())['status'], 'interrupted')

    def test_unsupported_harness_is_blocked_without_starting_inference(self):
        with patch.object(self.settings, 'profile', return_value=('unsupported', {'harness':'unsupported'})), \
                patch.object(expert.subprocess, 'Popen', side_effect=AssertionError('No unsupported inference')):
            result = self.manager.start(self.record, 'workflow', 'Explain.', self.bound, 'conversation-a')
        self.assertEqual(result['status'], 'blocked')
        self.assertIn('Unsupported expert harness', result['error'])
        self.assertIsNone(result['usage'])

    def test_worker_rechecks_supported_harness_without_fallback(self):
        result = self.start('deepseek')
        self.assertEqual(result['status'], 'queued', result)
        with patch.object(expert, 'SUPPORTED_HARNESSES', {'codex','claude','opencode'}):
            expert.work(self.manager.root()/result['id'], lambda *args:self.fail('No unsupported inference'))
        state = self.manager.status(result['id'])
        self.assertEqual(state['status'], 'failed')
        self.assertIn('Unsupported expert harness', state['error'])

    def test_cancel_queued_job_never_calls_runner(self):
        result = self.start()
        self.manager.cancel(result['id'], 'conversation-a')
        expert.work(self.manager.root()/result['id'], lambda *args: self.fail('No inference after cancel'))
        self.assertEqual(self.manager.status(result['id'])['status'], 'interrupted')

    def test_cancelled_worker_script_finishes_without_inherited_pythonpath(self):
        result = self.start()
        self.manager.cancel(result['id'], 'conversation-a')
        directory = self.manager.root() / result['id']
        project = Path(__file__).resolve().parents[2]
        self.clean_python(str(project / 'backend/expert_diagnostics.py'), '--job', str(directory))
        status = self.manager.status(result['id'])
        self.assertEqual(status['status'], 'interrupted')
        self.assertEqual(status['error'], 'Cancelled before inference')
        self.assertFalse((directory / 'control').exists())

    def test_independent_backend_can_start_reconcile_and_cancel(self):
        code = '''
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch
from backend import expert_diagnostics as expert
from backend.harness_config import Settings

project = Path(sys.argv[1])
settings = Settings(project, sys.argv[2])
manager = expert.ExpertDiagnostics(project, settings)
record = dict(id='a' * 32, status='completed')
# The process boundary is a live owner stub; no native CLI or API is launched.
with patch.object(expert.subprocess, 'Popen', return_value=SimpleNamespace(pid=os.getpid())):
    result = manager.start(record, 'workflow', 'Explain.', expert.binding(settings),
                           'conversation-a', request_id='independent-backend')
assert result['status'] == 'queued', result
assert manager.status(result['id'], 'conversation-a')['status'] == 'queued'
directory = manager.root() / result['id']
saved = json.loads((directory / 'record.json').read_text())
dead_owner = dict(pid=99999999, start_ticks='invalid', boot_id='invalid')
saved.update(status='running', owner=dead_owner)
(directory / 'record.json').write_text(json.dumps(saved))
assert manager.status(result['id'], 'conversation-a')['status'] == 'interrupted'
(directory / 'execution.json').write_text(json.dumps(dict(owner=dead_owner)))
cancelled = manager.cancel(result['id'], 'conversation-a')
assert cancelled['status'] == 'interrupted', cancelled
assert not cancelled['cancellation_requested'], cancelled
'''
        self.clean_python('-c', code, str(self.project), str(self.config))

    def test_crashed_worker_retains_logged_usage_without_restart(self):
        result = self.start()
        directory = self.manager.root()/result['id']
        state = json.loads((directory/'record.json').read_text())
        state.update(status='running', owner={'pid':99999999, 'start_ticks':'invalid', 'boot_id':'invalid'})
        (directory/'record.json').write_text(json.dumps(state))
        (directory/'stdout.jsonl').write_text(json.dumps({'type':'turn.completed', 'usage':{'input_tokens':10}})+'\n')
        with patch.object(expert.subprocess, 'Popen', side_effect=AssertionError('No restart')):
            status = self.manager.status(result['id'])
        self.assertEqual(status['status'], 'interrupted')
        self.assertTrue(status['usage']['available'])

    @unittest.skipUnless(os.environ.get('VIC_TEST_CODEX'), 'Set VIC_TEST_CODEX to a validated local CLI for native mock test')
    def test_native_codex_reads_only_diagnostic_namespaces(self):
        from frontend.tests.test_codex_bridge import mock_provider
        provider = mock_provider()
        self.addCleanup(provider.server_close)
        self.addCleanup(provider.shutdown)
        provider.sequence = [('expert_read', {'kind':kind,'path':path}) for kind,path in
            [('knowledge','SKILL.md'), ('knowledge','references/mechanism.md'), ('evidence','run.json')]]
        provider.reply = 'infilt 描述产流分配。缺少当前参数产物，不足以判断当前值。'
        provider.reply += '\n[knowledge:references/mechanism.md] [evidence:run.json]'
        self.profile_file.write_text(f'model="gpt-5.3-codex"\nbase_url="http://127.0.0.1:{provider.server_port}/v1"\napi_key="native-local-fixture-only"\n')
        config = json.loads(self.config.read_text())
        config['profiles']['codex']['executable'] = os.environ['VIC_TEST_CODEX']
        config['harness_timeout_seconds'] = 25
        self.config.write_text(json.dumps(config))
        result = self.start()
        expert.work(self.manager.root()/result['id'])
        state = self.manager.status(result['id'])
        self.assertTrue(provider.requests, state)
        advertised = provider.requests[0]['body'].get('tools', [])
        names = [item.get('name', item.get('type')) for item in advertised]
        allowed = {'diagnostic_catalog','diagnostic_read','diagnostic_compute','diagnostic_reference','expert_read', 'list_mcp_resources', 'list_mcp_resource_templates',
                   'read_mcp_resource', 'request_user_input'}
        self.assertFalse(set(names)-allowed, advertised)
        self.assertIn('expert_read', names)
        self.assertFalse(any(item.get('type') == 'namespace' for item in advertised))
        self.assertEqual(state['status'], 'complete', state)
        self.assertTrue(state['usage']['available'])

    @unittest.skipUnless(os.environ.get('VIC_TEST_CLAUDE'), 'Native Claude mock test requires VIC_TEST_CLAUDE')
    def test_native_claude_frozen_reader(self):
        self.native_reader('claude', os.environ['VIC_TEST_CLAUDE'])

    @unittest.skipUnless(os.environ.get('VIC_TEST_OPENCODE'), 'Native OpenCode mock test requires VIC_TEST_OPENCODE')
    def test_native_opencode_frozen_reader(self):
        self.native_reader('opencode', os.environ['VIC_TEST_OPENCODE'])

    @unittest.skipUnless(os.environ.get('VIC_TEST_DEEPSEEK'), 'Native DeepSeek mock test requires VIC_TEST_DEEPSEEK')
    def test_native_deepseek_chat_completions_frozen_reader(self):
        forbidden = [('evidence', '../record.json'), ('evidence', '/etc/passwd'),
                     ('evidence', 'other_run.json'), ('knowledge', '../record.json')]
        directory, requests = self.native_reader('deepseek', os.environ['VIC_TEST_DEEPSEEK'], forbidden)
        self.assertEqual(len(requests), 8)
        self.assert_native_deepseek_evidence(directory)

    @unittest.skipUnless(os.environ.get('VIC_TEST_DEEPSEEK'), 'Native DeepSeek mock test requires VIC_TEST_DEEPSEEK')
    def test_native_deepseek_responses_frozen_reader(self):
        from frontend.tests.test_codex_bridge import mock_provider
        provider = mock_provider()
        self.addCleanup(provider.server_close)
        self.addCleanup(provider.shutdown)
        provider.sequence = [('mcp__vic__expert_read', {'kind':kind, 'path':path}) for kind,path in [
            ('knowledge','SKILL.md'), ('knowledge','references/mechanism.md'), ('evidence','run.json'),
            ('evidence','../record.json'), ('evidence','/etc/passwd'),
            ('evidence','other_run.json'), ('knowledge','../record.json')]]
        provider.reply = 'Evidence insufficient; the available record does not establish a runoff bias.'
        provider.reply += '\n[knowledge:references/mechanism.md] [evidence:run.json]'
        self.profile_file.write_text(f'model="local-mock-model"\nbase_url="http://127.0.0.1:{provider.server_port}/v1"\napi_key="local-native-test-key"\n')
        config = json.loads(self.config.read_text())
        config['profiles']['deepseek'].update(executable=os.environ['VIC_TEST_DEEPSEEK'], protocol='responses')
        config['harness_timeout_seconds'] = 40
        self.config.write_text(json.dumps(config))
        result = self.start('deepseek')
        self.assertEqual(result['status'], 'queued', result)
        directory = self.manager.root()/result['id']
        expert.work(directory)
        self.assertEqual(len(provider.requests), 8)
        for request in provider.requests:
            self.assertEqual(request['path'], '/v1/responses')
            self.assertEqual(request['body']['model'], 'local-mock-model')
            self.assertEqual({tool.get('name',tool.get('type')) for tool in request['body'].get('tools',[])},
                             {'mcp__vic__'+name for name in ('expert_read','diagnostic_catalog','diagnostic_read','diagnostic_compute','diagnostic_reference')})
        self.assert_native_deepseek_evidence(directory)

    def assert_native_deepseek_evidence(self, directory):
        # Check the real CLI read chain, authorization rejection, report and raw usage; fixtures do not assess hydrological quality.
        state = self.manager.status(directory.name, 'conversation-a', True)
        self.assertEqual(state['status'], 'complete', state)
        self.assertTrue(state['usage']['available'])
        self.assertIsNone(state['actual_cost'])
        self.assertEqual(state['diagnostic_quality'], 'not_evaluated')
        reads = [json.loads(line) for line in (directory/'reads.jsonl').read_text().splitlines()]
        self.assertEqual({(item['kind'],item['path']) for item in reads},
            {('knowledge','SKILL.md'), ('knowledge','references/mechanism.md'), ('evidence','run.json')})
        self.assertEqual(len(reads), 3)
        events = [json.loads(line) for line in (directory/'stdout.jsonl').read_text().splitlines()]
        errors = [event for event in events if 'Path is not in this diagnostic snapshot' in json.dumps(event)]
        self.assertGreaterEqual(len(errors), 4, events)

    def native_reader(self, harness, executable, forbidden_reads=()):
        # The real CLI connects only to a loopback fake service; all answers and usage are fixture data.
        requests = []
        reads = [('knowledge','SKILL.md'), ('knowledge','references/mechanism.md'), ('evidence','run.json')] + list(forbidden_reads)
        report = '当前资料不足以判断，应先补齐可比证据。'
        report += '\n[knowledge:references/mechanism.md] [evidence:run.json]'

        class Provider(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                query = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                names = [tool.get('function', tool).get('name') for tool in query.get('tools', [])]
                name = next((name for name in names if name and name.endswith('expert_read')), None)
                index = sum(any(tool.get('function',tool).get('name','').endswith('expert_read')
                    for tool in request.get('tools',[])) for request in requests)
                requests.append(query)
                forbidden_probe = harness == 'opencode' and index == 0
                read_index = index - 1 if harness == 'opencode' else index
                invoke = name is not None and (forbidden_probe or 0 <= read_index < len(reads))
                arguments = {}
                if invoke:
                    arguments = {'id':'forbidden-diagnostic-skill'} if forbidden_probe else dict(zip(('kind','path'), reads[read_index]))
                if forbidden_probe:
                    name = 'skill'
                call_id = 'read_'+str(index)
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                self.send_header('Connection', 'close')
                self.end_headers()
                if harness == 'claude':
                    events = [
                        ('message_start', {'type':'message_start','message':{'id':call_id,'type':'message',
                            'role':'assistant','model':query['model'],'content':[], 'stop_reason':None,
                            'stop_sequence':None,'usage':{'input_tokens':10,'output_tokens':0}}}),
                        ('content_block_start', {'type':'content_block_start','index':0,'content_block':
                            {'type':'tool_use','id':call_id,'name':name,'input':{}} if invoke else {'type':'text','text':''}}),
                        ('content_block_delta', {'type':'content_block_delta','index':0,'delta':
                            {'type':'input_json_delta','partial_json':json.dumps(arguments)} if invoke else {'type':'text_delta','text':report}}),
                        ('content_block_stop', {'type':'content_block_stop','index':0}),
                        ('message_delta', {'type':'message_delta','delta':{'stop_reason':'tool_use' if invoke else 'end_turn',
                            'stop_sequence':None},'usage':{'output_tokens':10}}),
                        ('message_stop', {'type':'message_stop'})]
                    for kind, event in events:
                        self.wfile.write(('event: '+kind+'\ndata: '+json.dumps(event)+'\n\n').encode())
                else:
                    delta = {'role':'assistant', 'tool_calls':[{'index':0,'id':call_id,'type':'function',
                             'function':{'name':name,'arguments':json.dumps(arguments)}}]} if invoke else {'role':'assistant','content':report}
                    for content, finish in [(delta,None), ({},'tool_calls' if invoke else 'stop')]:
                        event = {'id':call_id,'object':'chat.completion.chunk','created':1,'model':query['model'],
                                 'choices':[{'index':0,'delta':content,'finish_reason':finish}],
                                 'usage':{'prompt_tokens':10,'completion_tokens':10,'total_tokens':20}}
                        self.wfile.write(('data: '+json.dumps(event)+'\n\n').encode())
                    self.wfile.write(b'data: [DONE]\n\n')
                self.wfile.flush()
                self.close_connection = True

        provider = http.server.ThreadingHTTPServer(('127.0.0.1',0), Provider)
        threading.Thread(target=provider.serve_forever, daemon=True).start()
        self.addCleanup(provider.server_close)
        self.addCleanup(provider.shutdown)
        self.profile_file.write_text(f'model="local-mock-model"\nbase_url="http://127.0.0.1:{provider.server_port}/v1"\napi_key="local-native-test-key"\n')
        config = json.loads(self.config.read_text())
        config['profiles'][harness].update(executable=executable,
            protocol='anthropic' if harness=='claude' else 'chat_completions')
        config['harness_timeout_seconds'] = 30
        self.config.write_text(json.dumps(config))
        if harness == 'opencode':
            forbidden = self.project/'.opencode/skills/forbidden-diagnostic-skill'
            forbidden.mkdir(parents=True)
            (forbidden/'SKILL.md').write_text('---\nname: forbidden-diagnostic-skill\ndescription: outside the frozen evidence\n---\nPRIVATE_SKILL_MUST_NOT_BE_READ')
        result = self.start(harness)
        self.assertEqual(result['status'], 'queued', result)
        expert.work(self.manager.root()/result['id'])
        state = self.manager.status(result['id'])
        self.assertEqual(state['status'], 'complete', state)
        self.assertTrue(state['usage']['available'])
        self.assertGreaterEqual(len(requests), 4)
        for request in requests:
            names = [tool.get('function',tool).get('name') for tool in request.get('tools',[])]
            self.assertEqual(request['model'], 'local-mock-model')
            if not names:
                continue
            prefix = 'vic_' if harness == 'opencode' else 'mcp__vic__'
            allowed = {prefix + name for name in ('expert_read','diagnostic_catalog','diagnostic_read','diagnostic_compute','diagnostic_reference')}
            if harness == 'opencode':
                allowed.add('skill')
            self.assertFalse(set(names)-allowed, names)
            self.assertTrue(any(name.endswith('expert_read') for name in names), names)
        if harness == 'opencode':
            events = (self.manager.root()/result['id']/'stdout.jsonl').read_text()
            probes = [json.loads(line)['part'] for line in events.splitlines()
                      if json.loads(line).get('part',{}).get('tool') == 'skill']
            self.assertTrue(probes)
            self.assertTrue(all(part['state']['status'] == 'error' for part in probes), probes)
            self.assertNotIn('PRIVATE_SKILL_MUST_NOT_BE_READ', json.dumps(requests)+events)
        return self.manager.root()/result['id'], requests

    def test_web_tools_bind_run_and_do_not_launch_on_status_queries(self):
        from backend import workflow
        from types import SimpleNamespace
        controller = workflow.BasinWorkflow(SimpleNamespace(), self.project/'cache')
        context = {'basin':{'comid':123}, 'draft':{'basin':{'comid':123}, 'purpose':'engineering',
                   'period':{'start':'2000-01-01','end':'2000-01-02'}},
                   '_expert_binding':self.bound, '_expert_context_id':'conversation-a', '_expert_request_id':'q1'}
        record = dict(self.record, contract=workflow.contract(context), expert_context_id='conversation-a', expert_binding=self.bound)
        path = controller.root/self.record['id']/'record.json'
        path.parent.mkdir()
        output_temp=tempfile.TemporaryDirectory()
        self.addCleanup(output_temp.cleanup)
        output=Path(output_temp.name)/('wb_123_'+record['id'][:12])
        config=dict(output_dir=str(output/'inputs'),request={'task_id':output.name,'basin':{'comid':123},'output_root':str(output/'tasks')})
        config_path=path.parent/'input-prep.json'
        config_path.write_text(json.dumps(config))
        record.update(config=str(config_path),config_hash=workflow.fingerprint(config),
                      output_dir=str(output),task_dir=str(output/'tasks'/output.name))
        path.write_text(json.dumps(record))
        original = expert.ExpertDiagnostics.start
        def without_process(manager,*args,**kwargs):
            return original(manager,*args,**kwargs,launch=False)
        with patch.object(workflow,'PROJECT',self.project), patch.object(expert.ExpertDiagnostics,'start',without_process):
            result = controller.call('expert_diagnosis_start',{'run_id':self.record['id'],'question':'Explain.'},context)
        with patch.object(workflow,'PROJECT',self.project), patch.object(expert.ExpertDiagnostics,'start',side_effect=AssertionError('No inference on query')):
            for _ in range(2):
                state=controller.call('expert_diagnosis_status',{'diagnosis_id':result['id']},context)
                self.assertEqual(state['id'],result['id'])
            changed=dict(context,_expert_context_id='different-conversation')
            with self.assertRaises(ValueError):
                controller.call('expert_diagnosis_status',{'diagnosis_id':result['id']},changed)

    def test_api_resource_identity_and_snapshot_tampering(self):
        self.profile_file.write_text(self.profile_file.read_text()+'api_resource_id="resource-fixture"\n')
        result=self.start()
        self.assertEqual(result['binding']['api_resource_id'],'resource-fixture')
        directory=self.manager.root()/result['id']
        (directory/'evidence.json').write_text('{}')
        expert.work(directory,lambda *args:self.fail('Changed evidence must block before inference'))
        self.assertEqual(self.manager.status(result['id'])['status'],'failed')

    def test_old_candidates_and_other_run_evidence_are_not_followed(self):
        task=self.project/'task';task.mkdir()
        other=self.project/'other';other.mkdir()
        history=task/'old.json';history.write_text('{"error":"physical constraint invalid"}')
        foreign=other/'report.json';foreign.write_text('{"error":"physical constraint invalid"}')
        (task/'state.json').write_text(json.dumps({'history':[{'path':str(history)}], 'report':str(foreign)}))
        evidence=expert.snapshot_evidence(dict(self.record,task_dir=str(task)),'workflow')
        sources=[entry['source'] for entry in evidence['files'].values()]
        self.assertNotIn(str(history),sources)
        self.assertNotIn(str(foreign),sources)
        self.assertFalse(expert.decision(evidence)['trigger'])

    def test_existing_tfallback_log_is_a_supported_physical_signal(self):
        task=self.project/'task';task.mkdir()
        log=task/'stderr.log';log.write_text('WARNING: TFALLBACK applied to a model cell\n')
        (task/'state.json').write_text(json.dumps({'log':str(log)}))
        evidence=expert.snapshot_evidence(dict(self.record,task_dir=str(task),status='failed'),'workflow')
        self.assertTrue(expert.decision(evidence)['trigger'])

    def test_diagnosis_id_is_not_attached_as_a_numerical_run(self):
        from types import SimpleNamespace
        frontend = Path(__file__).resolve().parents[2] / 'frontend'
        if not frontend.is_dir():
            self.skipTest('The optional web workbench is absent')
        with patch.object(sys, 'path', [str(frontend), *sys.path]):
            from conversations import RecordWorkflow
        attached=[]
        owner=SimpleNamespace(lock=threading.RLock(), job=lambda identifier:None, workflow_calls={},
            app=SimpleNamespace(workflow=SimpleNamespace(call=lambda *args:{'id':'d'*32,'status':'queued'})),
            attach_run=lambda *args:attached.append(args))
        result=RecordWorkflow(owner,'conversation-a').call('expert_diagnosis_start',{'question':'Explain.'},{'job_id':'conversation-a'})
        self.assertEqual(result['id'],'d'*32)
        self.assertEqual(attached,[])


if __name__ == '__main__':
    unittest.main()
