"""Inventory, build, validation, and promotion orchestration."""

from __future__ import annotations

import hashlib
import json
import logging
import multiprocessing
import os
import platform
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import netCDF4
import numpy as np
import pandas as pd
import rasterio
import xarray as xr

from . import __version__
from .config import MetForcingConfig, check_output_path
from .domain import (
    TargetGrid,
    aggregate_elevation,
    inventory_elevation,
    load_target_grid,
    make_metsim_domain,
)
from .sources import iter_year_periods, prepare_daily, source_inventory
from .validation import _check_daily_dataset, daily_product_path, product_paths, validate_run

LOG = logging.getLogger(__name__)
_YEAR_CONTEXT = None


class BuildError(RuntimeError):
    """Raised when a MetSim input package cannot be built safely."""


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def sha256_file(path: Path, block_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(block_size):
            digest.update(block)
    return digest.hexdigest()


def _git_state(start: Path) -> dict[str, Any]:
    current = start.resolve()
    root: Path | None = None
    for candidate in (current, *current.parents):
        if (candidate / ".git").exists():
            root = candidate
            break
    if root is None:
        return {"root": None, "commit": None, "dirty": None}
    try:
        commit = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        status = subprocess.run(
            ["git", "-C", str(root), "status", "--short"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return {"root": str(root), "commit": None, "dirty": None}
    return {"root": str(root), "commit": commit, "dirty": bool(status.strip())}


def _environment() -> dict[str, str]:
    return {
        "python": platform.python_version(),
        "met_forcing_prep": __version__,
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "xarray": xr.__version__,
        "netCDF4": netCDF4.__version__,
        "rasterio": rasterio.__version__,
        "executable": sys.executable,
    }


def inventory_config(
    config: MetForcingConfig,
    grid: TargetGrid | None = None,
    *, hourly_cache=None,
) -> dict[str, Any]:
    grid = grid or load_target_grid(config.paths.domain)
    state_start = config.period.start - timedelta(days=config.build.state_days)
    meteorology = source_inventory(config, state_start, config.period.end)
    if config.source.dataset == "era5land":
        from .era5land import inspect
        meteorology["era5land"] = inspect(config, grid, state_start, config.period.end,
                                        hourly_cache=hourly_cache)
    elif config.source.dataset == "mswep_mswx":
        from .mswep_mswx import inspect
        meteorology["mswep_mswx"] = inspect(config, grid, state_start, config.period.end)
    elevation = inventory_elevation(config, grid)
    return {
        "case_id": config.case.case_id,
        "grid_id": config.case.grid_id,
        "domain": {"path": str(config.paths.domain), "sha256": sha256_file(config.paths.domain), **grid.summary()},
        "period": {
            "forcing_start": config.period.start.isoformat(),
            "forcing_end": config.period.end.isoformat(),
            "state_start": state_start.isoformat(),
            "state_days": config.build.state_days,
        },
        "source": meteorology,
        "elevation": elevation.as_dict(),
    }


def _netcdf_encoding(dataset: xr.Dataset, compression_level: int) -> dict[str, dict[str, Any]]:
    encoding: dict[str, dict[str, Any]] = {}
    for name in dataset.data_vars:
        encoding[name] = {
            "zlib": True,
            "complevel": compression_level,
            "shuffle": True,
        }
        if np.issubdtype(dataset[name].dtype, np.floating):
            encoding[name]["dtype"] = "float32"
            encoding[name]["_FillValue"] = np.float32(np.nan)
    if "time" in dataset.coords:
        first = pd.Timestamp(dataset["time"].values[0]).normalize()
        encoding["time"] = {
            "units": f"days since {first:%Y-%m-%d 00:00:00}",
            "calendar": "proleptic_gregorian",
            "dtype": "float64",
            "_FillValue": None,
        }
    return encoding


def _write_netcdf(path: Path, dataset: xr.Dataset, compression_level: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    if temporary.exists():
        temporary.unlink()
    dataset.to_netcdf(
        temporary,
        engine="netcdf4",
        encoding=_netcdf_encoding(dataset, compression_level),
    )
    os.replace(temporary, path)


def _new_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def _product_record(path: Path, run_dir: Path, hash_content: bool = True) -> dict[str, Any]:
    stat = path.stat()
    return {
        "path": str(path.relative_to(run_dir)),
        "size_bytes": stat.st_size,
        **({"sha256": sha256_file(path)} if hash_content else {"mtime_ns": stat.st_mtime_ns}),
    }


def _manifest(
    config: MetForcingConfig,
    run_dir: Path,
    inventory: dict[str, Any],
    validation: dict[str, Any],
) -> dict[str, Any]:
    products = product_paths(config, run_dir)
    product_files = sorted((run_dir / "products").rglob("*.nc"))
    config_hash = sha256_file(config.config_path)
    identity = {
        "dataset": config.source.dataset,
        "grid_id": config.case.grid_id,
        "start": config.period.start.isoformat(),
        "end": config.period.end.isoformat(),
        "config_sha256": config_hash,
    }
    identity_hash = hashlib.sha256(
        json.dumps(identity, sort_keys=True).encode("utf-8")
    ).hexdigest()[:16]
    return {
        "schema_version": 1,
        "product_id": (
            f"{config.source.dataset}-{config.case.grid_id}-"
            f"{config.period.start:%Y%m%d}-{config.period.end:%Y%m%d}-{identity_hash}"
        ),
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "run_dir": str(run_dir),
        "configuration": config.as_dict(),
        "configuration_sha256": config_hash,
        "git": _git_state(config.config_path.parent),
        "environment": _environment(),
        "inventory": inventory,
        "transformations": {
            **({"era5land": {
                "prec": "precomputed UTC daily total * 1000; date unchanged" if config.source.temporal_mode == "daily" else "next-day 00 UTC forecast total * 1000" if config.source.precipitation_mode == "forecast_accumulated" else "interval-end hourly increments summed * 1000",
                "temperature": "precomputed UTC daily min/max, K to degC" if config.source.temporal_mode == "daily" else "UTC 00..23 hourly min/max, K to degC",
                "wind": "precomputed UTC daily mean speed, retained at 10 m" if config.source.temporal_mode == "daily" else "mean of hourly hypot(u10, v10), retained at 10 m",
                "temporal_mode": config.source.temporal_mode,
                "spatial": config.source.spatial_method,
                "precipitation_mode": config.source.precipitation_mode,
                "gap_fill": config.source.gap_fill,
            }} if config.source.dataset == 'era5land' else {}),
            **({'mswep_mswx': {
                'prec': 'MSWEP V2.8 native mm d-1 daily total; values and UTC date unchanged',
                'temperature': 'MSWX V1.0 native degree_Celsius daily Tmin/Tmax; values unchanged',
                'wind': 'MSWX V1.0 daily mean speed retained at 10 m, m s-1',
                'temporal_mode': 'daily', 'precipitation_mode': 'daily_total',
                'spatial': config.source.spatial_method, 'gap_fill': 'error',
                **({'file_layout': 'yearly', 'mswx_root': str(config.source.mswx_root),
                    'time_reference_source': config.source.time_reference_source}
                   if config.source.file_layout == 'yearly' else {}),
            }} if config.source.dataset == 'mswep_mswx' else {}),
            "elevation": f"{config.domain.elevation_dataset} DEM average resampling to exact target-cell bounds",
        },
        "products": [_product_record(path, run_dir, config.validation.recheck_products) for path in product_files],
        "validation": {
            "status": validation["status"],
            "report": str((products.report_dir / "validation_report.json").relative_to(run_dir)),
        },
    }


def _build_daily_year(config, grid, period, path, gap_filling, hourly_cache, source_reference=None):
    year, start, end = period
    started = time.monotonic()
    LOG.info("Preparing daily meteorology %s: %s..%s", year, start, end)
    daily = prepare_daily(config, grid, start, end,
                          era5_mapping=gap_filling, era5_cache=hourly_cache, source_reference=source_reference)
    daily.attrs["product_role"] = "metsim_daily_forcing"
    checked = None
    if not config.validation.recheck_products:
        issues = []
        mask = grid.mask > 0 if config.domain.mask_mode == "domain" else np.ones(grid.shape, dtype=bool)
        summary = _check_daily_dataset(config, grid, path, start, end, mask, issues, daily)
        checked = {"summary": summary, "issues": issues}
    _write_netcdf(path, daily, config.build.compression_level)
    return {"year": year, "pid": os.getpid(), "elapsed_seconds": time.monotonic() - started,
            "check": checked, "cache": hourly_cache.summary() if hourly_cache is not None else None}


def _init_year_worker(config, grid, gap_filling, cache_bytes, log_level, source_reference=None):
    from .era5land import HourlyWindowCache
    global _YEAR_CONTEXT
    logging.basicConfig(level=log_level, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    _YEAR_CONTEXT = (config, grid, gap_filling,
                     HourlyWindowCache(cache_bytes) if config.source.dataset == 'era5land' else None, source_reference)


def _year_worker(task):
    config, grid, gap_filling, hourly_cache, source_reference = _YEAR_CONTEXT
    period, path = task
    return _build_daily_year(config, grid, period, path, gap_filling, hourly_cache, source_reference)


def build(config: MetForcingConfig, run_id: str | None = None) -> dict[str, Any]:
    run_id = run_id or _new_run_id()
    if not run_id or any(
        character not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
        for character in run_id
    ):
        raise BuildError("run_id may contain only letters, numbers, '-' or '_'")
    run_dir = config.paths.output_root / config.case.case_id / run_id
    check_output_path(config, run_dir)
    if run_dir.exists():
        raise BuildError(f"Run directory already exists: {run_dir}")

    # Complete the read-only coverage inventory before creating a run
    # directory, so a missing source file does not leave an unusable stub.
    grid = load_target_grid(config.paths.domain)
    hourly_cache = None
    if config.source.dataset == "era5land":
        from .era5land import HourlyWindowCache
        hourly_cache = HourlyWindowCache(config.build.hourly_cache_max_mb * 1024**2)
    inventory = inventory_config(config, grid, hourly_cache=hourly_cache)

    products = product_paths(config, run_dir)
    products.daily_dir.mkdir(parents=True)
    products.state_path.parent.mkdir(parents=True)
    products.domain_path.parent.mkdir(parents=True)
    products.report_dir.mkdir(parents=True)
    (run_dir / "intermediate").mkdir()
    (run_dir / "logs").mkdir()

    write_json(products.report_dir / "inventory.json", inventory)
    source_options = {}
    source_reference = None
    if config.source.dataset == "era5land":
        gap_filling = inventory["source"]["era5land"]["gap_filling"]
        source_options["era5_mapping"] = gap_filling
        source_options["era5_cache"] = hourly_cache
        write_json(products.report_dir / "gap_filling.json", gap_filling)
    elif config.source.dataset == 'mswep_mswx':
        source_reference = inventory['source']['mswep_mswx']['source_grid']
        source_options['source_reference'] = source_reference

    periods = list(iter_year_periods(config.period.start, config.period.end))
    workers = min(config.build.year_workers, len(periods))
    tasks = [(period, daily_product_path(config, products, period[0])) for period in periods]
    year_results = []
    gap_filling = source_options.get("era5_mapping")
    if workers == 1:
        for period, path in tasks:
            year_results.append(_build_daily_year(config, grid, period, path, gap_filling, hourly_cache, source_reference))
    else:
        # Spawn independent NetCDF readers/writers; never copy open handles or
        # large annual arrays between processes. Only the parent writes reports.
        if hourly_cache is not None:
            hourly_cache.clear()
        LOG.info("Preparing %s years with %s workers; total hourly cache budget %s MiB",
                 len(periods), workers, config.build.hourly_cache_max_mb)
        with multiprocessing.get_context("spawn").Pool(
            workers, initializer=_init_year_worker,
            initargs=(config, grid, gap_filling,
                      hourly_cache.max_bytes // workers if hourly_cache is not None else 0, LOG.getEffectiveLevel(), source_reference),
        ) as pool:
            for result in pool.imap_unordered(_year_worker, tasks, chunksize=1):
                year_results.append(result)
                LOG.info("Completed daily meteorology %s in %.1f s", result["year"], result["elapsed_seconds"])
        # Pool context terminates outstanding jobs on failure; no success manifest
        # is produced unless every year and the remaining products complete.
    year_results.sort(key=lambda item: item["year"])
    daily_checks = ({item["year"]: item["check"] for item in year_results}
                    if not config.validation.recheck_products else None)

    state_end = config.period.start - timedelta(days=1)
    state_start = config.period.start - timedelta(days=config.build.state_days)
    state_source = prepare_daily(config, grid, state_start, state_end, **source_options)
    state = state_source[["prec", "t_min", "t_max"]].copy()
    state.attrs.update(
        product_role="metsim_initial_state",
        state_days=config.build.state_days,
        forcing_start=config.period.start.isoformat(),
    )
    _write_netcdf(products.state_path, state, config.build.compression_level)

    elevation_inventory = inventory_elevation(config, grid)
    elevation, valid_fraction = aggregate_elevation(elevation_inventory, grid)
    domain = make_metsim_domain(config, grid, elevation, valid_fraction)
    domain.attrs["product_role"] = "metsim_domain"
    _write_netcdf(products.domain_path, domain, config.build.compression_level)

    validation = validate_run(config, grid, run_dir, datasets=(
        {'state': state, 'domain': domain}
        if not config.validation.recheck_products else None), daily_checks=daily_checks)
    if not config.validation.recheck_products:
        validation['status'] = 'complete' if validation['status'] == 'passed' else 'failed'
    report_name = 'validation_report.json' if config.validation.recheck_products else 'build_report.json'
    write_json(products.report_dir / report_name, validation)
    manifest = _manifest(config, run_dir, inventory, validation)
    if not config.validation.recheck_products:
        manifest['build'] = manifest.pop('validation')
        manifest['build']['report'] = 'reports/build_report.json'
    if hourly_cache is not None:
        manifest["hourly_window_cache"] = hourly_cache.summary()
        if workers > 1:
            caches = {}
            for item in year_results:
                previous = caches.get(item["pid"])
                if previous is None or item["cache"]["misses"] >= previous["misses"]:
                    caches[item["pid"]] = item["cache"]
            for key in ("hits", "misses"):
                manifest["hourly_window_cache"][key] += sum(cache[key] for cache in caches.values())
            manifest["hourly_window_cache"]["peak_bytes"] = max(
                hourly_cache.peak_bytes, sum(cache["peak_bytes"] for cache in caches.values()))
            manifest["hourly_window_cache"]["scope"] = (
                "one build; total budget divided across year workers; parent cache cleared before workers start; "
                "source path, variable, size and mtime; no persisted source copies")
    manifest["year_processing"] = {
        "workers": workers, "requested_workers": config.build.year_workers,
        "years": [{key: item[key] for key in ("year", "pid", "elapsed_seconds")} for item in year_results],
    }
    write_json(products.report_dir / "build_manifest.json", manifest)
    if config.validation.strict and validation["status"] != ("passed" if config.validation.recheck_products else "complete"):
        raise BuildError(
            f"Validation failed with {validation['summary']['errors']} error(s); "
            f"see {products.report_dir / report_name}"
        )
    return manifest


def validate_existing(config: MetForcingConfig, run_dir: Path) -> dict[str, Any]:
    run_dir = run_dir.expanduser().resolve()
    check_output_path(config, run_dir)
    if not run_dir.is_dir():
        raise BuildError(f"Run directory does not exist: {run_dir}")
    grid = load_target_grid(config.paths.domain)
    manifest_path = run_dir / "reports" / "build_manifest.json"
    if not manifest_path.is_file():
        raise BuildError(f"Missing build manifest: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errors = []
    if manifest.get("configuration_sha256") != sha256_file(config.config_path):
        errors.append("Configuration changed since build")
    if manifest.get("inventory", {}).get("domain", {}).get("sha256") != sha256_file(config.paths.domain):
        errors.append("Target domain changed since build; old untracked runs must be rebuilt")
    expected = {str(path.relative_to(run_dir)) for path in (run_dir / "products").rglob("*.nc")}
    recorded = {item["path"] for item in manifest.get("products", [])}
    if not recorded or recorded != expected:
        errors.append("Product file set differs from manifest")
    for item in manifest.get("products", []):
        path = run_dir / item["path"]
        if not path.resolve().is_relative_to((run_dir / "products").resolve()):
            errors.append("Product path outside products directory")
        elif not path.is_file() or (sha256_file(path) != item['sha256'] if 'sha256' in item else
                                   (path.stat().st_size != item['size_bytes'] or path.stat().st_mtime_ns != item['mtime_ns'])):
            errors.append(f"Product SHA-256 differs: {item['path']}")
    if errors:
        report = {"status": "failed", "summary": {"errors": len(errors), "warnings": 0},
                  "issues": [{"level": "error", "code": "provenance", "message": error} for error in errors]}
    else:
        try:
            report = validate_run(config, grid, run_dir)
        except (OSError, ValueError, KeyError, IndexError) as exc:
            report = {"status": "failed", "summary": {"errors": 1, "warnings": 0},
                      "issues": [{"level": "error", "code": "structure", "message": str(exc)}]}
    write_json(run_dir / "reports" / "validation_report.json", report)
    return report


def promote(
    config: MetForcingConfig,
    run_dir: Path,
    destination: Path | None = None,
) -> Path:
    run_dir = run_dir.expanduser().resolve()
    manifest_path = run_dir / "reports" / "build_manifest.json"
    validation_path = run_dir / "reports" / "validation_report.json"
    if not manifest_path.is_file() or not validation_path.is_file():
        raise BuildError(f"Run lacks build/validation reports: {run_dir}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    validation = validate_existing(config, run_dir)
    if validation.get("status") != "passed":
        raise BuildError("Only a validation-passed run can be promoted")
    if destination is None:
        if config.paths.promote_root is None:
            raise BuildError("No paths.promote_root configured; pass --destination")
        destination = (
            config.paths.promote_root / config.case.case_id / manifest["product_id"]
        )
    destination = destination.expanduser().resolve()
    check_output_path(config, destination)
    if destination.is_relative_to(run_dir):
        raise BuildError("Promotion target must be outside the candidate run directory")
    if destination.exists():
        raise BuildError(f"Promotion target already exists: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(run_dir, destination)
    return destination
