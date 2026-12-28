"""Even with the same COMID, an unregistered Run is not data owned by the current conversation."""
from types import SimpleNamespace
import unittest
from backend.diagnostic_tools import selected_record


class EvidenceOwnershipTests(unittest.TestCase):
    def setUp(self):
        self.record = dict(id='a'*32, status='completed', contract={'comid': 43042509})
        self.workflow = SimpleNamespace(get=lambda run_id: self.record)
        self.context = dict(basin={'comid': 43042509}, registered_run_ids=[])

    def test_same_basin_without_registered_run_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'does not belong to'):
            selected_record(self.workflow, self.record['id'], self.context)

    def test_explicit_registered_run_is_readable(self):
        self.context['registered_run_ids'] = [self.record['id']]
        self.assertEqual(selected_record(self.workflow, self.record['id'], self.context), self.record)

    def test_explicit_comparison_keeps_the_source_run_identity(self):
        source = selected_record(self.workflow, self.record['id'], self.context, allow_cross_basin=True)
        self.assertEqual(source['id'], self.record['id'])

    def test_cleared_run_is_rejected_even_for_explicit_comparison(self):
        self.record['status'] = 'cleared'
        with self.assertRaisesRegex(ValueError, 'artifacts have been cleared'):
            selected_record(self.workflow, self.record['id'], self.context, allow_cross_basin=True)
