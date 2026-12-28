"""Offline batch spatial-review tests using real drafts, spatial records and operator receipts."""
from copy import deepcopy
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from backend.batch_spatial_review import confirm_review, create_review, main
from backend.modeling_requests import ModelingRequests
from backend.spatial import SpatialService
from backend.stations import manifest_identity, reference_area_comparison
from backend.workflow import BasinWorkflow


class BatchSpatialReviewTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.operator = self.root / 'operator'
        self.operator.mkdir(mode=0o700)
        self.requests = ModelingRequests(self.root / 'runtime')
        self.settings = {'enabled': True}
        self.config = self.root / 'workflow.json'
        self.config.write_text(json.dumps(self.settings), encoding='utf-8')
        store = SimpleNamespace(config={}, cache=self.root / 'runtime')
        self.spatial = SpatialService(store, self.config)
        # Published spatial records bind real paths, hashes and drafts; fixtures replace raw basin raster checks.
        verify = patch('backend.spatial.verify_report_proof')
        verify.start()
        self.addCleanup(verify.stop)

    def ready(self, station_id, *, delineated_area=104, historical_d8=False):
        values = dict(task_name='测试站点', purpose='engineering', period={'start': '2000-01-01', 'end': '2000-01-03'},
                      space=dict(grdc_station_id=station_id, name='', extraction_mode='merit', outlet_mode='point',
                                 snap_radius_m=5000, minimum_channel_area_km2=1))
        if historical_d8:
            values['space']['extraction_mode'] = 'd8'
            # Simulate a draft registered by an older version.
            with patch('backend.modeling_requests.check_draft', return_value=([], [])):
                state = self.requests.draft(values)
        else:
            state = self.requests.draft(values)
        identity = hashlib.md5(station_id.encode()).hexdigest()
        record_dir = self.spatial.root / identity
        record_dir.mkdir(parents=True)
        figure = record_dir / 'spatial-review.png'
        figure.write_bytes(b'fixture map for ' + station_id.encode())
        outlet = dict(grdc_station_id=station_id, requested=[110, 32],
                      outlet=dict(longitude=110.01, latitude=32.01), snap_distance_m=1210)
        if historical_d8:
            outlet['extraction_mode'] = 'd8'
        else:
            outlet.update(extraction_mode='merit', model_domain={'comid': 43000001})
        area = reference_area_comparison(100, delineated_area)
        report = dict(station=outlet, comid=43000001, station_area_km2=delineated_area, merit_parent_area_km2=110,
                      reference_area_comparison=area)
        evidence = self.spatial._save(record_dir, 'evidence.json', dict(status='prepared', report=report,
            selection={'grdc_station_id': station_id}, reference_area={'value_km2': 100},
            figure={'path': str(figure), 'sha256': manifest_identity(figure)},
            settings_sha256=manifest_identity(self.config)))
        self.requests._save_review(state, dict(evidence, evidence_id=identity))
        return dict(station_id=station_id, draft_id=state['draft_id'], evidence_id=identity)

    def awaiting_choice(self, entry):
        state = self.requests.get(entry['draft_id'])
        candidate_dir = self.spatial.root / ('a' * 32)
        candidate_dir.mkdir()
        candidates = self.spatial._save(candidate_dir, 'candidates.json',
            dict(selection=dict(grdc_station_id=entry['station_id'], requested=[110, 32]),
                 reference_area={'value_km2': 102},
                 candidates=[dict(candidate_id='reach-43000001', comid=43000001)]))
        review_dir = self.spatial.root / ('b' * 32)
        review_dir.mkdir()
        figure = review_dir / 'native-candidates.png'
        figure.write_bytes(b'fixture candidate map')
        self.spatial._save(review_dir, 'review.json', dict(status='needs_review',
            candidate_set_id=candidate_dir.name, candidate_set_digest=candidates['digest'], extraction_job_id=None,
            candidate_id='reach-43000001', settings_sha256=manifest_identity(self.config),
            figure=dict(path=str(figure), sha256=manifest_identity(figure)),
            candidates=[dict(candidate_id='D2', longitude=110.02, latitude=32, distance_m=2300, upstream_area_km2=101)]))
        self.requests._save_review(state, dict(review_id=review_dir.name))
        return dict(station_id=entry['station_id'], draft_id=entry['draft_id'], review_id=review_dir.name)

    def snapshot(self, *entries):
        return create_review(self.requests, self.spatial, self.settings, self.operator, list(entries))

    def approval(self, review, stations, *, message_id='message-1'):
        return dict(review_id=review['review_id'], review_digest=review['review_digest'],
                    source='本批真人复核会话', message_id=message_id, message='确认列出的站点出口及配置。',
                    station_ids=stations)

    def apply(self, approval):
        return confirm_review(self.requests, self.spatial, self.settings, self.operator, approval)

    def path(self, entry):
        return self.requests.confirmed_path(self.requests.get(entry['draft_id']))

    def test_five_station_snapshot_supports_partial_approval_and_is_idempotent(self):
        first, second, third, fourth = [self.ready(str(index)) for index in range(1, 5)]
        candidate = self.awaiting_choice(third)
        review = self.snapshot(first, second, candidate, {'station_id': '5'},
                               {key: value for key, value in fourth.items() if key != 'evidence_id'})
        self.assertEqual([row['status'] for row in review['stations']],
                         ['ready', 'ready', 'needs_review', 'awaiting_draft', 'awaiting_evidence'])
        text = Path(review['review_path']).read_text(encoding='utf-8')
        self.assertIn('43000001', text)
        self.assertIn('4.00%', text)
        self.assertIn('D2', text)
        self.assertIn('[Review figure](1.png)', text)
        self.assertIn('1 configuration at the reviewed revision', text)
        self.assertIn('"snap_radius_m": 5000', text)
        with self.assertRaisesRegex(ValueError, 'Only distinct GRDC station IDs that are ready for confirmation'):
            self.apply(self.approval(review, ['1', '3']))
        self.assertFalse(self.path(first).exists())
        authorization = self.approval(review, ['2'])
        result = self.apply(authorization)
        self.assertEqual(result['status'], 'confirmed')
        self.assertEqual([row['station_id'] for row in result['confirmations']], ['2'])
        self.assertFalse(self.path(first).exists())
        self.assertEqual(json.loads(self.path(second).read_text())['authorization'], authorization['message'])
        self.assertEqual(self.apply(authorization), result)
        self.assertFalse((self.requests.root.parent / 'workflows').exists())

    def test_batch_excludes_previous_d8_domain_and_final_area_warning_from_approval(self):
        d8 = self.ready('1', historical_d8=True)
        outside = self.ready('2', delineated_area=128)
        review = self.snapshot(d8, outside)
        self.assertEqual([r['status'] for r in review['stations']], ['needs_new_extraction']*2)
        self.assertIn('MERIT', review['stations'][0]['reason'])
        self.assertIn('station drainage area', review['stations'][1]['reason'])
        for entry in (d8, outside):
            with self.assertRaises(ValueError):
                self.apply(self.approval(review, [entry['station_id']]))
            self.assertFalse(self.path(entry).exists())

    def test_changed_draft_prevents_all_selected_writes_even_if_other_is_ready(self):
        first, second = self.ready('1'), self.ready('2')
        review = self.snapshot(first, second)
        state = self.requests.get(second['draft_id'])
        values = deepcopy(state['values'])
        values['task_name'] = '复核图展示后修订'
        self.requests.draft(values, draft_id=second['draft_id'], previous_revision=state['revision'])
        with self.assertRaisesRegex(ValueError, 'draft has changed'):
            self.apply(self.approval(review, ['1', '2']))
        self.assertFalse(self.path(first).exists())
        self.assertFalse(self.path(second).exists())

    def test_message_cannot_cross_review_scope_or_be_reapplied_with_other_stations(self):
        first, second = self.ready('1'), self.ready('2')
        first_review = self.snapshot(first)
        second_review = self.snapshot(first, second)
        approval = self.approval(first_review, ['1'])
        with self.assertRaisesRegex(ValueError, 'review ID and digest'):
            self.apply(dict(approval, review_id=second_review['review_id']))
        self.apply(approval)
        with self.assertRaisesRegex(ValueError, 'user message has already been used for another review scope'):
            self.apply(self.approval(second_review, ['2']))
        self.assertFalse(self.path(second).exists())

    def test_copied_and_source_figure_tampering_block_approval(self):
        first = self.ready('1')
        review = self.snapshot(first)
        copied = self.operator / review['review_id'] / '1.png'
        original = copied.read_bytes()
        copied.write_bytes(b'altered copy')
        with self.assertRaisesRegex(ValueError, 'Review artifact content has changed'):
            self.apply(self.approval(review, ['1']))
        copied.write_bytes(original)
        source = self.spatial.root / first['evidence_id'] / 'spatial-review.png'
        source.write_bytes(b'altered original')
        with self.assertRaisesRegex(ValueError, 'spatial review map changed'):
            self.apply(self.approval(review, ['1']))
        self.assertFalse(self.path(first).exists())

    def test_partial_io_failure_preserves_receipt_and_can_resume_same_message(self):
        first, second = self.ready('1'), self.ready('2')
        approval = self.approval(self.snapshot(first, second), ['1', '2'])
        save = self.requests._save_confirmation

        def write(state, confirmed):
            if state['draft_id'] == second['draft_id']:
                raise OSError('fixture storage failure')
            return save(state, confirmed)

        with patch.object(self.requests, '_save_confirmation', side_effect=write):
            result = self.apply(approval)
        self.assertEqual(result['status'], 'incomplete')
        self.assertEqual([row['station_id'] for row in result['confirmations']], ['1'])
        self.assertEqual(result['remaining_stations'], ['2'])
        self.assertFalse(self.path(second).exists())
        self.assertEqual(json.loads(Path(result['receipt_path']).read_text())['status'], 'incomplete')
        resumed = self.apply(approval)
        self.assertEqual(resumed['status'], 'confirmed')
        self.assertTrue(resumed['confirmations'][0]['preexisting'])
        self.assertTrue(self.path(second).is_file())

    def test_cli_uses_registered_workflow_and_private_operator_directory(self):
        archive_root = self.root/'runs'
        runtime = self.requests.root.parent
        self.requests.archive = BasinWorkflow(None, runtime, self.config, archive_root=archive_root)
        registry = self.root/'registration.json'
        registry.write_text(json.dumps(dict(schema_version=1, task_archive_root=str(archive_root))), encoding='utf-8')
        first = self.ready('1')
        station_file = self.operator / 'stations.json'
        station_file.write_text(json.dumps([first]), encoding='utf-8')
        args = ['--registration', str(registry), '--runtime', str(runtime), '--workflow-config', str(self.config),
                '--operator-dir', str(self.operator)]
        with patch('backend.batch_spatial_review._spatial', return_value=self.spatial):
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(main(args + ['create', '--input', str(station_file)]), 0)
            snapshot = json.loads(output.getvalue())
            approval_file = self.operator / 'user-message.json'
            approval_file.write_text(json.dumps(self.approval(snapshot, ['1'])), encoding='utf-8')
            outside = self.root / 'unsafe-approval.json'
            outside.write_bytes(approval_file.read_bytes())
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(main(args + ['confirm', '--input', str(outside)]), 2)
            self.assertIn('dedicated directory', json.loads(output.getvalue())['detail'])
            self.assertFalse(self.path(first).exists())
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(main(args + ['confirm', '--input', str(approval_file)]), 0)
            self.assertEqual(json.loads(output.getvalue())['status'], 'confirmed')
        saved = archive_root/first['draft_id']/'requirements/confirmed/1.json'
        self.assertEqual(saved.read_bytes(), self.path(first).read_bytes())
        with self.assertRaisesRegex(ValueError, 'separate from the execution registry directory'):
            create_review(self.requests, self.spatial, self.settings, self.requests.root, [first])


if __name__ == '__main__':
    unittest.main()
