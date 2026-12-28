"""Validation contracts for VIC5 Image domain and parameter candidates."""

from __future__ import annotations

from contextlib import nullcontext
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import xarray as xr

from .config import ParameterPrepConfig
from .image_fractions import mapped_root_sums
from .pipeline import (
    INTEGER_PARAMETER_VARIABLES,
    PARAMETER_DIMENSIONS,
    REQUIRED_DOMAIN_VARIABLES,
    REQUIRED_PARAMETER_VARIABLES,
    BuildError,
    load_target_grid,
)


def _issue(
    issues: list[dict[str, str]], severity: str, code: str, message: str
) -> None:
    issues.append({"severity": severity, "code": code, "message": message})


def _check_fraction_sum(name, sums, tolerance, issues, *, native):
    """The trusted source may rely on vic_init.c. Generated products implement their own contract."""
    if np.any(~np.isfinite(sums)) or np.any(sums <= 0):
        _issue(issues, "error", "fraction_total", f"{name}: missing, nonfinite or zero active total")
        return
    errors = np.abs(sums - 1.)
    count = int(np.count_nonzero(errors > tolerance))
    if count:
        severity = "warning" if native else "error"
        action = "VIC Image normalizes source proportions" if native else "generated proportions must sum to one"
        _issue(issues, severity, "fraction_sum", f"{name}: {action}; {count} totals, max deviation {errors.max():.8g}")


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def _coordinates_match(
    actual: np.ndarray, expected: np.ndarray, tolerance: float
) -> bool:
    return actual.shape == expected.shape and np.allclose(
        actual, expected, rtol=0, atol=tolerance, equal_nan=False
    )


def _finite_on_mask(values: np.ndarray, mask: np.ndarray) -> bool:
    if values.ndim < 2 or values.shape[-2:] != mask.shape:
        return False
    return bool(np.all(np.isfinite(values[..., mask])))


def _check_domain(
    config: ParameterPrepConfig,
    path: Path,
    issues: list[dict[str, str]],
    in_memory: xr.Dataset | None = None,
    target: Any = None,
) -> tuple[np.ndarray | None, dict[str, Any]]:
    summary: dict[str, Any] = {"path": str(path)}
    if in_memory is None and not path.is_file():
        _issue(issues, "error", "domain_missing", f"Missing candidate domain: {path}")
        return None, summary
    target = target if target is not None else load_target_grid(config.paths.target_grid)
    with (nullcontext(in_memory) if in_memory is not None else xr.open_dataset(path, decode_cf=False)) as dataset:
        missing = sorted(REQUIRED_DOMAIN_VARIABLES.difference(dataset.variables))
        if missing:
            _issue(issues, "error", "domain_variables", f"Missing variables: {missing}")
            return None, summary
        for name, expected in (("lat", target.lat), ("lon", target.lon)):
            if not _coordinates_match(
                np.asarray(dataset[name].values),
                expected,
                config.validation.coordinate_tolerance_deg,
            ):
                _issue(
                    issues,
                    "error",
                    "domain_coordinates",
                    f"Candidate domain {name} differs from the target grid",
                )
        mask_variable = dataset["mask"]
        mask = np.asarray(mask_variable.values)
        if mask.shape != target.shape:
            _issue(
                issues,
                "error",
                "domain_shape",
                f"Domain mask shape {mask.shape} differs from target {target.shape}",
            )
            return None, summary
        if mask_variable.dtype.kind not in "iu":
            _issue(issues, "error", "domain_mask_dtype", "Domain mask must be stored as an integer")
        if not np.all(np.isin(mask, [0, 1])):
            _issue(issues, "error", "domain_mask_values", "Domain mask must be binary")
        if config.domain.mask_source == "target" and target.mask is not None and not np.array_equal(
            mask.astype(np.int32), target.mask
        ):
            _issue(issues, "error", "domain_mask_target", "Domain mask differs from target-grid mask")
        active = mask == 1
        if not np.any(active):
            _issue(issues, "error", "domain_empty", "Domain has no active cells")
        frac = np.asarray(dataset["frac"].values, dtype=np.float64)
        area = np.asarray(dataset["area"].values, dtype=np.float64)
        if frac.shape != target.shape or not np.all(np.isfinite(frac)):
            _issue(issues, "error", "domain_frac", "Domain frac must be finite on the full grid")
        elif np.any(frac < 0) or np.any(frac > 1):
            _issue(issues, "error", "domain_frac_range", "Domain frac must be within [0, 1]")
        if area.shape != target.shape or not np.all(np.isfinite(area)) or np.any(area <= 0):
            _issue(issues, "error", "domain_area", "Domain area must be finite and positive")
        if frac.shape == target.shape and np.any(frac[active] <= 0):
            _issue(issues, "error", "domain_active_frac", "Active cells must have positive frac")
        if config.domain.mode == "target":
            for name, expected in (("frac", target.frac), ("area", target.area)):
                if expected is None or not np.array_equal(dataset[name].values, expected):
                    _issue(issues, "error", "domain_target_values",
                           f"Candidate {name} differs from target domain")
        summary.update(
            shape=list(target.shape),
            active_cells=int(np.count_nonzero(active)),
            frac_min=float(np.nanmin(frac)),
            frac_max=float(np.nanmax(frac)),
            area_min_m2=float(np.nanmin(area)),
            area_max_m2=float(np.nanmax(area)),
        )
    return active, summary


def _check_integer_contract(
    dataset: xr.Dataset,
    issues: list[dict[str, str]],
) -> None:
    for name in sorted(INTEGER_PARAMETER_VARIABLES):
        if name not in dataset.variables:
            continue
        variable = dataset[name]
        values = np.asarray(variable.values)
        if variable.dtype.kind not in "iu":
            _issue(
                issues,
                "error",
                "parameter_integer_dtype",
                f"{name} is stored as {variable.dtype}, expected an integer type",
            )
        if not np.all(np.isfinite(values)) or not np.all(values == np.rint(values)):
            _issue(
                issues,
                "error",
                "parameter_integer_values",
                f"{name} contains non-finite or non-integer values",
            )


def _check_parameters(
    config: ParameterPrepConfig,
    path: Path,
    active: np.ndarray | None,
    issues: list[dict[str, str]],
    in_memory: xr.Dataset | None = None,
    target: Any = None,
    *,
    profile_only: bool = False,
) -> dict[str, Any]:
    summary: dict[str, Any] = {"path": str(path)}
    if in_memory is None and not path.is_file():
        _issue(issues, "error", "parameters_missing", f"Missing candidate parameters: {path}")
        return summary
    target = target if target is not None else load_target_grid(config.paths.target_grid)
    with (nullcontext(in_memory) if in_memory is not None else xr.open_dataset(path, decode_cf=False)) as dataset:
        required = REQUIRED_PARAMETER_VARIABLES
        if profile_only:
            required = required.difference({"elev", "AreaFract", "Pfactor"})
        missing = sorted(required.difference(dataset.variables))
        if config.snow_bands.mode == "merit_dem" and not profile_only:
            missing = sorted(set(missing) | {n for n in ("elevation", "dem_valid_fraction") if n not in dataset.variables})
        if missing:
            _issue(issues, "error", "parameter_variables", f"Missing variables: {missing}")
            return summary
        if config.snow_bands.mode == "merit_dem" and not profile_only:
            expected_dims = {"AreaFract": ("snow_band", "lat", "lon"),
                             "Pfactor": ("snow_band", "lat", "lon"),
                             "elevation": ("snow_band", "lat", "lon"),
                             "elev": ("lat", "lon"), "dem_valid_fraction": ("lat", "lon")}
            bad = [name for name, dims in expected_dims.items() if dataset[name].dims != dims]
            if bad:
                _issue(issues, "error", "snow_dem_dimensions", f"DEM snow variables have wrong dimensions: {bad}")
                return summary
        for name, expected in (("lat", target.lat), ("lon", target.lon)):
            if not _coordinates_match(
                np.asarray(dataset[name].values),
                expected,
                config.validation.coordinate_tolerance_deg,
            ):
                _issue(
                    issues,
                    "error",
                    "parameter_coordinates",
                    f"Candidate parameter {name} differs from the target grid",
                )
        for name, expected in PARAMETER_DIMENSIONS.items():
            if profile_only and name == "snow_band":
                continue
            actual = dataset.sizes.get(name)
            if actual != expected:
                _issue(
                    issues,
                    "error",
                    "parameter_dimensions",
                    f"Dimension {name} is {actual}, expected {expected}",
                )
        _check_integer_contract(dataset, issues)
        run_cell = np.asarray(dataset["run_cell"].values)
        if run_cell.shape != target.shape or not np.all(np.isin(run_cell, [0, 1])):
            _issue(issues, "error", "run_cell_values", "run_cell must be a binary target-grid array")
            return summary
        if active is not None and not np.array_equal(run_cell == 1, active):
            _issue(issues, "error", "run_cell_domain", "run_cell differs from candidate domain mask")
        used = run_cell == 1

        required_finite = (
            "infilt",
            "Ds",
            "Dsmax",
            "Ws",
            "c",
            "elev",
            "depth",
            "Ksat",
            "bulk_density",
            "soil_density",
            "Wcr_FRACT",
            "Wpwp_FRACT",
            "AreaFract",
            "Pfactor",
        )
        for name in required_finite:
            if profile_only and name in {"elev", "AreaFract", "Pfactor"}:
                continue
            values = np.asarray(dataset[name].values, dtype=np.float64)
            if not _finite_on_mask(values, used):
                _issue(
                    issues,
                    "error",
                    "active_nonfinite",
                    f"{name} contains non-finite values on active cells or has wrong spatial dimensions",
                )

        fraction_tolerance = config.validation.fraction_tolerance
        cv = np.asarray(dataset["Cv"].values, dtype=np.float64)
        cv_sum = np.nansum(cv, axis=0)
        # VICGlobal uses NaN for absent classes; Nveg below independently checks
        # the number of occupied classes. Existing classes must have valid shares.
        if np.any(np.isinf(cv[..., used])) or np.any(cv[..., used] < 0) or np.any(cv[..., used] > 1):
            _issue(issues, "error", "cv_range", "Occupied Cv classes must have finite shares in [0, 1]")
        _check_fraction_sum("Cv", cv_sum[used], fraction_tolerance, issues, native=True)
        nveg = np.asarray(dataset["Nveg"].values, dtype=np.int64)
        vegetation_count = np.count_nonzero(np.isfinite(cv) & (cv > 0), axis=0)
        if np.any(nveg[used] != vegetation_count[used]):
            _issue(issues, "error", "nveg_count", "Nveg differs from the number of positive Cv classes")

        roots = np.asarray(dataset["root_fract"].values, dtype=np.float64)
        root_depth = np.asarray(dataset["root_depth"].values, dtype=np.float64)
        root_axis = dataset["root_fract"].dims.index("root_zone")
        root_sum = np.sum(roots, axis=root_axis)
        active_vegetation = (cv > 0) & used[None, :, :]
        # calc_root_fractions runs before vic_init's later normalization.
        # Native vegetation classes exclude the final reserved bare-soil class.
        rooted = active_vegetation.copy()
        rooted[-1] = False
        r = np.moveaxis(roots, root_axis, -1)[rooted]
        z = np.moveaxis(root_depth, root_axis, -1)[rooted]
        _, row, col = np.nonzero(rooted)
        soil = np.asarray(dataset["depth"].values, dtype=float)[:, row, col].T
        totals = r.sum(axis=1)
        if (not np.all(np.isfinite(r)) or np.any((r < 0) | (r > 1))
                or not np.all(np.isfinite(z)) or np.any(z < 0) or np.any(z.sum(axis=1) <= 0)
                or np.any((z == 0) & (r > 0))):
            _issue(issues, "error", "root_profile", "An occupied root zone has invalid fractions or thickness")
        elif (np.any(np.abs(totals - 1.) > 1e-4)
              or np.any(np.abs(mapped_root_sums(r, z, soil) - 1.) > 1e-4)):
            _issue(issues, "error", "root_fraction_sum", "Zone or retained soil-layer root sums exceed VIC's 1e-4 tolerance")
        else:
            _check_fraction_sum("root_fract", totals, fraction_tolerance, issues, native=True)

        if "resid_moist" in dataset:
            residual = np.asarray(dataset["resid_moist"].values, dtype=float)[..., used]
            sentinel = residual == -99999.
            if not np.isfinite(residual).all() or np.any((residual < 0) & ~sentinel):
                _issue(issues, "error", "residual_moisture", "Invalid active resid_moist; the native MISSING value is -99999")
            if sentinel.any():
                _issue(issues, "warning", "residual_moisture_default",
                       f"{int(sentinel.sum())} layer cells retain -99999 for the Image driver's SOIL_RESID_MOIST default")

        if not profile_only:
            area = np.asarray(dataset["AreaFract"].values, dtype=float)
            precip = np.asarray(dataset["Pfactor"].values, dtype=float)
            for name, values in (("AreaFract", area), ("Pfactor", precip)):
                selected = values[..., used]
                if not np.isfinite(selected).all() or np.any((selected < 0) | (selected > 1)):
                    _issue(issues, "error", "snow_fraction_range", f"{name}: active shares must be finite and in [0, 1]")
                sums = np.sum(values, axis=dataset[name].dims.index("snow_band"))
                _check_fraction_sum(name, sums[used], fraction_tolerance, issues,
                                    native=config.snow_bands.mode == "vicglobal")
            active_area, active_precip = area[..., used], precip[..., used]
            if np.any((active_area == 0.) & (active_precip > 0.)):
                _issue(issues, "error", "snow_precipitation_without_area", "A zero-area band has positive precipitation")
            elif active_area.size:
                # VIC uses normalized precipitation / normalized area in each occupied band.
                with np.errstate(over="ignore", divide="ignore", invalid="ignore"):
                    area_share = active_area / active_area.sum(axis=0)
                    precip_share = active_precip / active_precip.sum(axis=0)
                    occupied = active_area > 0.
                    multiplier = precip_share[occupied] / area_share[occupied]
                if not np.isfinite(multiplier).all():
                    _issue(issues, "error", "snow_precipitation_multiplier", "Effective precipitation multiplier is nonfinite")

        if config.snow_bands.mode == "merit_dem" and not profile_only:
            elevation = np.asarray(dataset["elevation"].values, dtype=float)
            mean = np.asarray(dataset["elev"].values, dtype=float)
            valid = np.asarray(dataset["dem_valid_fraction"].values, dtype=float)
            if dataset.attrs.get("snow_band_source") != "MERIT_DEM":
                _issue(issues, "error", "snow_dem_source", "Snow bands must identify MERIT_DEM as their source")
            if not _finite_on_mask(elevation, used) or not _finite_on_mask(valid, used):
                _issue(issues, "error", "snow_dem_nonfinite", "DEM elevation/coverage must be finite on active cells")
            if not np.allclose(precip[..., used], area[..., used], rtol=0, atol=1e-12):
                _issue(issues, "error", "snow_precipitation", "Uniform precipitation requires Pfactor=AreaFract")
            if np.any(valid[used] <= 0) or np.any(valid[used] > 1) or np.any(valid[used] < config.snow_bands.minimum_valid_fraction - 1e-12):
                _issue(issues, "error", "snow_dem_coverage", "DEM valid fraction violates the configured minimum")
            weighted = np.sum(area * elevation, axis=dataset["AreaFract"].dims.index("snow_band"))
            if not np.allclose(weighted[used], mean[used], rtol=0, atol=1e-6):
                _issue(issues, "error", "snow_mean_elevation", "DEM cell elevation differs from weighted snow-band elevation")

        for name, lower, upper in (
            ("LAI", 0.0, None),
            ("albedo", 0.0, 1.0),
            ("fcanopy", 0.0, 1.0),
        ):
            values = np.asarray(dataset[name].values, dtype=np.float64)
            month_axis = dataset[name].dims.index("month")
            monthly_vegetation = np.expand_dims(active_vegetation, axis=month_axis)
            selected = values[np.broadcast_to(monthly_vegetation, values.shape)]
            if not np.all(np.isfinite(selected)) or np.any(selected < lower) or (
                upper is not None and np.any(selected > upper)
            ):
                _issue(issues, "error", "vegetation_range", f"Used {name} values are invalid")

        depth = np.asarray(dataset["depth"].values, dtype=np.float64)[..., used]
        ksat = np.asarray(dataset["Ksat"].values, dtype=np.float64)[..., used]
        bulk = np.asarray(dataset["bulk_density"].values, dtype=np.float64)[..., used]
        soil = np.asarray(dataset["soil_density"].values, dtype=np.float64)[..., used]
        wcr = np.asarray(dataset["Wcr_FRACT"].values, dtype=np.float64)[..., used]
        wpwp = np.asarray(dataset["Wpwp_FRACT"].values, dtype=np.float64)[..., used]
        if np.any(depth <= 0) or np.any(ksat <= 0):
            _issue(issues, "error", "soil_positive", "Active depth and Ksat must be positive")
        if np.any(bulk <= 0) or np.any(soil <= bulk):
            _issue(issues, "error", "soil_density", "Active soil_density must exceed bulk_density > 0")
        if np.any(wpwp < 0) or np.any(wcr > 1) or np.any(wpwp > wcr):
            _issue(issues, "error", "soil_moisture_fraction", "Wpwp_FRACT/Wcr_FRACT relationship is invalid")
        for name in ("Ds", "Ws"):
            values = np.asarray(dataset[name].values, dtype=np.float64)[used]
            if np.any(values < 0) or np.any(values > 1):
                _issue(issues, "error", "soil_parameter_range", f"Active {name} must be within [0, 1]")
        dsmax = np.asarray(dataset["Dsmax"].values, dtype=np.float64)[used]
        # decode_cf=False preserves raw values; check declared missing values independently of valid physical zero.
        for name in ("_FillValue", "missing_value"):
            markers = np.asarray(dataset["Dsmax"].attrs.get(name, []), dtype=np.float64).ravel()
            if np.isin(dsmax, markers).any():
                _issue(issues, "error", "active_missing", "Dsmax contains declared missing values on active cells")
                break
        if np.any(dsmax < 0):
            _issue(issues, "error", "soil_parameter_range", "Active Dsmax must be nonnegative")

        summary.update(
            active_cells=int(np.count_nonzero(used)),
            vegetation_profiles=int(np.count_nonzero(active_vegetation)),
            cv_sum_min=float(np.min(cv_sum[used])) if np.any(used) else None,
            cv_sum_max=float(np.max(cv_sum[used])) if np.any(used) else None,
            root_sum_min=(
                float(np.min(root_sum[active_vegetation]))
                if np.any(active_vegetation)
                else None
            ),
            root_sum_max=(
                float(np.max(root_sum[active_vegetation]))
                if np.any(active_vegetation)
                else None
            ),
        )
    return summary


def validate_run(
    config: ParameterPrepConfig,
    run_dir: Path,
    *,
    write_report: bool,
    domain_dataset: xr.Dataset | None = None,
    parameter_dataset: xr.Dataset | None = None,
    target: Any = None,
) -> dict[str, Any]:
    run_dir = run_dir.resolve()
    parameter_path = run_dir / "products" / "params" / config.build.parameter_filename
    domain_path = run_dir / "products" / "domain" / config.build.domain_filename
    issues: list[dict[str, str]] = []
    try:
        active, domain_summary = _check_domain(config, domain_path, issues, domain_dataset, target)
        parameter_summary = _check_parameters(config, parameter_path, active, issues, parameter_dataset, target)
    except (OSError, ValueError, KeyError, BuildError) as exc:
        _issue(issues, "error", "validation_exception", str(exc))
        domain_summary = {"path": str(domain_path)}
        parameter_summary = {"path": str(parameter_path)}
    errors = sum(item["severity"] == "error" for item in issues)
    warnings = sum(item["severity"] == "warning" for item in issues)
    report = {
        "status": "passed" if errors == 0 else "failed",
        "validated_utc": datetime.now(timezone.utc).isoformat(),
        "run_dir": str(run_dir),
        "domain": domain_summary,
        "parameters": parameter_summary,
        "issues": issues,
        "summary": {"errors": errors, "warnings": warnings},
    }
    if write_report:
        _write_json(run_dir / "reports" / "validation_report.json", report)
    return report
