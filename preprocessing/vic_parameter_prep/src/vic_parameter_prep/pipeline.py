"""Read-only inventory, nearest-profile build, and promotion orchestration."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import platform
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import netCDF4
import numpy as np
import xarray as xr
from netCDF4 import Dataset

from . import __version__
from .config import NEAREST_VALID_PROFILE_5X5, ParameterPrepConfig


class BuildError(RuntimeError):
    """Raised when source data cannot safely produce VIC candidate files."""


PARAMETER_DIMENSIONS = {
    "nlayer": 3,
    "snow_band": 5,
    "veg_class": 17,
    "root_zone": 3,
    "month": 12,
}
INTEGER_PARAMETER_VARIABLES = {
    "layer",
    "snow_band",
    "veg_class",
    "root_zone",
    "month",
    "run_cell",
    "gridcell",
    "fs_active",
    "Nveg",
    "overstory",
}
REQUIRED_PARAMETER_VARIABLES = {
    "lat",
    "lon",
    "run_cell",
    "gridcell",
    "fs_active",
    "Nveg",
    "overstory",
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
    "Cv",
    "root_depth",
    "root_fract",
    "LAI",
    "albedo",
    "fcanopy",
}
REQUIRED_DOMAIN_VARIABLES = {"lat", "lon", "mask", "frac", "area"}


@dataclass(frozen=True)
class TargetGrid:
    lat: np.ndarray
    lon: np.ndarray
    mask: np.ndarray | None
    frac: np.ndarray | None = None
    area: np.ndarray | None = None

    @property
    def shape(self) -> tuple[int, int]:
        return (self.lat.size, self.lon.size)

    def summary(self) -> dict[str, Any]:
        return {
            "shape": [int(self.lat.size), int(self.lon.size)],
            "lat_range": [float(self.lat.min()), float(self.lat.max())],
            "lon_range": [float(self.lon.min()), float(self.lon.max())],
            "lat_order": "ascending" if self.lat[0] < self.lat[-1] else "descending",
            "lon_order": "ascending" if self.lon[0] < self.lon[-1] else "descending",
            "active_cells": (
                int(np.count_nonzero(self.mask)) if self.mask is not None else None
            ),
        }


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def sha256_file(path: Path, block_size: int = 8 * 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(block_size):
            digest.update(block)
    return digest.hexdigest()


def _file_record(path: Path, *, checksum: bool) -> dict[str, Any]:
    if not path.is_file():
        raise BuildError(f"Input file does not exist: {path}")
    stat = path.stat()
    return {
        "path": str(path),
        "size_bytes": stat.st_size,
        "mtime_ns": stat.st_mtime_ns,
        "sha256": sha256_file(path) if checksum else None,
    }


def _git_state(start: Path) -> dict[str, Any]:
    root = next((p for p in (start.resolve(), *start.resolve().parents) if (p / ".git").exists()), None)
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
    environment = {
        "python": platform.python_version(),
        "vic_parameter_prep": __version__,
        "numpy": np.__version__,
        "xarray": xr.__version__,
        "netCDF4": netCDF4.__version__,
        "executable": sys.executable,
    }
    if "rasterio" in sys.modules:
        environment["rasterio"] = sys.modules["rasterio"].__version__
        environment["gdal"] = sys.modules["rasterio"].__gdal_version__
    return environment


def _plain_array(variable: Any) -> np.ndarray:
    values = np.ma.asarray(variable[:])
    if not np.ma.isMaskedArray(values) or not np.any(np.ma.getmaskarray(values)):
        return np.asarray(values)
    if np.issubdtype(variable.dtype, np.floating):
        return np.asarray(values.filled(np.nan))
    raise BuildError(f"Integer variable {variable.name!r} contains masked values")


def _validate_axis(values: np.ndarray, name: str, path: Path) -> np.ndarray:
    values = np.asarray(values, dtype=np.float64)
    if values.ndim != 1 or values.size < 2:
        raise BuildError(f"{path}: {name} must be a one-dimensional axis with >=2 cells")
    if not np.all(np.isfinite(values)):
        raise BuildError(f"{path}: {name} contains non-finite values")
    difference = np.diff(values)
    if not (np.all(difference > 0) or np.all(difference < 0)):
        raise BuildError(f"{path}: {name} must be strictly monotonic")
    return values


def load_target_grid(path: Path) -> TargetGrid:
    if not path.is_file():
        raise BuildError(f"Target-grid file does not exist: {path}")
    with Dataset(path, "r") as dataset:
        missing = {"lat", "lon"}.difference(dataset.variables)
        if missing:
            raise BuildError(f"{path}: missing target coordinate(s) {sorted(missing)}")
        lat = _validate_axis(_plain_array(dataset.variables["lat"]), "lat", path)
        lon = _validate_axis(_plain_array(dataset.variables["lon"]), "lon", path)
        mask = None
        fields: dict[str, np.ndarray] = {}
        for name in ("mask", "frac", "area"):
            if name in dataset.variables:
                variable = dataset.variables[name]
                if variable.dimensions != ("lat", "lon"):
                    raise BuildError(f"{path}: {name} dimensions must be (lat, lon)")
                if name == "area" and getattr(variable, "units", "m2") not in {"m2", "m^2", "m**2"}:
                    raise BuildError(f"{path}: target area units must be m2")
                fields[name] = _plain_array(variable)
        if "mask" in dataset.variables:
            raw_mask = fields["mask"]
            if raw_mask.shape != (lat.size, lon.size):
                raise BuildError(
                    f"{path}: mask shape {raw_mask.shape} differs from {(lat.size, lon.size)}"
                )
            if not np.all(np.isfinite(raw_mask)) or not np.all(
                np.abs(raw_mask - np.rint(raw_mask)) <= 1e-8
            ):
                raise BuildError(f"{path}: mask must contain finite integer-like values")
            mask = np.rint(raw_mask).astype(np.int32)
            if not np.all(np.isin(mask, [0, 1])):
                raise BuildError(f"{path}: target mask must be binary")
    return TargetGrid(
        lat=lat, lon=lon, mask=mask, frac=fields.get("frac"), area=fields.get("area")
    )


def _check_target_domain(target: TargetGrid) -> None:
    if target.mask is None or target.frac is None or target.area is None:
        raise BuildError("domain.mode=target requires mask, frac and area in target_grid")
    if not np.any(target.mask == 1):
        raise BuildError("Target domain has no active cells")
    for name, values in (("frac", target.frac), ("area", target.area)):
        if values.shape != target.shape or not np.all(np.isfinite(values)):
            raise BuildError(f"Target {name} must be finite with shape {target.shape}")
    if np.any(target.area <= 0):
        raise BuildError("Target area must be positive in m2")
    if np.any(target.frac < 0) or np.any(target.frac > 1):
        raise BuildError("Target frac must be within [0, 1]")
    if np.any(target.frac[target.mask == 1] <= 0):
        raise BuildError("Target active cells must have positive frac")


def _nearest_indices(source: np.ndarray, target: np.ndarray) -> np.ndarray:
    return np.abs(source[:, None] - target[None, :]).argmin(axis=0).astype(np.int64)


def _source_schema(path: Path) -> dict[str, Any]:
    with Dataset(path, "r") as dataset:
        dimensions = {name: len(value) for name, value in dataset.dimensions.items()}
        variables = {
            name: {"dtype": str(variable.dtype), "dimensions": list(variable.dimensions)}
            for name, variable in dataset.variables.items()
        }
    return {"dimensions": dimensions, "variables": variables}


def _source_coordinates(path: Path) -> tuple[np.ndarray, np.ndarray]:
    with Dataset(path, "r") as dataset:
        missing = {"lat", "lon"}.difference(dataset.variables)
        if missing:
            raise BuildError(f"{path}: missing source coordinate(s) {sorted(missing)}")
        lat = _validate_axis(_plain_array(dataset.variables["lat"]), "lat", path)
        lon = _validate_axis(_plain_array(dataset.variables["lon"]), "lon", path)
    return lat, lon


def _verify_source_schema(config: ParameterPrepConfig) -> tuple[np.ndarray, np.ndarray]:
    parameter_schema = _source_schema(config.paths.source_parameters)
    domain_schema = _source_schema(config.paths.source_domain)
    required = REQUIRED_PARAMETER_VARIABLES
    if config.snow_bands.mode == "merit_dem":
        required = required.difference({"AreaFract", "Pfactor", "elev"})
    missing_parameters = sorted(
        required.difference(parameter_schema["variables"])
    )
    missing_domain = sorted(REQUIRED_DOMAIN_VARIABLES.difference(domain_schema["variables"]))
    if missing_parameters:
        raise BuildError(f"Source parameter file is missing variables: {missing_parameters}")
    if missing_domain:
        raise BuildError(f"Source domain file is missing variables: {missing_domain}")
    for name, expected in PARAMETER_DIMENSIONS.items():
        if name == "snow_band" and config.snow_bands.mode == "merit_dem":
            continue
        actual = parameter_schema["dimensions"].get(name)
        if actual != expected:
            raise BuildError(
                f"Source parameter dimension {name!r} is {actual}, expected {expected}"
            )

    parameter_lat, parameter_lon = _source_coordinates(config.paths.source_parameters)
    domain_lat, domain_lon = _source_coordinates(config.paths.source_domain)
    if not np.array_equal(parameter_lat, domain_lat) or not np.array_equal(
        parameter_lon, domain_lon
    ):
        raise BuildError("Source parameter and domain coordinates differ")
    return parameter_lat, parameter_lon


def inventory_config(
    config: ParameterPrepConfig,
    *,
    hash_sources: bool = False,
    target: TargetGrid | None = None,
) -> dict[str, Any]:
    grid = target if target is not None else load_target_grid(config.paths.target_grid)
    source_lat, source_lon = _verify_source_schema(config)
    lat_indices = _nearest_indices(source_lat, grid.lat)
    lon_indices = _nearest_indices(source_lon, grid.lon)
    if grid.lat.min() < source_lat.min() or grid.lat.max() > source_lat.max():
        raise BuildError("Target latitude extends beyond the VICGlobal source grid")
    if grid.lon.min() < source_lon.min() or grid.lon.max() > source_lon.max():
        raise BuildError("Target longitude extends beyond the VICGlobal source grid")
    if config.domain.mask_source == "target" and grid.mask is None:
        raise BuildError("domain.mask_source=target requires mask in paths.target_grid")
    if config.domain.mode == "target":
        _check_target_domain(grid)
    repair = None
    if config.source_repair.mode == "disabled":
        _check_source_support(config, grid, lat_indices, lon_indices)
    else:
        from .source_repair import SourcePair
        rr, cc = np.nonzero(grid.mask == 1)
        with SourcePair(config.paths.source_parameters, config.paths.source_domain, config=config) as source:
            repair = source.screen(grid.lat[rr], grid.lon[cc], config.source_repair,
                                   source_region=config.source.dataset)
        repair["implementation_sha256"] = {
            name: sha256_file(Path(__file__).with_name(name))
            for name in ("source_repair.py", "pipeline.py", "config.py", "validation.py")
        }
        for record in repair["mappings"]:
            index = record["target_index"]
            record.update(target_row=int(rr[index]), target_col=int(cc[index]))
        if not repair["screen_pass"]:
            failures = []
            if repair["gap_cells"] != repair["candidate_cells"]:
                unresolved = repair["gap_cells"] - repair["candidate_cells"]
                failures.append(f"{unresolved} unsupported nearest source cells could not be mapped")
            if repair["invalid_Dsmax_cells"]:
                failures.append(f'{repair["invalid_Dsmax_cells"]} supported nearest source cells have invalid Dsmax')
            error = BuildError(f"Source repair ({config.source_repair.mode}) failed: " + ", ".join(failures))
            error.source_repair_report = repair
            raise error

    check_parameters = hash_sources or config.source.parameters_sha256 is not None
    check_domain = hash_sources or config.source.domain_sha256 is not None
    parameter_record = _file_record(
        config.paths.source_parameters, checksum=check_parameters
    )
    domain_record = _file_record(config.paths.source_domain, checksum=check_domain)
    for record, expected, label in (
        (parameter_record, config.source.parameters_sha256, "parameters"),
        (domain_record, config.source.domain_sha256, "domain"),
    ):
        if expected is not None and record["sha256"] != expected:
            raise BuildError(
                f"Source {label} SHA-256 mismatch: expected {expected}, got {record['sha256']}"
            )
        record["checksum_verified"] = expected is not None

    inventory = {
        "case_id": config.case.case_id,
        "grid_id": config.case.grid_id,
        "source": {
            "dataset": config.source.dataset,
            "version": config.source.version,
            "parameters": parameter_record,
            "domain": domain_record,
            "shape": [int(source_lat.size), int(source_lon.size)],
            "lat_range": [float(source_lat.min()), float(source_lat.max())],
            "lon_range": [float(source_lon.min()), float(source_lon.max())],
        },
        "target": {**_file_record(config.paths.target_grid, checksum=True), **grid.summary()},
        "mapping": {
            "method": config.build.method,
            "domain_mode": config.domain.mode,
            "tie_break": "first source index on each coordinate axis",
            "lat_source_indices": lat_indices.tolist(),
            "lon_source_indices": lon_indices.tolist(),
            "source_lat": source_lat[lat_indices].tolist(),
            "source_lon": source_lon[lon_indices].tolist(),
            "lat_source_index_range": [int(lat_indices.min()), int(lat_indices.max())],
            "lon_source_index_range": [int(lon_indices.min()), int(lon_indices.max())],
            "max_lat_distance_deg": float(
                np.max(np.abs(source_lat[lat_indices] - grid.lat))
            ),
            "max_lon_distance_deg": float(
                np.max(np.abs(source_lon[lon_indices] - grid.lon))
            ),
        },
    }
    if repair is not None:
        inventory["source_repair"] = repair
        inventory["mapping"]["overrides"] = repair["mappings"]
        inventory["mapping"]["method"] = "nearest_profile_with_bounded_overrides"
    if config.snow_bands.mode == "merit_dem":
        from .snow_bands import inventory_dem

        inventory["snow_bands"] = inventory_dem(config.snow_bands, grid)
    return inventory


def _variable_attributes(variable: Any) -> dict[str, Any]:
    attributes: dict[str, Any] = {}
    for name in variable.ncattrs():
        if name in {"_FillValue", "scale_factor", "add_offset"}:
            continue
        value = variable.getncattr(name)
        attributes[name] = value.item() if isinstance(value, np.generic) else value
    return attributes


def _sample_variable(
    variable: Any,
    lat_indices: np.ndarray,
    lon_indices: np.ndarray,
    overrides: list[dict[str, Any]] | None = None,
) -> np.ndarray:
    dimensions = variable.dimensions
    if "lat" not in dimensions and "lon" not in dimensions:
        return _plain_array(variable)
    if "lat" not in dimensions or "lon" not in dimensions:
        raise BuildError(
            f"Variable {variable.name!r} must contain both lat and lon when spatial"
        )
    lat_axis = dimensions.index("lat")
    lon_axis = dimensions.index("lon")
    lat_min = int(lat_indices.min())
    lon_min = int(lon_indices.min())
    key: list[slice] = [slice(None)] * variable.ndim
    key[lat_axis] = slice(lat_min, int(lat_indices.max()) + 1)
    key[lon_axis] = slice(lon_min, int(lon_indices.max()) + 1)
    # Uncompressed HDF5 chunks permit direct hyperslab reads. Caching whole
    # multi-megabyte chunks wastes source I/O for small basin windows.
    chunks = variable.chunking()
    filters = variable.filters()
    if isinstance(chunks, list) and filters is not None and not any(
        value for name, value in filters.items() if name != "complevel"
    ):
        variable.set_var_chunk_cache(size=0, nelems=0, preemption=0)
    values = np.ma.asarray(variable[tuple(key)])
    if overrides:
        # Apply paired (row, col) overrides before checking integer fill values.
        # NetCDF array indexing is orthogonal; independent vector indices would
        # produce a Cartesian product rather than one source profile per cell.
        values = np.ma.take(values, lat_indices-lat_min, axis=lat_axis)
        values = np.ma.take(values, lon_indices-lon_min, axis=lon_axis)
        for record in overrides:
            source_key = [slice(None)] * variable.ndim
            source_key[lat_axis] = slice(record["source_row"], record["source_row"]+1)
            source_key[lon_axis] = slice(record["source_col"], record["source_col"]+1)
            donor = np.ma.asarray(variable[tuple(source_key)])
            destination = [slice(None)] * variable.ndim
            destination[lat_axis] = record["target_row"]
            destination[lon_axis] = record["target_col"]
            values[tuple(destination)] = np.squeeze(donor, axis=(lat_axis, lon_axis))
    if np.ma.isMaskedArray(values) and np.any(np.ma.getmaskarray(values)):
        if np.issubdtype(variable.dtype, np.floating):
            if variable.name == "resid_moist":
                # A source may declare VIC's exact MISSING value as its NetCDF
                # fill. Keep that raw value available to the Image driver.
                raw = np.ma.getdata(values)
                values = np.ma.array(raw, mask=np.ma.getmaskarray(values) & (raw != -99999.))
            values = values.filled(np.nan)
        else:
            raise BuildError(f"Integer variable {variable.name!r} contains masked values")
    values = np.asarray(values)
    if overrides:
        return values
    values = np.take(values, lat_indices - lat_min, axis=lat_axis)
    return np.take(values, lon_indices - lon_min, axis=lon_axis)


def _sample_parameters(
    path: Path,
    target: TargetGrid,
    lat_indices: np.ndarray,
    lon_indices: np.ndarray,
    *,
    dem_snow_bands: bool = False,
    overrides: list[dict[str, Any]] | None = None,
) -> xr.Dataset:
    variables: dict[str, tuple[tuple[str, ...], np.ndarray, dict[str, Any]]] = {}
    with Dataset(path, "r") as source:
        for name, variable in source.variables.items():
            if name in {"lat", "lon"}:
                continue
            if dem_snow_bands and (name in {"AreaFract", "Pfactor", "elevation", "elev", "snow_band"} or "snow_band" in variable.dimensions):
                continue
            variables[name] = (
                variable.dimensions,
                _sample_variable(variable, lat_indices, lon_indices, overrides),
                _variable_attributes(variable),
            )
    return xr.Dataset(
        data_vars=variables,
        coords={"lat": target.lat.copy(), "lon": target.lon.copy()},
    )


def _check_source_support(
    config: ParameterPrepConfig,
    target: TargetGrid,
    lat_indices: np.ndarray,
    lon_indices: np.ndarray,
) -> None:
    """Never activate a target cell whose nearest source profile is inactive."""
    with Dataset(config.paths.source_domain, "r") as source:
        if source.variables["mask"].dimensions != ("lat", "lon"):
            raise BuildError("Source mask dimensions must be (lat, lon)")
        mask = _sample_variable(source.variables["mask"], lat_indices, lon_indices)
    active = target.mask == 1 if config.domain.mask_source == "target" else mask == 1
    if not np.any(active):
        raise BuildError("Candidate domain has no active cells")
    with Dataset(config.paths.source_parameters, "r") as source:
        if source.variables["run_cell"].dimensions != ("lat", "lon"):
            raise BuildError("Source run_cell dimensions must be (lat, lon)")
        run_cell = _sample_variable(source.variables["run_cell"], lat_indices, lon_indices)
    for name, values in (("source mask", mask), ("source run_cell", run_cell)):
        valid = np.isfinite(values) & (np.abs(values - 1) <= config.build.integer_tolerance)
        if np.any(active & ~valid):
            raise BuildError(
                f"{int(np.count_nonzero(active & ~valid))} active target cells have an "
                f"inactive or invalid nearest {name}; no alternate neighbor is selected"
            )


def _repair_integer_variables(
    parameters: xr.Dataset,
    tolerance: float,
) -> list[dict[str, Any]]:
    changes: list[dict[str, Any]] = []
    for name in sorted(INTEGER_PARAMETER_VARIABLES.intersection(parameters.variables)):
        values = np.asarray(parameters[name].values)
        if not np.all(np.isfinite(values)):
            raise BuildError(f"Integer-contract variable {name!r} contains non-finite values")
        difference = np.abs(values.astype(np.float64) - np.rint(values))
        maximum = float(difference.max()) if difference.size else 0.0
        if maximum > tolerance:
            raise BuildError(
                f"Integer-contract variable {name!r} differs from integers by {maximum}, "
                f"above tolerance {tolerance}"
            )
        old_dtype = str(values.dtype)
        limits = np.iinfo(np.int32)
        if np.any(np.rint(values) < limits.min) or np.any(np.rint(values) > limits.max):
            raise BuildError(f"Integer-contract variable {name!r} exceeds int32 range")
        parameters[name] = xr.DataArray(
            np.rint(values).astype(np.int32),
            dims=parameters[name].dims,
            attrs=parameters[name].attrs,
        )
        changes.append(
            {
                "variable": name,
                "from_dtype": old_dtype,
                "to_dtype": "int32",
                "max_rounding": maximum,
                "changed": old_dtype != "int32" or maximum > 0,
            }
        )
    return changes


def _repair_root_fractions(parameters: xr.Dataset) -> dict[str, Any]:
    roots = np.asarray(parameters["root_fract"].values, dtype=np.float64).copy()
    root_dims = parameters["root_fract"].dims
    if "root_zone" not in root_dims:
        raise BuildError("root_fract lacks root_zone dimension")
    root_axis = root_dims.index("root_zone")
    moved = np.moveaxis(roots, root_axis, 0)
    cover = np.asarray(parameters["Cv"].values, dtype=np.float64)
    if moved.shape[1:] != cover.shape:
        raise BuildError("root_fract dimensions excluding root_zone do not match Cv")
    totals = np.sum(moved, axis=0)
    finite = np.all(np.isfinite(moved), axis=0)
    valid = (cover > 0) & finite & (totals > 0) & np.all(moved >= 0, axis=0)
    invalid_used = (cover > 0) & ~valid
    if np.any(invalid_used):
        raise BuildError(
            f"{int(np.count_nonzero(invalid_used))} positive-Cv profiles have invalid root fractions"
        )

    selected = moved[:, valid]
    original = selected.copy()
    selected /= np.sum(selected, axis=0)
    residual = 1.0 - np.sum(selected, axis=0)
    largest = np.argmax(selected, axis=0)
    selected[largest, np.arange(selected.shape[1])] += residual
    moved[:, valid] = selected
    repaired = np.moveaxis(moved, 0, root_axis)
    parameters["root_fract"] = xr.DataArray(
        repaired,
        dims=root_dims,
        attrs=parameters["root_fract"].attrs,
    )
    return {
        "profiles_normalized": int(np.count_nonzero(valid)),
        "profiles_changed": int(
            np.count_nonzero(np.any(np.abs(selected - original) > 0, axis=0))
        ),
        "max_absolute_correction": (
            float(np.max(np.abs(selected - original))) if selected.size else 0.0
        ),
    }


def _axis_bounds(values: np.ndarray) -> np.ndarray:
    differences = np.diff(values)
    bounds = np.empty(values.size + 1, dtype=np.float64)
    bounds[1:-1] = (values[:-1] + values[1:]) / 2.0
    bounds[0] = values[0] - differences[0] / 2.0
    bounds[-1] = values[-1] + differences[-1] / 2.0
    return bounds


def _cell_area(lat: np.ndarray, lon: np.ndarray, radius_m: float) -> np.ndarray:
    lat_bounds = np.deg2rad(_axis_bounds(lat))
    lon_bounds = np.deg2rad(_axis_bounds(lon))
    lat_factor = np.abs(np.sin(lat_bounds[1:]) - np.sin(lat_bounds[:-1]))
    lon_width = np.abs(np.diff(lon_bounds))
    return radius_m**2 * lat_factor[:, None] * lon_width[None, :]


def _build_domain(
    config: ParameterPrepConfig,
    target: TargetGrid,
    lat_indices: np.ndarray,
    lon_indices: np.ndarray,
) -> xr.Dataset:
    if config.domain.mode == "target":
        _check_target_domain(target)
        with xr.open_dataset(config.paths.target_grid) as source:
            domain = source[["mask", "frac", "area"]].load()
        domain["mask"] = domain["mask"].astype(np.int32)
        return domain
    with Dataset(config.paths.source_domain, "r") as source:
        source_mask = _sample_variable(source.variables["mask"], lat_indices, lon_indices)
        source_frac = _sample_variable(source.variables["frac"], lat_indices, lon_indices)
        frac_attrs = _variable_attributes(source.variables["frac"])
    if config.domain.mask_source == "target":
        if target.mask is None:
            raise BuildError("Target mask requested but target_grid has no mask")
        mask = target.mask.copy()
    else:
        difference = np.abs(source_mask.astype(np.float64) - np.rint(source_mask))
        if not np.all(np.isfinite(source_mask)) or float(difference.max()) > config.build.integer_tolerance:
            raise BuildError("Nearest source domain mask is not finite and integer-like")
        mask = np.rint(source_mask).astype(np.int32)
    if not np.all(np.isin(mask, [0, 1])):
        raise BuildError("Candidate VIC domain mask must be binary")
    domain = xr.Dataset(
        data_vars={
            "mask": (("lat", "lon"), mask.astype(np.int32), {"units": "1"}),
            "frac": (("lat", "lon"), source_frac.astype(np.float64), frac_attrs),
            "area": (
                ("lat", "lon"),
                _cell_area(target.lat, target.lon, config.domain.earth_radius_m),
                {"units": "m2", "long_name": "target grid-cell area"},
            ),
        },
        coords={"lat": target.lat.copy(), "lon": target.lon.copy()},
    )
    return domain


def _encoding(dataset: xr.Dataset, compression_level: int) -> dict[str, dict[str, Any]]:
    encoding: dict[str, dict[str, Any]] = {}
    for name in dataset.variables:
        options: dict[str, Any] = {"_FillValue": None}
        if name in dataset.data_vars:
            options.update(zlib=True, complevel=compression_level, shuffle=True)
            if np.issubdtype(dataset[name].dtype, np.floating):
                options["_FillValue"] = np.nan
        encoding[name] = options
    return encoding


def _write_netcdf(path: Path, dataset: xr.Dataset, compression_level: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    if temporary.exists():
        temporary.unlink()
    dataset.to_netcdf(
        temporary,
        engine="netcdf4",
        format="NETCDF4_CLASSIC",
        encoding=_encoding(dataset, compression_level),
    )
    os.replace(temporary, path)


def _new_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def _product_paths(config: ParameterPrepConfig, run_dir: Path) -> tuple[Path, Path]:
    products = run_dir / "products"
    return (
        products / "params" / config.build.parameter_filename,
        products / "domain" / config.build.domain_filename,
    )


def _product_record(path: Path, run_dir: Path, hash_content: bool = True) -> dict[str, Any]:
    return {
        "path": str(path.relative_to(run_dir)),
        "size_bytes": path.stat().st_size,
        **({"sha256": sha256_file(path)} if hash_content else {"mtime_ns": path.stat().st_mtime_ns}),
    }


def build(config: ParameterPrepConfig, run_id: str | None = None) -> dict[str, Any]:
    started = time.perf_counter()
    timings: dict[str, float] = {}
    if config.build.method != "nearest_profile":
        raise BuildError(
            "build.method=aggregate_by_variable is reserved for the later weighted "
            "implementation; use nearest_profile for the current compatible baseline"
        )
    run_id = run_id or _new_run_id()
    if not run_id or any(char not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-" for char in run_id):
        raise BuildError("run-id may contain only letters, numbers, '-' and '_'")
    run_dir = config.paths.output_root / config.case.case_id / run_id
    if run_dir.exists():
        raise BuildError(f"Run directory already exists: {run_dir}")

    target = load_target_grid(config.paths.target_grid)
    try:
        inventory = inventory_config(config, target=target)
    except BuildError as error:
        if hasattr(error, "source_repair_report"):
            write_json(run_dir / "reports" / "source_repair.json", error.source_repair_report)
        raise
    lat_indices = np.asarray(inventory["mapping"]["lat_source_indices"], dtype=np.int64)
    lon_indices = np.asarray(inventory["mapping"]["lon_source_indices"], dtype=np.int64)
    (run_dir / "reports").mkdir(parents=True)
    write_json(run_dir / "reports" / "inventory.json", inventory)
    timings['inventory_and_mapping_seconds'] = time.perf_counter() - started

    step_started = time.perf_counter()
    logging.info("Extracting VICGlobal parameter profiles")
    parameters = _sample_parameters(
        config.paths.source_parameters, target, lat_indices, lon_indices,
        dem_snow_bands=config.snow_bands.mode == "merit_dem",
        overrides=inventory["mapping"].get("overrides"),
    )
    timings['vicglobal_parameters_seconds'] = time.perf_counter() - step_started
    logging.info("VICGlobal parameter extraction complete: %.3f s", timings['vicglobal_parameters_seconds'])
    step_started = time.perf_counter()
    domain = _build_domain(config, target, lat_indices, lon_indices)
    timings['domain_seconds'] = time.perf_counter() - step_started
    snow_report = None
    step_started = time.perf_counter()
    if config.snow_bands.mode == "merit_dem":
        snow, snow_report = _build_snow_bands(config, target, inventory["snow_bands"], run_dir)
        parameters = xr.merge([parameters, snow], compat="no_conflicts")
        parameters.attrs.update(snow.attrs)
    timings['snow_bands_seconds'] = time.perf_counter() - step_started
    step_started = time.perf_counter()
    parameters["run_cell"] = xr.DataArray(
        np.asarray(domain["mask"].values, dtype=np.int32),
        dims=("lat", "lon"),
        attrs=parameters["run_cell"].attrs,
    )
    integer_repairs: list[dict[str, Any]] = []
    if config.build.repair_integer_types:
        integer_repairs = _repair_integer_variables(
            parameters, config.build.integer_tolerance
        )
    root_repair: dict[str, Any] | None = None
    if config.build.repair_root_fractions:
        root_repair = _repair_root_fractions(parameters)

    provenance = {
        "source_dataset": config.source.dataset,
        "source_version": config.source.version,
        "source_parameters": str(config.paths.source_parameters),
        "source_domain": str(config.paths.source_domain),
        "target_grid": str(config.paths.target_grid),
        "spatial_mapping": "nearest_profile",
        "domain_mode": config.domain.mode,
        "source_files_modified": "false",
    }
    parameters.attrs.update(provenance)
    if "source_repair" in inventory:
        repair = dict(inventory["source_repair"], application_status=(
            "applied_to_candidate" if inventory["source_repair"]["candidate_cells"] else "not_applied"))
        write_json(run_dir / "reports" / "source_repair.json", repair)
        parameters.attrs["spatial_mapping"] = inventory["mapping"]["method"]
        parameters.attrs["source_repair_report"] = "reports/source_repair.json"
    domain.attrs.update(provenance)
    parameter_path, domain_path = _product_paths(config, run_dir)
    from .validation import validate_run

    if not config.validation.recheck_products:
        validation = validate_run(config, run_dir, write_report=False,
                                  domain_dataset=domain, parameter_dataset=parameters, target=target)
        validation['status'] = 'complete' if validation['status'] == 'passed' else 'failed'
        validation['created_utc'] = validation.pop('validated_utc')
        write_json(run_dir/'reports/build_report.json', validation)
    _write_netcdf(parameter_path, parameters, config.build.compression_level)
    _write_netcdf(domain_path, domain, config.build.compression_level)

    from .validation import validate_run

    if config.validation.recheck_products:
        validation = validate_run(config, run_dir, write_report=True)
    timings['finalize_write_validate_seconds'] = time.perf_counter() - step_started
    identity = {
        "dataset": config.source.dataset,
        "version": config.source.version,
        "grid_id": config.case.grid_id,
        "method": config.build.method,
        "config_sha256": sha256_file(config.config_path),
        "target_sha256": sha256_file(config.paths.target_grid),
    }
    if config.snow_bands.mode == "merit_dem":
        identity["snow_dem_inventory_sha256"] = hashlib.sha256(
            json.dumps(inventory["snow_bands"], sort_keys=True).encode("utf-8")
        ).hexdigest()
    identity_hash = hashlib.sha256(
        json.dumps(identity, sort_keys=True).encode("utf-8")
    ).hexdigest()[:16]
    manifest = {
        "schema_version": 1,
        "product_id": (
            f"{config.source.dataset}-{config.source.version}-{config.case.grid_id}-"
            f"nearest-{identity_hash}"
        ),
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "run_dir": str(run_dir),
        "configuration": config.as_dict(),
        "configuration_sha256": identity["config_sha256"],
        "git": _git_state(config.config_path.parent),
        "environment": _environment(),
        "inventory": inventory,
        "transformations": {
            "parameters": (
                "VICGlobal soil/vegetation profile from nearest source; snow bands and mean elevation from MERIT DEM"
                if config.snow_bands.mode == "merit_dem" else
                "one complete VICGlobal profile from the nearest source cell"
            ),
            "domain_frac": (
                "target grid" if config.domain.mode == "target" else "nearest source cell"
            ),
            "domain_mask": config.domain.mask_source,
            "domain_area": (
                "target grid" if config.domain.mode == "target" else (
                    f"spherical target-cell area with radius {config.domain.earth_radius_m} m"
                )
            ),
            "run_cell": "replaced with candidate domain mask",
            "integer_repairs": integer_repairs,
            "root_fraction_repair": root_repair,
            "snow_bands": {
                "mode": config.snow_bands.mode,
                "report": "reports/snow_band_report.json" if snow_report else None,
                "variables": ["AreaFract", "elevation", "Pfactor", "elev"] if snow_report else [],
            },
        },
        "products": [
            _product_record(parameter_path, run_dir, config.validation.recheck_products),
            _product_record(domain_path, run_dir, config.validation.recheck_products),
        ],
        "validation" if config.validation.recheck_products else "build": {
            "status": validation["status"],
            "report": "reports/validation_report.json" if config.validation.recheck_products else "reports/build_report.json",
        },
        "performance": timings,
    }
    if "source_repair" in inventory:
        manifest["transformations"]["source_repair"] = repair
        manifest["source_repair_report_sha256"] = sha256_file(run_dir / "reports" / "source_repair.json")
    timings['elapsed_before_manifest_seconds'] = time.perf_counter() - started
    write_json(run_dir / "reports" / "build_manifest.json", manifest)
    if config.validation.strict and validation["status"] != ("passed" if config.validation.recheck_products else "complete"):
        raise BuildError(
            f"Candidate files were retained at {run_dir}, but validation failed"
        )
    return manifest


def validate_existing(config: ParameterPrepConfig, run_dir: Path) -> dict[str, Any]:
    from .validation import validate_run

    config = _verify_run_inputs(config, run_dir)
    return validate_run(config, run_dir.resolve(), write_report=True)


def _verify_run_inputs(config: ParameterPrepConfig, run_dir: Path) -> ParameterPrepConfig:
    manifest_path = run_dir / "reports" / "build_manifest.json"
    if not manifest_path.is_file():
        raise BuildError("Run lacks build_manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("configuration_sha256") != sha256_file(config.config_path):
        raise BuildError("Configuration changed since build; use the original configuration")
    recorded_config = manifest.get("configuration")
    if recorded_config != config.as_dict() and config.source_repair.mode == NEAREST_VALID_PROFILE_5X5:
        # An original INI without a repair mode used to resolve to disabled.
        legacy = replace(config, source_repair=replace(config.source_repair, mode="disabled"))
        if recorded_config == legacy.as_dict():
            config = legacy
    if recorded_config != config.as_dict():
        raise BuildError("Resolved configuration changed since build")
    if config.source_repair.mode != "disabled":
        from .source_repair import source_record
        for name in ("parameters", "domain"):
            recorded = manifest["inventory"]["source"][name]
            current = source_record(recorded["path"])
            if any(current[key] != recorded[key] for key in ("size_bytes", "mtime_ns")):
                raise BuildError("Source repair input changed since build")
        for name, digest in manifest["inventory"]["source_repair"]["implementation_sha256"].items():
            if sha256_file(Path(__file__).with_name(name)) != digest:
                raise BuildError("Source repair implementation changed since build")
        repair_path = run_dir / "reports" / "source_repair.json"
        if not repair_path.is_file() or sha256_file(repair_path) != manifest.get("source_repair_report_sha256"):
            raise BuildError("Source repair report missing or changed since build")
    target_hash = manifest.get("inventory", {}).get("target", {}).get("sha256")
    if target_hash != sha256_file(config.paths.target_grid):
        raise BuildError("Target grid changed since build or lacks a recorded hash; rebuild")
    if config.snow_bands.mode == "merit_dem":
        from .snow_bands import verify_dem_inputs

        dem_inventory = manifest.get("inventory", {}).get("snow_bands")
        if not dem_inventory:
            raise BuildError("MERIT snow-band run lacks a recorded DEM inventory; rebuild")
        verify_dem_inputs(dem_inventory)
    return config


def _build_snow_bands(config: ParameterPrepConfig, target: TargetGrid,
                      inventory: dict[str, Any], run_dir: Path) -> tuple[xr.Dataset, dict[str, Any]]:
    from .snow_bands import compute_snow_bands, SnowBandError

    try:
        data, report = compute_snow_bands(config.snow_bands, target, inventory)
    except (SnowBandError, OSError) as exc:
        write_json(run_dir / "reports/snow_band_report.json", {"status": "failed", "error": str(exc)})
        raise BuildError(f"DEM snow bands failed; retained report at {run_dir}: {exc}") from exc
    write_json(run_dir / "reports/snow_band_report.json", report)
    return data, report


def build_snow_bands(config: ParameterPrepConfig, run_id: str | None = None) -> dict[str, Any]:
    """Diagnostic DEM-only entrypoint; normal build calls the same implementation."""
    from .snow_bands import inventory_dem

    run_id = run_id or _new_run_id()
    if not run_id or any(char not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-" for char in run_id):
        raise BuildError("run-id may contain only letters, numbers, '-' and '_'")
    target = load_target_grid(config.paths.target_grid)
    _check_target_domain(target)
    run_dir = config.paths.output_root / config.case.case_id / run_id
    if run_dir.exists():
        raise BuildError(f"Run directory already exists: {run_dir}")
    (run_dir / "reports").mkdir(parents=True)
    try:
        inventory = inventory_dem(config.snow_bands, target)
    except (OSError, ValueError) as exc:
        write_json(run_dir / "reports/snow_band_report.json", {"status": "failed", "stage": "inventory", "error": str(exc)})
        raise BuildError(f"DEM inventory failed; retained report at {run_dir}: {exc}") from exc
    write_json(run_dir / "reports/snow_band_inventory.json", inventory)
    data, report = _build_snow_bands(config, target, inventory, run_dir)
    path = run_dir / "products/snow_bands/snow_bands.nc"
    _write_netcdf(path, data, config.build.compression_level)
    manifest = {"schema_version": 1, "run_dir": str(run_dir), "configuration": config.as_dict(),
                "configuration_sha256": sha256_file(config.config_path),
                "target": _file_record(config.paths.target_grid, checksum=True), "inventory": inventory,
                "environment": _environment(), "products": [_product_record(path, run_dir)],
                "validation": {"status": report['status']}, "scope": "DEM snow bands only; not a complete VIC parameter product"}
    write_json(run_dir / "reports/snow_band_manifest.json", manifest)
    return manifest


def promote(
    config: ParameterPrepConfig,
    run_dir: Path,
    destination: Path | None = None,
) -> Path:
    run_dir = run_dir.resolve()
    destination = (destination or config.paths.promote_root)
    if destination is None:
        raise BuildError("No promotion destination was configured or supplied")
    destination = destination.expanduser().resolve()
    config = _verify_run_inputs(config, run_dir)
    manifest_path = run_dir / "reports" / "build_manifest.json"
    report_path = run_dir / "reports" / "validation_report.json"
    if not manifest_path.is_file() or not report_path.is_file():
        raise BuildError("Run lacks build_manifest.json or validation_report.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if manifest.get("validation", {}).get("status") != "passed" or report.get("status") != "passed":
        raise BuildError("Only a validation-passed run can be promoted")

    parameter_path, domain_path = _product_paths(config, run_dir)
    recorded = {item["path"]: item["sha256"] for item in manifest.get("products", [])}
    for path in (parameter_path, domain_path):
        relative = str(path.relative_to(run_dir))
        if not path.is_file() or recorded.get(relative) != sha256_file(path):
            raise BuildError(f"Candidate product is missing or changed after validation: {path}")

    targets = {
        parameter_path: destination / "params" / config.build.parameter_filename,
        domain_path: destination / "domain" / config.build.domain_filename,
        manifest_path: destination / "reports" / manifest["product_id"] / manifest_path.name,
        report_path: destination / "reports" / manifest["product_id"] / report_path.name,
    }
    if config.source_repair.mode != "disabled":
        repair_path = run_dir / "reports" / "source_repair.json"
        targets[repair_path] = destination / "reports" / manifest["product_id"] / repair_path.name
    existing = [path for path in targets.values() if path.exists()]
    if existing:
        raise BuildError(f"Promotion refuses existing target(s): {existing}")
    for source, target in targets.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(target.suffix + ".tmp")
        shutil.copy2(source, temporary)
        os.replace(temporary, target)
    return destination
