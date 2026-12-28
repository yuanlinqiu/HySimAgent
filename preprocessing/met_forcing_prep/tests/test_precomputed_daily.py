"""Precomputed ERA5-Land daily input: calendar, units, provenance and handoff.

Run with .venv/met-forcing-prep/bin/python -m unittest discover
-s preprocessing/met_forcing_prep/tests -p test_precomputed_daily.py.
All fixtures are generated, without external data.
"""
from dataclasses import replace
from datetime import date
from pathlib import Path
import configparser
import sys
import tempfile
import unittest

import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import from_origin
import xarray as xr

from met_forcing_prep.cds import request_plan
from met_forcing_prep.config import ConfigError, load_config
from met_forcing_prep.domain import load_target_grid
from met_forcing_prep.era5land import HourlyWindowCache, inspect, prepare_daily, required_files
from met_forcing_prep.pipeline import build, validate_existing
from met_forcing_prep.sources import SourceError
from met_forcing_prep.validation import validate_run

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts/orchestration'))
sys.path.insert(0, str(ROOT / 'scripts/metsim'))
from request import meteorology_source_patterns, source_files
from daily_units import validate_precipitation_units


class DailyMeteorologyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / 'daily.ini'
        cp = configparser.ConfigParser(interpolation=None)
        cp.read(ROOT / 'preprocessing/met_forcing_prep/configs/era5land_daily_target.ini')
        cp['paths'].update(domain=str(self.root / 'domain.nc'), output_root=str(self.root / 'outputs'),
                           elevation_root=str(self.root / 'dem'))
        cp['source'].update(root=str(self.root / 'source'), gap_fill='error', spatial_method='exact')
        cp['period'].update(start='2000-01-01', end='2000-12-31')
        cp['domain']['elevation_pattern'] = '*.tif'
        with self.path.open('w') as f:
            cp.write(f)
        self.config = load_config(self.path)
        self.cp = cp
        xr.Dataset({'mask': (('lat', 'lon'), np.ones((2, 2), dtype='int32'))},
                   coords={'lat': [1., 0.9], 'lon': [-1., -0.9]}).to_netcdf(self.root / 'domain.nc')
        self.grid = load_target_grid(self.root / 'domain.nc')
        (self.root / 'dem').mkdir()
        with rasterio.open(self.root / 'dem/tile.tif', 'w', driver='GTiff', width=8, height=8,
                           count=1, dtype='float32', crs='EPSG:4326',
                           transform=from_origin(-1.1, 1.1, .05, .05), nodata=-9999) as ds:
            ds.write(np.full((8, 8), 100, dtype='float32'), 1)
        self.paths = {}
        for year, start in [(1999, '1999-10-03'), (2000, '2000-01-01')]:
            days = pd.date_range(start, f'{year}-12-31')
            n = len(days)
            data = {'tp': np.arange(1, n + 1) * .001,
                    'tmin': np.full(n, 273.15), 'tmax': np.full(n, 283.15),
                    'wind': np.full(n, 5.)}
            for name, values in data.items():
                path = self.config.source.root / self.config.source.daily_file_patterns[name].format(year=year)
                path.parent.mkdir(parents=True, exist_ok=True)
                method = {'tp': 'sum', 'tmin': 'minimum', 'tmax': 'maximum', 'wind': 'mean'}[name]
                ds = xr.Dataset({name: (('valid_time', 'latitude', 'longitude'),
                    np.broadcast_to(values[:, None, None], (n, 2, 2)).copy(),
                    {'units': 'm' if name == 'tp' else 'm s**-1' if name == 'wind' else 'K',
                     'cell_methods': 'time: ' + method})},
                    coords={'valid_time': days, 'latitude': [1., .9], 'longitude': [359., 359.1]},
                    attrs={'source_time_zone': 'UTC', 'daily_method': 'precomputed fixture'})
                ds.to_netcdf(path)
                self.paths[name, year] = path

    def change(self, name, transform, year=2000):
        path = self.paths[name, year]
        with xr.open_dataset(path) as source:
            ds = source.load()
        transform(ds).to_netcdf(path, mode='w')

    def daily(self, start=date(2000, 1, 1), end=date(2000, 12, 31), **kwargs):
        return prepare_daily(self.config, self.grid, start, end, **kwargs)

    def test_full_year_state_units_and_source_plan(self):
        manifest = build(self.config, 'daily')
        run = Path(manifest['run_dir'])
        with xr.open_dataset(run / 'products/daily/era5land_metsim_daily_2000.nc') as ds:
            np.testing.assert_allclose(ds.prec[:, 0, 0], np.arange(1, 367))
            np.testing.assert_allclose(ds.t_min, 0., atol=1e-4)
            np.testing.assert_allclose(ds.t_max, 10., atol=1e-4)
            np.testing.assert_allclose(ds.wind, 5.)
            self.assertEqual({name: ds[name].attrs.get('units') for name in ('prec', 't_min', 't_max', 'wind')},
                             {'prec': 'mm day-1', 't_min': 'degC', 't_max': 'degC', 'wind': 'm s-1'})
            self.assertEqual(ds.sizes['time'], 366)
            self.assertEqual(float(ds.prec.sel(time='2000-02-29')[0, 0]), 60.)
            validate_precipitation_units(ds.prec.attrs.get('units'), 1, 'daily fixture')
            with self.assertRaises(ValueError):
                validate_precipitation_units(ds.prec.attrs.get('units'), 86400, 'daily fixture')
        with xr.open_dataset(run / 'products/state/state_2000-01-01.nc') as ds:
            self.assertEqual(ds.sizes['time'], 90)
            self.assertEqual(str(ds.time.values[-1])[:10], '1999-12-31')
            self.assertNotIn('wind', ds)
            self.assertEqual({name: ds[name].attrs.get('units') for name in ('prec', 't_min', 't_max')},
                             {'prec': 'mm day-1', 't_min': 'degC', 't_max': 'degC'})
            self.assertEqual(float(ds.prec[-1, 0, 0]), 90.)
        self.assertEqual(manifest['inventory']['source']['file_count'], 8)
        gap = manifest['inventory']['source']['era5land']['gap_filling']
        self.assertEqual((gap['method'], gap['affected_cells']), ('error', 0))
        self.assertIn('date unchanged', manifest['transformations']['era5land']['prec'])
        self.assertEqual(validate_existing(self.config, run)['status'], 'passed')
        request = {'profiles': {'meteorology': {s: dict(self.cp[s]) for s in self.cp.sections()}},
                   'meteorology_period': {'start': '2000-01-01', 'end': '2000-12-31'}}
        paths = {Path(p) for p in source_files(request, 'meteorology')}
        expected = set(required_files(self.config, date(1999, 10, 3), date(2000, 12, 31)))
        self.assertEqual(paths, expected | {self.root / 'dem/tile.tif'})

    def test_missing_duplicate_and_subdaily_dates_rejected(self):
        for transform, message in [
            (lambda d: d.drop_sel(valid_time='2000-02-29'), 'incomplete daily'),
            (lambda d: xr.concat([d, d.isel(valid_time=[-1])], dim='valid_time'), 'duplicate'),
            (lambda d: d.assign_coords(valid_time=d.valid_time + np.timedelta64(12, 'h')), '00:00'),
        ]:
            with self.subTest(message=message):
                path = self.paths['tp', 2000]
                original = path.read_bytes()
                self.change('tp', transform)
                with self.assertRaisesRegex(SourceError, message):
                    self.daily()
                path.write_bytes(original)

    def test_state_units_checked_in_memory_and_on_disk(self):
        run = Path(build(self.config, 'state-units')['run_dir'])
        state_path = run / 'products/state/state_2000-01-01.nc'
        with xr.open_dataset(state_path) as dataset:
            state = dataset.load()
        for name, units in [('prec', 'm'), ('t_min', 'K'), ('t_max', None)]:
            with self.subTest(variable=name):
                wrong = state.copy(deep=True)
                if units is None:
                    wrong[name].attrs.pop('units')
                else:
                    wrong[name].attrs['units'] = units
                report = validate_run(self.config, self.grid, run, datasets={'state': wrong})
                self.assertEqual(report['status'], 'failed')
                self.assertEqual([issue['code'] for issue in report['issues']], ['state_units'])
                wrong.to_netcdf(state_path, mode='w')
                report = validate_run(self.config, self.grid, run)
                self.assertEqual([issue['code'] for issue in report['issues']], ['state_units'])

    def test_state_dimension_order_rejected_before_values_are_used(self):
        run = Path(build(self.config, 'state-dimensions')['run_dir'])
        with xr.open_dataset(run / 'products/state/state_2000-01-01.nc') as dataset:
            state = dataset.load()
        state['prec'] = state.prec.transpose('time', 'lon', 'lat')
        report = validate_run(self.config, self.grid, run, datasets={'state': state})
        self.assertEqual(report['status'], 'failed')
        self.assertEqual([issue['code'] for issue in report['issues']], ['state_dimensions'])

    def test_annual_headers_checked_once_and_cross_year_parallel_build(self):
        inventory = inspect(self.config, self.grid, date(1999, 10, 3), date(2000, 12, 31))
        self.assertEqual(len(inventory['mapping']), 8)
        self.cp['period'].update(start='1999-12-31', end='2000-01-02')
        self.cp['build']['state_days'] = '1'
        self.cp['validation']['recheck_products'] = 'false'
        with self.path.open('w') as f:
            self.cp.write(f)
        config = load_config(self.path)
        manifest = build(config, 'parallel')
        self.assertEqual(manifest['build']['status'], 'complete')
        self.assertEqual(manifest['year_processing']['workers'], 2)
        run = Path(manifest['run_dir'])
        with xr.open_dataset(run / 'products/daily/era5land_metsim_daily_1999.nc') as ds:
            self.assertEqual(float(ds.prec[0, 0, 0]), 90.)
        with xr.open_dataset(run / 'products/daily/era5land_metsim_daily_2000.nc') as ds:
            np.testing.assert_allclose(ds.prec[:, 0, 0], [1., 2.])

    def test_invalid_metadata_and_units_rejected(self):
        for name, key, value in [('tmin', 'cell_methods', 'time: mean'), ('tp', 'units', 'mm'),
                                  ('wind', 'units', 'knots')]:
            with self.subTest(name=name, key=key):
                original = self.paths[name, 2000].read_bytes()
                def change(d):
                    d[name].attrs[key] = value
                    return d
                self.change(name, change)
                with self.assertRaises(SourceError):
                    self.daily()
                self.paths[name, 2000].write_bytes(original)
        self.change('tp', lambda d: d.assign_attrs(source_time_zone='UTC+08:00'))
        with self.assertRaisesRegex(SourceError, 'source_time_zone'):
            self.daily()

    def test_invalid_values_rejected(self):
        for name, value, message in [('tp', -1., 'negative precipitation'), ('tmin', 300., 'minimum temperature'),
                                      ('wind', -1., 'negative wind'), ('wind', np.nan, 'non-finite')]:
            with self.subTest(name=name, value=value):
                original = self.paths[name, 2000].read_bytes()
                def bad(d):
                    d[name].values[0, 0, 0] = value
                    return d
                self.change(name, bad)
                with self.assertRaisesRegex(SourceError, message):
                    self.daily()
                self.paths[name, 2000].write_bytes(original)

    def test_daily_spatial_fill_and_cached_provenance(self):
        self.config = replace(self.config, source=replace(self.config.source,
            gap_fill='nearest_valid', gap_fill_max_fraction=.5))
        def mask(d):
            d.wind.values[:, 0, 0] = np.nan
            return d
        for year in (1999, 2000):
            self.change('wind', mask, year)
        cache = HourlyWindowCache(1024 * 1024)
        plan = inspect(self.config, self.grid, date(1999, 10, 3), date(2000, 12, 31), hourly_cache=cache)
        self.assertEqual(plan['gap_filling']['affected_cells'], 1)
        for _ in range(2):
            ds = self.daily(date(2000, 2, 28), date(2000, 2, 29),
                            gap_filling=plan['gap_filling'], hourly_cache=cache)
            np.testing.assert_allclose(ds.wind, 5.)
        self.assertGreater(cache.hits, 0)

    def test_daily_mode_requires_daily_total_and_refuses_downloader(self):
        with self.assertRaisesRegex(ConfigError, 'Downloader requires'):
            request_plan(self.config)
        for mode in ('forecast_accumulated', 'hourly_increment'):
            cp = configparser.ConfigParser(interpolation=None)
            cp.read(self.path)
            cp['source']['precipitation_mode'] = mode
            with self.path.open('w') as f:
                cp.write(f)
            with self.assertRaisesRegex(ConfigError, 'daily_total'):
                load_config(self.path)
            with self.assertRaisesRegex(ValueError, 'daily_total'):
                meteorology_source_patterns(dict(cp['source']))

    def test_path_escape_rejected(self):
        self.cp['source']['tp_file_pattern'] = '../outside_{year}.nc'
        with self.path.open('w') as f:
            self.cp.write(f)
        with self.assertRaisesRegex(ConfigError, 'relative path'):
            load_config(self.path)
        with self.assertRaisesRegex(ValueError, 'below source.root'):
            meteorology_source_patterns(dict(self.cp['source']))


if __name__ == '__main__':
    unittest.main()
