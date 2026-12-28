"""Protect the shared queue and execution limit used by global batches."""
from pathlib import Path
import unittest
from unittest.mock import patch

from backend.workflow import BasinWorkflow


class GlobalCapacityTests(unittest.TestCase):
    @patch("backend.workflow.executor_alive", side_effect=lambda record, path: record["running"])
    @patch("backend.workflow.read")
    def test_tenth_run_can_enter_but_eleventh_cannot(self, read, _executor_alive):
        workflow = BasinWorkflow.__new__(BasinWorkflow)
        records = [Path(str(index)) for index in range(11)]
        workflow._record_paths = lambda: records
        workflow._starting = lambda record: record["queued"]

        # An occupied slot can be a queued dispatch or an active execution.
        for occupied in (9, 10):
            with self.subTest(occupied=occupied):
                read.side_effect = lambda path: {
                    "running": int(path.name) < 5,
                    "queued": 5 <= int(path.name) < occupied,
                }
                if occupied == 9:
                    workflow._check_capacity(records[-1])
                else:
                    with self.assertRaisesRegex(ValueError, "10"):
                        workflow._check_capacity(records[-1])
