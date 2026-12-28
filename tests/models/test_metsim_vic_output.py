"""Run actual MetSim cells and verify the direct VIC output boundary."""

from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd
import tempfile
import unittest
from unittest.mock import patch
import xarray as xr
from netCDF4 import Dataset, num2date

ROOT = Path(__file__).resolve().parents[2]
if Path(sys.prefix).resolve() != (ROOT / '.venv/metsim').resolve():
    raise unittest.SkipTest('Run this model test with .venv/metsim/bin/python')
sys.path.insert(0, str(ROOT / 'scripts/metsim'))
import run_metsim as workflow
from daily_units import validate_daily_units
try:
    from metsim import MetSim
except ModuleNotFoundError as exc:
    if exc.name == 'metsim':
        raise unittest.SkipTest('requires the project .venv/metsim interpreter') from exc
    raise
from metsim.units import convert_output
from metsim.vic import OUTPUTS
import metsim.metsim as model


def inputs(tmp_path, start='2000-02-28', stop='2000-03-01'):
    dates = pd.date_range(start, stop)
    state_dates = pd.date_range(dates[0] - pd.Timedelta(days=90), periods=90)
    coordinates = {'lat': np.array([45.1, 45.2], dtype='f4'),
                   'lon': np.array([110.1, 110.2], dtype='f8')}
    mask = np.array([[1, 0], [1, 1]], dtype='i4')
    domain = xr.Dataset({
        'mask': (('lat', 'lon'), mask),
        'elev': (('lat', 'lon'), np.full((2, 2), 800.)),
    }, coords=coordinates)
    domain.to_netcdf(tmp_path / 'domain.nc')

    def meteorology(times):
        shape = (len(times), 2, 2)
        precipitation = np.broadcast_to(
            (1.25 + np.arange(len(times)) % 5)[:, None, None], shape).copy()
        return xr.Dataset({
            'prec': (('time', 'lat', 'lon'), precipitation, {'units': 'mm day-1'}),
            't_min': (('time', 'lat', 'lon'), np.full(shape, 4.), {'units': 'degC'}),
            't_max': (('time', 'lat', 'lon'), np.full(shape, 15.), {'units': 'degC'}),
            'wind': (('time', 'lat', 'lon'), np.full(shape, 2.), {'units': 'm s-1'}),
        }, coords={'time': times, **coordinates})

    forcing = meteorology(dates)
    forcing.to_netcdf(tmp_path / 'daily.nc', encoding={'time': {'calendar': 'standard'}})
    meteorology(state_dates).drop_vars('wind').to_netcdf(tmp_path / 'state.nc')
    return dict(
        start=dates[0], stop=dates[-1], forcing=str(tmp_path / 'daily.nc'),
        domain=str(tmp_path / 'domain.nc'), state=str(tmp_path / 'state.nc'),
        forcing_fmt='netcdf', time_step=360, scheduler='synchronous',
        chunks={'lat': 2, 'lon': 1}, out_dir=str(tmp_path / 'final'),
        out_prefix='forcing_', out_format='vic5',
        forcing_vars={key: key for key in ('prec', 't_min', 't_max', 'wind')},
        state_vars={key: key for key in ('prec', 't_min', 't_max')},
        domain_vars={key: key for key in ('mask', 'elev', 'lat', 'lon')},
    ), forcing, mask.astype(bool)


def direct_output_check(tmp_path, start, stop, vapor_pressure_values=None):
    params, forcing, active = inputs(tmp_path, start, stop)
    if pd.Timestamp(start).year == 2001:
        params['scheduler'] = 'threading'
    Path(params['out_dir']).mkdir()
    # Capture the physical model's results before the output conversion. This
    # independently checks VP's actual internal kPa and all unchanged variables.
    original = model.wrap_run_cell
    expected = {}

    def capture(*args, **kwargs):
        complete, daily = original(*args, **kwargs)
        if vapor_pressure_values is not None:
            complete['vapor_pressure'] = np.resize(vapor_pressure_values, len(complete))
        cell = args[2]
        expected[(float(cell.lat.values), float(cell.lon.values))] = complete.copy()
        return complete, daily

    with patch.object(model, 'wrap_run_cell', capture):
        MetSim(params).run()
    paths = sorted(Path(params['out_dir']).glob('*.nc'))
    assert [p.name for p in paths] == [f'forcing_{y}.nc' for y in sorted(set(forcing.time.dt.year.values))]
    assert not (tmp_path / 'metsim_out').exists()
    with xr.open_mfdataset(paths) as result:
        assert set(result.data_vars) == {v['out_name'] for v in OUTPUTS.values()}
        expected_times = pd.date_range(start, pd.Timestamp(stop) + pd.Timedelta(hours=18), freq='6h')
        np.testing.assert_array_equal(result.time.values, expected_times.values)
        np.testing.assert_array_equal(result.lat.values, forcing.lat.values)
        np.testing.assert_array_equal(result.lon.values, forcing.lon.values)
        for internal, specification in OUTPUTS.items():
            field = result[specification['out_name']]
            assert field.dtype == np.float32
            assert field.dims == ('time', 'lat', 'lon')
            assert np.isnan(field.values[:, ~active]).all()
            for i, j in zip(*np.where(active)):
                key = (float(forcing.lat.values[i]), float(forcing.lon.values[j]))
                values = expected[key][internal].to_numpy()
                reference = values.astype(np.float32)
                np.testing.assert_array_equal(field.values[:, i, j], reference)
        np.testing.assert_allclose(
            result.PREC.values.reshape(len(forcing.time), 4, 2, 2).sum(axis=1)[:, active],
            forcing.prec.values[:, active], rtol=1e-7, atol=0,
        )
        assert (result.VP.values[:, active] > .01).all()
    for path in paths:
        with Dataset(path) as result:
            time = result.variables['time']
            assert time.dtype == np.float64
            assert time.calendar == 'standard'
            assert '_FillValue' not in time.ncattrs()
            assert time.units == f'days since {path.stem[-4:]}-01-01'
            assert num2date(time[0], time.units, time.calendar).year == int(path.stem[-4:])
            for name, specification in workflow.REQUIRED_VIC_VARS.items():
                variable = result.variables[name]
                assert variable.units == specification['units']
                assert np.isnan(variable._FillValue)
                assert np.isnan(variable.missing_value)


def daily_vapor_pressure_check(tmp_path):
    params, _, _ = inputs(tmp_path)
    params.update(time_step=1440, out_format='netcdf',
                  out_vars={'vapor_pressure': {'out_name': 'VP', 'units': 'kPa'}})
    Path(params['out_dir']).mkdir()
    original = model.wrap_run_cell
    internal = {}

    def capture(*args, **kwargs):
        result = original(*args, **kwargs)
        cell = args[2]
        internal[(float(cell.lat.values), float(cell.lon.values))] = result[0].vapor_pressure.to_numpy().copy()
        return result

    with patch.object(model, 'wrap_run_cell', capture):
        MetSim(params).run()
    path, = Path(params['out_dir']).glob('*.nc')
    with xr.open_dataset(path) as result:
        cell = (float(result.lat.values[0]), float(result.lon.values[0]))
        np.testing.assert_array_equal(result.VP.values[:, 0, 0], (internal[cell] / 1000).astype('f4'))
    assert MetSim.params['out_format'] == 'netcdf'
    assert 'air_pressure' not in MetSim.params['out_vars']



class TestMetSimVicOutput(unittest.TestCase):
    def test_direct_output_matches_kernel_and_vic_contract(self):
        for start, stop in [('2000-02-28', '2000-03-01'), ('2001-12-31', '2002-01-02')]:
            with self.subTest(start=start), tempfile.TemporaryDirectory() as directory:
                direct_output_check(Path(directory), start, stop)

    def test_vapor_pressure_uses_declared_internal_units(self):
        expected_kpa = np.array([0., .000005, .5, 1.7])
        for step, values in [(360, expected_kpa), (1440, expected_kpa * 1000)]:
            for units, multiplier in [('Pa', 1000.), ('hPa', 10.), ('kPa', 1.)]:
                with self.subTest(step=step, units=units):
                    np.testing.assert_allclose(
                        convert_output('vapor_pressure', values, step, units),
                        expected_kpa * multiplier, rtol=1e-15, atol=0,
                    )

    def test_vic_vapor_pressure_rounds_internal_kpa_once(self):
        values = np.array([.1, .2, .3, .6, .7, 1.1, 1.123456789], dtype=np.float64)
        previous_raw_file = (values / 1000.).astype(np.float32)
        previous_vic_file = previous_raw_file * np.float32(1000.)
        self.assertTrue(np.any(previous_vic_file != values.astype(np.float32)),
                        'Fixture must detect reintroduction of historical double rounding')
        with tempfile.TemporaryDirectory() as directory:
            direct_output_check(Path(directory), '2000-02-28', '2000-03-01',
                                vapor_pressure_values=values)

    def test_daily_vapor_pressure_run_uses_pa_internally(self):
        with tempfile.TemporaryDirectory() as directory:
            daily_vapor_pressure_check(Path(directory))

    def test_native_output_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            params, _, _ = inputs(Path(directory))
            Path(params['out_dir']).mkdir()
            path = Path(params['out_dir']) / 'forcing_2000.nc'
            path.write_bytes(b'accepted product')
            with self.assertRaises(OSError):
                MetSim(params).run()
            self.assertEqual(path.read_bytes(), b'accepted product')

    def test_computed_values_and_times_checked_before_write(self):
        original = model.wrap_run_cell
        for fault in ('nonfinite', 'negative_prec', 'time'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as directory:
                params, _, _ = inputs(Path(directory))
                Path(params['out_dir']).mkdir()

                def corrupt(*args, **kwargs):
                    complete, state = original(*args, **kwargs)
                    if fault == 'nonfinite':
                        complete.iloc[0, complete.columns.get_loc('vapor_pressure')] = np.nan
                    elif fault == 'negative_prec':
                        complete.iloc[0, complete.columns.get_loc('prec')] = -1
                    else:
                        complete = complete.iloc[:-1]
                    return complete, state

                with patch.object(model, 'wrap_run_cell', corrupt), self.assertRaises(ValueError):
                    MetSim(params).run()

    def test_explicit_state_units_checked(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            params, _, _ = inputs(folder)
            settings = SimpleNamespace(
                work_dir=folder / 'work', daily_forcing_dir=folder / 'missing',
                daily_file_template='daily_{year}.nc', initial_state_path=Path(params['state']),
            )
            self.assertEqual(workflow.create_state_file(settings, 2000), settings.initial_state_path)
            with xr.open_dataset(settings.initial_state_path) as source:
                state = source.load()
            state.t_min.attrs['units'] = 'K'
            state.to_netcdf(settings.initial_state_path)
            with self.assertRaisesRegex(ValueError, 't_min units'):
                workflow.create_state_file(settings, 2000)

    def test_daily_input_units_are_checked_before_preparation(self):
        for role, units in [('t_min', 'K'), ('t_max', None), ('wind', 'knots')]:
            metadata = dict(prec='mm day-1', t_min='degC', t_max='C', wind='m s-1')
            metadata[role] = units
            with self.subTest(role=role), self.assertRaisesRegex(ValueError, role):
                validate_daily_units(metadata, 1, 'daily')
        validate_daily_units(dict(prec='mm day-1', t_min='degC', t_max='C'), 1, 'state')


if __name__ == '__main__':
    unittest.main()
