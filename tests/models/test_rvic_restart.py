"""Restart serialization checks; run with the project RVIC interpreter."""
from datetime import datetime
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
try:
    import numpy as np
    from netCDF4 import Dataset, date2num
    from rvic.core.share import NcGlobals, TIMEUNITS
    from rvic.core.variables import Rvar
except ImportError as exc:
    RVIC_IMPORT_ERROR = str(exc)
else:
    RVIC_IMPORT_ERROR = None


@unittest.skipIf(RVIC_IMPORT_ERROR, 'RVIC runtime unavailable: ' + str(RVIC_IMPORT_ERROR))
class RestartWriterTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.output = Path(directory.name) / 'restart.nc'
        # Only the state consumed by write_restart is needed; no model run or
        # parameter generation is involved in these serialization tests.
        self.writer = Rvar.__new__(Rvar)
        self.writer.timestamp = datetime(2000, 1, 3, 6)
        self.writer._start_date = datetime(2000, 1, 1)
        self.writer._calendar = 'standard'
        self.writer._calendar_key = 2
        self.writer._start_ord = date2num(
            self.writer._start_date, TIMEUNITS, calendar='standard')
        self.writer.time_ord = date2num(
            self.writer.timestamp, TIMEUNITS, calendar='standard')
        self.writer._Rvar__fname_format = str(self.output)
        self.writer.file_format = 'NETCDF3_CLASSIC'
        self.writer.ncvaropts = {}
        self.writer.full_time_length = 3
        self.writer.unit_hydrograph_dt = 86400.
        self.writer.n_outlets = 2
        self.writer.outlet_y_ind = np.array([2, 3], dtype='i4')
        self.writer.outlet_x_ind = np.array([5, 6], dtype='i4')
        self.writer.outlet_decomp_ind = np.array([11, 17], dtype='i4')
        self.writer.ring = {'LIQ': np.array([[0., 1.25], [2.5, 0.], [7.75, 9.5]])}
        self.writer.RvicDomainFile = 'synthetic_domain.nc'
        self.writer.glob_atts = NcGlobals(
            title='Restart serialization test',
            RvicDomainFile=self.writer.RvicDomainFile)

    def check_roundtrip(self, history, restart, expected_width):
        path = self.writer.write_restart(history, restart)
        self.assertEqual(path, str(self.output))
        with Dataset(path) as dataset:
            self.assertEqual(dataset.data_model, self.writer.file_format)
            self.assertEqual(len(dataset.dimensions['max_chars']), expected_width)
            self.assertEqual(len(dataset.dimensions['tapes']), len(history))
            for variable, expected_names in [('locfnh', history), ('locfnhr', restart)]:
                values = dataset[variable][:]
                self.assertFalse(np.ma.getmaskarray(values).any())
                actual = [row.tobytes().rstrip(b' ').decode('utf-8') for row in values]
                self.assertEqual(actual, expected_names)
            np.testing.assert_array_equal(dataset['LIQ_ring'][:], self.writer.ring['LIQ'])
            for name in ('outlet_x_ind', 'outlet_y_ind', 'outlet_decomp_ind'):
                np.testing.assert_array_equal(dataset[name][:], getattr(self.writer, name))
            self.assertEqual(float(dataset['time'][0]), self.writer.time_ord)
            self.assertEqual(float(dataset['unit_hydrograph_dt'][:]), 86400.)

        restored = Rvar.__new__(Rvar)
        restored._calendar = 'standard'
        restored.ring = {}
        restored.unit_hydrograph_dt = self.writer.unit_hydrograph_dt
        restored.outlet_decomp_ind = self.writer.outlet_decomp_ind.copy()
        restored.RvicDomainFile = self.writer.RvicDomainFile
        restored.init_state(path, 'restart', datetime(1999, 1, 1))
        np.testing.assert_array_equal(restored.ring['LIQ'], self.writer.ring['LIQ'])
        self.assertEqual(restored.time_ord, self.writer.time_ord)

    def test_short_filenames_keep_separate_fields_and_minimum_width(self):
        self.check_roundtrip(['/tmp/history.nc'], ['/tmp/history.restart.nc'], 256)

    def test_ascii_capacity_boundaries_in_either_field(self):
        for length in (256, 257):
            for long_field in ('history', 'restart'):
                with self.subTest(length=length, long_field=long_field):
                    history = ['h' * length if long_field == 'history' else 'history.nc']
                    restart = ['r' * length if long_field == 'restart' else 'restart.nc']
                    self.check_roundtrip(history, restart, length)

    def test_width_covers_all_tapes_without_truncating_long_paths(self):
        self.check_roundtrip(
            ['history.nc', 'h' * 8192, 'other_history.nc'],
            ['r' * 4096, 'restart.nc', 'other_restart.nc'], 8192)

    def test_utf8_paths_use_encoded_byte_width(self):
        self.check_roundtrip(['/tmp/历史.nc'], ['/tmp/历史重启.nc'], 256)
        # Each Chinese character occupies three UTF-8 bytes.
        self.check_roundtrip(['水' * 100], ['重启' * 101], 606)

    def test_netcdf4_formats_preserve_long_utf8_paths(self):
        for file_format in ('NETCDF4', 'NETCDF4_CLASSIC'):
            with self.subTest(file_format=file_format):
                self.writer.file_format = file_format
                self.check_roundtrip(['水' * 100], ['重启' * 101], 606)


if __name__ == '__main__':
    unittest.main()
