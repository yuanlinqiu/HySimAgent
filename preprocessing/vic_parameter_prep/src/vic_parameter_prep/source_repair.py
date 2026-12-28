"""Bounded, traceable source-profile mapping shared by screening and builds.

Only unsupported nearest source cells are repairable. Active profiles with
negative or nonfinite Dsmax are never replaced. Finite zero is valid and is kept.
A mapping is a proposal until a build uses it.
"""
from __future__ import annotations

from dataclasses import asdict
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import xarray as xr
from netCDF4 import Dataset
from pyproj import Geod

from .config import NEAREST_VALID_PROFILE_5X5, SourceRepairConfig, ValidationConfig, SnowBandConfig
from .pipeline import (BuildError, TargetGrid, _sample_variable, _variable_attributes,
                       _repair_integer_variables, _repair_root_fractions, _source_coordinates,
                       REQUIRED_PARAMETER_VARIABLES, INTEGER_PARAMETER_VARIABLES)

GEOD = Geod(ellps="WGS84")
WINDOW_RADIUS_CELLS = 2
SNOW_VARIABLES = {"AreaFract", "Pfactor", "elevation", "elev", "snow_band"}


def _initialize_reader(parameters, lat, lon, config):
    # Each process opens its own read-only NetCDF handle. Do not share HDF5
    # handles across threads or inherit live handles through fork.
    global _reader
    _reader = SourcePair.__new__(SourcePair)
    _reader.parameters_path = Path(parameters)
    _reader.parameters = Dataset(parameters)
    _reader.lat, _reader.lon, _reader.config = lat, lon, config
    _reader.profiles = {}


def _profile_job(key):
    return key, _reader.check_profile(*key)


def _attributes_job(key):
    return key, {name: _sample_variable(_reader.parameters[name], np.array([key[0]]), np.array([key[1]]))
                 for name in ('Ds', 'Dsmax', 'Ws', 'c', 'Ksat', 'depth', 'Cv', 'Nveg')}


def nearest_indices(axis, points):
    """Axis nearest with original-index ties, without an axis-by-points array."""
    axis, points = np.asarray(axis), np.asarray(points)
    order = np.argsort(axis)
    sorted_axis = axis[order]
    right = np.clip(np.searchsorted(sorted_axis, points), 0, len(axis)-1)
    left = np.maximum(right-1, 0)
    a, b = order[left], order[right]
    da, db = np.abs(axis[a]-points), np.abs(axis[b]-points)
    return np.where((da < db) | ((da == db) & (a < b)), a, b)


def source_record(path):
    path = Path(path)
    stat = path.stat()
    return dict(path=str(path.resolve()), size_bytes=stat.st_size, mtime_ns=stat.st_mtime_ns)


def choose_pair(results):
    """Choose a single passing pair; retain the closest failed proposal if none pass."""
    return min(results, key=lambda r: (
        not r["screen_pass"], r["gap_cells"],
        r["maximum_distance_km"], r["source_region"],
    )) if results else None


class SourcePair:
    """One paired regional source, with per-session candidate validation cache."""

    def __init__(self, parameters, domain, *, config=None):
        self.parameters_path, self.domain_path = Path(parameters), Path(domain)
        self.config = config or SimpleNamespace(
            build=SimpleNamespace(integer_tolerance=1e-6, repair_integer_types=True,
                                  repair_root_fractions=True),
            validation=ValidationConfig(True, 1e-8, 1e-6),
            snow_bands=SnowBandConfig(mode="merit_dem"),
        )
        self.fingerprints = [source_record(p) for p in (parameters, domain)]
        self.lat, self.lon = _source_coordinates(self.parameters_path)
        lat, lon = _source_coordinates(self.domain_path)
        if not np.array_equal(self.lat, lat) or not np.array_equal(self.lon, lon):
            raise BuildError("Source parameter and domain coordinates differ")
        self.profiles = {}
        self.parameters = Dataset(self.parameters_path)
        try:
            with Dataset(self.domain_path) as d:
                self.mask = self._field(d.variables["mask"])
            self.run_cell = self._field(self.parameters.variables["run_cell"])
            self.dsmax = self._field(self.parameters.variables["Dsmax"])
        except BaseException:
            self.parameters.close()
            raise
        tolerance = self.config.build.integer_tolerance
        self.support = (np.isfinite(self.mask) & (np.abs(self.mask-1) <= tolerance)
                        & np.isfinite(self.run_cell) & (np.abs(self.run_cell-1) <= tolerance))

    def _field(self, variable):
        if variable.dimensions != ("lat", "lon"):
            raise BuildError(f"{variable.name} dimensions must be (lat, lon)")
        return np.asarray(np.ma.asarray(variable[:]).astype(float).filled(np.nan))

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.parameters.close()
        self.verify_unchanged()

    def verify_unchanged(self):
        current = [source_record(p) for p in (self.parameters_path, self.domain_path)]
        if current != self.fingerprints:
            raise BuildError("Source files changed during source-profile screening")

    def profile(self, row, col):
        variables = {}
        names = (REQUIRED_PARAMETER_VARIABLES | INTEGER_PARAMETER_VARIABLES) - {"lat", "lon"} - SNOW_VARIABLES
        # The existing monthly/root checks apply only to positive-Cv classes.
        # Keep full dimensions but avoid reading unused vegetation profiles.
        cv = _sample_variable(self.parameters['Cv'], np.array([row]), np.array([col]))
        used = np.flatnonzero(cv[:, 0, 0] > 0)
        for name in sorted(names.intersection(self.parameters.variables)):
            variable = self.parameters[name]
            values = cv if name == 'Cv' else None
            if name in {'LAI', 'albedo', 'fcanopy', 'root_depth', 'root_fract'} and variable.dimensions[-2:] == ('lat', 'lon'):
                axis = variable.dimensions.index('veg_class')
                shape = list(variable.shape); shape[-2:] = [1, 1]
                values = np.full(shape, np.nan)
                if used.size:
                    key = [slice(None)] * variable.ndim
                    key[axis] = used
                    key[-2:] = [slice(row, row+1), slice(col, col+1)]
                    filters = variable.filters()
                    if isinstance(variable.chunking(), list) and filters is not None and not any(
                        value for field, value in filters.items() if field != 'complevel'
                    ):
                        variable.set_var_chunk_cache(size=0, nelems=0, preemption=0)
                    destination = [slice(None)] * variable.ndim; destination[axis] = used
                    values[tuple(destination)] = np.ma.asarray(variable[tuple(key)]).astype(float).filled(np.nan)
            if values is None:
                values = _sample_variable(variable, np.array([row]), np.array([col]))
            variables[name] = (variable.dimensions,
                               values,
                               _variable_attributes(variable))
        return xr.Dataset(variables, coords={"lat": self.lat[[row]], "lon": self.lon[[col]]})

    def _pool(self, workers):
        return ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context('spawn'),
            initializer=_initialize_reader, initargs=(str(self.parameters_path), self.lat, self.lon, self.config))

    def prefetch_candidates(self, targets, policy, *, workers=8):
        """Validate only local candidates, nearest first, with a bounded pool."""
        queues = []
        for latitude, longitude in targets:
            rows, cols = nearest_indices(self.lat, latitude), nearest_indices(self.lon, longitude)
            gaps = np.flatnonzero(~self.support[rows, cols])
            if len(gaps)/len(latitude) > policy.max_repaired_cell_fraction:
                continue
            queues.extend([[(r,c) for r,c,_ in self.candidates(latitude[i], longitude[i], policy.max_distance_km)]
                           for i in gaps])
        with self._pool(workers) as pool:
            while queues:
                pending = []
                for queue in queues:
                    while queue and queue[0] in self.profiles and not self.profiles[queue[0]]['passed']:
                        queue.pop(0)
                    if queue and queue[0] not in self.profiles:
                        pending.append(queue)
                keys = sorted({queue[0] for queue in pending})
                if not keys:
                    break
                print(f'checking {len(keys)} local donor profiles with {workers} readers', flush=True)
                for index, (key, check) in enumerate(pool.map(_profile_job, keys)):
                    self.profiles[key] = check
                    if (index+1) % 100 == 0:
                        print(f'checked {index+1}/{len(keys)} donor profiles', flush=True)
                queues = pending

    def diagnostic_attributes(self, cells, *, workers=8):
        keys = sorted(set(cells))
        if not keys:
            return {}
        with self._pool(workers) as pool:
            return dict(pool.map(_attributes_job, keys))

    def check_profile(self, row, col):
        key = (int(row), int(col))
        if key not in self.profiles:
            from .validation import _check_parameters
            issues = []
            try:
                profile = self.profile(*key)
                if self.config.build.repair_integer_types:
                    _repair_integer_variables(profile, self.config.build.integer_tolerance)
                if self.config.build.repair_root_fractions:
                    _repair_root_fractions(profile)
                target = TargetGrid(self.lat[[row]], self.lon[[col]], np.ones((1, 1), dtype=np.int32))
                _check_parameters(self.config, self.parameters_path, target.mask == 1,
                                  issues, profile, target, profile_only=True)
            except (BuildError, ValueError, KeyError, IndexError) as error:
                issues.append(dict(severity="error", code="source_profile", message=str(error)))
            self.profiles[key] = dict(passed=not any(i["severity"] == "error" for i in issues),
                                      issues=issues)
        return self.profiles[key]

    def candidates(self, latitude, longitude, radius_km):
        # These intentionally generous WGS84 bounds cannot exclude a point in
        # the search circle; the geodesic distance below is the actual gate.
        latitude_pad = radius_km / 110.0
        rows = np.flatnonzero(np.abs(self.lat-latitude) <= latitude_pad)
        high_latitude = min(89.999999, abs(latitude)+latitude_pad)
        longitude_pad = min(180., radius_km / (110.0*np.cos(np.deg2rad(high_latitude))))
        cols = np.flatnonzero(np.abs(self.lon-longitude) <= longitude_pad)
        return self._rank_candidates(latitude, longitude, rows, cols, radius_km=radius_km)

    def window_candidates(self, latitude, longitude, center_row, center_col):
        radius = WINDOW_RADIUS_CELLS
        rows = np.arange(max(0, center_row-radius), min(self.lat.size, center_row+radius+1))
        cols = np.arange(max(0, center_col-radius), min(self.lon.size, center_col+radius+1))
        return self._rank_candidates(latitude, longitude, rows, cols)

    def _rank_candidates(self, latitude, longitude, rows, cols, *, radius_km=None):
        rr, cc = np.meshgrid(rows, cols, indexing="ij")
        rr, cc = rr.ravel(), cc.ravel()
        good = self.support[rr, cc] & np.isfinite(self.dsmax[rr, cc]) & (self.dsmax[rr, cc] >= 0)
        rr, cc = rr[good], cc[good]
        _, _, distance = GEOD.inv(np.full(rr.size, longitude), np.full(rr.size, latitude),
                                  self.lon[cc], self.lat[rr])
        distance = np.asarray(distance)/1000
        if radius_km is not None:
            keep = distance <= radius_km
            rr, cc, distance = rr[keep], cc[keep], distance[keep]
        order = np.lexsort((cc, rr, distance))
        return [(int(rr[i]), int(cc[i]), float(distance[i])) for i in order]

    def screen(self, latitude, longitude, policy=SourceRepairConfig(), *, source_region=""):
        latitude, longitude = np.asarray(latitude), np.asarray(longitude)
        if latitude.ndim != 1 or latitude.shape != longitude.shape or not latitude.size:
            raise BuildError("Screen requires nonempty paired target coordinates")
        if not (np.isfinite(latitude).all() and np.isfinite(longitude).all()):
            raise BuildError("Target coordinates must be finite")
        if not (latitude.min() >= self.lat.min() and latitude.max() <= self.lat.max()
                and longitude.min() >= self.lon.min() and longitude.max() <= self.lon.max()):
            raise BuildError("Target coordinates extend beyond the paired source axes")
        rows, cols = nearest_indices(self.lat, latitude), nearest_indices(self.lon, longitude)
        supported = self.support[rows, cols]
        dsmax = self.dsmax[rows, cols]
        bad_dsmax = supported & (~np.isfinite(dsmax) | (dsmax < 0))
        gaps = np.flatnonzero(~supported)
        fraction = len(gaps)/len(latitude)
        window = policy.mode == NEAREST_VALID_PROFILE_5X5
        fraction_exceeded = policy.mode == "nearest_valid_profile" and fraction > policy.max_repaired_cell_fraction
        records = []
        for i in gaps:
            record = dict(target_index=int(i), target_lat=float(latitude[i]), target_lon=float(longitude[i]),
                          original_row=int(rows[i]), original_col=int(cols[i]),
                          original_lat=float(self.lat[rows[i]]), original_lon=float(self.lon[cols[i]]),
                          source_region=source_region, reason="P01_inactive_source",
                          status="repair_disabled", rejected_candidates=[])
            records.append(record)
            if policy.mode == "disabled":
                continue
            if fraction_exceeded:
                record["status"] = "fraction_exceeded_not_searched"
                continue
            if window:
                record["status"] = "no_valid_profile_in_5x5_window"
                candidates = self.window_candidates(latitude[i], longitude[i], rows[i], cols[i])
            else:
                record["status"] = "no_valid_profile_within_radius"
                candidates = self.candidates(latitude[i], longitude[i], policy.max_distance_km)
            for row, col, distance in candidates:
                check = self.check_profile(row, col)
                if check["passed"]:
                    record.update(status="candidate_ready", source_row=row, source_col=col,
                                  source_lat=float(self.lat[row]), source_lon=float(self.lon[col]),
                                  distance_km=distance, profile_check="passed")
                    break
                record["rejected_candidates"].append(dict(row=row, col=col, distance_km=distance,
                                                          issues=check["issues"]))
        ready = sum(r["status"] == "candidate_ready" for r in records)
        valid = not np.any(bad_dsmax) and ready == len(gaps)
        report_policy = dict(mode=policy.mode, window_radius_cells=WINDOW_RADIUS_CELLS) if window else asdict(policy)
        return dict(source_region=source_region, active_cells=len(latitude), gap_cells=len(gaps),
                    repaired_cell_fraction=fraction, fraction_basis="active_cell_count_not_area",
                    invalid_Dsmax_cells=int(bad_dsmax.sum()), zero_Dsmax_cells=int(np.sum(supported & (dsmax == 0))),
                    invalid_Dsmax_target_indices=np.flatnonzero(bad_dsmax).tolist(),
                    baseline_pass=bool(supported.all() and not bad_dsmax.any()), screen_pass=bool(valid),
                    candidate_cells=ready, maximum_distance_km=max((r.get("distance_km", 0) for r in records), default=0),
                    policy=report_policy, application_status="mapping_proposed" if ready else "not_applied",
                    mappings=records)
