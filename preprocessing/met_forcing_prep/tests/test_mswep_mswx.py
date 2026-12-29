"""Native MSWEP/MSWX daily contracts and the existing MetSim handoff.

Synthetic 0.1 degree native-layout fixtures only; no writes to public data disks.
Run with .venv/met-forcing-prep/bin/python -m unittest discover
-s preprocessing/met_forcing_prep/tests -p test_mswep_mswx.py.
"""
import configparser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import from_origin
import xarray as xr

from met_forcing_prep.config import ConfigError, load_config
from met_forcing_prep.domain import load_target_grid
from met_forcing_prep.mswep_mswx import inspect, prepare_daily, required_files, source_path
from met_forcing_prep.pipeline import build, validate_existing
from met_forcing_prep.sources import SourceError, source_inventory


ROOT = Path(__file__).resolve().parents[3]
NATIVE_NAMES = {'tp': 'precipitation', 'tmin': 'air_temperature',
                'tmax': 'air_temperature', 'wind': 'wind_speed'}


class NativeSourceInventoryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.config = SimpleNamespace(source=SimpleNamespace(
            dataset='mswep_mswx', file_layout='daily', root=self.root, time_basis='utc', day_boundary_hour=0))

    def inventory(self, paths):
        with patch('met_forcing_prep.sources.required_source_files', return_value=tuple(paths)):
            return source_inventory(self.config, date(2000, 1, 1), date(2000, 1, 1))

    def test_four_concurrent_stats_preserve_input_order_and_empty_file_metadata(self):
        paths = [self.root / name for name in ('z.nc', 'b.nc', 'a.nc', 'm.nc')]
        for index, path in enumerate(paths):
            path.write_bytes(b'x' * index)
        original_stat = Path.stat
        barrier = threading.Barrier(4)
        finished = [threading.Event() for _ in paths]
        lock = threading.Lock()
        calls, threads, completion_order = Counter(), set(), []

        def reordered_stat(path, *args, **kwargs):
            index = paths.index(path)
            with lock:
                calls[path] += 1
                threads.add(threading.get_ident())
            info = original_stat(path, *args, **kwargs)
            barrier.wait(timeout=5)
            if index < 3 and not finished[index + 1].wait(timeout=5):
                raise AssertionError('Concurrent metadata reads did not complete')
            with lock:
                completion_order.append(index)
            finished[index].set()
            return info

        with patch.object(Path, 'stat', reordered_stat), self.assertLogs('met_forcing_prep', 'INFO') as logs:
            result = self.inventory(paths)
        self.assertEqual(completion_order, [3, 2, 1, 0])
        self.assertEqual(len(threads), 4)
        self.assertEqual(calls, Counter({path: 1 for path in paths}))
        self.assertEqual([entry['path'] for entry in result['files']], [str(path) for path in paths])
        self.assertEqual([entry['size_bytes'] for entry in result['files']], [0, 1, 2, 3])
        self.assertEqual(result['total_size_bytes'], 6)
        self.assertEqual(result['file_count'], 4)
        self.assertEqual(result['metadata_workers'], 4)
        self.assertIn('4 files with 4 metadata workers', '\n'.join(logs.output))

    def test_small_inventory_uses_no_more_workers_than_files(self):
        for count in range(4):
            with self.subTest(count=count):
                paths = [self.root / str(index) for index in range(count)]
                for path in paths:
                    path.write_bytes(b'x')
                result = self.inventory(paths)
                self.assertEqual(result['metadata_workers'], count)
                self.assertEqual(result['file_count'], count)

    def test_missing_and_directory_report_keep_input_order_with_one_stat_each(self):
        existing = self.root / 'existing.nc'
        existing.write_bytes(b'valid')
        directory = self.root / 'directory.nc'
        directory.mkdir()
        missing = [self.root / str(index) for index in reversed(range(12))]
        paths = [missing[0], existing, directory, *missing[1:]]
        expected_missing = [missing[0], directory, *missing[1:]]
        original_stat = Path.stat
        calls = Counter()
        lock = threading.Lock()

        def counted_stat(path, *args, **kwargs):
            with lock:
                calls[path] += 1
            return original_stat(path, *args, **kwargs)

        with patch.object(Path, 'stat', counted_stat), self.assertRaises(SourceError) as raised:
            self.inventory(paths)
        expected = ('Missing 13 required source file(s):\n' +
                    '\n'.join(str(path) for path in expected_missing[:10]) + '\n... and 3 more')
        self.assertEqual(str(raised.exception), expected)
        self.assertEqual(calls, Counter({path: 1 for path in paths}))

    def test_progress_counts_missing_metadata_at_256_boundary(self):
        paths = [self.root / str(index) for index in range(260)]
        calls = Counter()
        lock = threading.Lock()

        def fake_stat(path, *args, **kwargs):
            with lock:
                calls[path] += 1
            if path == paths[255]:
                raise FileNotFoundError(str(path))
            return SimpleNamespace(st_mode=stat.S_IFREG, st_size=0, st_mtime_ns=123)

        with patch.object(Path, 'stat', fake_stat), self.assertLogs('met_forcing_prep', 'INFO') as logs:
            with self.assertRaisesRegex(SourceError, 'Missing 1 required source'):
                self.inventory(paths)
        self.assertIn('Inventoried meteorological source files: 256/260', '\n'.join(logs.output))
        self.assertEqual(calls, Counter({path: 1 for path in paths}))

    def test_other_stat_errors_are_not_relabelled_as_missing(self):
        with patch.object(Path, 'stat', side_effect=PermissionError('denied')) as mocked:
            with self.assertRaisesRegex(PermissionError, 'denied'):
                self.inventory([self.root / 'restricted.nc'])
        self.assertEqual(mocked.call_count, 1)

    def test_unexpected_stat_error_cancels_queued_remote_calls(self):
        paths = [self.root / str(index) for index in range(64)]
        barrier = threading.Barrier(4)
        release = threading.Event()
        calls, shutdowns = [], []
        lock = threading.Lock()

        class RecordingExecutor(ThreadPoolExecutor):
            def shutdown(self, wait=True, *, cancel_futures=False):
                shutdowns.append((wait, cancel_futures))
                super().shutdown(wait=wait, cancel_futures=cancel_futures)
                if cancel_futures:
                    release.set()

        def blocked_stat(path, *args, **kwargs):
            with lock:
                calls.append(path)
            if path in paths[:4]:
                barrier.wait(timeout=5)
            if path == paths[0]:
                raise PermissionError('denied')
            if not release.wait(timeout=5):
                raise AssertionError('Queued calls were not cancelled before shutdown')
            return SimpleNamespace(st_mode=stat.S_IFREG, st_size=0, st_mtime_ns=123)

        with patch.object(Path, 'stat', blocked_stat), patch(
                'met_forcing_prep.sources.ThreadPoolExecutor', RecordingExecutor):
            with self.assertRaisesRegex(PermissionError, 'denied'):
                self.inventory(paths)
        self.assertIn((False, True), shutdowns)
        self.assertLessEqual(len(calls), 5)
        self.assertEqual(len(calls), len(set(calls)))

    def test_era5_inventory_stays_serial_and_keeps_existing_fields(self):
        self.config.source.dataset = 'era5land'
        paths = [self.root / str(index) for index in range(5)]
        for path in paths:
            path.write_bytes(b'x')
        original_stat = Path.stat
        calls, threads = Counter(), []

        def counted_stat(path, *args, **kwargs):
            calls[path] += 1
            threads.append(threading.get_ident())
            return original_stat(path, *args, **kwargs)

        with patch.object(Path, 'stat', counted_stat), patch(
                'met_forcing_prep.sources.ThreadPoolExecutor', side_effect=AssertionError('ERA5 must stay serial')):
            result = self.inventory(paths)
        self.assertEqual(threads, [threading.get_ident()] * len(paths))
        self.assertEqual(calls, Counter({path: 1 for path in paths}))
        self.assertNotIn('metadata_workers', result)
        self.assertEqual(result['total_size_bytes'], 5)
        self.assertEqual([entry['path'] for entry in result['files']], [str(path) for path in paths])


class NativeConfigFixture(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.path = self.root / 'native.ini'
        self.cp = configparser.ConfigParser(interpolation=None)
        self.cp.read(ROOT / 'preprocessing/met_forcing_prep/configs/mswep_mswx_target.ini')
        self.cp['case']['id'] = 'native_daily'
        self.cp['paths'].update(domain=str(self.root / 'domain.nc'),
                                output_root=str(self.root / 'outputs'),
                                elevation_root=str(self.root / 'dem'))
        example = json.loads((ROOT / 'config/tasks/mswep-mswx-daily.source.example.json').read_text())
        # The shared template uses yearly files; this fixture explicitly tests native daily files.
        self.cp['source'].clear()
        self.cp['source'].update({key: str(value).lower() if isinstance(value, bool) else str(value)
                                  for key, value in example['sources']['mswep_mswx'].items()})
        self.cp['source'].update(root=str(self.root / 'source'), spatial_method='exact')
        self.cp['period'].update(start='1999-12-31', end='2000-01-02')
        self.cp['build'].update(state_days='1', year_workers='2')
        self.cp['domain']['elevation_pattern'] = '*.tif'
        self.config = self.reload()

    def reload(self):
        with self.path.open('w') as stream:
            self.cp.write(stream)
        return load_config(self.path)


class NativeSourcePatternTests(NativeConfigFixture):
    def test_duplicate_source_paths_rejected(self):
        patterns = {role: pattern.replace('{year:04d}{doy:03d}', '2000001')
                    for role, pattern in self.config.source.daily_file_patterns.items()}
        config = replace(self.config, source=replace(self.config.source, daily_file_patterns=patterns))
        with self.assertRaisesRegex(SourceError, 'distinct native file'):
            required_files(config, date(2000, 1, 1), date(2000, 1, 2))

    def test_wrong_source_role_product_version_or_stream_rejected(self):
        patterns = self.config.source.daily_file_patterns
        for role, wrong in [
            ('tmin', patterns['tmax']), ('tmax', patterns['tmin']),
            ('tp', 'MSWX/V100/Past/P/Daily/{year:04d}{doy:03d}.nc'),
            ('tp', patterns['tp'].replace('V280', 'V316')),
            ('tmax', patterns['tmax'].replace('/Past/', '/NRT/')),
        ]:
            with self.subTest(role=role, pattern=wrong), patch.dict(self.cp['source'], {role + '_file_pattern': wrong}):
                with self.assertRaisesRegex(ConfigError, f'{role} must preserve its native'):
                    self.reload()


class NativeDailyMeteorologyTests(NativeConfigFixture):
    def setUp(self):
        super().setUp()
        xr.Dataset({'mask': (('lat', 'lon'), np.ones((2, 2), dtype=np.int32))},
                   coords={'lat': [1.05, .95], 'lon': [-1.05, -.95]}).to_netcdf(self.root / 'domain.nc')
        self.grid = load_target_grid(self.root / 'domain.nc')
        (self.root / 'dem').mkdir()
        with rasterio.open(self.root / 'dem/tile.tif', 'w', driver='GTiff',
                           width=8, height=8, count=1, dtype='float32', crs='EPSG:4326',
                           transform=from_origin(-1.2, 1.2, .05, .05), nodata=-9999) as dem:
            dem.write(np.full((8, 8), 100, dtype=np.float32), 1)
        days = list(pd.date_range('1999-12-30', '2000-01-02'))
        days += list(pd.date_range('2000-02-28', '2000-03-01'))
        self.paths = {}
        self.payloads = {}
        for day in days:
            for role, name in NATIVE_NAMES.items():
                values = np.array([[.25, .5], [.75, 1.]], dtype=np.float32)
                values += {'tp': float(day.dayofyear), 'tmin': -5.,
                           'tmax': 5., 'wind': 2.}[role]
                units = 'mm d-1' if role == 'tp' else 'm s-1' if role == 'wind' else 'degree_Celsius'
                dataset = xr.Dataset(
                    {name: (('time', 'lat', 'lon'), values[None], {'units': units})},
                    coords={'time': [day], 'lat': np.array([1.05, .95], dtype=np.float32),
                            'lon': np.array([-1.05, -.95], dtype=np.float32)},
                    attrs={'history': 'Synthetic native-layout fixture'})
                path = source_path(self.config, role, day.date())
                path.parent.mkdir(parents=True, exist_ok=True)
                dataset.to_netcdf(path, encoding={name: {'_FillValue': np.float32(-9999)},
                                                 'time': {'units': 'days since 1900-1-1 00:00:00'}})
                self.paths[role, day.date()] = path
                self.payloads[role, day.date()] = values

    def edit(self, role, transform, day=date(2000, 1, 1)):
        path = self.paths[role, day]
        with xr.open_dataset(path) as source:
            dataset = source.load()
        transform(dataset).to_netcdf(path, mode='w')

    def daily(self, start=date(2000, 1, 1), end=None):
        return prepare_daily(self.config, self.grid, start, end or start)

    def annual_files(self):
        weather = self.cp['source']
        for role in NATIVE_NAMES:
            del weather[role + '_file_pattern']
        weather.update(root=str(self.root/'annual/MSWEP'), mswx_root=str(self.root/'annual/MSWX'),
                       file_layout='yearly', file_pattern='MSWEP_Prec_{year:04d}.nc',
                       time_reference='UTC', time_reference_source='Synthetic midnight UTC daily data')
        self.cp['build']['state_days'] = '90'
        self.cp['period'].update(start='2000-01-01', end='2000-12-31')
        config = self.reload()
        for year in (1999, 2000):
            dates = pd.date_range(f'{year}-01-01', f'{year}-12-31')
            for role, name in NATIVE_NAMES.items():
                with xr.open_dataset(self.paths[role, date(2000, 1, 1)]) as example:
                    layer = example[name].isel(time=0, drop=True).load()
                data = layer.expand_dims(time=dates)
                if role == 'tp':
                    data = data.copy(data=data.values + dates.dayofyear.to_numpy()[:, None, None] - 1)
                    path = config.source.root/f'MSWEP_Prec_{year}.nc'
                else:
                    folder = role.capitalize()
                    path = config.source.mswx_root/folder/'Daily_ByYear'/f'MSWX_{folder}_{year}.nc'
                path.parent.mkdir(parents=True, exist_ok=True)
                data.to_netcdf(path)
        return config

    def test_annual_build_matches_daily_on_leap_day_and_uses_prior_year_for_state(self):
        config = self.annual_files()
        start, end = date(2000, 2, 28), date(2000, 3, 1)
        native = self.daily(start, end)
        annual = prepare_daily(config, self.grid, start, end)
        for name in ('prec', 't_min', 't_max', 'wind'):
            xr.testing.assert_equal(native[name], annual[name])
        manifest = build(config, 'annual')
        self.assertEqual(manifest['inventory']['source']['file_count'], 8)
        self.assertEqual(manifest['inventory']['source']['mswep_mswx']['mswx_root'], str(config.source.mswx_root))
        self.assertEqual(manifest['transformations']['mswep_mswx']['file_layout'], 'yearly')
        products = Path(manifest['run_dir'])/'products'
        with xr.open_dataset(products/'daily/mswep_mswx_metsim_daily_2000.nc') as forcing:
            self.assertEqual(forcing.sizes['time'], 366)
            self.assertEqual(float(forcing.prec[-1, 0, 0]), 366.25)
        with xr.open_dataset(next((products/'state').glob('*.nc'))) as state:
            self.assertEqual(state.sizes['time'], 90)
            self.assertEqual(str(state.time.values[0])[:10], '1999-10-03')
            self.assertEqual(float(state.prec[-1, 0, 0]), 365.25)

    def test_annual_inventory_records_declared_units_and_time_evidence_separately(self):
        config = self.annual_files()
        day = date(2000, 2, 29)
        for role, units in [('tp', 'mm d**-1'), ('wind', 'm s**-1')]:
            path = source_path(config, role, day)
            with xr.open_dataset(path) as ds:
                data = ds.load()
            data[NATIVE_NAMES[role]].attrs['units'] = units
            if role == 'wind':
                data.attrs['timezone'] = 'UTC'
                data[NATIVE_NAMES[role]].attrs['cell_methods'] = 'time: mean'
            data.to_netcdf(path, mode='w')
        inventory = inspect(config, self.grid, day, day)
        rows = {r['variable']: r for r in inventory['mapping']}
        self.assertEqual(rows['tp']['units'], 'mm d**-1')
        self.assertNotIn('timezone', rows['tp']['header']['dataset'])
        self.assertEqual(rows['wind']['header']['dataset']['timezone'], 'UTC')
        self.assertEqual(rows['wind']['header']['variable']['cell_methods'], 'time: mean')
        self.assertEqual(inventory['time_reference_source'], config.source.time_reference_source)

    def test_annual_layout_rejects_time_gaps_missing_year_and_outputs_in_either_root(self):
        config = self.annual_files()
        reference = self.cp['source']['time_reference_source']
        self.cp['source']['time_reference_source'] = 'REPLACE_WITH_UTC_DAY_BASIS'
        with self.assertRaisesRegex(ConfigError, 'time_reference_source'):
            self.reload()
        self.cp['source']['time_reference_source'] = reference
        for root in (config.source.root, config.source.mswx_root):
            self.cp['paths']['output_root'] = str(root/'outputs')
            with self.assertRaisesRegex(ConfigError, 'outside source'):
                self.reload()
        path = config.source.root/'MSWEP_Prec_2000.nc'
        with xr.open_dataset(path) as ds:
            incomplete = ds.isel(time=slice(1, None)).load()
        incomplete.to_netcdf(path, mode='w')
        with self.assertRaisesRegex(SourceError, 'every UTC day'):
            prepare_daily(config, self.grid, date(2000, 2, 29), date(2000, 2, 29))
        path.unlink()
        with self.assertRaisesRegex(SourceError, 'MSWEP_Prec_2000.nc'):
            prepare_daily(config, self.grid, date(2000, 2, 29), date(2000, 2, 29))

    def source_hashes(self):
        return {str(path): hashlib.sha256(path.read_bytes()).hexdigest()
                for path in self.paths.values()}

    def test_native_values_units_provenance_and_source_bytes_preserved(self):
        before = self.source_hashes()
        daily = self.daily()
        for output, role, units, method in [
            ('prec', 'tp', 'mm day-1', 'sum'),
            ('t_min', 'tmin', 'degC', 'minimum'),
            ('t_max', 'tmax', 'degC', 'maximum'),
            ('wind', 'wind', 'm s-1', 'mean'),
        ]:
            np.testing.assert_array_equal(daily[output].values[0], self.payloads[role, date(2000, 1, 1)])
            self.assertEqual(daily[output].attrs['units'], units)
            self.assertEqual(daily[output].attrs['cell_methods'], 'time: ' + method)
        self.assertEqual(daily.attrs['source_dataset'], 'mswep_mswx')
        self.assertEqual(daily.attrs['wind_height_m'], 10)
        self.assertEqual(daily.attrs['temperature_height_m'], 2)
        self.assertEqual(self.source_hashes(), before)

    def test_cross_year_and_leap_day_use_day_of_year_without_shift(self):
        required = required_files(self.config, date(1999, 12, 31), date(2000, 1, 1))
        self.assertEqual(len(required), 8)
        self.assertEqual({path.name for path in required}, {'1999365.nc', '2000001.nc'})
        leap = self.daily(date(2000, 2, 28), date(2000, 3, 1))
        self.assertEqual([str(t)[:10] for t in leap.time.values],
                         ['2000-02-28', '2000-02-29', '2000-03-01'])
        np.testing.assert_array_equal(leap.prec[:, 0, 0], [59.25, 60.25, 61.25])
        self.assertEqual(source_path(self.config, 'tp', date(2000, 2, 29)).name, '2000060.nc')

    def test_wrong_duplicate_and_nonmidnight_timestamps_rejected(self):
        path = self.paths['tp', date(2000, 1, 1)]
        original = path.read_bytes()
        for transform in [
            lambda d: d.assign_coords(time=d.time + np.timedelta64(1, 'D')),
            lambda d: d.assign_coords(time=d.time + np.timedelta64(12, 'h')),
            lambda d: xr.concat([d, d], dim='time'),
        ]:
            with self.subTest(transform=transform):
                try:
                    self.edit('tp', transform)
                    with self.assertRaisesRegex(SourceError, 'timestamp'):
                        self.daily()
                finally:
                    path.write_bytes(original)

    def test_missing_daily_file_stops_inventory_before_output_creation(self):
        self.paths['tp', date(2000, 1, 1)].unlink()
        with self.assertRaisesRegex(SourceError, 'Missing 1 required source'):
            build(self.config, 'missing-day')
        self.assertFalse(self.config.paths.output_root.exists())

    def test_invalid_values_fail_on_active_cells(self):
        for role, value, message in [('tp', -1., 'negative'), ('wind', -1., 'negative'),
                                      ('wind', np.nan, 'non-finite'), ('tmin', np.inf, 'non-finite'),
                                      ('tmin', 30., 'minimum temperature')]:
            with self.subTest(role=role, value=value):
                path = self.paths[role, date(2000, 1, 1)]
                original = path.read_bytes()
                def change(dataset):
                    dataset[NATIVE_NAMES[role]].values[0, 0, 0] = value
                    return dataset
                try:
                    self.edit(role, change)
                    with self.assertRaisesRegex(SourceError, message):
                        self.daily()
                finally:
                    path.write_bytes(original)

    def test_units_and_conflicting_metadata_rejected(self):
        for role, attributes in [('tp', {'units': 'm'}), ('tmin', {'units': 'K'}),
                                 ('wind', {'units': 'knots'}),
                                 ('tmax', {'cell_methods': 'time: mean'}),
                                 ('wind', {'wind_reference_height_m': 2}),
                                 ('tp', {'source_time_zone': 'UTC+08:00'})]:
            with self.subTest(role=role, attributes=attributes):
                path = self.paths[role, date(2000, 1, 1)]
                original = path.read_bytes()
                def change(dataset):
                    dataset[NATIVE_NAMES[role]].attrs.update(attributes)
                    return dataset
                try:
                    self.edit(role, change)
                    with self.assertRaises(SourceError):
                        self.daily()
                finally:
                    path.write_bytes(original)

    def test_conflicting_time_bounds_rejected(self):
        def change(dataset):
            dataset['time_bounds'] = (('time', 'bounds'), np.array(
                [['1999-12-31', '2000-01-01']], dtype='datetime64[ns]'))
            dataset.time.attrs['bounds'] = 'time_bounds'
            return dataset
        self.edit('tp', change)
        with self.assertRaisesRegex(SourceError, 'time bounds'):
            self.daily()

    def test_source_grid_change_is_not_silently_remapped(self):
        self.edit('wind', lambda d: d.assign_coords(lon=d.lon + .1))
        with self.assertRaisesRegex(SourceError, 'grid changed'):
            self.daily()

    def test_read_only_roots_and_symlink_outputs_rejected(self):
        shared = self.root / 'shared'
        shared.mkdir()
        self.enterContext(patch.dict(os.environ, {'HYSIMAGENT_READONLY_ROOTS': str(shared)}))
        alias = self.root / 'source-link'
        alias.symlink_to(self.config.source.root, target_is_directory=True)
        public_alias = self.root / 'public-link'
        public_alias.symlink_to(shared, target_is_directory=True)
        for field in ('output_root', 'promote_root'):
            original = self.cp['paths'][field]
            for destination in [str(shared / 'never-create-test-output'),
                                str(self.config.source.root / 'output'),
                                str(alias / 'output'), str(public_alias / 'never-create-test-output')]:
                with self.subTest(field=field, destination=destination):
                    self.cp['paths'][field] = destination
                    with self.assertRaises(ConfigError):
                        self.reload()
            self.cp['paths'][field] = original
        self.assertFalse((self.config.source.root / 'output').exists())

    def test_symlink_source_file_cannot_escape_root(self):
        path = self.paths['tp', date(2000, 1, 1)]
        outside = self.root / 'outside.nc'
        path.rename(outside)
        path.symlink_to(outside)
        with self.assertRaisesRegex(SourceError, 'symlink|escapes source.root'):
            self.daily()

    def test_build_rechecks_output_symlink_created_after_config_loading(self):
        self.config.paths.output_root.mkdir()
        (self.config.paths.output_root / self.config.case.case_id).symlink_to(
            self.config.source.root, target_is_directory=True)
        with self.assertRaisesRegex(ConfigError, 'outside source.root'):
            build(self.config, 'must-not-create')
        self.assertFalse((self.config.source.root / 'must-not-create').exists())

    def test_cross_year_parallel_build_state_manifest_and_source_preservation(self):
        before = self.source_hashes()
        self.cp['validation']['recheck_products'] = 'false'
        config = self.reload()
        manifest = build(config, 'parallel')
        run = Path(manifest['run_dir'])
        self.assertEqual(manifest['build']['status'], 'complete')
        self.assertEqual(manifest['year_processing']['workers'], 2)
        self.assertEqual([year['year'] for year in manifest['year_processing']['years']], [1999, 2000])
        self.assertEqual(manifest['inventory']['source']['file_count'], 16)
        gap = manifest['inventory']['source']['mswep_mswx']['gap_filling']
        self.assertEqual((gap['method'], gap['affected_cells']), ('error', 0))
        self.assertIn('mswep_mswx', manifest['transformations'])
        self.assertIn('unchanged', manifest['transformations']['mswep_mswx']['prec'])
        self.assertNotIn('hourly_window_cache', manifest)
        for year, expected in [(1999, [365.25]), (2000, [1.25, 2.25])]:
            with xr.open_dataset(run / f'products/daily/mswep_mswx_metsim_daily_{year}.nc') as daily:
                np.testing.assert_array_equal(daily.prec[:, 0, 0], expected)
        with xr.open_dataset(run / 'products/state/state_1999-12-31.nc') as state:
            self.assertEqual(state.sizes['time'], 1)
            self.assertEqual(str(state.time.values[0])[:10], '1999-12-30')
            self.assertEqual(float(state.prec[0, 0, 0]), 364.25)
            self.assertNotIn('wind', state)
            self.assertEqual(state.prec.attrs['units'], 'mm day-1')
        self.assertEqual(validate_existing(config, run)['status'], 'passed')
        self.assertEqual(self.source_hashes(), before)

    def test_parallel_years_must_share_the_inventoried_native_grid(self):
        # Reverse the entire second year's coordinate and payload order. Its
        # values still map correctly, and its files agree within that year.
        for day in (date(2000, 1, 1), date(2000, 1, 2)):
            for role in NATIVE_NAMES:
                self.edit(role, lambda dataset: dataset.isel(lat=slice(None, None, -1)), day=day)
        standalone = self.daily(date(2000, 1, 1), date(2000, 1, 2))
        np.testing.assert_array_equal(standalone.prec[:, 0, 0], [1.25, 2.25])
        self.assertEqual(self.config.build.year_workers, 2)
        with self.assertRaisesRegex(SourceError, 'grid differs from inventory'):
            build(self.config, 'cross-year-grid')
        run = self.config.paths.output_root / self.config.case.case_id / 'cross-year-grid'
        self.assertFalse((run / 'reports/build_manifest.json').exists())
        self.assertFalse((run / 'products/state/state_1999-12-31.nc').exists())

    def test_state_and_forcing_must_share_one_native_grid(self):
        history_day = date(1999, 12, 30)
        for role in NATIVE_NAMES:
            self.edit(role, lambda dataset: dataset.isel(lat=slice(None, None, -1)), day=history_day)
        # State and forcing each remain individually valid. The build must
        # reject their conflicting native identities across separate reads.
        standalone = self.daily(history_day)
        np.testing.assert_array_equal(standalone.prec[0], self.payloads['tp', history_day])
        np.testing.assert_array_equal(self.daily().prec[0], self.payloads['tp', date(2000, 1, 1)])
        with self.assertRaisesRegex(SourceError, 'grid differs from inventory'):
            build(self.config, 'state-forcing-grid')
        run = self.config.paths.output_root / self.config.case.case_id / 'state-forcing-grid'
        self.assertFalse((run / 'reports/build_manifest.json').exists())

    def test_state_reader_rejects_grid_changed_after_inventory(self):
        history_day = date(1999, 12, 30)
        inventory = inspect(self.config, self.grid, history_day, date(2000, 1, 2))
        for role in NATIVE_NAMES:
            self.edit(role, lambda dataset: dataset.isel(lat=slice(None, None, -1)), day=history_day)
        with self.assertRaisesRegex(SourceError, 'grid differs from inventory'):
            prepare_daily(self.config, self.grid, history_day, history_day,
                          source_reference=inventory['source_grid'])

    def test_physical_outliers_rejected_before_daily_product_publication(self):
        self.cp['period'].update(start='2000-01-01', end='2000-01-01')
        config = self.reload()
        for role, value, message in [('tmax', 100., 'temperature outside configured range'),
                                    ('wind', 200., 'wind outside configured range')]:
            with self.subTest(role=role):
                path = self.paths[role, date(2000, 1, 1)]
                original = path.read_bytes()
                def change(dataset):
                    dataset[NATIVE_NAMES[role]].values[0, 0, 0] = value
                    return dataset
                try:
                    self.edit(role, change)
                    with self.assertRaisesRegex(SourceError, message):
                        build(config, 'bad-' + role)
                    run = config.paths.output_root / config.case.case_id / ('bad-' + role)
                    self.assertFalse((run / 'products/daily/mswep_mswx_metsim_daily_2000.nc').exists())
                    self.assertFalse((run / 'reports/build_manifest.json').exists())
                finally:
                    path.write_bytes(original)

    def test_state_history_outliers_rejected_after_valid_daily_build(self):
        self.cp['period'].update(start='2000-01-01', end='2000-01-01')
        config = self.reload()
        history_day = date(1999, 12, 31)
        for role, value in [('tmin', -100.), ('wind', 200.)]:
            with self.subTest(role=role):
                path = self.paths[role, history_day]
                original = path.read_bytes()
                def change(dataset):
                    dataset[NATIVE_NAMES[role]].values[0, 0, 0] = value
                    return dataset
                try:
                    self.edit(role, change, day=history_day)
                    with self.assertRaisesRegex(SourceError, '1999-12-31: .*outside configured range'):
                        build(config, 'bad-state-' + role)
                    run = config.paths.output_root / config.case.case_id / ('bad-state-' + role)
                    self.assertTrue((run / 'products/daily/mswep_mswx_metsim_daily_2000.nc').is_file())
                    self.assertFalse((run / 'products/state/state_2000-01-01.nc').exists())
                    self.assertFalse((run / 'reports/build_manifest.json').exists())
                finally:
                    path.write_bytes(original)


if __name__ == '__main__':
    unittest.main()
