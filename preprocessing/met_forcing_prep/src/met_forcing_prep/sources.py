"""Meteorological source adapters for the common MetSim daily-input schema."""

from __future__ import annotations

import logging
import stat
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from datetime import date
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
import xarray as xr

from .config import MetForcingConfig
from .domain import TargetGrid


LOGGER = logging.getLogger("met_forcing_prep")
REQUIRED_DAILY_VARS = ("prec", "t_min", "t_max", "wind")


class SourceError(RuntimeError):
    """Raised when meteorological source data violate their adapter contract."""


def _dates(start: date, end: date) -> pd.DatetimeIndex:
    return pd.date_range(start.isoformat(), end.isoformat(), freq="D")


def _normalize_units(value: Any) -> str:
    return " ".join(str(value or "").strip().lower().replace("_", " ").split())


def _check_units(
    config: MetForcingConfig,
    path: Path,
    variable: xr.DataArray,
    accepted: set[str],
) -> None:
    actual = _normalize_units(variable.attrs.get("units"))
    normalized = {unit.lower() for unit in accepted}
    if actual in normalized:
        return
    message = (
        f"{path}: variable {variable.name!r} units {variable.attrs.get('units')!r} "
        f"do not match {sorted(accepted)}"
    )
    if config.source.allow_metadata_override:
        LOGGER.warning("metadata override: %s", message)
        return
    raise SourceError(message)


def _match_coordinates(
    source: np.ndarray,
    target: np.ndarray,
    name: str,
    tolerance: float,
) -> np.ndarray:
    source = np.asarray(source, dtype=float)
    target = np.asarray(target, dtype=float)
    indices: list[int] = []
    for value in target:
        matches = np.flatnonzero(np.isclose(source, value, atol=tolerance, rtol=0.0))
        if matches.size != 1:
            raise SourceError(
                f"Cannot uniquely match target {name}={value:.8f}; matches={matches.size}"
            )
        indices.append(int(matches[0]))
    return np.asarray(indices, dtype=int)


def _common_daily_dataset(
    config: MetForcingConfig,
    grid: TargetGrid,
    days: pd.DatetimeIndex,
    prec: np.ndarray,
    t_min: np.ndarray,
    t_max: np.ndarray,
    wind: np.ndarray,
) -> xr.Dataset:
    coords = {"time": days, "lat": grid.lat, "lon": grid.lon}
    dataset = xr.Dataset(
        data_vars={
            "prec": (
                ("time", "lat", "lon"),
                prec.astype(np.float32),
                {"long_name": "daily precipitation total", "units": "mm day-1"},
            ),
            "t_min": (
                ("time", "lat", "lon"),
                t_min.astype(np.float32),
                {"long_name": "daily minimum air temperature", "units": "degC"},
            ),
            "t_max": (
                ("time", "lat", "lon"),
                t_max.astype(np.float32),
                {"long_name": "daily maximum air temperature", "units": "degC"},
            ),
            "wind": (
                ("time", "lat", "lon"),
                wind.astype(np.float32),
                {"long_name": "daily mean wind speed", "units": "m s-1"},
            ),
        },
        coords=coords,
        attrs={
            "title": "Standard daily meteorological input for MetSim",
            "source_dataset": config.source.dataset,
            "grid_id": config.case.grid_id,
            "source_time_basis": config.source.time_basis,
            "day_boundary_hour": config.source.day_boundary_hour,
            "Conventions": "CF-1.8",
        },
    )
    dataset["time"].attrs.update(standard_name="time", axis="T")
    dataset["lat"].attrs.update(
        standard_name="latitude", units="degrees_north", axis="Y"
    )
    dataset["lon"].attrs.update(
        standard_name="longitude", units="degrees_east", axis="X"
    )
    return dataset


def required_source_files(
    config: MetForcingConfig,
    start: date,
    end: date,
) -> tuple[Path, ...]:
    if config.source.dataset == "era5land":
        from .era5land import required_files
        return required_files(config, start, end)
    if config.source.dataset == "mswep_mswx":
        from .mswep_mswx import required_files
        return required_files(config, start, end)
    raise SourceError(f"Unsupported meteorological source: {config.source.dataset}")


def _source_stat(path: Path):
    try:
        return path.stat()
    except FileNotFoundError:
        return None


def source_inventory(
    config: MetForcingConfig,
    start: date,
    end: date,
) -> dict[str, Any]:
    files = required_source_files(config, start, end)
    missing, records = [], []
    native = config.source.dataset == "mswep_mswx"
    metadata_workers = min(4, len(files)) if native else 1
    if native:
        LOGGER.info('Inventorying meteorological source files: %s files with %s metadata workers',
                    len(files), metadata_workers)
    pool_context = (ThreadPoolExecutor(max_workers=metadata_workers)
                    if native and metadata_workers else nullcontext())
    with pool_context as pool:
        # Executor.map retains input order even when network metadata arrives
        # out of order. Each path has exactly one stat; ERA5 remains serial.
        try:
            metadata = pool.map(_source_stat, files) if pool is not None else map(_source_stat, files)
            for index, (path, info) in enumerate(zip(files, metadata), 1):
                if info is None or not stat.S_ISREG(info.st_mode):
                    missing.append(str(path))
                    if not native:
                        continue
                else:
                    records.append({'path': str(path), 'size_bytes': info.st_size, 'mtime_ns': info.st_mtime_ns})
                if index % 256 == 0:
                    LOGGER.info('Inventoried meteorological source files: %s/%s', index, len(files))
        except BaseException:
            if pool is not None:
                # Do not drain thousands of queued remote stats on an I/O
                # failure; context exit waits only for already running calls.
                pool.shutdown(wait=False, cancel_futures=True)
            raise
    if missing:
        preview = "\n".join(missing[:10])
        suffix = f"\n... and {len(missing) - 10} more" if len(missing) > 10 else ""
        raise SourceError(f"Missing {len(missing)} required source file(s):\n{preview}{suffix}")
    return {
        "dataset": config.source.dataset,
        "root": str(config.source.root),
        "start": start.isoformat(),
        "end": end.isoformat(),
        "time_basis": config.source.time_basis,
        "day_boundary_hour": config.source.day_boundary_hour,
        **({"metadata_workers": metadata_workers} if native else {}),
        "file_count": len(records),
        "total_size_bytes": sum(record["size_bytes"] for record in records),
        "files": records,
    }


def prepare_daily(
    config: MetForcingConfig,
    grid: TargetGrid,
    start: date,
    end: date,
    *, era5_mapping: dict | None = None, era5_cache=None, source_reference=None,
) -> xr.Dataset:
    if config.source.dataset == "era5land":
        from .era5land import prepare_daily as prepare_era5land
        return prepare_era5land(config, grid, start, end, gap_filling=era5_mapping,
                               hourly_cache=era5_cache)
    if config.source.dataset == "mswep_mswx":
        from .mswep_mswx import prepare_daily as prepare_mswep_mswx
        return prepare_mswep_mswx(config, grid, start, end, source_reference=source_reference)
    raise SourceError(f"Unsupported meteorological source: {config.source.dataset}")


def iter_year_periods(start: date, end: date) -> Iterable[tuple[int, date, date]]:
    for year in range(start.year, end.year + 1):
        yield year, max(start, date(year, 1, 1)), min(end, date(year, 12, 31))
