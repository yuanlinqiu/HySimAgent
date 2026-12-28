"""Historical task archive migration through the normal result consumers."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json
import tempfile
import time
import unittest

from backend.codex_bridge import write_private
from backend.run_evidence import accepted_analysis, historical_output
from backend.workflow import BasinWorkflow, fingerprint
from frontend.run_configuration import configuration_view
from frontend.run_details import artifact, report_summary
from scripts.diagnostics.task_archive_migration import cutover, digest, inventory, rollback, stage, verify


class HistoricalArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.path = Path(self.temporary.name)
        self.new = self.path/'results/runs'
        self.workflow = BasinWorkflow(None, self.path/'runtime', archive_root=self.new)
        self.run_id = 'a'*32
        self.task_name = f'wb_17042505_{self.run_id[:12]}'
        self.model = self.path/'old'/self.task_name
        self.task = self.model/'tasks'/self.task_name
        self.control = self.workflow.root/self.run_id
        self.attempt = 'f'*12
        self.period = {'start': '2000-01-01', 'end': '2000-01-01'}
        config = dict(output_dir=str(self.model/'inputs'), request=dict(
            task_id=self.task_name, output_root=str(self.model/'tasks'), basin={'comid': 17042505}))
        write_private(self.control/'input-prep.json', config)
        self.record = dict(id=self.run_id, key='frozen', settings_hash='previous-settings',
                           config_hash=fingerprint(config), status='completed', stage='complete',
                           finished=time.time(), started=time.time() - 10, attempt=self.attempt,
                           output_dir=str(self.model), task_dir=str(self.task),
                           config=str(self.control/'input-prep.json'),
                           contract={'purpose': 'engineering', 'comid': 17042505, 'period': self.period})
        write_private(self.control/'record.json', self.record)
        write_private(self.control/'attempts'/self.attempt/'delivery.json', {'summary': 'verified'})
        self.write_products()

    @staticmethod
    def metadata(path):
        return dict(size=path.stat().st_size, mtime_ns=path.stat().st_mtime_ns, sha256=digest(path))

    def write_products(self):
        self.simulation = self.task/'stages/simulation/reviewed'
        products = self.simulation/'analysis'
        products.mkdir(parents=True)
        self.report = products/'report.json'
        self.flow = products/'streamflow.csv'
        self.flow.write_text('date,Station\n2000-01-01,4\n', encoding='utf-8')
        write_private(self.report, dict(self.period, units='m3/s', stations=['Station'], streamflow=[]))
        write_private(self.simulation/'status.json', {'status': 'complete', 'report': str(self.report)})
        write_private(self.simulation/'manifest.json', {'stages': {'analysis': {'status': 'complete', 'outputs': {
            'report': str(self.report), 'files': [str(self.report), str(self.flow)]}}}})
        globalfile = self.simulation/'global.txt'
        globalfile.write_text('MODEL_STEPS_PER_DAY 4\n', encoding='utf-8')
        config = self.simulation/'configuration_evidence.json'
        write_private(config, {'schema_version': 1, 'simulation_run': str(self.simulation), 'stages': {'vic': {
            'mode': 'model', 'files': {'vic_global': [dict(path=str(globalfile), fingerprint=self.metadata(globalfile))]}}}})
        outputs = dict(run_dir=str(self.simulation), status=str(self.simulation/'status.json'), report=str(self.report),
                       configuration_evidence=str(config), configuration_evidence_sha256=digest(config))
        write_private(self.task/'state.json', {'status': 'complete', 'stages': {'simulation': {
            'status': 'complete', 'outputs': outputs,
            'artifacts': {str(path): self.metadata(path) for path in (self.report, config)}}}})
        self.link = self.model/'internal-flow-link'
        self.link.symlink_to(self.flow)

    def write_subject(self, wrapped=False):
        subject = self.new.parent/'experiments/frozen'
        subject.mkdir(parents=True)
        receipt = dict(id=self.run_id, evidence={'record': str(self.control/'record.json')})
        if wrapped:
            write_private(subject/'telemetry'/f'{self.run_id}.result.json', {'response': receipt})
        else:
            write_private(subject/'outcome.json', receipt)
        (subject/'prompt.md').write_text('run input', encoding='utf-8')
        write_private(subject/'agent/native_home/session.json', {'secret': 'sentinel'})
        write_private(subject/'agent/execution.local.json', {'settings': 'sentinel'})
        write_private(subject/'agent/reply.json', {'message': 'bound'})
        return subject

    def test_copy_and_take_after_source_unavailable(self):
        app = SimpleNamespace(workflow=self.workflow)
        subject = self.write_subject()
        original_record = (self.control/'record.json').read_bytes()
        source_state = (self.task/'state.json').read_bytes()
        self.assertEqual(self.workflow.result(self.run_id)['acceptance_status'], 'accepted')
        original_files = accepted_analysis(self.workflow, self.run_id)[3]
        flow_id = next(key for key, value in original_files.items() if value == self.flow)
        stage(self.workflow, self.run_id, subject)
        self.assertEqual(verify(self.workflow, self.run_id)[3], 'accepted')
        self.assertIsNone(historical_output(self.workflow, self.control/'record.json', self.record))
        self.assertEqual(cutover(self.workflow, self.run_id)['decision'], 'switched')
        archived_task = self.new/self.run_id
        archived_output = archived_task/self.model.name
        archived_controls = archived_task/'control'/self.run_id
        self.assertEqual(original_record, (archived_controls/'record.json').read_bytes())
        self.assertEqual(source_state, (archived_output/self.task.relative_to(self.model)/'state.json').read_bytes())
        self.assertEqual((archived_controls/'experiment/prompt.md').read_text(), 'run input')
        self.assertTrue((archived_controls/'experiment/agent/reply.json').is_file())
        self.assertFalse((archived_controls/'experiment/agent/native_home').exists())
        self.assertFalse((archived_controls/'experiment/agent/execution.local.json').exists())

        backup = self.model.with_name('original-offline')
        self.model.rename(backup)
        try:
            summary = self.workflow.result(self.run_id)
            self.assertEqual(summary['acceptance_status'], 'accepted')
            self.assertEqual(Path(summary['evidence']['record']), archived_controls/'record.json')
            self.assertTrue(Path(summary['evidence']['task_state']).is_relative_to(archived_output))
            self.assertTrue(Path(summary['evidence']['analysis_report']).is_relative_to(archived_output))
            location, _, name = artifact(app, self.run_id, flow_id)
            self.assertEqual((location.parent, name), (archived_output/self.flow.parent.relative_to(self.model), 'streamflow.csv'))
            self.assertEqual(location.read_text(), 'date,Station\n2000-01-01,4\n')
            self.assertEqual((archived_output/self.link.name).read_text(), location.read_text())
            self.assertEqual(report_summary(app, self.run_id)['units'], 'm3/s')
            settings = configuration_view(app, self.run_id, 'vic')
            file_id = settings['sources']['simulation']['files'][0]['file_id']
            self.assertEqual(configuration_view(app, self.run_id, 'vic', file_id)['settings'],
                             {'MODEL_STEPS_PER_DAY': ['4']})
        finally:
            backup.rename(self.model)
        self.assertEqual(rollback(self.workflow, self.run_id)['decision'], 'rolled_back')
        self.assertEqual(artifact(app, self.run_id, flow_id)[0], self.flow)

    def test_calibration_best_replay_links_are_local_after_cutover(self):
        work = self.task/'stages/calibration/work'
        work.mkdir(parents=True)
        linked = work/'best/simulation'
        linked.parent.mkdir()
        linked.symlink_to(self.simulation, target_is_directory=True)
        report = work/'independent_acceptance.json'
        write_private(report, dict(
            status='passed', validation_used_for_selection=False, simulation_run=str(linked),
            full_trial=str(linked.parent),
            full_products={'analysis': {str(path): digest(path) for path in (self.flow, self.report)}},
            periods={name: {'pairs': 1, 'metrics': {}} for name in ('calibration', 'validation')},
        ))
        write_private(work/'best/manifest.json', dict(
            status='verified', full_trial=str(linked.parent), acceptance_sha256=digest(report)))
        outputs = dict(outcome='calibration', report=str(report), best_simulation=str(linked), run_dir=str(work))
        write_private(self.task/'state.json', {'status': 'complete', 'stages': {'calibration': {
            'status': 'complete', 'outputs': outputs, 'artifacts': {str(report): self.metadata(report)}}}})
        write_private(self.control/'record.json', dict(self.record, contract=dict(
            self.record['contract'], purpose='calibration')))
        self.assertEqual(self.workflow.result(self.run_id)['acceptance_status'], 'accepted')
        stage(self.workflow, self.run_id)
        cutover(self.workflow, self.run_id)
        self.model.rename(self.model.with_name('original-offline'))
        summary = self.workflow.result(self.run_id)
        self.assertEqual(summary['acceptance_status'], 'accepted')
        copied = Path(summary['evidence']['calibration_report'])
        self.assertTrue(copied.is_relative_to(self.new/self.run_id))
        app = SimpleNamespace(workflow=self.workflow)
        self.assertEqual(report_summary(app, self.run_id)['source_stage'], 'calibration')

    def test_rollback_when_archive_unavailable(self):
        stage(self.workflow, self.run_id)
        cutover(self.workflow, self.run_id)
        archived_output = self.new/self.run_id/self.model.name
        archived_output.rename(archived_output.with_name('unavailable'))
        result = rollback(self.workflow, self.run_id)
        self.assertEqual(result['decision'], 'rolled_back')
        self.assertTrue(Path(result['preserved_marker']).is_file())
        self.assertEqual(self.workflow.result(self.run_id)['acceptance_status'], 'accepted')

    def test_staging_refuses_an_archive_control_link(self):
        task = self.workflow.archive.reserve(logical_task_id=self.run_id)
        other = self.path/'unrelated'
        other.mkdir()
        (task/'control').symlink_to(other, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'another task'):
            stage(self.workflow, self.run_id)
        self.assertEqual(list(other.iterdir()), [])
        self.assertFalse((task/self.model.name).exists())

    def test_tampered_copy_blocks_cutover(self):
        stage(self.workflow, self.run_id)
        copy = self.new/self.run_id/self.model.name/self.report.relative_to(self.model)
        copy.write_text(json.dumps({'status': 'new'}), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'migration manifest'):
            cutover(self.workflow, self.run_id)
        self.assertFalse((self.control/'legacy-archive.json').exists())
        self.assertEqual(self.workflow.result(self.run_id)['acceptance_status'], 'accepted')

    def test_failed_and_cancelled_queued_for_inventory_only_when_not_resumable(self):
        for status in ('failed', 'cancelled'):
            with self.subTest(status=status):
                write_private(self.control/'record.json', dict(self.record, status=status))
                content = {'status': status, 'active_executor': False, 'can_resume': True}
                with patch.object(self.workflow, 'status', return_value=content):
                    self.assertEqual(list(inventory(self.workflow))[0]['decision'], 'active_or_resumable')
                    with self.assertRaises(ValueError):
                        stage(self.workflow, self.run_id)
                self.assertEqual(list(inventory(self.workflow))[0]['decision'], 'eligible')

    def test_late_delivery_blocks_stale_cutover_and_can_be_restaged(self):
        original = self.without_delivery()
        stage(self.workflow, self.run_id)
        def verify_then_deliver(*args, **kwargs):
            result = verify(*args, **kwargs)
            self.workflow.mark_delivered(self.run_id, 'late before switch')
            return result
        with patch('scripts.diagnostics.task_archive_migration.verify', side_effect=verify_then_deliver):
            with self.assertRaisesRegex(ValueError, 'P5 receipt changed.*Run stage and verify again'):
                cutover(self.workflow, self.run_id)
        self.assertFalse((self.control/'legacy-archive.json').exists())
        self.assertTrue(original.is_file())
        self.assertEqual(stage(self.workflow, self.run_id)['decision'], 'restaged')
        cutover(self.workflow, self.run_id)
        self.assertEqual(self.workflow.summary(self.run_id)['agent_delivery_status'], 'delivered')
        self.assertEqual(self.archive_control()/'attempts'/self.attempt/'delivery.json',
                         self.workflow._delivery_path(self.run_id, self.attempt))
        self.assertEqual(self.workflow._delivery_path(self.run_id, self.attempt).read_bytes(), original.read_bytes())

    def test_rollback_preserves_canonical_only_delivery(self):
        original = self.without_delivery()
        stage(self.workflow, self.run_id)
        cutover(self.workflow, self.run_id)
        self.workflow.mark_delivered(self.run_id, 'late after switch')
        canonical = self.workflow._delivery_path(self.run_id, self.attempt)
        self.assertFalse(original.exists())
        raw = canonical.read_bytes()
        rollback(self.workflow, self.run_id)
        self.assertEqual(original.read_bytes(), raw)
        self.assertEqual(canonical.read_bytes(), raw)
        self.assertEqual(self.workflow.summary(self.run_id)['agent_delivery_status'], 'delivered')

    def test_rollback_stops_on_a_conflicting_receipt(self):
        original = self.without_delivery()
        stage(self.workflow, self.run_id)
        cutover(self.workflow, self.run_id)
        self.workflow.mark_delivered(self.run_id, 'canonical')
        write_private(original, {'summary': 'conflicting existing original'})
        raw = original.read_bytes()
        with self.assertRaisesRegex(ValueError, 'old and new P5 receipts conflict'):
            rollback(self.workflow, self.run_id)
        self.assertTrue((self.control/'legacy-archive.json').exists())
        self.assertEqual(original.read_bytes(), raw)

    def test_restage_recovers_when_only_numeric_tree_was_published(self):
        stage(self.workflow, self.run_id)
        control = self.archive_control()
        task = self.new/self.run_id
        temporary = task/'.migration-interrupted'
        temporary.mkdir()
        control.rename(temporary/'control')
        self.assertEqual(stage(self.workflow, self.run_id)['decision'], 'restaged')
        self.assertTrue((control/'migration.json').is_file())
        self.assertEqual(verify(self.workflow, self.run_id)[3], 'accepted')

    def archive_control(self):
        return self.new/self.run_id/'control'/self.run_id

    def without_delivery(self):
        path = self.control/'attempts'/self.attempt/'delivery.json'
        path.unlink()
        return path

    def test_legacy_wrapped_subject_receipt(self):
        stage(self.workflow, self.run_id, self.write_subject(wrapped=True))
        self.assertEqual(verify(self.workflow, self.run_id)[3], 'accepted')


if __name__ == '__main__':
    unittest.main()
