"""Native VIC ingestion: numerical equivalence and boundary failures."""
from datetime import datetime, timedelta
import json
from pathlib import Path
from types import SimpleNamespace
import sys

import numpy as np
from netCDF4 import Dataset, date2num
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'src'))
from rvic.core.read_vic import VICDataModel
from rvic.core.utilities import read_domain
from rvic.core.variables import Rvar
from rvic.core.time_utility import Dtime, ord_to_datetime
from rvic.core.share import TIMEUNITS
from rvic.convolution import convolution_run


FIELDS = ['OUT_RUNOFF', 'OUT_BASEFLOW']
ROUTE = SimpleNamespace(source_y_ind=np.array([0, 1]), source_x_ind=np.array([0, 0]))


def write_flux(path, dates, *, dtype='f4', time_units='hours since 1999-01-01',
               units='mm', calendar='standard', lats=(10., 10.1), lons=(20., 20.1)):
    with Dataset(path, 'w') as ds:
        for name, size in [('time', len(dates)), ('lat', 2), ('lon', 2)]:
            ds.createDimension(name, size)
        tv = ds.createVariable('time', 'f8', ('time',))
        tv.units, tv.calendar = time_units, calendar
        tv[:] = date2num(dates, time_units, calendar=calendar)
        ds.createVariable('lat', 'f8', ('lat',))[:] = lats
        ds.createVariable('lon', 'f8', ('lon',))[:] = lons
        for field, amount in zip(FIELDS, [2.123456789, 0.345678912]):
            var = ds.createVariable(field, dtype, ('time', 'lat', 'lon'), fill_value=-9999.)
            var.units = units
            values = np.full((len(dates), 2, 2), amount, dtype=dtype)
            values[:, 1, 1] = -9999.
            var[:] = values
    return str(path)


def dates(start='1999-12-30', count=4, hours=24):
    begin = datetime.fromisoformat(start)
    return [begin + timedelta(hours=hours*i) for i in range(count)]


def read_flux(model, stamps):
    try:
        model.start(stamps[0], ROUTE)
        return np.array([model.read(stamp)['LIQ'] for stamp in stamps])
    finally:
        model.close()


def test_native_float64_retains_precision(tmp_path):
    stamps = dates()
    path = write_flux(tmp_path/'native.nc', stamps, dtype='f8')
    result = read_flux(VICDataModel([path]), stamps)
    expected = (np.float64(2.123456789)/86400. + np.float64(0.345678912)/86400.)
    np.testing.assert_array_equal(result[:, 0, 0], np.full(len(stamps), expected))
    rounded = np.float64(np.float32(2.123456789)*np.float32(1/86400.) +
                         np.float32(0.345678912)*np.float32(1/86400.))
    assert result[0, 0, 0] != rounded


def test_explicit_files_cross_year_and_time_origins_with_date_selection(tmp_path):
    stamps = dates(count=6)
    first = write_flux(tmp_path/'first.nc', stamps[:2])
    second = write_flux(tmp_path/'second.nc', stamps[2:], time_units='seconds since 2000-01-01')
    manifest = tmp_path/'vic_files.json'
    manifest.write_text(json.dumps([first, second]))
    model = VICDataModel(manifest, start_date='1999-12-31', end_date='2000-01-02')
    assert str(model.end) == '2000-01-02 00:00:00'
    assert model.secs_per_step == 86400.
    values = read_flux(model, stamps[1:4])
    assert values.shape == (3, 2, 2)
    np.testing.assert_array_equal(values[0], values[-1])
    with pytest.raises(ValueError, match='outside the requested'):
        model.start(stamps[4], ROUTE)


@pytest.mark.parametrize('units,expected_divisor', [('mm', 21600.), ('mm/day', 86400.)])
def test_depth_vs_daily_rate_uses_correct_time_support(tmp_path, units, expected_divisor):
    stamps = dates('2000-02-28', count=12, hours=6)
    path = write_flux(tmp_path/'flux.nc', stamps, units=units, dtype='f8')
    values = read_flux(VICDataModel([path], start_date='2000-02-28', end_date='2000-03-01'), stamps)
    assert values[0, 0, 0] == 2.123456789/expected_divisor + 0.345678912/expected_divisor


@pytest.mark.parametrize('fault,match', [
    ('overlap', 'overlap'), ('gap', 'continuous'), ('calendar', 'calendars'),
    ('units', 'variable units'), ('coordinates', 'coordinates'),
])
def test_rejects_inconsistent_file_pieces(tmp_path, fault, match):
    stamps = dates()
    first = write_flux(tmp_path/'a.nc', stamps[:2])
    second = write_flux(tmp_path/'b.nc', stamps[2:])
    with Dataset(second, 'a') as ds:
        if fault == 'overlap':
            ds['time'][:] -= 24
        elif fault == 'gap':
            ds['time'][:] += 24
        elif fault == 'calendar':
            ds['time'].calendar = 'noleap'
        elif fault == 'units':
            ds['OUT_RUNOFF'].units = 'm'
        else:
            ds['lon'][:] += 1
    with pytest.raises(ValueError, match=match):
        VICDataModel([first, second])


@pytest.mark.parametrize('fault,match', [
    ('missing', 'missing OUT_BASEFLOW'), ('dimension', 'expected'),
    ('packed', 'unpacked'), ('time', 'invalid time'),
    ('order', 'unordered'), ('unknown_units', 'unknown forcing units'),
])
def test_rejects_invalid_native_contract(tmp_path, fault, match):
    path = write_flux(tmp_path/'flux.nc', dates())
    with Dataset(path, 'a') as ds:
        if fault == 'missing':
            ds.renameVariable('OUT_BASEFLOW', 'OTHER')
        elif fault == 'dimension':
            ds.renameVariable('OUT_BASEFLOW', 'OTHER')
            ds.createVariable('OUT_BASEFLOW', 'f4', ('time', 'lon', 'lat')).units = 'mm'
        elif fault == 'packed':
            ds['OUT_RUNOFF'].scale_factor = .1
        elif fault == 'time':
            ds['time'][1] = np.nan
        elif fault == 'order':
            ds['time'][1] = ds['time'][0]
        else:
            ds['OUT_RUNOFF'].units = 'unknown'
    with pytest.raises(ValueError, match=match):
        VICDataModel([path])


@pytest.mark.parametrize('bad', [-9999., np.nan, np.inf])
def test_checks_missing_values_at_consumed_timestep(tmp_path, bad):
    stamps = dates()
    path = write_flux(tmp_path/'flux.nc', stamps)
    with Dataset(path, 'a') as ds:
        ds['OUT_RUNOFF'][2, 1, 0] = bad
    model = VICDataModel([path])
    try:
        model.start(stamps[0], ROUTE)
        # The inactive-cell fill value is permitted. A later source-cell error is not.
        model.read(stamps[0])
        model.read(stamps[1])
        with pytest.raises(ValueError, match='routing source cells'):
            model.read(stamps[2])
    finally:
        model.close()


def test_checks_rvic_grid_after_latitude_alignment(tmp_path):
    path = write_flux(tmp_path/'flux.nc', dates(), lats=(10.1, 10.))
    model = VICDataModel([path])
    assert not model.lat0_is_min
    lon, lat = np.meshgrid([20., 20.1], [10.1, 10.])
    config = {'LATITUDE_VAR': 'latitude', 'LONGITUDE_VAR': 'longitude'}
    model.validate_domain({'latitude': lat, 'longitude': lon}, config)
    with pytest.raises(ValueError, match='domain coordinates differ'):
        model.validate_domain({'latitude': lat[::-1], 'longitude': lon}, config)


def test_list_and_selected_date_boundaries(tmp_path):
    path = write_flux(tmp_path/'flux.nc', dates())
    for files in ([], ['relative.nc'], {'files': [path]}):
        with pytest.raises(ValueError, match='JSON array'):
            VICDataModel(files)
    with pytest.raises(ValueError, match='duplicate'):
        VICDataModel([path, path])
    with pytest.raises(ValueError, match='cover the requested'):
        VICDataModel([path], start_date='1999-12-29', end_date='2000-01-02')
    with pytest.raises(ValueError, match='after end date'):
        VICDataModel([path], start_date='2000-01-02', end_date='2000-01-01')


@pytest.mark.parametrize('forcing_ascending', [False, True])
@pytest.mark.parametrize('domain_ascending', [False, True])
def test_rvic_domain_alignment_and_parameter_flip_preserve_source_cell(tmp_path, forcing_ascending,
                                                                     domain_ascending):
    stamps = dates()
    forcing_lats = (10., 10.1) if forcing_ascending else (10.1, 10.)
    path = write_flux(tmp_path/'flux.nc', stamps, dtype='f8', lats=forcing_lats)
    with Dataset(path, 'a') as ds:
        ds['OUT_RUNOFF'][:, :, 0] = np.tile(forcing_lats, (len(stamps), 1))
        ds['OUT_BASEFLOW'][:, :, 0] = 0.
    domain = tmp_path/'domain.nc'
    with Dataset(domain, 'w') as ds:
        for name in ('lat', 'lon'):
            ds.createDimension(name, 2)
        ds.createVariable('lat', 'f8', ('lat',))[:] = (10., 10.1) if domain_ascending else (10.1, 10.)
        ds.createVariable('lon', 'f8', ('lon',))[:] = (20., 20.1)
        for name in ('area', 'mask', 'frac'):
            ds.createVariable(name, 'f8', ('lat', 'lon'))[:] = 1.
        ds['area'].units = 'm2'
    config = {'FILE_NAME': str(domain), 'LATITUDE_VAR': 'lat', 'LONGITUDE_VAR': 'lon',
              'AREA_VAR': 'area', 'LAND_MASK_VAR': 'mask', 'FRACTION_VAR': 'frac'}
    model = VICDataModel([path])
    aligned = read_domain(config, lat0_is_min=model.lat0_is_min)[0]
    model.validate_domain(aligned, config)
    route = Rvar.__new__(Rvar)
    route.RvicDomainFile = domain.name
    # RVIC parameters index from the northern row, before set_domain applies its flip.
    route.source_y_ind = np.array([0], dtype='i4')
    route.source_x_ind = np.array([0], dtype='i4')
    route.outlet_y_ind = np.array([0], dtype='i4')
    route.set_domain(aligned, config, model.lat0_is_min)
    try:
        model.start(stamps[0], route)
        value = model.read(stamps[0])['LIQ'][route.source_y_ind, route.source_x_ind]
        np.testing.assert_allclose(value, [10.1 / 86400.], rtol=0, atol=1e-18)
    finally:
        model.close()


def test_convolution_loop_consumes_first_and_last_selected_days(tmp_path):
    stamps = dates(count=6)
    path = write_flux(tmp_path/'flux.nc', stamps)
    model = VICDataModel([path], start_date='1999-12-31', end_date='2000-01-02')
    time = Dtime('1999-12-31-00', 'end', 0, '-999', 'nsteps', 99, '-999',
                 'standard', model.secs_per_step)
    time.end = model.end
    consumed = []

    class Route:
        agg_tsteps = 1
        source_y_ind, source_x_ind = ROUTE.source_y_ind, ROUTE.source_x_ind

        def convolve(self, fluxes, ordinal):
            consumed.append(ord_to_datetime(ordinal, TIMEUNITS, calendar='standard'))
            self.flow = fluxes['LIQ'][0, 0]
            return ord_to_datetime(ordinal + 1., TIMEUNITS, calendar='standard')

        def get_rof(self):
            return self.flow

        def get_storage(self):
            return 0.

    tape = SimpleNamespace(fields={'streamflow'}, update=lambda *args: None, finish=lambda: None)
    route = Route()
    try:
        model.start(time.timestamp, route)
        convolution_run({'Tape.0': tape}, model, route, time, {})
    finally:
        model.close()
    assert consumed == stamps[1:4]
