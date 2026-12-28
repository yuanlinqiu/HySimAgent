"""Target-grid loading and DEM elevation aggregation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
import xarray as xr
from rasterio.merge import merge
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject

from .config import MetForcingConfig


class DomainError(RuntimeError):
    """Raised when a domain or elevation source violates the grid contract."""


@dataclass(frozen=True)
class TargetGrid:
    lat: np.ndarray
    lon: np.ndarray
    mask: np.ndarray
    res_lat: float
    res_lon: float
    bbox: tuple[float, float, float, float]

    @property
    def shape(self) -> tuple[int, int]:
        return (self.lat.size, self.lon.size)

    def summary(self) -> dict[str, Any]:
        return {
            "shape": [int(self.lat.size), int(self.lon.size)],
            "resolution_degrees": [self.res_lat, self.res_lon],
            "bbox_cell_edges": list(self.bbox),
            "active_cells": int(np.count_nonzero(self.mask)),
            "latitude_order": "ascending" if self.lat[0] < self.lat[-1] else "descending",
            "longitude_order": "ascending" if self.lon[0] < self.lon[-1] else "descending",
        }


@dataclass(frozen=True)
class ElevationInventory:
    files: tuple[Path, ...]
    crs: str
    resolution: tuple[float, float]
    nodata: float | int | None
    dtype: str
    dataset: str = "MERIT"

    def as_dict(self) -> dict[str, Any]:
        return {
            "files": [file_record(path) for path in self.files],
            "crs": self.crs,
            "resolution": list(self.resolution),
            "nodata": self.nodata,
            "dtype": self.dtype,
            "dataset": self.dataset,
        }


def file_record(path: Path) -> dict[str, Any]:
    stat = path.stat()
    return {
        "path": str(path),
        "size_bytes": stat.st_size,
        "mtime_ns": stat.st_mtime_ns,
    }


def _one_dimensional_coordinate(values: np.ndarray, name: str) -> np.ndarray:
    array = np.asarray(values)
    if array.ndim == 1:
        return array.astype(np.float64)
    if array.ndim == 2:
        if name == "lat" and np.allclose(array, array[:, :1], equal_nan=True):
            return array[:, 0].astype(np.float64)
        if name == "lon" and np.allclose(array, array[:1, :], equal_nan=True):
            return array[0, :].astype(np.float64)
    raise DomainError(f"Domain coordinate {name!r} must define a rectilinear grid")


def load_target_grid(path: Path) -> TargetGrid:
    if not path.is_file():
        raise DomainError(f"Domain file does not exist: {path}")
    with xr.open_dataset(path) as dataset:
        missing = {"lat", "lon", "mask"}.difference(dataset.variables)
        if missing:
            raise DomainError(f"Domain is missing variable(s): {sorted(missing)}")
        lat = _one_dimensional_coordinate(dataset["lat"].values, "lat")
        lon = _one_dimensional_coordinate(dataset["lon"].values, "lon")
        mask = np.asarray(dataset["mask"].values)

    if lat.size < 1 or lon.size < 1:
        raise DomainError("Domain coordinates cannot be empty")
    if not np.all(np.isfinite(lat)) or not np.all(np.isfinite(lon)):
        raise DomainError("Domain coordinates contain non-finite values")
    if mask.shape != (lat.size, lon.size):
        raise DomainError(
            f"Domain mask shape {mask.shape} != coordinate shape {(lat.size, lon.size)}"
        )
    if not np.isfinite(mask).all() or not np.isin(mask, [0, 1]).all() or not np.any(mask):
        raise DomainError("Domain mask must be finite 0/1 with at least one active cell")
    if lat.size == 1 or lon.size == 1:
        raise DomainError("Domain must have at least two coordinates on each axis")
    dlat = np.diff(lat)
    dlon = np.diff(lon)
    if not (np.all(dlat > 0) or np.all(dlat < 0)):
        raise DomainError("Domain latitude must be strictly monotonic")
    if not (np.all(dlon > 0) or np.all(dlon < 0)):
        raise DomainError("Domain longitude must be strictly monotonic")
    res_lat = float(np.median(np.abs(dlat)))
    res_lon = float(np.median(np.abs(dlon)))
    if not np.allclose(np.abs(dlat), res_lat, rtol=0, atol=1e-8):
        raise DomainError("Domain latitude spacing is not regular")
    if not np.allclose(np.abs(dlon), res_lon, rtol=0, atol=1e-8):
        raise DomainError("Domain longitude spacing is not regular")
    bbox = (
        float(lon.min() - res_lon / 2),
        float(lat.min() - res_lat / 2),
        float(lon.max() + res_lon / 2),
        float(lat.max() + res_lat / 2),
    )
    return TargetGrid(lat, lon, mask, res_lat, res_lon, bbox)


def _overlaps(
    first: tuple[float, float, float, float],
    second: tuple[float, float, float, float],
) -> bool:
    return not (
        first[2] <= second[0]
        or first[0] >= second[2]
        or first[3] <= second[1]
        or first[1] >= second[3]
    )


def inventory_elevation(config: MetForcingConfig, grid: TargetGrid) -> ElevationInventory:
    root = config.paths.elevation_root
    if not root.is_dir():
        raise DomainError(f"Elevation root does not exist: {root}")
    candidates = sorted(path.resolve() for path in root.glob(config.domain.elevation_pattern))
    if not candidates:
        raise DomainError(
            f"No elevation files match {config.domain.elevation_pattern!r} below {root}"
        )

    selected: list[Path] = []
    reference: dict[str, Any] | None = None
    for path in candidates:
        with rasterio.open(path) as source:
            bounds = (
                source.bounds.left,
                source.bounds.bottom,
                source.bounds.right,
                source.bounds.top,
            )
            if not _overlaps(bounds, grid.bbox):
                continue
            if source.crs is None or not source.crs.is_geographic:
                raise DomainError(f"Elevation raster must use a geographic CRS: {path}")
            metadata = {
                "crs": source.crs.to_string(),
                "resolution": (abs(source.transform.a), abs(source.transform.e)),
                "nodata": source.nodata,
                "dtype": source.dtypes[0],
            }
            if reference is None:
                reference = metadata
            elif metadata["crs"] != reference["crs"] or not np.allclose(
                metadata["resolution"], reference["resolution"], rtol=0, atol=1e-12
            ):
                raise DomainError(f"Elevation tiles have inconsistent grid metadata: {path}")
            selected.append(path)

    if not selected or reference is None:
        raise DomainError(f"No elevation tile overlaps target bounds {grid.bbox}")
    return ElevationInventory(
        files=tuple(selected),
        crs=str(reference["crs"]),
        resolution=tuple(reference["resolution"]),
        nodata=reference["nodata"],
        dtype=str(reference["dtype"]),
        dataset=config.domain.elevation_dataset,
    )


def aggregate_elevation(
    inventory: ElevationInventory,
    grid: TargetGrid,
) -> tuple[np.ndarray, np.ndarray]:
    sources = [rasterio.open(path) for path in inventory.files]
    try:
        merged, source_transform = merge(
            sources,
            bounds=grid.bbox,
            nodata=inventory.nodata,
            masked=True,
        )
    finally:
        for source in sources:
            source.close()

    source_values = np.asarray(merged[0].filled(inventory.nodata), dtype=np.float32)
    source_valid = (~np.ma.getmaskarray(merged[0])).astype(np.float32)
    west, south, east, north = grid.bbox
    target_transform = from_origin(west, north, grid.res_lon, grid.res_lat)
    target_shape = grid.shape
    elevation_north_up = np.full(target_shape, np.nan, dtype=np.float32)
    valid_fraction_north_up = np.zeros(target_shape, dtype=np.float32)

    reproject(
        source=source_values,
        destination=elevation_north_up,
        src_transform=source_transform,
        src_crs=inventory.crs,
        src_nodata=inventory.nodata,
        dst_transform=target_transform,
        dst_crs=inventory.crs,
        dst_nodata=np.nan,
        resampling=Resampling.average,
    )
    reproject(
        source=source_valid,
        destination=valid_fraction_north_up,
        src_transform=source_transform,
        src_crs=inventory.crs,
        src_nodata=None,
        dst_transform=target_transform,
        dst_crs=inventory.crs,
        dst_nodata=0.0,
        resampling=Resampling.average,
    )

    elevation = elevation_north_up
    valid_fraction = valid_fraction_north_up
    if grid.lat[0] < grid.lat[-1]:
        elevation = elevation[::-1, :]
        valid_fraction = valid_fraction[::-1, :]
    if grid.lon[0] > grid.lon[-1]:
        elevation = elevation[:, ::-1]
        valid_fraction = valid_fraction[:, ::-1]
    return elevation.copy(), valid_fraction.copy()


def make_metsim_domain(
    config: MetForcingConfig,
    grid: TargetGrid,
    elevation: np.ndarray,
    valid_fraction: np.ndarray,
) -> xr.Dataset:
    if elevation.shape != grid.shape or valid_fraction.shape != grid.shape:
        raise DomainError("Aggregated elevation shape does not match target domain")
    if config.domain.mask_mode == "all_ones":
        mask = np.ones(grid.shape, dtype=np.int32)
    else:
        mask = (np.asarray(grid.mask) > 0).astype(np.int32)

    return xr.Dataset(
        data_vars={
            "elev": (
                ("lat", "lon"),
                elevation.astype(np.float32),
                {"long_name": f"{config.domain.elevation_dataset} DEM grid-cell mean elevation", "units": "m"},
            ),
            "mask": (
                ("lat", "lon"),
                mask,
                {"long_name": f"MetSim mask ({config.domain.mask_mode})", "units": "1"},
            ),
            "elevation_valid_fraction": (
                ("lat", "lon"),
                valid_fraction.astype(np.float32),
                {"long_name": "fraction of source DEM support with valid elevation", "units": "1"},
            ),
        },
        coords={"lat": grid.lat, "lon": grid.lon},
        attrs={
            "title": f"MetSim domain derived from the configured target grid and {config.domain.elevation_dataset} DEM",
            "elevation_dataset": config.domain.elevation_dataset,
            "grid_id": config.case.grid_id,
            "elevation_method": config.domain.elevation_method,
            "mask_mode": config.domain.mask_mode,
        },
    )
