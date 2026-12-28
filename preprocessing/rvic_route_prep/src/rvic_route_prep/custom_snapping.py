"""Bounded station snapping on paired native MERIT Hydro pixels."""
from __future__ import annotations

from collections import deque
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from pyproj import Geod
from rasterio import Affine

from .grdc_spatial import OFFSETS
from .utils import BuildError


GEOD = Geod(ellps='WGS84')


def _geodesic_distance_grid(transform, shape, station):
    """Keep coordinate and geodesic work arrays within one native row block."""
    nrow, ncol = shape
    distance = np.empty(shape, dtype=np.float64)
    block_rows = max(1, 65536 // max(1, ncol))
    for start in range(0, nrow, block_rows):
        stop = min(start + block_rows, nrow)
        rr, cc = np.indices((stop - start, ncol))
        rr += start
        # Retain the original array coordinate expression and evaluation order.
        lon, lat = transform * (cc + .5, rr + .5)
        _, _, values = GEOD.inv(np.full(lon.size, station['longitude']),
            np.full(lat.size, station['latitude']), lon.ravel(), lat.ravel())
        distance[start:stop] = np.asarray(values).reshape((stop - start, ncol))
    return distance


def _source_pixels(window, longitude, latitude):
    result = {}
    for layer in ('direction', 'upstream_area'):
        matches = []
        for tile in window['metadata']['layers'][layer]:
            col, row = ~Affine(*tile['transform']) * (longitude, latitude)
            row, col = math.floor(row), math.floor(col)
            if 0 <= row < tile['height'] and 0 <= col < tile['width']:
                matches.append(dict(path=tile['path'], row=row, col=col))
        if len(matches) != 1:
            raise BuildError(f'Snapped pixel must identify exactly one {layer} source tile')
        result[layer] = matches[0]
    return result


def _selected_reach_pixels(request, snap_window):
    """Map a verified MERIT reach chain onto the local snapping lattice."""
    from shapely.geometry import shape
    from .custom_merit import _native_index, chain_between_endpoints
    from .custom_snap_raster import load_study_window

    reference = request['delineation']['selected_reach']
    data = Path(reference['path']).read_bytes()
    if hashlib.sha256(data).hexdigest() != reference['sha256']:
        raise BuildError('Selected MERIT reach changed during station snapping')
    features = json.loads(data).get('features', [])
    if len(features) != 1 or type(features[0].get('properties', {}).get('COMID')) is not int:
        raise BuildError('Selected MERIT reach must contain a single feature with its COMID')
    line = shape(features[0]['geometry'])
    if line.geom_type != 'LineString' or line.is_empty or not line.is_valid or line.length <= 0:
        raise BuildError('Selected MERIT reach must be a valid LineString')
    review = dict(comid=features[0]['properties']['COMID'], reach_sha256=reference['sha256'],
                  chain_pixels=0)
    try:
        study = load_study_window(request, direction_only=True)
        anchors = [_native_index(study, xy) for xy in (line.coords[0], line.coords[-1])]
    except BuildError as error:
        review.update(reason='reach_window_or_endpoints_unverified', detail=str(error))
        return set(), None, review
    chain = chain_between_endpoints(study, anchors)
    if not chain:
        review['reason'] = 'reach_chain_unverified'
        return set(), None, review
    review['chain_pixels'] = len(chain)
    # Both windows read the same source D8 lattice; map pixel centers so
    # their different row/column origins cannot affect chain membership.
    to_local = ~snap_window['transform'] * study['transform']
    def local_pixel(index):
        row, col = divmod(index, study['direction'].shape[1])
        col, row = to_local * (col + .5, row + .5)
        return math.floor(row), math.floor(col)

    review['upstream_pixel'] = list(local_pixel(chain[0]))
    review['downstream_pixel'] = list(local_pixel(chain[-1]))
    return {local_pixel(index) for index in chain}, local_pixel(chain[-1]), review


def reach_endpoint_rejection(window, endpoint, chain, minimum):
    """The common downstream cell cannot identify a single selected branch."""
    row, col = endpoint
    height, width = window['direction'].shape
    for dr, dc in OFFSETS.values():
        nr, nc = row + dr, col + dc
        if not (0 <= nr < height and 0 <= nc < width
                and window['valid'][nr, nc] and window['area_valid'][nr, nc]):
            return 'reach_endpoint_neighbourhood_incomplete'
        direction = OFFSETS.get(int(window['direction'][nr, nc]))
        if ((nr, nc) not in chain and window['area'][nr, nc] >= minimum and direction is not None
                and (nr + direction[0], nc + direction[1]) == endpoint):
            return 'reach_endpoint_has_other_channel_inflow'
    return None


def select_snap_candidate(window, station, policy, *, reach_request=None):
    """Choose the nearest area-compatible channel chain, preserving ambiguity."""
    area = window['area']
    direction = window['direction']
    valid = window['valid'] & window['area_valid'] & np.isfinite(area) & (area > 0)
    nrow, ncol = direction.shape
    distance = _geodesic_distance_grid(window['transform'], direction.shape, station)
    in_radius = distance <= policy['snap_radius_m'] + 1e-8
    origin = policy.get('selected_reach_origin')
    if origin is not None:
        original_station = dict(station, longitude=origin[0], latitude=origin[1])
        original_distance = _geodesic_distance_grid(window['transform'], direction.shape, original_station)
        in_radius &= original_distance <= policy['snap_radius_m'] + .01
    reported = station.get('drainage_area_km2')
    minimum = policy.get('minimum_channel_area_km2')
    if reported is None and minimum is None:
        raise BuildError('Without drainage_area_km2, set delineation.minimum_channel_area_km2 before snapping')
    threshold = minimum if minimum is not None else 0.
    tolerance = policy['maximum_snap_area_relative_error']
    channel = valid & in_radius & (area >= threshold)
    error = np.abs(area - reported) / reported if reported is not None else None
    eligible = channel.copy()
    if error is not None:
        eligible &= error <= tolerance + 1e-12

    def candidate(pixel):
        row, col = pixel
        # Only reported representatives need coordinates. Use the same array
        # expression as the full distance grid, including the operation order.
        lon, lat = window['transform'] * (np.asarray([col]) + .5, np.asarray([row]) + .5)
        item = dict(window_pixel=[int(row), int(col)], longitude=float(lon[0]),
            latitude=float(lat[0]), distance_m=float(distance[pixel]),
            upstream_area_km2=float(area[pixel]), original_d8_code=int(direction[pixel]),
            area_relative_error=float(error[pixel]) if error is not None else None,
            area_signed_relative_error=float((area[pixel] - reported) / reported) if reported is not None else None)
        if origin is not None:
            item['original_distance_m'] = float(original_distance[pixel])
        item['source_pixels'] = _source_pixels(window, item['longitude'], item['latitude'])
        return item

    def ordering_key(pixel):
        return float(distance[pixel]), float(error[pixel]) if error is not None else 0., pixel

    def ordered(pixels):
        return sorted(pixels, key=ordering_key)

    area_check = dict(status='not_evaluated' if reported is None else 'failed',
        reported_area_km2=reported, maximum_relative_error=tolerance,
        formula='abs(upstream_area_km2 - reported_area_km2) / reported_area_km2')
    missing_count = int(np.count_nonzero(in_radius & ~valid))
    report = dict(status='unmatched', selected=None, proposed_candidate=None, candidates=[],
        candidate_groups=0, eligible_pixels=int(np.count_nonzero(eligible)),
        channel_pixels=int(np.count_nonzero(channel)), snap_radius_m=policy['snap_radius_m'],
        minimum_channel_area_km2=minimum, ambiguity_distance_m=policy['ambiguity_distance_m'],
        distance_method='WGS84_geodesic_straight_line', area_comparison=area_check,
        search_nodata_pixels=missing_count, local_topology='not_evaluated',
        selection='nearest_area_compatible_channel_chain' if reported is not None else 'nearest_threshold_channel_chain',
        channel_definition='positive upstream area meeting configured threshold and optional reported-area tolerance',
        chain_definition='D8 continuation through the unique largest-area incoming branch',
        original_station=dict(station), snapping_ready=False)
    pixels = {tuple(map(int, p)) for p in np.argwhere(eligible)}
    if origin is not None:
        # Verify reach identity before ranking new MERIT station candidates; exclude parallel channels regardless of proximity.
        reach_pixels, endpoint, reach_review = _selected_reach_pixels(reach_request, window)
        report.update(selected_reach_review=reach_review, original_station=original_station,
                      snap_reference=[station['longitude'], station['latitude']])
        if not reach_pixels:
            report.update(status='needs_review', reason=reach_review['reason'])
            return report
        if endpoint in pixels:
            reason = reach_endpoint_rejection(window, endpoint, reach_pixels, threshold)
            if reason:
                reach_pixels.remove(endpoint)
                reach_review['downstream_endpoint_rejection'] = reason
        pixels &= reach_pixels
        report['eligible_pixels'] = len(pixels)
    if not pixels:
        available = {tuple(map(int, p)) for p in np.argwhere(channel)}
        if origin is not None:
            available &= reach_pixels
        report['reason'] = ('no_area_compatible_channel_pixel' if available and reported is not None
                            else 'no_channel_pixel_on_selected_reach' if origin is not None
                            else 'no_channel_pixel_within_radius')
        if available:
            report['nearest_channel'] = candidate(min(available, key=ordering_key))
            if error is not None:
                closest = min(available, key=lambda p: (float(error[p]), float(distance[p]), p))
                report['closest_area_candidate'] = candidate(closest)
        if missing_count:
            report.update(status='needs_review', reason='incomplete_snap_search_data')
        return report

    def downstream(pixel):
        delta = OFFSETS.get(int(direction[pixel]))
        if delta is None:
            return None
        target = pixel[0] + delta[0], pixel[1] + delta[1]
        if 0 <= target[0] < nrow and 0 <= target[1] < ncol and valid[target]:
            return target
        return None

    edges = {p: downstream(p) for p in pixels}
    def complete_neighbourhood(pixel):
        for dr, dc in OFFSETS.values():
            neighbour = pixel[0] + dr, pixel[1] + dc
            if not (0 <= neighbour[0] < nrow and 0 <= neighbour[1] < ncol
                    and window['valid'][neighbour]):
                return False
            delta = OFFSETS.get(int(direction[neighbour]))
            inflows = delta is not None and (neighbour[0]+delta[0], neighbour[1]+delta[1]) == pixel
            # D8 must identify every neighbour, but only actual incoming
            # branches need area for the chain comparison. Missing area after
            # the accepted outlet does not make its upstream basin incomplete.
            # Missing area anywhere inside the search circle still fails above.
            if inflows and not valid[neighbour]:
                return False
        return True

    incomplete_neighbourhood = any(not complete_neighbourhood(pixel) for pixel in pixels)
    indegree = {p: 0 for p in pixels}
    decreasing = []
    for pixel, target in edges.items():
        if target in pixels:
            indegree[target] += 1
        if target is not None and area[target] < area[pixel] * (1 - 1e-6):
            decreasing.append(pixel)
    queue = deque(p for p in pixels if indegree[p] == 0)
    consumed = 0
    while queue:
        pixel = queue.popleft()
        consumed += 1
        target = edges[pixel]
        if target in pixels:
            indegree[target] -= 1
            if indegree[target] == 0:
                queue.append(target)
    cycle = consumed != len(pixels)

    parents = {p: p for p in pixels}
    def root(pixel):
        while parents[pixel] != pixel:
            parents[pixel] = parents[parents[pixel]]
            pixel = parents[pixel]
        return pixel

    for pixel, target in edges.items():
        if target not in pixels:
            continue
        other_areas = []
        for dr, dc in OFFSETS.values():
            neighbour = target[0] + dr, target[1] + dc
            if (neighbour != pixel and 0 <= neighbour[0] < nrow and 0 <= neighbour[1] < ncol
                    and valid[neighbour] and downstream(neighbour) == target):
                other_areas.append(float(area[neighbour]))
        if not other_areas or area[pixel] > max(other_areas) * (1 + 1e-6):
            parents[root(pixel)] = root(target)
    best = {}
    # The first globally sorted member of each group is its minimum under the
    # same complete key. Select those minima without sorting all eligible pixels.
    for pixel in pixels:
        component = root(pixel)
        previous = best.get(component)
        if previous is None or ordering_key(pixel) < ordering_key(previous):
            best[component] = pixel
    chosen = ordered(best.values())
    candidates = [candidate(p) for p in chosen[:50]]
    report.update(candidate_groups=len(chosen), candidates=candidates,
        candidates_truncated=len(chosen) > 50, proposed_candidate=candidates[0],
        local_topology='checked_candidate_edges_only')
    if reported is not None:
        area_check.update(status='passed', candidate_relative_error=candidates[0]['area_relative_error'])
    reasons = []
    if missing_count:
        reasons.append('incomplete_snap_search_data')
    if incomplete_neighbourhood:
        reasons.append('incomplete_candidate_neighbourhood')
    if cycle:
        reasons.append('candidate_d8_cycle')
    if decreasing:
        reasons.append('upstream_area_decreases_downstream')
    if len(candidates) > 1 and candidates[1]['distance_m'] - candidates[0]['distance_m'] <= policy['ambiguity_distance_m'] + 1e-8:
        reasons.append('ambiguous_nearby_channels')
    selected = candidates[0]
    reason = 'unique_nearest_compatible_channel'
    if origin is not None:
        reason = 'unique_candidate_on_selected_reach'
        limit = candidates[0]['distance_m'] + policy['ambiguity_distance_m'] + 1e-8
        reach_review['competing_groups_on_reach'] = sum(bool(distance[p] <= limit) for p in chosen)
    elif reasons == ['ambiguous_nearby_channels'] and reach_request is not None:
        reach_pixels, endpoint, review = _selected_reach_pixels(reach_request, window)
        limit = selected['distance_m'] + policy['ambiguity_distance_m'] + 1e-8
        matches = [p for p in reach_pixels & pixels if distance[p] <= limit]
        groups = {root(p) for p in matches}
        review['competing_groups_on_reach'] = len(groups)
        report['selected_reach_review'] = review
        if len(groups) == 1:
            best_match = min(matches, key=ordering_key)
            # An ambiguous shared downstream endpoint cannot identify this
            # reach's independent outlet. Keep it for review.
            if best_match != endpoint:
                selected = candidate(best_match)
                reason = 'unique_candidate_on_selected_reach'
                report['selection'] = 'nearest_compatible_pixel_of_unique_group_on_selected_reach'
                reasons.clear()
                if reported is not None:
                    area_check['candidate_relative_error'] = selected['area_relative_error']
    reviewed = policy.get('reviewed_candidate')
    if reviewed is not None:
        if reasons != ['ambiguous_nearby_channels']:
            raise BuildError('A reviewed outlet requires current, ambiguity-only snap candidates')
        limit = candidates[0]['distance_m'] + policy['ambiguity_distance_m'] + 1e-8
        matches = [item for item in candidates if item['distance_m'] <= limit
                   and [item['longitude'], item['latitude']] == reviewed]
        if len(matches) != 1:
            raise BuildError('The reviewed native outlet is outside the current competing snap candidate set')
        selected = matches[0]
        if reported is not None:
            area_check['candidate_relative_error'] = selected['area_relative_error']
        reason = 'user_reviewed_native_channel'
        report['selection'] = reason
        reasons.clear()
    if reasons:
        report.update(status='needs_review', reason=reasons[0], review_reasons=reasons)
    else:
        report.update(status='snapped', reason=reason, selected=selected, snapping_ready=True)
        if origin is not None:
            report['selected_reach_check'] = dict(
                reach_review, status='passed', method='native_d8_chain_between_reach_endpoints',
                snap_reference=report['snap_reference'], outlet_pixel=selected['window_pixel'],
                downstream_endpoint_check=('no_other_channel_inflow' if selected['window_pixel'] == list(endpoint)
                                           else 'outlet_before_endpoint'))
    return report


def reach_line(reach, comid):
    """Require the source feature for this exact COMID."""
    from shapely.geometry import shape

    if reach.get('properties', {}).get('COMID') != comid or not reach.get('geometry'):
        raise BuildError('Delineation stopped because the selected reach lacks its full source geometry or COMID.')
    line = shape(reach['geometry'])
    if line.geom_type != 'LineString' or line.is_empty or not line.is_valid or line.length <= 0:
        raise BuildError('The selected reach must be a single valid line to verify its native channel.')
    return line


def confluence_inflows(window, chain):
    """Check a terminal cell's actual incoming D8 edges from outside this reach."""
    row, col = divmod(chain[-1], window['direction'].shape[1])
    height, width = window['direction'].shape
    reach_pixels = set(chain)
    others = []
    for dr, dc in OFFSETS.values():
        nr, nc = row+dr, col+dc
        if not (0 <= nr < height and 0 <= nc < width and window['valid'][nr, nc]):
            raise BuildError('The native cells around the downstream endpoint are incomplete. Another channel may join the reach there.')
        step = OFFSETS.get(int(window['direction'][nr, nc]))
        if step is None or (nr+step[0], nc+step[1]) != (row, col):
            continue
        if nr*width+nc not in reach_pixels:
            others.append((nr, nc))
    return others


def verified_confluence(window, chain, topology, minimum):
    """Bind independent MERIT branches to their separate original D8 inflow edges."""
    from shapely.geometry import Point
    from .custom_merit import _native_index

    if topology and 'error' in topology:
        raise BuildError(topology['error'])
    if topology and topology['next_comid'] == 0:
        # Do not retreat from a registered natural outlet because of local hillslope inflow.
        return []
    actual = confluence_inflows(window, chain)
    tributaries = topology.get('tributaries', []) if topology else []
    if not tributaries:
        if topology is None and any(not window['area_valid'][pixel] or window['area'][pixel] >= minimum
                                    for pixel in actual):
            raise BuildError('Native D8 inflow reaches the selected endpoint, but MERIT tributary attribution evidence is missing.')
        return []

    junction = chain[-1]

    def touches_junction(line):
        for coordinate in (line.coords[0], line.coords[-1]):
            try:
                if _native_index(window, coordinate) == junction:
                    return True
            except BuildError:
                continue
        return False

    downstream = reach_line(topology['downstream'], topology['next_comid'])
    if not touches_junction(downstream):
        raise BuildError('The selected reach and downstream MERIT reach do not meet in the same native cell.')

    transform = window['transform']
    max_offset = math.hypot(transform.a, transform.e) / 2
    hits = []
    for reach in tributaries:
        comid = reach['properties']['COMID']
        line = reach_line(reach, comid)
        if not touches_junction(line):
            raise BuildError(f'MERIT tributary COMID {comid} does not share the native confluence cell of the selected reach.')
        distances = sorted((line.distance(Point(transform * (col+.5, row+.5))), (row,col))
                           for row, col in actual)
        # A diagonal inflow edge may only touch an adjacent hillslope corner; use cell-center distance to verify the unique true inflow edge, not drainage-area increments.
        if (not distances or distances[0][0] > max_offset * (1+1e-8)
                or (len(distances)>1 and abs(distances[1][0]-distances[0][0]) <= max_offset*1e-6)
                or distances[0][1] in hits):
            raise BuildError(f'MERIT tributary COMID {comid} does not have a unique, independent native D8 inflow edge.')
        hits.append(distances[0][1])
    return [list(pixel) for pixel in hits]


def snap_selected_reach(window, station, policy, reach, comid, original, *, confluence=None):
    """Select a native pixel on the chosen vector reach and retain separate area evidence."""
    from .custom_merit import _native_index, _pixel_record, chain_between_endpoints

    line = reach_line(reach, comid)
    anchors = [_native_index(window, xy) for xy in (line.coords[0], line.coords[-1])]
    if anchors[0] == anchors[1]:
        raise BuildError('Both ends of the selected reach lie in the same native cell. A unique D8 channel cannot be verified.')
    chain = chain_between_endpoints(window, anchors)
    if chain is None:
        raise BuildError('Delineation stopped because the reach endpoints do not identify a single continuous native D8 channel.')
    end = chain[-1]
    width = window['direction'].shape[1]
    row, col = np.divmod(chain, width)
    lon, lat = window['transform'] * (col+.5, row+.5)
    radius = policy['snap_radius_m']
    def geodesic_offsets(x, y):
        return np.asarray(GEOD.inv(np.full(len(chain), x), np.full(len(chain), y), lon, lat)[2])

    original_distance = geodesic_offsets(*original)
    vector_distance = geodesic_offsets(station['longitude'], station['latitude'])
    in_radius = (original_distance <= radius+.01) & (vector_distance <= radius+.01)
    minimum = policy['minimum_channel_area_km2'] or 0.
    evidence = dict(comid=comid, method='native_d8_chain_between_reach_endpoints',
                    snap_reference=[station['longitude'], station['latitude']], chain_pixels=len(chain),
                    upstream_pixel=list(divmod(chain[0], width)), downstream_pixel=list(divmod(end, width)),
                    reach_geometry_sha256=hashlib.sha256(json.dumps(reach['geometry'], sort_keys=True).encode()).hexdigest())
    # Exclude shared confluences using MERIT adjacency and actual D8 inflow edges before checking area on usable cells of this reach.
    use_predecessor = False
    if in_radius[-1]:
        inflows = verified_confluence(window, chain, confluence, minimum)
        if inflows:
            closest = min(np.flatnonzero(in_radius), key=lambda index: (vector_distance[index], chain[index]))
            use_predecessor = closest == len(chain)-1
            in_radius[-1] = False
            evidence.update(independent_incoming_pixels=inflows, next_comid=confluence['next_comid'],
                            tributary_comids=[row['properties']['COMID'] for row in confluence['tributaries']],
                            downstream_endpoint_rejection='reach_endpoint_has_other_channel_inflow')
    area = window['area'][row, col]
    valid_area = window['area_valid'][row, col] & np.isfinite(area) & (area > 0)
    if np.any(in_radius & ~valid_area):
        raise BuildError('The selected reach lacks native upstream area data within the valid snap range and cannot be verified.')
    neighbour_pairs = in_radius[:-1] & in_radius[1:]
    if np.any(neighbour_pairs & (area[1:] < area[:-1] * (1 - 1e-6))):
        raise BuildError('The native upstream area of the selected reach decreases abnormally along the D8 flow direction and cannot be verified.')
    channel = in_radius & (area >= minimum)
    if use_predecessor:
        # When vector snapping hits a shared confluence, check only this reach's immediately upstream native cell flowing directly into it.
        channel[:-2] = False
    tolerance = policy['maximum_snap_area_relative_error']
    reference = station.get('drainage_area_km2')
    with np.errstate(over='ignore'):
        error = (area-reference)/reference if reference is not None else None
    gate = dict(status='not_evaluated' if reference is None else 'failed', reported_area_km2=reference,
                maximum_relative_error=tolerance)
    report = dict(status='unmatched', selected=None, snapping_ready=False, candidates=[],
                  minimum_channel_area_km2=minimum, snap_radius_m=radius, area_comparison=gate,
                  selection='nearest_compatible_pixel_on_selected_reach', raster_window=window['metadata'],
                  snap_reference=evidence['snap_reference'],
                  selected_reach_check=evidence)
    possible = list(np.flatnonzero(channel))

    def pixel(index):
        result = _pixel_record(window, chain[index])
        signed = float(error[index]) if error is not None and np.isfinite(error[index]) else None
        result.update(distance_m=float(vector_distance[index]),
                      original_distance_m=float(original_distance[index]),
                      area_relative_error=abs(signed) if signed is not None else None,
                      area_signed_relative_error=signed)
        return result

    def order(index):
        return float(vector_distance[index]), float(abs(error[index])) if error is not None else 0., chain[index]

    if not possible:
        report['reason'] = 'no_channel_pixel_on_selected_reach'
        return report
    compatible = [index for index in possible if error is None or abs(error[index]) <= tolerance+1e-12]
    if not compatible:
        report['reason'] = 'no_area_compatible_channel_pixel'
        report['closest_area_candidate'] = pixel(min(possible, key=lambda index: (abs(error[index]), order(index))))
        return report
    chosen = min(compatible, key=order)
    selected = pixel(chosen)
    if error is not None:
        gate.update(status='passed', candidate_relative_error=selected['area_relative_error'])
    rule = 'outlet_before_endpoint'
    if use_predecessor:
        rule = 'upstream_predecessor_of_shared_confluence'
    elif chain[chosen] == end:
        rule = 'no_other_channel_inflow'
    evidence.update(status='passed', outlet_pixel=selected['window_pixel'], downstream_endpoint_check=rule)
    report.update(status='snapped', reason='unique_candidate_on_selected_reach', selected=selected, snapping_ready=True,
                  candidates=[selected], candidate_groups=1)
    return report


def snap_custom_station(request):
    """Read a local raster window and retain its exact source/grid evidence."""
    from .custom_snap_raster import load_snap_window
    if (request['station'].get('drainage_area_km2') is None
            and request['delineation'].get('minimum_channel_area_km2') is None):
        raise BuildError('Without drainage_area_km2, set delineation.minimum_channel_area_km2 before snapping')
    if 'selected_reach_origin' in request['delineation']:
        from .custom_snap_raster import load_study_window

        policy = request['delineation']
        expected = policy['selected_reach']
        data = Path(expected['path']).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected['sha256']:
            raise BuildError('Selected MERIT reach changed during station snapping')
        collection = json.loads(data)
        features = collection.get('features', [])
        if len(features) != 1 or type(features[0].get('properties', {}).get('COMID')) is not int:
            raise BuildError('Selected MERIT reach must contain a single feature with its COMID')
        reach = features[0]
        comid = reach['properties']['COMID']
        window = None
        try:
            window = load_study_window(request, reach_bounds=reach_line(reach, comid).bounds)
            return snap_selected_reach(window, request['station'], policy, reach, comid,
                                       policy['selected_reach_origin'], confluence=collection.get('station_outlet_topology'))
        except BuildError as error:
            return dict(status='needs_review', selected=None, snapping_ready=False, candidates=[],
                        reason='selected_native_chain_unverified', detail=str(error),
                        selected_reach_check=dict(status='unverified', comid=comid),
                        raster_window=window['metadata'] if window is not None else None)
    window = load_snap_window(request)
    report = select_snap_candidate(window, request['station'], request['delineation'],
        reach_request=request if 'selected_reach' in request['delineation'] else None)
    report['raster_window'] = window['metadata']
    return report
