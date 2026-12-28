"""Native D8 boundary graph on a geographic lattice, without D8 resampling.

This is the basin-constrained crossing algorithm, not PyFlwDir IHU.
"""
from __future__ import annotations

from dataclasses import dataclass
import logging

import networkx as nx
from numba import njit
import numpy as np
import pyflwdir
from pyproj import Geod, Transformer
from rasterio.features import geometry_mask
from shapely import distance as geometry_distance, points
from shapely.geometry import mapping
from shapely.ops import unary_union

from .basin_inputs import BasinInputs, project, read_native
from .fixed_config import FixedBasinConfig
from .utils import BuildError

LOG = logging.getLogger(__name__)
ARCGIS_SOUTH_UP = {(0, 1): 1, (-1, 1): 2, (-1, 0): 4, (-1, -1): 8,
                  (0, -1): 16, (1, -1): 32, (1, 0): 64, (1, 1): 128}


@njit(cache=True)
def boundary_candidates(downstream, cells, basin, area, cell_count):
    # Sparse observed links: at most 8 neighbours per coarse cell, rather than
    # allocating an O(number_of_cells**2) matrix for large basins.
    best = {}
    counts = np.zeros(cell_count, np.int64)
    for i in range(downstream.size):
        if not basin[i]:
            continue
        a = cells[i]
        if a < 0:
            continue
        counts[a] += 1
        j = downstream[i]
        if j < 0 or j >= downstream.size or not basin[j]:
            continue
        b = cells[j]
        if b < 0 or a == b:
            continue
        key = (np.int64(a), np.int64(b))
        if key not in best:
            best[key] = int(i)
        elif area[i] > area[best[key]]:
            best[key] = int(i)
    return best, counts


@njit(cache=True)
def mainstem_parent(current, downstream, basin, area, ncol):
    row, col = current//ncol, current % ncol
    best, weight = -1, -1.
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == dc == 0:
                continue
            r, c = row+dr, col+dc
            if r < 0 or c < 0 or c >= ncol:
                continue
            j = r*ncol+c
            if j >= downstream.size:
                continue
            if basin[j] and downstream[j] == current and area[j] > weight:
                best, weight = j, area[j]
    return best


def terminal_length_direction(terminal, downstream, basin, area, direction, transform, to_geo):
    """Infer a length orientation, without adding a downstream edge to the sink."""
    ncol = direction.shape[1]
    row, col = divmod(terminal, ncol)
    offsets = {code: delta for delta, code in ARCGIS_SOUTH_UP.items()}
    code = int(direction.ravel()[terminal])
    if code in offsets:
        dr, dc = offsets[code]
        start_row, start_col = row, col
        end_row, end_col = row-dr, col+dc  # Native raster rows increase southward.
        reference = terminal
        method = 'terminal_native_d8'
    else:
        reference = int(mainstem_parent(terminal, downstream, basin, area, ncol))
        if reference < 0:
            raise BuildError('Cannot infer outlet length direction: no native D8 step enters the terminal')
        start_row, start_col = divmod(reference, ncol)
        end_row, end_col = row, col
        method = 'largest_upstream_native_d8_step'
    xx = transform.c+(np.array([start_col, end_col])+.5)*transform.a
    yy = transform.f+(np.array([start_row, end_row])+.5)*transform.e
    ll, pp = to_geo.transform(xx, yy)
    azimuth, _, length = Geod(ellps='WGS84').inv(float(ll[0]), float(pp[0]), float(ll[1]), float(pp[1]))
    if not np.isfinite(azimuth) or not np.isfinite(length) or length <= 0:
        raise BuildError('Invalid native outlet step for length orientation')
    # Convert projected/native directions to geographic D8 using their bearing.
    sectors = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
    dr, dc = sectors[int(np.floor((azimuth % 360+22.5)/45)) % 8]
    return dict(method=method, reference_native_index=reference,
                terminal_native_direction_code=code,
                reference_native_direction_code=int(direction.ravel()[reference]),
                geographic_azimuth_deg=float(azimuth % 360), direction_code=ARCGIS_SOUTH_UP[(dr, dc)],
                coarse_offset=[dr, dc], native_step_length_m=float(length),
                inferred_continuation=method == 'largest_upstream_native_d8_step')


def choose_tree(active, root, edges):
    """Use only observed native crossings; deterministic maximum-area selection."""
    graph = nx.DiGraph()
    graph.add_nodes_from(sorted(int(i) for i in active))
    greedy = {}
    for (a, b), edge in sorted(edges.items()):
        if a == root:
            continue
        weight = edge['original_upstream_area_km2']
        if a not in greedy or weight > edges[(a, greedy[a])]['original_upstream_area_km2']:
            greedy[a] = b
        graph.add_edge(b, a, weight=float(np.log1p(weight)))
    reachable = nx.descendants(graph, root) | {root}
    if reachable != set(active):
        raise BuildError(f'{len(set(active)-reachable)} coarse cells have no native crossing path to the outlet')
    tree = nx.maximum_spanning_arborescence(graph, attr='weight', preserve_attrs=True)
    if not nx.is_arborescence(tree) or tree.in_degree(root) != 0:
        raise BuildError('Cannot construct a single-outlet coarse tree')
    downstream = {a: b for b, a in tree.edges}
    downstream[root] = root
    changes = [dict(cell=a, maximum_area_target=greedy[a], selected_target=b)
               for a, b in sorted(downstream.items()) if a != root and b != greedy[a]]
    return downstream, tree, changes


@dataclass
class GeographicRouting:
    direction: np.ndarray
    distance: np.ndarray
    source_area: np.ndarray
    original_area: np.ndarray
    native_report: dict
    routing_report: dict
    river_lines: list
    native_artifacts: dict | None = None


def boundary_nodata_report(inside, valid, area_valid, polygon, transform, config):
    """Screen missing native pixel centres; never mask or repair the D8 array."""
    missing = inside & (~valid | ~area_valid)
    rr, cc = np.where(missing)
    fraction = float(rr.size / max(1, np.count_nonzero(inside)))
    limit = float(np.hypot(transform.a, transform.e) / 2)
    report = dict(policy=config.boundary_nodata_policy, missing_pixels=int(rr.size),
                  polygon_pixels=int(np.count_nonzero(inside)), missing_pixel_fraction=fraction,
                  maximum_pixel_fraction=config.maximum_boundary_nodata_fraction,
                  boundary_distance_limit_native_units=limit, pixels=[])

    def reject(reason):
        report['rejection_reason'] = reason
        error = BuildError('Missing or invalid direction/upstream area within the published polygon: ' + reason)
        error.native_nodata_report = report
        raise error

    if not rr.size:
        return missing, report
    if config.boundary_nodata_policy == 'error':
        reject('boundary_nodata_policy=error')
    if fraction > config.maximum_boundary_nodata_fraction:
        reject(f'missing pixel fraction {fraction:.8g} exceeds {config.maximum_boundary_nodata_fraction:.8g}')
    # Interior rings do not qualify as the external basin fringe.
    parts = [polygon] if polygon.geom_type == 'Polygon' else list(polygon.geoms)
    exterior = unary_union([part.exterior for part in parts])
    xx = transform.c + (cc + .5) * transform.a
    yy = transform.f + (rr + .5) * transform.e
    distances = geometry_distance(points(xx, yy), exterior)
    report['maximum_distance_native_units'] = float(distances.max())
    report['interior_missing_pixels'] = int(np.count_nonzero(distances > limit + limit * 1e-8))
    if report['interior_missing_pixels']:
        reject(f'{report["interior_missing_pixels"]} missing pixels are beyond the exterior boundary band')
    report['pixels'] = [dict(row=int(r), col=int(c), x=float(x), y=float(y),
                                    distance_native_units=float(d), missing_direction=bool(not valid[r, c]),
                                    missing_upstream_area=bool(not area_valid[r, c]))
                                 for r, c, x, y, d in zip(rr, cc, xx, yy, distances)]
    return missing, report


def select_native_pixel(inputs, config, direction, area, valid, area_valid, transform, inside):
    """Stop at an explicit accepted pixel centre; never search for another outlet."""
    x, y = Transformer.from_crs(4326, inputs.crs, always_xy=True).transform(
        config.outlet_longitude, config.outlet_latitude)
    cc, rr = ~transform * (x, y)
    row, col = int(np.floor(rr)), int(np.floor(cc))
    if (not 0 <= row < direction.shape[0] or not 0 <= col < direction.shape[1]
            or not np.allclose([rr-row, cc-col], [.5, .5], rtol=0, atol=1e-6)):
        raise BuildError('native_pixel outlet must be the exact centre of a covered native pixel')
    if not (valid[row, col] and area_valid[row, col] and inside[row, col]):
        raise BuildError('native_pixel outlet is missing native data or lies outside the supplied footprint')
    terminal = row*direction.shape[1]+col
    routed = direction.copy()
    routed[row, col] = 0
    flow = pyflwdir.from_array(routed, ftype='d8', transform=transform, latlon=inputs.crs.is_geographic)
    basin = flow.basins(idxs=np.array([terminal])) > 0
    offsets = {code: (-dr, dc) for (dr, dc), code in ARCGIS_SOUTH_UP.items()}
    delta = offsets.get(int(direction[row, col]))
    if delta is not None:
        rr, cc = row+delta[0], col+delta[1]
        if 0 <= rr < basin.shape[0] and 0 <= cc < basin.shape[1] and basin[rr, cc]:
            raise BuildError('Original D8 contains a cycle through the specified native-pixel outlet')
    if basin[0].any() or basin[-1].any() or basin[:, 0].any() or basin[:, -1].any():
        raise BuildError('Specified native-pixel basin touches the routing window edge; increase saved study coverage or buffer')
    if np.any(basin & (~valid | ~area_valid)) or np.any(flow.rank[basin] < 0):
        raise BuildError('Specified native-pixel basin contains cycles or missing native data')
    adjacent = np.zeros_like(basin)
    height, width = basin.shape
    for dr, dc in offsets.values():
        r0, r1 = max(0, -dr), min(height, height-dr)
        c0, c1 = max(0, -dc), min(width, width-dc)
        adjacent[r0+dr:r1+dr, c0+dc:c1+dc] |= basin[r0:r1, c0:c1]
    if np.any(adjacent & ~valid):
        raise BuildError('Specified native-pixel basin borders missing D8 pixels; upstream completeness is unknown')
    indices = np.flatnonzero(basin)
    targets = flow.idxs_ds[indices]
    if np.any(area.ravel()[targets] < area.ravel()[indices]*(1-1e-6)):
        raise BuildError('Companion upstream area decreases along retained original D8 edges')
    terminals = np.flatnonzero(basin.ravel() & (flow.idxs_ds == np.arange(flow.size)))
    if terminals.tolist() != [terminal]:
        raise BuildError('Native pixels do not all reach the specified native-pixel outlet')
    if config.outlet_boundary_mode == 'exact_footprint' and not np.array_equal(basin, inside):
        raise BuildError('Specified native-pixel basin differs from its accepted D8 footprint')
    report = dict(status='passed', mode='native_pixel', selection_rule='accepted_native_pixel_centre_no_search',
        selected=dict(native_index=terminal, row=row, col=col,
                      lon=config.outlet_longitude, lat=config.outlet_latitude,
                      upstream_area_km2=float(area[row, col])),
        retained_pixels=int(basin.sum()), retained_terminals=terminals.tolist(),
        all_retained_pixels_reach_outlet=True, original_outlet_direction=int(direction[row, col]),
        local_outlet_direction=0, original_direction_unchanged=True,
        original_outlet_cycle=False, adjacent_unknown_direction_pixels=0, upstream_area_decreasing_edges=0,
        boundary_mode=config.outlet_boundary_mode,
        independent_boundary_validation=('not_evaluated' if config.outlet_boundary_mode == 'exact_footprint'
                                         else 'published_polygon_metrics'))
    return terminal, basin, flow, routed, report


def build_native_graph(inputs: BasinInputs, domain: dict, config: FixedBasinConfig) -> GeographicRouting:
    direction, area, valid, area_valid, transform = read_native(inputs, config)
    polygon_native = project(inputs.polygon, inputs.polygon_crs, inputs.crs)
    inside = geometry_mask([mapping(polygon_native)], direction.shape, transform, invert=True)
    missing, nodata_report = boundary_nodata_report(inside, valid, area_valid, polygon_native, transform, config)
    supported = inside & valid & area_valid
    if not supported.any():
        raise BuildError('No valid direction/upstream-area seed within the published polygon')
    seed = int(np.argmax(np.where(supported, area, -1)))
    outlet_report, native_artifacts = None, None
    if config.outlet_mode in ('vector_reach', 'native_pixel'):
        from .vector_outlet import select_vector_outlet, upstream_domain
        select_outlet = select_vector_outlet if config.outlet_mode == 'vector_reach' else select_native_pixel
        terminal, basin, flow, local_direction, outlet_report = select_outlet(
            inputs, config, direction, area, valid, area_valid, transform, inside)
        new_domain, footprint, footprint_area = upstream_domain(inputs, config, basin, transform)
        footprint_equal_area = project(footprint, 4326, 8857)
        outlet_report['selected_geometry_comparison'] = dict(
            basis=('EPSG:8857_full_native_pixel_footprint_and_original_vector_polygon'
                   if config.outlet_mode == 'vector_reach' or config.outlet_boundary_mode == 'published_polygon'
                   else 'D8_derived_footprint_self_consistency'),
            extra_area_km2=float(footprint_equal_area.difference(inputs.polygon_equal_area).area/1e6),
            missing_area_km2=float(inputs.polygon_equal_area.difference(footprint_equal_area).area/1e6),
            iou=float(footprint_equal_area.intersection(inputs.polygon_equal_area).area
                      / footprint_equal_area.union(inputs.polygon_equal_area).area))
        domain.clear()
        domain.update(new_domain)
        native_artifacts = dict(mask=basin, direction=np.where(basin, local_direction, 247).astype(np.uint8),
                                transform=transform, crs=inputs.crs, footprint=footprint,
                                outlet_candidates=outlet_report)
        cycle_affected = flow.rank == -1
    else:
        # Explicit outlet selectors construct and validate their own flow graph.
        # Only the terminal mode needs this unmodified graph and its rank array.
        flow = pyflwdir.from_array(direction, ftype='d8', transform=transform,
                                  latlon=inputs.crs.is_geographic)
        cycle_affected = flow.rank == -1
        # The buffer can include unrelated basins; reject cyclic paths from the
        # selected polygon even when the cycle itself is outside the polygon.
        if config.outlet_mode == 'native_terminal' and np.any(cycle_affected & inside & valid):
            raise BuildError('Native D8 paths from the published polygon contain cycles')
        terminal = seed
        while int(flow.idxs_ds[terminal]) != terminal:
            terminal = int(flow.idxs_ds[terminal])
        basin = flow.basins(idxs=np.array([terminal])) > 0
    row, col = divmod(terminal, flow.shape[1])
    if row in (0, flow.shape[0]-1) or col in (0, flow.shape[1]-1):
        raise BuildError('Basin terminal is on the native window edge; increase source coverage/buffer')
    if np.any(missing & basin):
        nodata_report['rejection_reason'] = 'Missing boundary pixels belong to the selected D8 basin'
        error = BuildError(nodata_report['rejection_reason'])
        error.native_nodata_report = nodata_report
        raise error
    if np.any(cycle_affected & basin):
        raise BuildError('Selected native D8 basin contains cycles')
    if np.any(basin & ~area_valid):
        raise BuildError('The D8 basin contains missing companion upstream-area values')
    nodata_report.update(excluded_pixel_count=int(np.count_nonzero(missing)),
                         missing_pixels_in_selected_d8_basin=0,
                         excluded_full_pixel_area_km2=float(np.sum(flow.area[missing], dtype=np.float64) / 1e6))
    intersection = int(np.count_nonzero(inside & basin))
    union = int(np.count_nonzero(inside | basin))
    iou = intersection/max(1, union)
    native_area = float(np.sum(flow.area[basin], dtype=np.float64)/1e6)
    polygon_area = inputs.polygon_equal_area.area/1e6
    relative_area_error = abs(native_area/polygon_area-1)
    supplied_area = float(area.ravel()[terminal])
    ratio = supplied_area/native_area
    native_report = dict(seed_native_index=seed, terminal_native_index=terminal,
                         boundary_nodata=nodata_report,
                         cycle_affected_pixels_outside_polygon=int(np.count_nonzero(cycle_affected & ~inside & valid)),
                         polygon_d8_iou=iou, native_basin_area_km2=native_area,
                         official_polygon_area_km2=polygon_area,
                         relative_area_error=relative_area_error,
                         original_upstream_area_at_terminal_km2=supplied_area,
                         supplied_to_d8_area_ratio=ratio,
                         native_shape=list(flow.shape), native_crs=inputs.crs.to_string())
    if outlet_report is not None:
        native_report.update(outlet_selection=outlet_report,
                             domain_basis='selected_D8_upstream_full_pixel_footprints',
                             footprint_equal_area_km2=footprint_area)
    if config.outlet_mode == 'native_pixel' and config.outlet_boundary_mode == 'exact_footprint':
        native_report['derived_polygon_area_km2'] = native_report.pop('official_polygon_area_km2')
        native_report.update(boundary_comparison_basis='D8_derived_footprint_self_consistency',
                             independent_boundary_validation='not_evaluated')
    if iou < config.minimum_polygon_iou or relative_area_error > config.maximum_area_error:
        raise BuildError(f'Published polygon/native D8 mismatch: {native_report}')
    if not config.minimum_uparea_ratio <= ratio <= config.maximum_uparea_ratio:
        raise BuildError(f'Companion upstream area differs from the D8 basin: {native_report}')
    LOG.info('Native basin %.3f km2; polygon/D8 IoU %.6f', native_area, iou)
    lat, lon = domain['lat'], domain['lon']
    rows, cols = domain['mask'].shape
    west, south = lon[0]-.05, lat[0]-.05
    if config.area_method == 'whole_native_pixels':
        # Share grid-edge precision with native_pixel_domain so a pixel cannot map to different grid cells.
        west, south = round(west, 10), round(south, 10)
    cells = np.full(flow.shape, -1, np.int32)
    to_geo = Transformer.from_crs(inputs.crs, 4326, always_xy=True)
    x = transform.c+(np.arange(flow.shape[1])+.5)*transform.a
    for start in range(0, flow.shape[0], 128):
        stop = min(start+128, flow.shape[0])
        y = transform.f+(np.arange(start, stop)+.5)*transform.e
        ll, pp = to_geo.transform(np.tile(x, stop-start), np.repeat(y, x.size))
        if config.area_method == 'whole_native_pixels':
            ll, pp = np.round(ll, 12), np.round(pp, 12)
        cc, rr = (ll-west)/config.resolution, (pp-south)/config.resolution
        if config.area_method == 'whole_native_pixels':
            # Remove floating-point residue at grid edges before assigning whole-pixel centers by rounding.
            cc, rr = np.round(cc, 10), np.round(rr, 10)
        cc, rr = np.floor(cc).astype(np.int32), np.floor(rr).astype(np.int32)
        good = (rr >= 0) & (rr < rows) & (cc >= 0) & (cc < cols)
        cells[start:stop] = np.where(good, rr*cols+cc, -1).reshape(stop-start, flow.shape[1])
    if np.any(basin & (cells < 0)):
        raise BuildError('Native basin extends outside polygon-derived geographic extent')
    root = int(cells.ravel()[terminal])
    candidates, counts = boundary_candidates(flow.idxs_ds, cells.ravel(), basin.ravel(),
                                             area.ravel(), rows*cols)
    mask = domain['mask'].ravel()
    missing = np.flatnonzero(mask & (counts == 0))
    extra = np.flatnonzero(~mask & (counts > 0))
    footprint_links = {}
    if outlet_report is not None and len(missing):
        from .vector_outlet import footprint_boundary_links
        footprint_links = footprint_boundary_links(inputs, domain, basin, transform, cells, area, missing)
        represented = {a for a, b in footprint_links}
        missing = np.array([i for i in missing if int(i) not in represented], dtype=np.int64)
    local = (domain['area']*domain['frac']).ravel()/1e6
    missing_fraction = float(local[missing].sum()/local.sum())
    if len(extra) or missing_fraction > config.max_unrepresented_fraction:
        raise BuildError(f'Boundary/target-cell mismatch: polygon-only={missing.tolist()}, '
                         f'D8-only={extra.tolist()}, unrepresented area fraction={missing_fraction:.8g}')
    # Explicit configured tolerance only: retained raw domain is written by the
    # orchestrator before this mutation. Never invent edges for unsupported cells.
    if len(missing):
        mask[missing] = False
        domain['frac'].ravel()[missing] = 0
        local[missing] = 0
    if not mask[root]:
        raise BuildError('Native terminal does not belong to the selected geographic domain')
    active = np.flatnonzero(mask).tolist()
    edges = {}
    for (a, b), pixel in sorted(candidates.items()):
        if not (mask[a] and mask[b]) or a == root:
            continue
        ar, ac = divmod(a, cols)
        br, bc = divmod(b, cols)
        if max(abs(ar-br), abs(ac-bc)) != 1:
            raise BuildError('Native edge crosses nonadjacent geographic cells')
        edges[(a, b)] = dict(native_boundary_pixel=int(pixel),
                             original_upstream_area_km2=float(area.ravel()[pixel]))
    edges.update(footprint_links)
    ds, tree, changes = choose_tree(active, root, edges)
    edges[(root, root)] = dict(native_boundary_pixel=terminal,
                              original_upstream_area_km2=supplied_area)
    coarse = np.full(mask.size, 247, np.uint8)
    distance = np.zeros(mask.size)
    original_area = np.full(mask.size, np.nan)
    river_lines = []
    links = []
    geod = Geod(ellps='WGS84')
    terminal_direction = terminal_length_direction(terminal, flow.idxs_ds, basin.ravel(), area.ravel(),
                                                    direction, transform, to_geo)
    for a, b in sorted(ds.items()):
        ar, ac = divmod(a, cols)
        br, bc = divmod(b, cols)
        coarse[a] = 0 if a == b else ARCGIS_SOUTH_UP[(br-ar, bc-ac)]
        if a == root:
            dr, dc = terminal_direction['coarse_offset']
            target_lon, target_lat = float(lon[ac]+dc*config.resolution), float(lat[ar]+dr*config.resolution)
        else:
            target_lon, target_lat = float(lon[bc]), float(lat[br])
        _, _, length = geod.inv(float(lon[ac]), float(lat[ar]), target_lon, target_lat)
        distance[a] = float(length)
        if not np.isfinite(distance[a]) or distance[a] <= 0:
            raise BuildError('Invalid coarse-cell centre distance, including virtual outlet neighbour')
        original_area[a] = edges[(a, b)]['original_upstream_area_km2']
        links.append(dict(source=a, target=b, flow_distance_m=distance[a],
                          length_target_lon=target_lon, length_target_lat=target_lat,
                          length_target_is_virtual=a == root,
                          **edges[(a, b)]))
        river_lines.append(dict(type='Feature', properties={'source': a, 'target': b,
                                 'geometry_basis': 'coarse_cell_centres', 'virtual_target': a == root},
                                geometry=dict(type='LineString', coordinates=[
                                    [float(lon[ac]), float(lat[ar])], [target_lon, target_lat]])))
    upstream = local.copy()
    for a in reversed(list(nx.topological_sort(tree))):
        if a != root:
            upstream[ds[a]] += upstream[a]
    if not np.isclose(upstream[root], local.sum(), rtol=1e-12):
        raise BuildError('Coarse accumulated area is not conserved')
    ox, oy = to_geo.transform(transform.c+(col+.5)*transform.a, transform.f+(row+.5)*transform.e)
    report = dict(method='native_basin_crossings', is_pyflwdir_ihu=False,
                  tree_objective='sum(log1p(original_upstream_area_km2)) on observed native boundary crossings',
                  active_cells=len(active), root=root, outlet_lon=ox, outlet_lat=oy,
                  outlet_is_observed_gauge=False, outlets=1, cycles=0,
                  boundary_only_cells_excluded=missing.tolist(), excluded_area_fraction=missing_fraction,
                  changes_from_per_cell_maximum_area=changes, selected_links=links,
                  flow_distance_method='coarse_cell_centres', terminal_length_direction=terminal_direction,
                  source_area_basis='geographic_domain_area_times_fraction_accumulated_on_coarse_D8',
                  grid_fractional_area_km2=float(local.sum()), root_accumulated_area_km2=float(upstream[root]),
                  terminal_cell_flow_distance_m=float(distance[root]),
                  local_connectivity_approximations='One downstream coarse neighbour per cell; centre distances omit native channel bends; outlet length uses a virtual neighbour without a routing edge.')
    if outlet_report is not None:
        report['domain_basis'] = native_report['domain_basis']
        report['native_pixel_fragment_links'] = [dict(source=a, target=b, **edge)
                                                   for (a, b), edge in sorted(footprint_links.items())]
    shape = domain['mask'].shape
    return GeographicRouting(coarse.reshape(shape), distance.reshape(shape), upstream.reshape(shape),
                             original_area.reshape(shape), native_report, report, river_lines, native_artifacts)
