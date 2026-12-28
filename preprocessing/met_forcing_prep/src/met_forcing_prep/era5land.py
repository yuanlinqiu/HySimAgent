"""CDS ERA5-Land NetCDF to UTC daily MetSim input.

Accumulated tp uses forecast steps 01..24 (next-day 00 UTC). An explicit
hourly_increment mode accepts de-accumulated, interval-end hourly totals.
"""
from __future__ import annotations

from collections import OrderedDict
from contextlib import contextmanager
from datetime import date, timedelta
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from .config import DAILY_VARIABLES, MetForcingConfig
from .domain import TargetGrid
from .sources import SourceError, _check_units, _common_daily_dataset, _match_coordinates

VARIABLES = ("tp", "t2m", "u10", "v10")
UNITS = {"tp": {"m"}, "t2m": {"k", "kelvin"},
         "tmin": {"k", "kelvin"}, "tmax": {"k", "kelvin"},
         "wind": {"m s-1", "m/s", "m s**-1"},
         "u10": {"m s-1", "m/s", "m s**-1"}, "v10": {"m s-1", "m/s", "m s**-1"}}
LOG = logging.getLogger(__name__)


class HourlyWindowCache:
    """Build-local LRU of decoded windows, bounded by bytes and source metadata."""

    def __init__(self, max_bytes: int):
        self.max_bytes = max_bytes
        self.entries = OrderedDict()
        self.current_bytes = self.peak_bytes = self.hits = self.misses = 0

    def _remove(self, key):
        entry = self.entries.pop(key, None)
        if entry is not None:
            self.current_bytes -= entry["bytes"]

    def clear(self):
        self.entries.clear()
        self.current_bytes = 0

    def entry(self, path, variable, stamp):
        key = (str(path), variable)
        entry = self.entries.get(key)
        if entry is not None and entry["stamp"] != stamp:
            self._remove(key)
            entry = None
        return entry

    def read(self, path, variable, stamp, header, times, bounds, load):
        key = (str(path), variable)
        first_lat, last_lat, first_lon, last_lon = bounds
        entry = self.entry(path, variable, stamp)
        if entry is not None:
            row, stop_row, col, stop_col = entry["bounds"]
            first_time = int(np.searchsorted(entry["times"], times[0]))
            last_time = int(np.searchsorted(entry["times"], times[-1], side="right"))
            if (row <= first_lat <= last_lat <= stop_row and
                    col <= first_lon <= last_lon <= stop_col and
                    np.array_equal(entry["times"][first_time:last_time], times)):
                self.entries.move_to_end(key)
                self.hits += 1
                return entry["values"][first_time:last_time,
                                       first_lat - row:last_lat - row + 1,
                                       first_lon - col:last_lon - col + 1]
        self.misses += 1
        values = load()
        after = path.stat()
        if (after.st_size, after.st_mtime_ns) != stamp:
            raise SourceError(f"{path}: source changed while reading an hourly window")
        # Detached coordinates and attributes share the existing byte budget.
        # No Dataset/backend handle is retained between source reads.
        size = (values.nbytes + times.nbytes + sum(header[name].nbytes for name in ("time", "lat", "lon"))
                + len(repr(header.attrs).encode()) + 4096)
        if size <= self.max_bytes:
            self._remove(key)
            while self.entries and self.current_bytes + size > self.max_bytes:
                self._remove(next(iter(self.entries)))
            values.setflags(write=False)
            metadata = xr.Dataset(coords={name: header[name].copy(deep=True)
                                          for name in ("time", "lat", "lon")}, attrs=dict(header.attrs))
            self.entries[key] = {"stamp": stamp, "times": times.copy(), "values": values,
                                 "header": metadata, "bounds": bounds, "bytes": size}
            self.current_bytes += size
            self.peak_bytes = max(self.peak_bytes, self.current_bytes)
        return values

    def summary(self):
        return {"max_bytes": self.max_bytes, "peak_bytes": self.peak_bytes,
                "hits": self.hits, "misses": self.misses,
                "scope": "one build; source path, variable, size and mtime; no persisted source copies"}


def variables(config: MetForcingConfig) -> tuple[str, ...]:
    if config.source.temporal_mode == "daily":
        return DAILY_VARIABLES
    return VARIABLES


def _times(variable: str, start: date, end: date, mode: str = "hourly") -> pd.DatetimeIndex:
    if mode == "daily":
        return pd.date_range(start, end, freq="D")
    # Instantaneous fields: D 00..23. Precipitation intervals: D 01..D+1 00.
    shift = pd.Timedelta(hours=1 if variable == "tp" else 0)
    return pd.date_range(pd.Timestamp(start) + shift,
                         pd.Timestamp(end) + pd.Timedelta(hours=23) + shift, freq="h")


def _path(config: MetForcingConfig, variable: str, month: pd.Period) -> Path:
    pattern = config.source.daily_file_patterns.get(variable, config.source.file_pattern)
    return config.source.root / pattern.format(
        variable=variable, year=month.year, month=month.month)


def required_files(config: MetForcingConfig, start: date, end: date) -> tuple[Path, ...]:
    paths = set()
    for variable in variables(config):
        times = _times(variable, start, end, config.source.temporal_mode)
        for month in pd.period_range(times[0], times[-1], freq="M"):
            paths.add(_path(config, variable, month))
    return tuple(sorted(paths))


def _normalize(data: xr.DataArray, path: Path) -> xr.DataArray:
    aliases = {"valid_time": "time", "latitude": "lat", "longitude": "lon"}
    data = data.rename({old: new for old, new in aliases.items() if old in data.dims})
    if set(data.dims) != {"time", "lat", "lon"}:
        raise SourceError(f"{path}: {data.name} needs time/lat/lon only; got {data.dims}. "
                          "Resolve forecast step, expver or ensemble dimensions explicitly upstream.")
    for name in ("time", "lat", "lon"):
        if name not in data.coords or data[name].dims != (name,):
            raise SourceError(f"{path}: {name} must be a one-dimensional coordinate")
    lon = np.asarray(data.lon.values, dtype=float)
    if not np.isfinite(lon).all() or np.any(lon < -180) or np.any(lon > 360):
        raise SourceError(f"{path}: invalid longitude coordinates")
    data = data.assign_coords(lon=(lon + 180) % 360 - 180).sortby("lon").sortby("lat")
    for name in ("lat", "lon"):
        values = np.asarray(data[name].values, dtype=float)
        if not len(values) or not np.isfinite(values).all() or np.any(np.diff(values) <= 0):
            raise SourceError(f"{path}: {name} must have finite unique centers")
        if name == "lat" and np.any(np.abs(values) > 90):
            raise SourceError(f"{path}: invalid latitude coordinates")
    return data.transpose("time", "lat", "lon")


def _indices(config: MetForcingConfig, source: np.ndarray, target: np.ndarray, name: str) -> np.ndarray:
    tolerance = config.validation.coordinate_tolerance_deg
    if config.source.spatial_method == "exact":
        return _match_coordinates(source, target, name, tolerance)
    if np.any(target < source.min() - tolerance) or np.any(target > source.max() + tolerance):
        raise SourceError(f"ERA5-Land target {name} outside source centers; extrapolation refused")
    # Source axes sorted ascending; numerical ties choose the lower coordinate.
    distances = np.abs(source[:, None] - target[None, :])
    ties = np.isclose(distances, distances.min(axis=0), rtol=0, atol=1e-12)
    return np.argmax(ties, axis=0)


@contextmanager
def _source(path, variable, hourly_cache):
    """Expose normalized metadata and a lazy window reader with one source lifetime."""
    if not path.is_file():
        raise SourceError(f"Missing ERA5-Land input: {path}")
    stat = path.stat()
    stamp = (stat.st_size, stat.st_mtime_ns)
    cache = hourly_cache if hourly_cache is not None and hourly_cache.max_bytes > 0 else None
    entry = cache.entry(path, variable, stamp) if cache is not None else None
    dataset = data = None

    def open_data():
        nonlocal dataset, data
        if data is None:
            dataset = xr.open_dataset(path)
            if variable not in dataset:
                raise SourceError(f"{path}: missing ERA5-Land variable {variable}")
            data = _normalize(dataset[variable], path)
            # Keep upstream daily-processing provenance in cached headers too.
            data.attrs = dict(data.attrs)
            for key in ("source_time_zone", "daily_method", "wind_reference_height_m"):
                if key in dataset.attrs:
                    data.attrs.setdefault(key, dataset.attrs[key])
        return data

    try:
        header = entry["header"] if entry is not None else open_data()

        def window(wanted, lat, lon):
            first_lat, last_lat = int(np.min(lat)), int(np.max(lat))
            first_lon, last_lon = int(np.min(lon)), int(np.max(lon))
            current = path.stat()
            if (current.st_size, current.st_mtime_ns) != stamp:
                raise SourceError(f"{path}: source changed while reading an hourly window")

            def load():
                return open_data().sel(time=wanted).isel(
                    lat=slice(first_lat, last_lat + 1), lon=slice(first_lon, last_lon + 1)).values

            values = (cache.read(path, variable, stamp, header, wanted.values,
                                 (first_lat, last_lat, first_lon, last_lon), load)
                      if cache is not None else load())
            return values, first_lat, first_lon

        yield header, window
    finally:
        if dataset is not None:
            dataset.close()


def _monthly_sources(config, grid, variable, start, end, hourly_cache):
    """Validate source windows; annual daily files need only one header check."""
    expected = _times(variable, start, end, config.source.temporal_mode)
    seen = []
    reference_axes = None
    windows = []
    for month in pd.period_range(expected[0], expected[-1], freq="M"):
        path = _path(config, variable, month)
        wanted = expected[expected.to_period("M") == month]
        if config.source.temporal_mode == "daily" and windows and windows[-1][0] == path:
            windows[-1] = (path, windows[-1][1].append(wanted))
        else:
            windows.append((path, wanted))
    for path, wanted in windows:
        with _source(path, variable, hourly_cache) as (data, window_read):
            if config.source.temporal_mode == "daily":
                statistic = {"tp": "sum", "tmin": "minimum", "tmax": "maximum", "wind": "mean"}[variable]
                if (str(data.attrs.get("source_time_zone", "")).lower() not in {"utc", "utc+00:00"}
                        or " ".join(str(data.attrs.get("cell_methods", "")).split()) != f"time: {statistic}"):
                    raise SourceError(f"{path}: daily {variable} requires source_time_zone=UTC and cell_methods='time: {statistic}'")
                if variable == "wind" and data.attrs.get("wind_reference_height_m", 10) != 10:
                    raise SourceError(f"{path}: daily wind must be at 10 m")
            _check_units(config, path, xr.DataArray(name=variable, attrs=data.attrs), UNITS[variable])
            axes = (data.lat.values, data.lon.values)
            if reference_axes is not None and any(
                not np.array_equal(previous, current) for previous, current in zip(reference_axes, axes)
            ):
                raise SourceError(f"{path}: source grid changed between months")
            reference_axes = axes
            lat = _indices(config, data.lat.values, grid.lat, "lat")
            lon = _indices(config, data.lon.values, grid.lon, "lon")
            times = pd.DatetimeIndex(data.time.values)
            if times.hasnans or times.has_duplicates or not times.is_monotonic_increasing:
                raise SourceError(f"{path}: invalid, duplicate or unordered timestamps")
            if config.source.temporal_mode == "daily" and not times.equals(times.normalize()):
                raise SourceError(f"{path}: daily timestamps must label the represented UTC day at 00:00")
            selected_times = times[(times >= wanted[0]) & (times <= wanted[-1])]
            if not np.array_equal(selected_times.values, wanted.values):
                cadence = config.source.temporal_mode
                raise SourceError(f"{path}: incomplete {cadence} coverage for {variable}: "
                                  f"{wanted[0]}..{wanted[-1]}")
            seen.extend(selected_times)
            record = {"variable": variable, "path": str(path),
                            "start": str(wanted[0]), "end": str(wanted[-1]),
                            "source_lat": data.lat.values[lat].tolist(),
                            "source_lon": data.lon.values[lon].tolist(),
                            "max_lat_offset_deg": float(np.max(np.abs(data.lat.values[lat] - grid.lat))),
                            "max_lon_offset_deg": float(np.max(np.abs(data.lon.values[lon] - grid.lon)))}
            if config.source.temporal_mode == "daily":
                record["daily_metadata"] = {key: data.attrs.get(key) for key in
                    ("units", "cell_methods", "source_time_zone", "daily_method")}
            yield data, window_read, wanted, lat, lon, record
    if not np.array_equal(pd.DatetimeIndex(seen).values, expected.values):
        raise SourceError(f"ERA5-Land {variable}: time coverage differs")


def _read(config: MetForcingConfig, grid: TargetGrid, variable: str,
          start: date, end: date, *, values: bool,
          gap_filling: dict | None = None,
          hourly_cache: HourlyWindowCache | None = None) -> tuple[np.ndarray | None, list[dict]]:
    pieces, records = [], []
    for data, window_read, wanted, lat, lon, record in _monthly_sources(
            config, grid, variable, start, end, hourly_cache):
        records.append(record)
        if values:
            path = record["path"]
            month = wanted[0].to_period("M")
            LOG.info("Reading ERA5-Land %s %s: %s..%s", variable, month, wanted[0], wanted[-1])
            fills = (gap_filling or {}).get("cells", [])
            try:
                donor_lat = np.array([data.get_index("lat").get_loc(fill["donor_lat"]) for fill in fills], dtype=int)
                donor_lon = np.array([data.get_index("lon").get_loc(fill["donor_lon"]) for fill in fills], dtype=int)
            except KeyError as exc:
                raise SourceError(f"{path}: gap-fill donor is no longer on the source grid") from exc
            window, first_lat, first_lon = window_read(
                wanted,
                np.concatenate((lat, donor_lat)), np.concatenate((lon, donor_lon)))
            primary = np.take(np.take(window, lat - first_lat, axis=1), lon - first_lon, axis=2)
            # np.take owns its result, including for cached read-only windows;
            # gap filling can update it without another same-dtype copy.
            array = np.asarray(primary, dtype=np.float64)
            for index, fill in enumerate(fills):
                i, j = fill["target_index"]
                if variable not in fill["masked_variables"]:
                    continue
                missing = ~np.isfinite(array[:, i, j])
                if missing.any():
                    donor = window[:, donor_lat[index] - first_lat, donor_lon[index] - first_lon]
                    if not np.isfinite(donor).all():
                        raise SourceError(f"{path}: gap-fill donor is no longer complete")
                    array[missing, i, j] = donor[missing]
            pieces.append(array)
    if not values:
        return None, records
    return (pieces[0] if len(pieces) == 1 else np.concatenate(pieces, axis=0)), records


def _distance_km(lat: float, lon: float, source_lat: np.ndarray, source_lon: np.ndarray) -> np.ndarray:
    phi, phi_source = np.deg2rad(lat), np.deg2rad(source_lat)
    a = np.sin((phi_source - phi) / 2) ** 2 + np.cos(phi) * np.cos(phi_source) * np.sin(np.deg2rad(source_lon - lon) / 2) ** 2
    return 6371.0 * 2 * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def _gap_fill_plan(config: MetForcingConfig, grid: TargetGrid, start: date, end: date,
                   *, hourly_cache: HourlyWindowCache | None = None, mapping: list | None = None) -> dict:
    """Map fixed non-land cells using one spatial slice per variable."""
    plan = {"method": config.source.gap_fill, "window_start": str(start), "window_end": str(end),
            "max_distance_km": config.source.gap_fill_max_distance_km,
            "max_affected_fraction": config.source.gap_fill_max_fraction, "cells": [],
            "mask_basis": "fixed_spatial", "mask_samples": []}
    if config.source.gap_fill == "error":
        plan['affected_cells'] = 0  # This strict policy never fills a target cell.
        return plan
    used = grid.mask > 0 if config.domain.mask_mode == "domain" else np.ones(grid.shape, dtype=bool)
    counts = {name: np.zeros(grid.shape, dtype=np.int64) for name in variables(config)}
    common_valid = None
    reference_axes = None
    # Limit reads to the target rectangle plus the configured donor search radius.
    margin_lat = np.rad2deg(config.source.gap_fill_max_distance_km / 6371.0)
    cosine = np.cos(np.deg2rad(min(89.9, float(np.max(np.abs(grid.lat))) + margin_lat)))
    margin_lon = margin_lat / cosine
    for name in variables(config):
        sampled = False
        sample_count = 0
        for data, window_read, wanted, ilat, ilon, record in _monthly_sources(
                config, grid, name, start, end, hourly_cache):
            if mapping is not None:
                mapping.append(record)
            sample_count += len(wanted)
            axes = (data.lat.values, data.lon.values)
            if reference_axes is None:
                reference_axes = axes
            elif any(not np.array_equal(a, b) for a, b in zip(reference_axes, axes)):
                raise SourceError("Gap filling requires identical source grids across variables and months")
            # Later files need only header/time coverage checks here. Values are
            # read and checked when generating daily products, without a prescan.
            if sampled:
                continue
            LOG.info("Reading ERA5-Land spatial mask %s at %s", name, wanted[0])
            candidate_ilat = np.flatnonzero((axes[0] >= grid.lat.min() - margin_lat) &
                                           (axes[0] <= grid.lat.max() + margin_lat))
            candidate_ilon = np.flatnonzero((axes[1] >= grid.lon.min() - margin_lon) &
                                           (axes[1] <= grid.lon.max() + margin_lon))
            window, first_lat, first_lon = window_read(
                wanted[:1], np.concatenate((ilat, candidate_ilat)),
                np.concatenate((ilon, candidate_ilon)))
            primary = np.take(np.take(window, ilat - first_lat, axis=1), ilon - first_lon, axis=2)
            counts[name] += (~np.isfinite(primary)).sum(axis=0)
            if not len(candidate_ilat) or not len(candidate_ilon):
                valid = np.zeros((len(candidate_ilat), len(candidate_ilon)), dtype=bool)
            else:
                neighborhood = np.take(np.take(window, candidate_ilat - first_lat, axis=1),
                                       candidate_ilon - first_lon, axis=2)
                valid = np.isfinite(neighborhood).all(axis=0)
            common_valid = valid if common_valid is None else common_valid & valid
            candidate_lat, candidate_lon = axes[0][candidate_ilat], axes[1][candidate_ilon]
            plan["mask_samples"].append({"variable": name, "path": record["path"],
                                         "time": str(wanted[0])})
            sampled = True
        counts[name] *= sample_count
    affected = used & np.logical_or.reduce([count > 0 for count in counts.values()])
    fraction = float(affected.sum() / used.sum())
    plan.update(affected_cells=int(affected.sum()), affected_fraction=fraction,
                active_cells=int(used.sum()))
    if fraction > config.source.gap_fill_max_fraction:
        raise SourceError(f"Gap filling affects {fraction:.3%} of active cells; exceeds configured fraction limit")
    lat_mesh, lon_mesh = np.meshgrid(candidate_lat, candidate_lon, indexing="ij")
    for i, j in zip(*np.where(affected)):
        distance = _distance_km(float(grid.lat[i]), float(grid.lon[j]), lat_mesh, lon_mesh)
        eligible = common_valid & (distance <= config.source.gap_fill_max_distance_km)
        if not eligible.any():
            raise SourceError(f"No complete gap-fill donor within {config.source.gap_fill_max_distance_km} km of target ({grid.lat[i]}, {grid.lon[j]})")
        best = distance[eligible].min()
        # Stable tie break: smaller latitude, then longitude on ascending source axes.
        row, col = np.argwhere(eligible & np.isclose(distance, best, rtol=0, atol=1e-6))[0]
        plan["cells"].append({"target_index": [int(i), int(j)],
                              "target_lat": float(grid.lat[i]), "target_lon": float(grid.lon[j]),
                              "original_source_lat": float(reference_axes[0][ilat[i]]),
                              "original_source_lon": float(reference_axes[1][ilon[j]]),
                              "donor_lat": float(candidate_lat[row]), "donor_lon": float(candidate_lon[col]),
                              "distance_km": float(distance[row, col]),
                              "masked_variables": [name for name, count in counts.items() if count[i, j]],
                              "expected_filled_values": {name: int(count[i, j]) for name, count in counts.items()}})
    return plan


def inspect(config: MetForcingConfig, grid: TargetGrid, start: date, end: date,
            *, hourly_cache: HourlyWindowCache | None = None) -> dict:
    mapping = []
    if config.source.gap_fill == "error":
        for variable in variables(config):
            _, records = _read(config, grid, variable, start, end, values=False, hourly_cache=hourly_cache)
            mapping.extend(records)
    gap_filling = _gap_fill_plan(config, grid, start, end, hourly_cache=hourly_cache, mapping=mapping)
    daily = config.source.temporal_mode == "daily"
    return {"spatial_method": config.source.spatial_method,
            "precipitation_mode": config.source.precipitation_mode,
            "temporal_mode": config.source.temporal_mode,
            "precipitation_interval": "represented UTC day; precomputed daily total, no timestamp shift" if daily else "day 01 UTC through next day 00 UTC (interval ends)",
            "temperature_sampling": "precomputed UTC daily min/max" if daily else "hourly 00..23 UTC",
            "wind_hours_utc": [] if daily else list(range(24)),
            "accumulation_tolerance_m": config.source.accumulation_tolerance_m,
            "wind_height_m": 10, "mapping": mapping,
            "gap_filling": gap_filling}


def prepare_daily(config: MetForcingConfig, grid: TargetGrid, start: date, end: date,
                  *, gap_filling: dict | None = None,
                  hourly_cache: HourlyWindowCache | None = None) -> xr.Dataset:
    if gap_filling is None and config.source.gap_fill == "nearest_valid":
        window_start = config.period.start - timedelta(days=config.build.state_days)
        gap_filling = inspect(config, grid, window_start, config.period.end,
                              hourly_cache=hourly_cache)["gap_filling"]
    # A daily year has fewer samples than an hourly month. Read it in one
    # window to avoid reopening annual archives for each month on mounted disks.
    # Hourly inputs retain the monthly bound and last tp endpoint.
    daily = []
    used = grid.mask > 0 if config.domain.mask_mode == "domain" else np.ones(grid.shape, dtype=bool)
    precomputed = config.source.temporal_mode == "daily"
    for period in pd.period_range(start, end, freq="Y" if precomputed else "M"):
        first, last = max(start, period.start_time.date()), min(end, period.end_time.date())
        days = pd.date_range(first, last, freq="D")
        arrays = {}
        for name in variables(config):
            raw, _ = _read(config, grid, name, first, last, values=True, gap_filling=gap_filling,
                           hourly_cache=hourly_cache)
            samples = 1 if precomputed else 24
            arrays[name] = raw.reshape((len(days), samples, *grid.shape))
            if not np.isfinite(arrays[name][:, :, used]).all():
                raise SourceError(f"ERA5-Land {name}: non-finite values on used cells")
        tp = arrays.pop("tp")
        if np.any(tp[:, :, used] < 0):
            raise SourceError("ERA5-Land tp: negative precipitation")
        if precomputed:
            prec = tp[:, 0] * 1000.0
        elif config.source.precipitation_mode == "forecast_accumulated":
            if np.any(np.diff(tp, axis=1)[:, :, used] < -config.source.accumulation_tolerance_m):
                raise SourceError("ERA5-Land tp decreases within forecast day; check precipitation_mode")
            prec = tp[:, -1] * 1000.0
        else:
            prec = tp.sum(axis=1) * 1000.0
        if precomputed:
            t_min, t_max = arrays["tmin"][:, 0] - 273.15, arrays["tmax"][:, 0] - 273.15
        else:
            temp = arrays.pop("t2m")
            t_min, t_max = temp.min(axis=1) - 273.15, temp.max(axis=1) - 273.15
            del temp
        if np.any(t_min[:, used] > t_max[:, used]):
            raise SourceError("ERA5-Land daily minimum temperature exceeds maximum")
        wind = arrays["wind"][:, 0] if precomputed else np.hypot(arrays["u10"], arrays["v10"]).mean(axis=1)
        if np.any(wind[:, used] < 0):
            raise SourceError("ERA5-Land wind: negative wind speed")
        daily.append(_common_daily_dataset(config, grid, days, prec,
                                           t_min, t_max, wind))
    result = xr.concat(daily, dim="time")
    result.attrs.update(precipitation_mode=config.source.precipitation_mode,
                        gap_fill=config.source.gap_fill,
                        gap_fill_affected_cells=len((gap_filling or {}).get("cells", [])),
                        temporal_mode=config.source.temporal_mode,
                        spatial_method=config.source.spatial_method, wind_height_m=10)
    if config.source.temporal_mode == "daily":
        result.attrs["wind_sampling"] = "precomputed UTC daily mean speed"
    else:
        result.attrs["wind_sampling_hours"] = 1
    return result
