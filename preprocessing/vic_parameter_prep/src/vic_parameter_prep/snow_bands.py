"""Area-weighted snow bands from native MERIT DEM on the final model grid.

The footprint is the full target rectangle's valid DEM land, not a reconstructed
subcell basin polygon. Domain frac/area remain separate model area weights.
"""
from __future__ import annotations

from contextlib import ExitStack
import logging
from pathlib import Path
import re
import time
from typing import Any

import numpy as np
import rasterio
from rasterio.windows import Window
import xarray as xr

from .config import SnowBandConfig


class SnowBandError(ValueError):
    """A DEM cannot supply reproducible snow bands for the active target grid."""


def axis_bounds(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    if values.ndim != 1 or values.size < 2 or not np.all(np.isfinite(values)):
        raise SnowBandError("Snow-band target axes must contain at least two finite centers")
    delta = np.diff(values)
    if not (np.all(delta > 0) or np.all(delta < 0)):
        raise SnowBandError("Snow-band target axes must be strictly monotonic")
    return np.r_[values[0] - delta[0] / 2, (values[:-1] + values[1:]) / 2,
                 values[-1] + delta[-1] / 2]


def _intersection(a: list[float], b: list[float]) -> list[float] | None:
    box = [max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])]
    return box if box[2] - box[0] > 1e-12 and box[3] - box[1] > 1e-12 else None


def _solid_angle(box: list[float]) -> float:
    left, bottom, right, top = box
    return float(np.deg2rad(right - left) * (np.sin(np.deg2rad(top)) - np.sin(np.deg2rad(bottom))))


def _merit_tile_bounds(path: Path) -> list[float] | None:
    """Official 5-degree tiles label the SW pixel center (3 arcseconds)."""
    match = re.fullmatch(r"([ns])(\d{2})([ew])(\d{3})_dem\.tif", path.name)
    if match is None:
        return None
    south = int(match[2]) * (1 if match[1] == "n" else -1)
    west = int(match[4]) * (1 if match[3] == "e" else -1)
    half_pixel = 3 / 3600 / 2
    return [west - half_pixel, south - half_pixel, west + 5 - half_pixel, south + 5 - half_pixel]


def inventory_dem(settings: SnowBandConfig, target: Any) -> dict[str, Any]:
    if settings.mode != "merit_dem" or settings.dem_root is None:
        raise SnowBandError("DEM snow-band generation requires snow_bands.mode=merit_dem and dem_root")
    if target.mask is None or not np.any(target.mask == 1):
        raise SnowBandError("DEM snow bands require a non-empty target mask")
    yb, xb = axis_bounds(target.lat), axis_bounds(target.lon)
    if min(yb) < -90 or max(yb) > 90 or min(xb) < -180 or max(xb) > 180:
        raise SnowBandError("Target cell bounds cross a pole or the unsupported longitude seam")
    rr, cc = np.where(target.mask == 1)
    footprint = [float(min(xb[cc].min(), xb[cc + 1].min())),
                 float(min(yb[rr].min(), yb[rr + 1].min())),
                 float(max(xb[cc].max(), xb[cc + 1].max())),
                 float(max(yb[rr].max(), yb[rr + 1].max()))]
    # Resolve the configured root once, not every global tile across a data drive.
    # Opening selected rasters verifies that the matched paths are actual files.
    paths = sorted(settings.dem_root.glob(settings.dem_pattern))
    if not paths:
        raise SnowBandError(f"No DEM tiles match {settings.dem_root / settings.dem_pattern}")
    tiles = []
    opened = 0
    for path in paths:
        expected_bounds = _merit_tile_bounds(path)
        if expected_bounds is not None and _intersection(expected_bounds, footprint) is None:
            continue
        with rasterio.open(path) as src:
            opened += 1
            bounds = list(src.bounds)
            if expected_bounds is not None and (not np.allclose(bounds, expected_bounds, rtol=0, atol=1e-9)
                                               or src.shape != (6000, 6000)):
                raise SnowBandError(f"Official MERIT tile name and raster geometry disagree: {path}")
            if _intersection(bounds, footprint) is None:
                continue
            t = src.transform
            if src.crs != rasterio.crs.CRS.from_epsg(4326) or t.b != 0 or t.d != 0 or t.a <= 0 or t.e >= 0:
                raise SnowBandError(f"DEM must be north-up EPSG:4326 without rotation: {path}")
            if src.count != 1 or src.scales != (1.0,) or src.offsets != (0.0,):
                raise SnowBandError(f"DEM must have one unscaled elevation band in meters: {path}")
            stat = path.stat()
            tiles.append({"path": str(path), "size_bytes": stat.st_size, "mtime_ns": stat.st_mtime_ns,
                          "bounds": bounds, "transform": list(t)[:6], "shape": [src.height, src.width],
                          "nodata": float(src.nodata) if src.nodata is not None and np.isfinite(src.nodata) else None,
                          "resolution_deg": [t.a, -t.e], "crs": "EPSG:4326"})
    if not tiles:
        raise SnowBandError("No DEM tile intersects the active target footprint")
    for i, a in enumerate(tiles):
        for b in tiles[i + 1:]:
            overlap = _intersection(a['bounds'], b['bounds'])
            overlaps_active = overlap is not None and any(
                _intersection(overlap, [float(min(xb[c:c+2])), float(min(yb[r:r+2])),
                                        float(max(xb[c:c+2])), float(max(yb[r:r+2]))]) is not None
                for r, c in zip(rr, cc))
            if overlaps_active:
                raise SnowBandError(f"Overlapping DEM tiles would double-count area: {a['path']} and {b['path']}")
    return {"mode": "merit_dem", "dem_root": str(settings.dem_root), "dem_pattern": settings.dem_pattern,
            "algorithm_version": 1,
            "discovered_tiles": len(paths), "selected_tiles": len(tiles), "tiles": tiles,
            "opened_tile_headers": opened,
            "footprint": "full target rectangle, valid DEM land only; no subcell basin polygon",
            "area_weighting": "spherical latitude area and exact pixel/target overlap",
            "method": "equal_elevation_intervals", "band_count": settings.band_count,
            "minimum_elevation_range_m": settings.minimum_elevation_range_m,
            "minimum_valid_fraction": settings.minimum_valid_fraction,
            "precipitation": "uniform over represented land; file Pfactor equals AreaFract",
            "negative_elevations": "retained", "nodata": "excluded and reported; no VICGlobal fallback"}


def partition_elevations(elevation: np.ndarray, weights: np.ndarray, bands: int,
                         minimum_range_m: float) -> tuple[np.ndarray, np.ndarray]:
    elevation, weights = np.asarray(elevation, dtype=float), np.asarray(weights, dtype=float)
    if elevation.ndim != 1 or elevation.shape != weights.shape or not elevation.size:
        raise SnowBandError("Elevation/area samples must be matching non-empty vectors")
    if not np.all(np.isfinite(elevation)) or not np.all(np.isfinite(weights)) or np.any(weights <= 0):
        raise SnowBandError("Elevation samples must be finite and area weights positive")
    low, high = float(elevation.min()), float(elevation.max())
    if high - low <= minimum_range_m:
        index = np.zeros(elevation.size, dtype=int)
    else:
        index = np.minimum(((elevation - low) / (high - low) * bands).astype(int), bands - 1)
    areas = np.bincount(index, weights=weights, minlength=bands)
    sums = np.bincount(index, weights=weights * elevation, minlength=bands)
    means = np.divide(sums, areas, out=np.zeros(bands), where=areas > 0)
    fractions = areas / areas.sum()
    fractions[fractions.argmax()] += 1 - fractions.sum()
    return fractions, means


def _pixel_window(src: Any, box: list[float]) -> Window | None:
    left, bottom, right, top = box
    t = src.transform
    c0 = max(0, int(np.floor((left - t.c) / t.a + 1e-9)))
    c1 = min(src.width, int(np.ceil((right - t.c) / t.a - 1e-9)))
    r0 = max(0, int(np.floor((t.f - top) / -t.e + 1e-9)))
    r1 = min(src.height, int(np.ceil((t.f - bottom) / -t.e - 1e-9)))
    if c1 <= c0 or r1 <= r0:
        return None
    return Window(c0, r0, c1 - c0, r1 - r0)


class _DEMWindowReader:
    """Retain native elevations and NoData for a bounded, build-local tile window."""

    def __init__(self, src: Any, box: list[float] | None, stats: dict[str, Any]):
        self.src, self.stats = src, stats
        self.cached: np.ma.MaskedArray | None = None
        self.window = _pixel_window(src, box) if box is not None else None
        if self.window is not None:
            pixels = int(self.window.width * self.window.height)
            # Budget the native values, a full boolean mask and entry overhead.
            estimate = pixels * (np.dtype(src.dtypes[0]).itemsize + 1) + 1024
            if stats['cache_bytes'] + estimate <= stats['cache_limit_bytes']:
                self.cached = self._read(self.window)
                stats['cache_bytes'] += self.cached.data.nbytes + np.asarray(self.cached.mask).nbytes + 1024
                stats['cached_tiles'] += 1
        if self.cached is None:
            stats['uncached_tiles'] += 1

    def _read(self, window: Window) -> np.ma.MaskedArray:
        started = time.perf_counter()
        data = self.src.read(1, window=window, masked=True)
        self.stats['source_read_seconds'] += time.perf_counter() - started
        self.stats['source_read_calls'] += 1
        return data

    def read(self, window: Window) -> np.ma.MaskedArray:
        if self.cached is not None:
            r = int(window.row_off - self.window.row_off)
            c = int(window.col_off - self.window.col_off)
            height, width = int(window.height), int(window.width)
            if r >= 0 and c >= 0 and r + height <= self.window.height and c + width <= self.window.width:
                self.stats['cache_hits'] += 1
                return self.cached[r:r + height, c:c + width]
        return self._read(window)


def _samples(src: Any, box: list[float], reader: _DEMWindowReader | None = None) -> tuple[np.ndarray, np.ndarray]:
    left, bottom, right, top = box
    t = src.transform
    window = _pixel_window(src, box)
    if window is None:
        return np.array([]), np.array([])
    c0, r0 = int(window.col_off), int(window.row_off)
    c1, r1 = c0 + int(window.width), r0 + int(window.height)
    a = reader.read(window) if reader is not None else src.read(1, window=window, masked=True)
    values = np.asarray(a.data, dtype=float)
    px_left = t.c + np.arange(c0, c1) * t.a
    px_top = t.f + np.arange(r0, r1) * t.e
    lon_width = np.maximum(0, np.minimum(right, px_left + t.a) - np.maximum(left, px_left))
    lat_top, lat_bottom = np.minimum(top, px_top), np.maximum(bottom, px_top + t.e)
    lat_weight = np.maximum(0, np.sin(np.deg2rad(lat_top)) - np.sin(np.deg2rad(lat_bottom)))
    weights = lat_weight[:, None] * np.deg2rad(lon_width)[None, :]
    used = ~np.ma.getmaskarray(a) & np.isfinite(values) & (weights > 0)
    return values[used], weights[used]


def compute_snow_bands(settings: SnowBandConfig, target: Any,
                       inventory: dict[str, Any]) -> tuple[xr.Dataset, dict[str, Any]]:
    started = time.perf_counter()
    verify_dem_inputs(inventory)
    yb, xb = axis_bounds(target.lat), axis_bounds(target.lon)
    rr, cc = np.where(target.mask == 1)
    footprint = [float(min(xb[cc].min(), xb[cc + 1].min())),
                 float(min(yb[rr].min(), yb[rr + 1].min())),
                 float(max(xb[cc].max(), xb[cc + 1].max())),
                 float(max(yb[rr].max(), yb[rr + 1].max()))]
    performance = {'cache_limit_bytes': settings.dem_window_cache_max_mb * 1024**2,
                   'cache_bytes': 0, 'cached_tiles': 0, 'uncached_tiles': 0,
                   'cache_hits': 0, 'source_read_calls': 0, 'source_read_seconds': 0.0}
    shape = (settings.band_count, *target.shape)
    fractions, elevations = np.zeros(shape), np.zeros(shape)
    mean = np.zeros(target.shape)
    valid_fraction = np.zeros(target.shape)
    cells = []
    with ExitStack() as stack:
        sources = []
        for tile in inventory['tiles']:
            src = stack.enter_context(rasterio.open(tile['path']))
            reader = _DEMWindowReader(src, _intersection(tile['bounds'], footprint), performance)
            sources.append((tile, src, reader))
            logging.info("Snow-band DEM ready: %s (%s)", tile['path'],
                         'native window cached' if reader.cached is not None else 'cell window reads')
        for r, c in np.argwhere(target.mask == 1):
            box = [float(min(xb[c:c+2])), float(min(yb[r:r+2])),
                   float(max(xb[c:c+2])), float(max(yb[r:r+2]))]
            full_area, covered = _solid_angle(box), 0.0
            values, weights = [], []
            for tile, src, reader in sources:
                intersection = _intersection(box, tile['bounds'])
                if intersection is not None:
                    covered += _solid_angle(intersection)
                    z, w = _samples(src, intersection, reader)
                    values.append(z)
                    weights.append(w)
            if full_area <= 0 or abs(covered / full_area - 1) > 1e-7:
                raise SnowBandError(f"Incomplete DEM tile footprint at target [{r},{c}] ({target.lat[r]},{target.lon[c]}): covered={covered/full_area if full_area else 0}")
            z, w = np.concatenate(values), np.concatenate(weights)
            valid = float(w.sum() / full_area)
            if not z.size or valid < settings.minimum_valid_fraction - 1e-12:
                raise SnowBandError(f"Insufficient valid DEM at target [{r},{c}]: valid_fraction={valid}, pixels={z.size}")
            fractions[:, r, c], elevations[:, r, c] = partition_elevations(z, w, settings.band_count, settings.minimum_elevation_range_m)
            mean[r, c] = np.dot(fractions[:, r, c], elevations[:, r, c])
            valid_fraction[r, c] = min(1.0, valid)
            cells.append({"target_index": [int(r), int(c)], "lat": float(target.lat[r]), "lon": float(target.lon[c]),
                          "valid_pixels": int(z.size), "valid_fraction": min(1.0, valid),
                          "nodata_fraction": max(0.0, 1.0 - valid), "minimum_elevation_m": float(z.min()),
                          "maximum_elevation_m": float(z.max()), "negative_elevation_pixels": int(np.count_nonzero(z < 0)),
                          "used_bands": int(np.count_nonzero(fractions[:, r, c]))})
    verify_dem_inputs(inventory)
    data = xr.Dataset(
        data_vars={"AreaFract": (("snow_band", "lat", "lon"), fractions, {"units": "1"}),
                   "elevation": (("snow_band", "lat", "lon"), elevations, {"units": "m"}),
                   "Pfactor": (("snow_band", "lat", "lon"), fractions.copy(), {"units": "1", "description": "precipitation fraction, not runtime multiplier"}),
                   "elev": (("lat", "lon"), mean, {"units": "m", "description": "DEM area-weighted mean over represented land"}),
                   "dem_valid_fraction": (("lat", "lon"), valid_fraction, {"units": "1"})},
        coords={"snow_band": np.arange(1, settings.band_count + 1, dtype=np.int32), "lat": target.lat, "lon": target.lon},
        attrs={"snow_band_source": "MERIT_DEM", "snow_band_method": inventory['method'],
               "snow_band_footprint": inventory['footprint'], "snow_band_precipitation": "uniform"})
    report = {"status": "passed", "active_cells": len(cells), "tiles": inventory['selected_tiles'],
              "minimum_valid_fraction": min(c['valid_fraction'] for c in cells),
              "maximum_nodata_fraction": max(c['nodata_fraction'] for c in cells),
              "negative_elevation_pixels": sum(c['negative_elevation_pixels'] for c in cells),
              "cells": cells, "not_evaluated": ["precipitation elevation gradient", "subcell basin polygon", "hydrological accuracy"]}
    performance['elapsed_seconds'] = time.perf_counter() - started
    report['performance'] = performance
    logging.info("Snow bands complete: %s cells, %.3f s, %s DEM reads, %.1f MiB cached",
                 len(cells), performance['elapsed_seconds'], performance['source_read_calls'],
                 performance['cache_bytes'] / 1024**2)
    return data, report


def verify_dem_inputs(inventory: dict[str, Any]) -> None:
    for tile in inventory['tiles']:
        path = Path(tile['path'])
        if not path.is_file() or path.stat().st_size != tile['size_bytes'] or path.stat().st_mtime_ns != tile['mtime_ns']:
            raise SnowBandError(f"DEM tile changed or missing since inventory: {path}")
