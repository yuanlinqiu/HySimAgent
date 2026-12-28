"""Delineate a custom station catchment on unchanged, paired native D8 data."""
from __future__ import annotations

from collections import deque
import math
from pathlib import Path

import numpy as np
from pyproj import Geod
from rasterio.features import shapes
from shapely.geometry import shape
from shapely.ops import unary_union

from .custom_snap_raster import load_study_window
from .custom_snapping import _source_pixels
from .grdc_spatial import OFFSETS
from .utils import BuildError


_GEOD = Geod(ellps='WGS84')


def _pixel_areas_km2(mask, transform):
    """Sum WGS84 geodesic quadrilateral areas, with one calculation per row."""
    counts = np.count_nonzero(mask, axis=1)
    areas = np.zeros(mask.shape[0], dtype=np.float64)
    west, east = transform.c, transform.c + transform.a
    for row in np.flatnonzero(counts):
        north = transform.f + int(row) * transform.e
        south = north + transform.e
        signed_area, _ = _GEOD.polygon_area_perimeter(
            [west, east, east, west], [north, north, south, south])
        areas[row] = abs(signed_area) / 1e6
    return float(np.dot(counts.astype(np.float64), areas))


def _adjacent_missing(mask, valid):
    """Find unknown D8 pixels bordering retained pixels, including diagonals."""
    adjacent = np.zeros(mask.shape, dtype=bool)
    height, width = mask.shape
    for dr, dc in OFFSETS.values():
        r0, r1 = max(0, -dr), min(height, height - dr)
        c0, c1 = max(0, -dc), min(width, width - dc)
        adjacent[r0 + dr:r1 + dr, c0 + dc:c1 + dc] |= mask[r0:r1, c0:c1]
    return adjacent & ~valid


def delineate_request(request: dict, selected: dict) -> dict:
    """Trace exact upstream pixels and check completeness within study_bounds.

    The accepted source pixel is verified before use. Original D8 data remain
    unchanged: only the outlet's outgoing edge is excluded from upstream
    traversal, and a return to that outlet is rejected as an original cycle.
    Companion upstream area is a same-source consistency check, not an
    independent observation or independent basin-boundary validation.
    """
    report = dict(schema_version=1, status='checking',
        method='reverse_original_native_D8_from_accepted_station_outlet',
        source_direction_unchanged=True, selected_outlet=selected,
        independent_boundary_validation='not_evaluated',
        hydrological_accuracy='not_evaluated')

    def reject(reason, message):
        report.update(status='failed', rejection_reason=reason, message=message)
        error = BuildError(message)
        error.delineation_report = report
        raise error

    try:
        tolerance = float(request['delineation'].get('maximum_delineation_area_relative_error', .05))
    except (TypeError, ValueError):
        reject('invalid_area_tolerance', 'Delineation area relative-error tolerance must be numeric')
    if not math.isfinite(tolerance) or not 0 <= tolerance < 1:
        reject('invalid_area_tolerance', 'Delineation area relative-error tolerance must be within [0,1)')
    if not isinstance(selected, dict):
        reject('missing_accepted_outlet', 'Delineation requires an accepted snapped outlet')
    try:
        window = load_study_window(request)
    except BuildError as exc:
        reject('source_window_invalid', str(exc))
    direction, area = window['direction'], window['area']
    valid, area_valid = window['valid'], window['area_valid']
    transform = window['transform']
    height, width = direction.shape
    report['raster_window'] = window['metadata']
    report['estimated_working_memory_gb'] = direction.size * 120 / 1e9

    try:
        longitude, latitude = float(selected['longitude']), float(selected['latitude'])
        if not math.isfinite(longitude) or not math.isfinite(latitude):
            raise ValueError('nonfinite coordinates')
        column_float, row_float = ~transform * (longitude, latitude)
        row, column = math.floor(row_float), math.floor(column_float)
        if not (0 <= row < height and 0 <= column < width):
            reject('outlet_outside_window', 'Accepted outlet is outside the aligned delineation window')
        if abs(row_float - row - .5) > 1e-6 or abs(column_float - column - .5) > 1e-6:
            reject('outlet_not_native_center', 'Accepted outlet must identify an exact native pixel centre')
        actual_sources = _source_pixels(window, longitude, latitude)
        expected_sources = selected['source_pixels']
        for layer, actual in actual_sources.items():
            expected = expected_sources[layer]
            if (str(Path(expected['path']).expanduser().resolve()) != actual['path']
                    or expected['row'] != actual['row'] or expected['col'] != actual['col']):
                reject('outlet_source_mismatch', f'Accepted outlet {layer} source pixel changed')
        if not valid[row, column] or not area_valid[row, column]:
            reject('outlet_missing_source', 'Accepted outlet lacks paired valid direction/upstream-area data')
        if selected['original_d8_code'] != int(direction[row, column]):
            reject('outlet_direction_changed', 'Accepted outlet original D8 code changed')
        if selected['upstream_area_km2'] != float(area[row, column]):
            reject('outlet_area_changed', 'Accepted outlet companion upstream area changed')
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        reject('invalid_accepted_outlet', f'Invalid accepted outlet source identity: {exc}')
    report['outlet_verification'] = dict(status='passed', window_pixel=[row, column],
        source_pixels=actual_sources, original_d8_code=int(direction[row, column]),
        upstream_area_km2=float(area[row, column]),
        scope='native_source_paths_indices_centres_and_current_pixel_values')

    mask = np.zeros(direction.shape, dtype=bool)
    mask[row, column] = True
    queue = deque([(row, column)])
    decreasing_count = 0
    decreasing_examples = []
    while queue:
        current_row, current_column = queue.popleft()
        for code, (dr, dc) in OFFSETS.items():
            upstream_row, upstream_column = current_row - dr, current_column - dc
            if not (0 <= upstream_row < height and 0 <= upstream_column < width):
                continue
            if (not valid[upstream_row, upstream_column]
                    or int(direction[upstream_row, upstream_column]) != code):
                continue
            if (area_valid[upstream_row, upstream_column] and area_valid[current_row, current_column]
                    and area[current_row, current_column] < area[upstream_row, upstream_column] * (1 - 1e-6)):
                decreasing_count += 1
                if len(decreasing_examples) < 20:
                    decreasing_examples.append(dict(upstream_pixel=[upstream_row, upstream_column],
                        downstream_pixel=[current_row, current_column],
                        upstream_area_km2=float(area[upstream_row, upstream_column]),
                        downstream_area_km2=float(area[current_row, current_column])))
            if not mask[upstream_row, upstream_column]:
                mask[upstream_row, upstream_column] = True
                queue.append((upstream_row, upstream_column))
    report['retained_pixels'] = int(np.count_nonzero(mask))
    report['topology'] = dict(original_outlet_cycle=False,
        all_retained_pixels_reach_outlet=True, original_internal_D8_edges_preserved=True,
        upstream_area_decreasing_edges=decreasing_count,
        upstream_area_decreasing_examples=decreasing_examples,
        upstream_area_decreasing_relative_tolerance=1e-6)

    # In a single-successor D8 graph, a cycle in the reverse ancestors must
    # include the chosen outlet. Cutting its outgoing edge first would hide it.
    outlet_delta = OFFSETS.get(int(direction[row, column]))
    if outlet_delta is not None:
        downstream_row, downstream_column = row + outlet_delta[0], column + outlet_delta[1]
        if (0 <= downstream_row < height and 0 <= downstream_column < width
                and mask[downstream_row, downstream_column]):
            report['topology']['original_outlet_cycle'] = True
            report['topology']['all_retained_pixels_reach_outlet'] = False
            reject('original_outlet_cycle', 'Original D8 contains a cycle through the accepted outlet')
    edge_pixels = int(np.count_nonzero(mask[0]) + np.count_nonzero(mask[-1])
                      + np.count_nonzero(mask[1:-1, 0]) + np.count_nonzero(mask[1:-1, -1]))
    report['completeness'] = dict(window_edge_pixels=edge_pixels,
        criterion='no_retained_edge_pixel_and_no_adjacent_unknown_D8',
        unknown_direction_neighbour_policy='reject_including_diagonals')
    if edge_pixels:
        reject('window_edge_truncation', 'Upstream catchment touches the native study window edge; expand explicit study_bounds and source coverage')
    unknown_neighbours = _adjacent_missing(mask, valid)
    unknown_count = int(np.count_nonzero(unknown_neighbours))
    report['completeness']['adjacent_unknown_direction_pixels'] = unknown_count
    if unknown_count:
        reject('adjacent_direction_nodata', 'Upstream catchment borders missing D8 pixels; complete upstream coverage cannot be established')
    missing_area = int(np.count_nonzero(mask & ~area_valid))
    report['completeness']['retained_missing_upstream_area_pixels'] = missing_area
    if missing_area:
        reject('retained_upstream_area_missing', 'Upstream catchment contains missing or invalid companion upstream-area values')
    if decreasing_count:
        reject('upstream_area_decreases_downstream', 'Companion upstream area decreases along retained original D8 edges')

    native_area = _pixel_areas_km2(mask, transform)
    supplied_area = float(area[row, column])
    if not math.isfinite(native_area) or native_area <= 0:
        reject('invalid_computed_area', 'Cannot compute a positive WGS84 native catchment area')
    relative_error = abs(native_area - supplied_area) / supplied_area
    report['area_comparison'] = dict(status='passed' if relative_error <= tolerance + 1e-12 else 'failed',
        native_basin_area_km2=native_area, supplied_upstream_area_km2=supplied_area,
        relative_error=relative_error, maximum_relative_error=tolerance,
        formula='abs(native_basin_area_km2 - supplied_upstream_area_km2) / supplied_upstream_area_km2',
        native_area_method='sum_WGS84_geodesic_native_pixel_quadrilaterals',
        interpretation='same_source_D8_and_companion_area_consistency_not_independent_boundary_validation')
    if relative_error > tolerance + 1e-12:
        reject('delineated_area_mismatch', 'Delineated native catchment area differs from companion upstream area beyond the configured tolerance')

    polygons = [shape(geometry) for geometry, value in
                shapes(mask.astype(np.uint8), mask=mask, transform=transform, connectivity=4) if value == 1]
    # Polygonization collapses collinear pixel edges. Restore native-step
    # vertices before any downstream projection so a long geographic edge is
    # represented by the same small segments used by upstream_domain().
    edge_step = min(abs(transform.a), abs(transform.e))
    footprint = unary_union(polygons).segmentize(edge_step)
    if (footprint.is_empty or not footprint.is_valid
            or footprint.geom_type not in {'Polygon', 'MultiPolygon'}):
        reject('invalid_pixel_footprint', 'Cannot represent retained full native pixel footprints as a valid basin geometry')
    report.update(status='delineated', basin_bounds=list(footprint.bounds),
        geometry=dict(crs='EPSG:4326', type=footprint.geom_type,
            basis='union_of_complete_retained_native_pixel_footprints', connectivity=4,
            maximum_edge_segment_degrees=edge_step,
            geometry_area_degrees_squared=float(footprint.area)),
        routing='not_executed', simulation='not_executed')
    return dict(mask=mask, direction=direction, area=area, valid=valid, area_valid=area_valid, transform=transform,
        crs=window['crs'], footprint=footprint, report=report, metadata=window['metadata'])
