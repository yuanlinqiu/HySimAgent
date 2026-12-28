"""The public router must reject retired workflows before reading inputs or writing output."""
import io
import unittest
from contextlib import redirect_stderr

from rvic_route_prep.cli import _parser


class RetiredStationCommandsTests(unittest.TestCase):
    def test_station_tools_are_not_public_subcommands(self):
        parser = _parser()
        for command in ('custom-station-check', 'custom-basin-delineate', 'custom-basin-build', 'custom-merit-parameters'):
            with self.subTest(command=command), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as rejected:
                parser.parse_args([command])
            self.assertEqual(rejected.exception.code, 2)
            self.assertNotIn(command, parser.format_help())
