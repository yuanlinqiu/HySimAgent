"""Read a recorded list of native VIC flux files without conversion products."""
import json
from bisect import bisect_right
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from netCDF4 import Dataset, date2num, num2date

from .read_forcing import liquid_flux_multiplier


class VICDataModel:
    """RVIC data-model interface for VIC's (time, lat, lon) NetCDF output.

    Only metadata and time coordinates are inspected at construction. Fluxes are
    checked on the routing source cells as each timestep is consumed.
    """

    time_units = 'seconds since 1970-01-01 00:00:00'

    def __init__(self, file_list, time_fld='time', lat_fld='lat',
                 liq_flds=('OUT_RUNOFF', 'OUT_BASEFLOW'), *, lon_fld='lon',
                 start_date=None, end_date=None):
        if isinstance(file_list, (str, Path)):
            with open(file_list, encoding='utf-8') as handle:
                file_list = json.load(handle)
        if (not isinstance(file_list, (list, tuple)) or not file_list or
                any(not isinstance(p, str) or not Path(p).is_absolute() for p in file_list)):
            raise ValueError('DATL_FILE_LIST requires a nonempty JSON array of absolute file paths')
        if len({str(Path(p).resolve()) for p in file_list}) != len(file_list):
            raise ValueError('DATL_FILE_LIST contains duplicate files')
        self.files = list(file_list)
        self.time_fld, self.lat_fld, self.lon_fld = time_fld, lat_fld, lon_fld
        self.liq_flds = [liq_flds] if isinstance(liq_flds, str) else list(liq_flds)
        if not self.liq_flds or len(set(self.liq_flds)) != len(self.liq_flds):
            raise ValueError('VIC liquid forcing fields must be nonempty and distinct')
        self.ice_flds = []
        self.current_fhdl = None
        self.current_filenum = None
        self._pieces = []
        unit_signature = None
        previous = None
        all_times = []
        for number, path in enumerate(self.files):
            with Dataset(path) as dataset:
                tv = dataset.variables[time_fld]
                calendar = getattr(tv, 'calendar', 'standard')
                if number == 0:
                    self.calendar = calendar
                    self.lats = self._coordinate(dataset, lat_fld)
                    self.lons = self._coordinate(dataset, lon_fld)
                    self.lat0_is_min = len(self.lats) > 1 and self.lats[-1] > self.lats[0]
                elif calendar != self.calendar:
                    raise ValueError('VIC files have inconsistent calendars')
                for name, expected in ((lat_fld, self.lats), (lon_fld, self.lons)):
                    actual = self._coordinate(dataset, name)
                    if actual.shape != expected.shape or not np.allclose(actual, expected, rtol=0, atol=1e-5):
                        raise ValueError('VIC files have inconsistent coordinates: ' + name)
                if tv.dimensions != (time_fld,):
                    raise ValueError('VIC time must be a one-dimensional coordinate')
                raw_times = np.ma.asarray(tv[:])
                if (raw_times.size == 0 or np.ma.getmaskarray(raw_times).any() or
                        not np.isfinite(raw_times).all()):
                    raise ValueError('VIC file has empty or invalid time coordinates')
                dates = num2date(raw_times, tv.units, calendar=calendar)
                times = np.asarray(date2num(dates, self.time_units, calendar=calendar), dtype=np.float64)
                if (np.any(np.diff(times) <= 0) or
                        (previous is not None and times[0] <= previous)):
                    raise ValueError('VIC dates overlap or are unordered')
                previous = times[-1]
                signature = []
                for field in self.liq_flds:
                    if field not in dataset.variables:
                        raise ValueError('VIC output is missing ' + field)
                    var = dataset.variables[field]
                    if var.dimensions != (time_fld, lat_fld, lon_fld):
                        raise ValueError(field + ': expected (time,lat,lon)')
                    if var.dtype.kind != 'f' or any(a in var.ncattrs() for a in ('scale_factor', 'add_offset')):
                        raise ValueError(field + ': VIC input requires unpacked floating-point data')
                    signature.append((field, getattr(var, 'units', '')))
                if unit_signature is not None and signature != unit_signature:
                    raise ValueError('VIC files have inconsistent variable units')
                unit_signature = signature
                self._pieces.append({'number': number, 'times': times})
                all_times.append(times)
        times = np.concatenate(all_times)
        if len(times) < 2:
            raise ValueError('Need more than 1 forcing timestep to calculate timestep')
        self.secs_per_step = float(times[1] - times[0])
        if not np.allclose(np.diff(times), self.secs_per_step, rtol=0, atol=1e-5):
            raise ValueError('VIC timestamps must be continuous with a constant timestep')
        lower = self._date_bound(start_date) if start_date else times[0]
        upper = self._date_bound(end_date, after=True) if end_date else times[-1] + self.secs_per_step
        if lower >= upper:
            raise ValueError('VIC start date is after end date')
        selected = times[(times >= lower) & (times < upper)]
        if (not len(selected) or not np.isclose(selected[0], lower, rtol=0, atol=1e-5) or
                not np.isclose(selected[-1] + self.secs_per_step, upper, rtol=0, atol=1e-5)):
            raise ValueError('VIC files do not cover the requested dates exactly')
        self._lower, self._upper = lower, upper
        self.end = num2date(selected[-1], self.time_units, calendar=self.calendar)
        self.start_dates = [piece['times'][0] for piece in self._pieces]
        self.end_ords = [piece['times'][-1] for piece in self._pieces]
        self.fld_mult = {field: liquid_flux_multiplier(units, self.secs_per_step)
                         for field, units in unit_signature}

    @staticmethod
    def _coordinate(dataset, name):
        variable = dataset.variables[name]
        values = np.ma.asarray(variable[:])
        if (variable.dimensions != (name,) or not values.size or
                np.ma.getmaskarray(values).any() or not np.isfinite(values).all() or
                (len(values) > 1 and not (np.all(np.diff(values) > 0) or np.all(np.diff(values) < 0)))):
            raise ValueError('Invalid VIC coordinate: ' + name)
        return np.asarray(values)

    def _date_bound(self, value, after=False):
        stamp = datetime.strptime(value, '%Y-%m-%d')
        if after:
            stamp += timedelta(days=1)
        return float(date2num(stamp, self.time_units, calendar=self.calendar))

    def validate_domain(self, domain_data, config):
        """Check coordinates after RVIC aligns the domain to the forcing latitude order."""
        lons, lats = np.meshgrid(self.lons, self.lats)
        for option, expected in (('LATITUDE_VAR', lats), ('LONGITUDE_VAR', lons)):
            actual = np.asarray(domain_data[config[option]])
            if actual.shape != expected.shape or not np.allclose(actual, expected, rtol=0, atol=1e-5):
                raise ValueError('VIC and RVIC domain coordinates differ: ' + option)

    def start(self, timestamp, rout_var):
        self._source_y = np.asarray(rout_var.source_y_ind)
        self._source_x = np.asarray(rout_var.source_x_ind)
        if (self._source_y.shape != self._source_x.shape or
                np.any(self._source_y < 0) or np.any(self._source_y >= len(self.lats)) or
                np.any(self._source_x < 0) or np.any(self._source_x >= len(self.lons))):
            raise ValueError('RVIC source indices fall outside the VIC grid')
        self._locate(timestamp)

    def _locate(self, timestamp):
        value = float(date2num(timestamp, self.time_units, calendar=self.calendar))
        if value < self._lower or value >= self._upper:
            raise ValueError('Timestamp is outside the requested VIC date range')
        number = bisect_right(self.start_dates, value) - 1
        times = self._pieces[number]['times']
        index = int(np.searchsorted(times, value))
        if index == len(times) or not np.isclose(times[index], value, rtol=0, atol=1e-5):
            raise ValueError('Timestamp does not exist in VIC input files')
        if self.current_filenum != number:
            self.close()
            self.current_filenum = number
            self.current_file = self.files[number]
            self.current_fhdl = Dataset(self.current_file)
            self._variables = {field: self.current_fhdl.variables[field] for field in self.liq_flds}
        self.current_tind = index

    def read(self, timestamp):
        self._locate(timestamp)
        result = None
        for field, variable in self._variables.items():
            values = np.ma.asarray(variable[self.current_tind])
            source = values[self._source_y, self._source_x]
            if np.ma.getmaskarray(source).any() or not np.isfinite(source).all():
                raise ValueError(f'{self.current_file}:{field}: missing or non-finite values in routing source cells at {timestamp}')
            # Retain native floating-point precision; no intermediate float32 product.
            flux = np.ma.filled(values, np.nan) * np.float64(self.fld_mult[field])
            result = flux if result is None else result + flux
        return {'LIQ': result.astype(np.float64, copy=False)}

    def close(self):
        if self.current_fhdl is not None:
            self.current_fhdl.close()
            self.current_fhdl = None
        self.current_filenum = None
