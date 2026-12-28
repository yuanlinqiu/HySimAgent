"""Strict validation of prepared MetSim forcing, state, and domain inputs."""

from __future__ import annotations

from contextlib import nullcontext
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import xarray as xr

from .config import MetForcingConfig
from .domain import TargetGrid
from .sources import REQUIRED_DAILY_VARS, iter_year_periods


@dataclass(frozen=True)
class RunProducts:
    run_dir: Path
    daily_dir: Path
    state_path: Path
    domain_path: Path
    report_dir: Path


def product_paths(config: MetForcingConfig, run_dir: Path) -> RunProducts:
    products = run_dir / "products"
    return RunProducts(
        run_dir=run_dir,
        daily_dir=products / "daily",
        state_path=products / "state" / f"state_{config.period.start.isoformat()}.nc",
        domain_path=products / "static" / "domain_metsim.nc",
        report_dir=run_dir / "reports",
    )


def daily_product_path(
    config: MetForcingConfig,
    products: RunProducts,
    year: int,
) -> Path:
    return products.daily_dir / f"{config.source.dataset}_metsim_daily_{year}.nc"


def _issue(issues: list[dict[str, str]], level: str, code: str, message: str) -> None:
    issues.append({"level": level, "code": code, "message": message})


def _coordinates_match(
    actual: np.ndarray,
    expected: np.ndarray,
    tolerance: float,
) -> bool:
    return actual.shape == expected.shape and np.allclose(
        actual, expected, rtol=0, atol=tolerance, equal_nan=False
    )


def _expected_time(start: date, end: date) -> pd.DatetimeIndex:
    return pd.date_range(start.isoformat(), end.isoformat(), freq="D")


def _check_time(
    issues: list[dict[str, str]],
    path: Path,
    actual: np.ndarray,
    expected: pd.DatetimeIndex,
) -> None:
    timestamps = pd.DatetimeIndex(actual)
    if len(timestamps) != len(expected) or not np.array_equal(
        timestamps.values, expected.values
    ):
        _issue(
            issues,
            "error",
            "time_coverage",
            f"{path}: expected {expected[0]}..{expected[-1]} ({len(expected)} days), "
            f"got {len(timestamps)} record(s)",
        )


def _used_values(values: np.ndarray, mask: np.ndarray) -> np.ndarray:
    return np.asarray(values)[:, mask]


def _check_daily_dataset(
    config: MetForcingConfig,
    grid: TargetGrid,
    path: Path,
    start: date,
    end: date,
    mask: np.ndarray,
    issues: list[dict[str, str]],
    in_memory: xr.Dataset | None = None,
) -> dict[str, Any]:
    summary: dict[str, Any] = {"path": str(path), "start": start.isoformat(), "end": end.isoformat()}
    if in_memory is None and not path.is_file():
        _issue(issues, "error", "missing_daily", f"Missing daily product: {path}")
        return summary
    with (nullcontext(in_memory) if in_memory is not None else xr.open_dataset(path)) as dataset:
        missing = sorted(set(REQUIRED_DAILY_VARS).difference(dataset.data_vars))
        if missing:
            _issue(issues, "error", "daily_variables", f"{path}: missing {missing}")
            return summary
        for coord, expected in (("lat", grid.lat), ("lon", grid.lon)):
            if coord not in dataset or not _coordinates_match(
                dataset[coord].values,
                expected,
                config.validation.coordinate_tolerance_deg,
            ):
                _issue(
                    issues,
                    "error",
                    "daily_coordinates",
                    f"{path}: {coord} does not match target domain",
                )
        if "time" not in dataset:
            _issue(issues, "error", "daily_time", f"{path}: missing time coordinate")
            return summary
        _check_time(issues, path, dataset["time"].values, _expected_time(start, end))
        expected_units = {
            "prec": "mm day-1",
            "t_min": "degC",
            "t_max": "degC",
            "wind": "m s-1",
        }
        arrays: dict[str, np.ndarray] = {}
        for name, units in expected_units.items():
            variable = dataset[name]
            if variable.dims != ("time", "lat", "lon"):
                _issue(
                    issues,
                    "error",
                    "daily_dimensions",
                    f"{path}: {name} dimensions are {variable.dims}",
                )
                continue
            if variable.attrs.get("units") != units:
                _issue(
                    issues,
                    "error",
                    "daily_units",
                    f"{path}: {name} units are {variable.attrs.get('units')!r}, expected {units!r}",
                )
            arrays[name] = _used_values(variable.values, mask)
            if not np.all(np.isfinite(arrays[name])):
                _issue(
                    issues,
                    "error",
                    "daily_nonfinite",
                    f"{path}: {name} contains non-finite values on used cells",
                )

        if set(arrays) == set(REQUIRED_DAILY_VARS):
            if np.any(arrays["prec"] < 0):
                _issue(issues, "error", "negative_prec", f"{path}: prec contains negative values")
            if np.any(arrays["wind"] < 0):
                _issue(issues, "error", "negative_wind", f"{path}: wind contains negative values")
            if np.any(arrays["wind"] > config.validation.wind_max_ms):
                _issue(issues, "error", "wind_range", f"{path}: wind exceeds configured maximum")
            if np.any(arrays["t_max"] < arrays["t_min"]):
                _issue(issues, "error", "temperature_order", f"{path}: t_max is below t_min")
            if np.any(arrays["t_min"] < config.validation.temperature_min_c) or np.any(
                arrays["t_max"] > config.validation.temperature_max_c
            ):
                _issue(
                    issues,
                    "error",
                    "temperature_range",
                    f"{path}: temperature exceeds configured physical range",
                )
            summary.update(
                time_steps=int(dataset.sizes["time"]),
                prec_min=float(np.nanmin(arrays["prec"])),
                prec_max=float(np.nanmax(arrays["prec"])),
                t_min=float(np.nanmin(arrays["t_min"])),
                t_max=float(np.nanmax(arrays["t_max"])),
                wind_min=float(np.nanmin(arrays["wind"])),
                wind_max=float(np.nanmax(arrays["wind"])),
            )
    return summary


def _check_domain(
    config: MetForcingConfig,
    grid: TargetGrid,
    path: Path,
    issues: list[dict[str, str]],
    in_memory: xr.Dataset | None = None,
) -> tuple[np.ndarray, dict[str, Any]]:
    summary: dict[str, Any] = {"path": str(path)}
    fallback_mask = np.asarray(grid.mask) > 0
    if in_memory is None and not path.is_file():
        _issue(issues, "error", "missing_domain", f"Missing MetSim domain: {path}")
        return fallback_mask, summary
    with (nullcontext(in_memory) if in_memory is not None else xr.open_dataset(path)) as dataset:
        missing = {"elev", "mask", "elevation_valid_fraction"}.difference(dataset.data_vars)
        if missing:
            _issue(issues, "error", "domain_variables", f"{path}: missing {sorted(missing)}")
            return fallback_mask, summary
        for coord, expected in (("lat", grid.lat), ("lon", grid.lon)):
            if coord not in dataset or not _coordinates_match(
                dataset[coord].values,
                expected,
                config.validation.coordinate_tolerance_deg,
            ):
                _issue(
                    issues,
                    "error",
                    "domain_coordinates",
                    f"{path}: {coord} does not match target domain",
                )
        mask_values = np.asarray(dataset["mask"].values)
        if mask_values.shape != grid.shape or not np.all(np.isin(mask_values, [0, 1])):
            _issue(issues, "error", "domain_mask", f"{path}: mask must be binary with shape {grid.shape}")
            used = fallback_mask
        else:
            used = mask_values > 0
            if config.domain.mask_mode == "all_ones" and not np.all(used):
                _issue(issues, "error", "domain_mask_mode", f"{path}: all_ones mask contains zero cells")
            if config.domain.mask_mode == "domain" and not np.array_equal(
                used, np.asarray(grid.mask) > 0
            ):
                _issue(issues, "error", "domain_mask_mode", f"{path}: mask differs from target domain")
        elevation = np.asarray(dataset["elev"].values)[used]
        valid_fraction = np.asarray(dataset["elevation_valid_fraction"].values)[used]
        if not np.all(np.isfinite(elevation)):
            _issue(issues, "error", "elevation_nonfinite", f"{path}: used elevations are non-finite")
        if np.any(valid_fraction <= 0) or not np.all(np.isfinite(valid_fraction)):
            _issue(issues, "error", "elevation_support", f"{path}: used cells lack valid {config.domain.elevation_dataset} support")
        if elevation.size and (
            np.nanmin(elevation) < config.validation.elevation_min_m
            or np.nanmax(elevation) > config.validation.elevation_max_m
        ):
            _issue(issues, "error", "elevation_range", f"{path}: elevation exceeds configured range")
        summary.update(
            shape=list(grid.shape),
            used_cells=int(np.count_nonzero(used)),
            elevation_min=float(np.nanmin(elevation)) if elevation.size else None,
            elevation_max=float(np.nanmax(elevation)) if elevation.size else None,
            valid_fraction_min=float(np.nanmin(valid_fraction)) if valid_fraction.size else None,
        )
        return used, summary


def _check_state(
    config: MetForcingConfig,
    grid: TargetGrid,
    path: Path,
    mask: np.ndarray,
    issues: list[dict[str, str]],
    in_memory: xr.Dataset | None = None,
) -> dict[str, Any]:
    state_end = config.period.start - timedelta(days=1)
    state_start = config.period.start - timedelta(days=config.build.state_days)
    summary: dict[str, Any] = {
        "path": str(path),
        "start": state_start.isoformat(),
        "end": state_end.isoformat(),
    }
    if in_memory is None and not path.is_file():
        _issue(issues, "error", "missing_state", f"Missing MetSim state: {path}")
        return summary
    with (nullcontext(in_memory) if in_memory is not None else xr.open_dataset(path)) as dataset:
        required = {"prec", "t_min", "t_max"}
        missing = required.difference(dataset.data_vars)
        if missing:
            _issue(issues, "error", "state_variables", f"{path}: missing {sorted(missing)}")
            return summary
        for coord, expected in (("lat", grid.lat), ("lon", grid.lon)):
            if coord not in dataset or not _coordinates_match(
                dataset[coord].values,
                expected,
                config.validation.coordinate_tolerance_deg,
            ):
                _issue(issues, "error", "state_coordinates", f"{path}: {coord} does not match")
        _check_time(issues, path, dataset["time"].values, _expected_time(state_start, state_end))
        for name, units in {"prec": "mm day-1", "t_min": "degC", "t_max": "degC"}.items():
            variable = dataset[name]
            if variable.dims != ("time", "lat", "lon"):
                _issue(issues, "error", "state_dimensions",
                       f"{path}: {name} dimensions are {variable.dims}")
                continue
            if variable.attrs.get("units") != units:
                _issue(issues, "error", "state_units",
                       f"{path}: {name} units are {variable.attrs.get('units')!r}, expected {units!r}")
            values = _used_values(variable.values, mask)
            if not np.all(np.isfinite(values)):
                _issue(issues, "error", "state_nonfinite", f"{path}: {name} is non-finite")
        summary["time_steps"] = int(dataset.sizes.get("time", 0))
    return summary


def validate_run(
    config: MetForcingConfig,
    grid: TargetGrid,
    run_dir: Path,
    *,
    datasets: dict[str, Any] | None = None,
    daily_checks: dict[int, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    products = product_paths(config, run_dir)
    issues: list[dict[str, str]] = []
    data = datasets or {}
    mask, domain_summary = _check_domain(config, grid, products.domain_path, issues, data.get('domain'))
    state_summary = _check_state(config, grid, products.state_path, mask, issues, data.get('state'))
    daily_summaries = []
    for year, start, end in iter_year_periods(config.period.start, config.period.end):
        if daily_checks is not None:
            checked = daily_checks[year]
            issues.extend(checked["issues"])
            daily_summaries.append(checked["summary"])
            continue
        daily_summaries.append(
            _check_daily_dataset(
                config,
                grid,
                daily_product_path(config, products, year),
                start,
                end,
                mask,
                issues,
                data.get('daily', {}).get(year),
            )
        )
    errors = sum(issue["level"] == "error" for issue in issues)
    warnings = sum(issue["level"] == "warning" for issue in issues)
    return {
        "status": "passed" if errors == 0 else "failed",
        "case_id": config.case.case_id,
        "grid_id": config.case.grid_id,
        "dataset": config.source.dataset,
        "summary": {"errors": errors, "warnings": warnings},
        "issues": issues,
        "domain": domain_summary,
        "state": state_summary,
        "daily": daily_summaries,
    }
