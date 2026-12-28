"""On-demand gauge snapping and outlet relationships on the original D8 grid.

Distances are WGS84 straight-line distances. D8 is used only to establish
connectivity and contributing-area relationships, never to move the model outlet.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math

import numpy as np
from pyproj import Geod, Transformer

from .utils import BuildError


OFFSETS = {1: (0, 1), 2: (1, 1), 4: (1, 0), 8: (1, -1),
           16: (0, -1), 32: (-1, -1), 64: (-1, 0), 128: (-1, 1)}
GEOD = Geod(ellps='WGS84')


@dataclass(frozen=True)
class SpatialPolicy:
    snap_radius_m: float = 5000
    maximum_snap_area_relative_error: float = .1
    ambiguity_distance_m: float = 100
    upstream_distance_m: float = 50000
    maximum_transfer_area_fraction: float = .1
    maximum_trace_steps: int = 200000

    def validate(self):
        for name, value in asdict(self).items():
            if not math.isfinite(value) or value < 0:
                raise BuildError(f'spatial.{name} must be finite and nonnegative')
        for name in ('maximum_snap_area_relative_error', 'maximum_transfer_area_fraction'):
            if not 0 <= getattr(self, name) < 1:
                raise BuildError(f'spatial.{name} must be within [0,1)')
        if (self.snap_radius_m <= 0 or self.maximum_trace_steps < 1
                or self.upstream_distance_m <= 0):
            raise BuildError('Invalid snap radius, trace budget or distance thresholds')


class NativeNetwork:
    def __init__(self, direction, area, valid, area_valid, transform, crs):
        self.direction, self.area = direction, area
        self.valid, self.area_valid = valid, area_valid
        self.transform, self.crs = transform, crs
        self.shape = direction.shape
        self.to_geo = Transformer.from_crs(crs, 4326, always_xy=True)
        self.from_geo = Transformer.from_crs(4326, crs, always_xy=True)

    def inside(self, pixel):
        r, c = pixel
        return 0 <= r < self.shape[0] and 0 <= c < self.shape[1]

    def pixel(self, lon, lat):
        x, y = self.from_geo.transform(lon, lat)
        c, r = ~self.transform * (x, y)
        return math.floor(r), math.floor(c)

    def coordinates(self, pixel):
        r, c = pixel
        return self.to_geo.transform(*(self.transform * (c+.5, r+.5)))

    def downstream(self, pixel):
        if not self.inside(pixel) or not self.valid[pixel]:
            return None, 'incomplete_source_coverage'
        code = int(self.direction[pixel])
        if code in (0, 255):
            return None, 'sink'
        if code not in OFFSETS:
            return None, 'invalid_d8'
        dr, dc = OFFSETS[code]
        target = (pixel[0]+dr, pixel[1]+dc)
        if not self.inside(target) or not self.valid[target]:
            return None, 'incomplete_source_coverage'
        return target, None

    def incoming(self, pixel):
        parents = []
        r, c = pixel
        # A missing neighbour could hide a tributary. Source data must cover
        # the path neighbourhood; invalid ocean/nodata cells are not invented.
        for dr, dc in OFFSETS.values():
            parent = (r+dr, c+dc)
            if not self.inside(parent):
                raise BuildError('Path neighbourhood leaves source coverage')
            if not self.valid[parent]:
                continue
            target, _ = self.downstream(parent)
            if target == pixel:
                if not self.area_valid[parent] or self.area[parent] <= 0:
                    raise BuildError('Tributary has missing/nonpositive upstream area')
                parents.append(parent)
        return parents

    def trace(self, start, target, limit):
        path, seen, current = [], set(), start
        for _ in range(limit):
            if current in seen:
                return path, 'cycle'
            seen.add(current)
            path.append(current)
            if not self.inside(current) or not self.valid[current] or not self.area_valid[current]:
                return path, 'incomplete_source_coverage'
            if current == target:
                return path, 'reached'
            current, reason = self.downstream(current)
            if reason:
                return path, reason
        return path, 'trace_budget_exceeded'

    def snap_window(self, lon, lat, policy):
        """Inclusive native row/column bounds of the search and neighbour halo."""
        az = np.arange(0, 360, 5, dtype=float)
        xx, yy, _ = GEOD.fwd(np.full(az.size, lon), np.full(az.size, lat), az,
                            np.full(az.size, policy.snap_radius_m))
        x, y = self.from_geo.transform(xx, yy)
        c, r = ~self.transform * (x, y)
        r0, r1 = math.floor(min(r))-1, math.ceil(max(r))+1
        c0, c1 = math.floor(min(c))-1, math.ceil(max(c))+1
        return r0, r1, c0, c1

    def snap(self, lon, lat, reported_area, policy):
        # Search only a small station window, not every pixel of the basin.
        r0, r1, c0, c1 = self.snap_window(lon, lat, policy)
        if r0 < 0 or c0 < 0 or r1 >= self.shape[0] or c1 >= self.shape[1]:
            return dict(status='needs_review', reason='snap_window_outside_source_coverage')
        window = np.s_[r0:r1+1, c0:c1+1]
        area = self.area[window]
        error = np.abs(area/reported_area-1)
        allowed = (self.valid[window] & self.area_valid[window] & (area > 0)
                   & (error <= policy.maximum_snap_area_relative_error))
        rr, cc = np.where(allowed)
        rr, cc = rr+r0, cc+c0
        x, y = self.transform * (cc+.5, rr+.5)
        xs, ys = self.to_geo.transform(x, y)
        _, _, distances = GEOD.inv(np.full(len(xs), lon), np.full(len(ys), lat), xs, ys)
        keep = np.asarray(distances) <= policy.snap_radius_m
        rr, cc, distances = rr[keep], cc[keep], np.asarray(distances)[keep]
        if not len(rr):
            return dict(status='unmatched', reason='no_area_compatible_native_pixel')
        # Group adjacent, flow-connected eligible pixels. Two nearby branches
        # must not be resolved merely by an arbitrary pixel tie-break.
        pixels = set(zip(rr.tolist(), cc.tolist()))
        parents = {p: p for p in pixels}
        def root(p):
            while parents[p] != p:
                parents[p] = parents[parents[p]]
                p = parents[p]
            return p
        for p in pixels:
            target, _ = self.downstream(p)
            if target in pixels:
                parents[root(p)] = root(target)
        best = {}
        for r, c, distance in zip(rr, cc, distances):
            pixel = int(r), int(c)
            group = root(pixel)
            candidate = (float(distance), pixel)
            if group not in best or candidate < best[group]:
                best[group] = candidate
        candidates = []
        for distance, pixel in sorted(best.values()):
            x, y = self.coordinates(pixel)
            candidates.append(dict(pixel=list(pixel), longitude=x, latitude=y,
                distance_m=distance, upstream_area_km2=float(self.area[pixel]),
                area_relative_error=abs(float(self.area[pixel])/reported_area-1)))
        result = dict(status='snapped', selected=candidates[0], candidate_groups=len(candidates),
                      candidates=candidates[:5], selection='nearest_area_compatible_D8_chain')
        if len(candidates) > 1 and candidates[1]['distance_m']-candidates[0]['distance_m'] <= policy.ambiguity_distance_m:
            result.update(status='needs_review', reason='ambiguous_nearby_channels')
        return result

    def relationship(self, station, outlet, policy):
        lon, lat = self.coordinates(station)
        ox, oy = self.coordinates(outlet)
        distance = float(GEOD.inv(lon, lat, ox, oy)[2])
        report = dict(distance_m=distance, distance_method='WGS84_geodesic_straight_line',
                      spatial_status='unsupported', calibration_ready=False,
                      temporal_suitability='not_evaluated')
        if distance > policy.upstream_distance_m:
            return dict(report, reason='beyond_upstream_distance_limit', relation='not_traced')
        path, state = self.trace(station, outlet, policy.maximum_trace_steps)
        if state == 'reached':
            relation = 'same_pixel' if station == outlet else 'upstream'
        else:
            reverse, reverse_state = self.trace(outlet, station, policy.maximum_trace_steps)
            if reverse_state == 'reached':
                relation, path = 'downstream', reverse
            else:
                incomplete = any(x != 'sink' for x in (state, reverse_state))
                return dict(report, relation='unresolved' if incomplete else 'different_branches',
                            spatial_status='needs_review' if incomplete else 'unsupported',
                            reason='no_confirmed_upstream_downstream_path',
                            trace_states=[state, reverse_state])
        model_area = float(self.area[outlet])
        station_area = float(self.area[station])
        if model_area <= 0 or station_area <= 0:
            raise BuildError('Station/outlet has nonpositive native upstream area')
        mainstem, ambiguous, max_side = True, False, 0.
        for previous, current in zip(path, path[1:]):
            a, b = float(self.area[previous]), float(self.area[current])
            if b < a*(1-1e-6):
                return dict(report, relation=relation, spatial_status='needs_review',
                            reason='upstream_area_decreases_downstream')
            incoming = self.incoming(current)
            sides = [float(self.area[p]) for p in incoming if p != previous]
            if sides:
                largest = max(sides)
                max_side = max(max_side, largest)
                if largest > a*(1+1e-6):
                    mainstem = False
                if abs(largest-a) <= max(1e-9, a*1e-6):
                    ambiguous = True
        fraction = abs(station_area-model_area)/model_area
        transfer = max(0., (model_area-station_area)/model_area)
        report.update(relation=relation, mainstem=mainstem and not ambiguous,
            mainstem_ambiguous=ambiguous, mainstem_definition='largest_upstream_area_at_each_confluence',
            model_upstream_area_km2=model_area, station_upstream_area_km2=station_area,
            incremental_area_fraction=fraction, transfer_area_fraction=transfer,
            largest_side_tributary_km2=max_side, largest_side_tributary_fraction=max_side/model_area,
            path_pixels=len(path), path_start=list(path[0]), path_end=list(path[-1]))
        if (relation in ('same_pixel', 'upstream') and mainstem and not ambiguous
                and transfer <= policy.maximum_transfer_area_fraction):
            report.update(spatial_status='upstream_routing_candidate',
                          reason=('station_at_parent_native_pixel' if relation == 'same_pixel'
                                  else 'upstream_mainstem_with_small_transfer_region'),
                          comparison_target='snapped_station')
        else:
            reasons = []
            if relation == 'downstream':
                reasons.append('station_downstream_of_parent_domain')
            if not mainstem or ambiguous:
                reasons.append('not_unambiguous_mainstem')
            if transfer > policy.maximum_transfer_area_fraction:
                reasons.append('transfer_area_exceeds_limit')
            report['reason'] = ';'.join(reasons) or 'not_station_routing_candidate'
        return report
