"""Select an outlet on the matching vector reach, then stop native D8 there."""
from dataclasses import replace

import numpy as np
import pyogrio
import pyflwdir
from pyogrio.raw import read as read_vector
from pyproj import CRS, Geod
from rasterio.features import rasterize, shapes
from shapely import from_wkb, make_valid
from shapely.geometry import Point, box, shape
from shapely.ops import unary_union

from .basin_inputs import make_domain, native_pixel_domain, project
from .utils import BuildError


def select_reach(config):
    if config.outlet_reach_layer is None and len(pyogrio.list_layers(config.outlet_reach)) != 1:
        raise BuildError('A multi-layer outlet reach requires outlet.layer')
    info = pyogrio.read_info(config.outlet_reach, layer=config.outlet_reach_layer)
    if config.outlet_reach_id_field not in info['fields']:
        raise BuildError('Outlet reach identity field is missing')
    identity_type = info['dtypes'][list(info['fields']).index(config.outlet_reach_id_field)]
    if str(identity_type).startswith('float'):
        raise BuildError('Outlet reach identity must use an integer/string field')
    field = config.outlet_reach_id_field.replace('"', '""')
    identity = config.outlet_reach_id.replace("'", "''")
    meta, _, geometries, _ = read_vector(config.outlet_reach, layer=config.outlet_reach_layer,
        where=f'"{field}" = \'{identity}\'', columns=[], max_features=2, force_2d=True)
    if geometries is None or len(geometries) != 1 or not meta['crs']:
        raise BuildError('Select exactly one corresponding outlet reach with an explicit CRS')
    line = from_wkb(geometries[0])
    if line.geom_type != 'LineString' or line.is_empty or not line.is_valid or line.length == 0:
        raise BuildError('Outlet reach must be a valid nonempty single LineString')
    return line, CRS.from_user_input(meta['crs'])


def _path(downstream, start):
    result, seen = [], set()
    while start not in seen and 0 <= start < downstream.size:
        result.append(start)
        seen.add(start)
        target = int(downstream[start])
        if target == start:
            break
        start = target
    return result


def select_vector_outlet(inputs, config, direction, area, valid, area_valid, transform, inside):
    line, crs = select_reach(config)
    native_line = project(line, crs, inputs.crs)
    geo_line = project(line, crs, 4326)
    report = dict(status='searching', mode='vector_reach', reach_id=config.outlet_reach_id,
        search_radius_m=config.outlet_search_radius_m, ambiguity_iou_margin=config.outlet_ambiguity_iou_margin,
        direction_verified_by='native_D8_endpoint_path', candidates=[])

    def reject(message, status='failed'):
        report.update(status=status, reason=message)
        error = BuildError(message)
        error.outlet_candidate_report = report
        raise error

    # Use the D8 order, never assume a shapefile's coordinate order is downstream.
    raw_flow = pyflwdir.from_array(direction, ftype='d8', transform=transform,
                                 latlon=inputs.crs.is_geographic)
    anchors = []
    for coordinate in (native_line.coords[0], native_line.coords[-1]):
        cc, rr = ~transform * coordinate
        r, c = int(np.floor(rr)), int(np.floor(cc))
        if not (0 <= r < direction.shape[0] and 0 <= c < direction.shape[1] and valid[r, c]):
            reject('A vector reach endpoint has no valid native D8 pixel', 'needs_review')
        anchors.append(r*direction.shape[1]+c)
    paths = [_path(raw_flow.idxs_ds, index) for index in anchors]
    if anchors[0] in paths[1] and anchors[0] != anchors[1]:
        downstream_end, upstream_end = 0, 1
    elif anchors[1] in paths[0] and anchors[0] != anchors[1]:
        downstream_end, upstream_end = 1, 0
    else:
        report['endpoint_native_indices'] = anchors
        reject('Vector reach endpoints do not establish an unambiguous connected D8 flow direction', 'needs_review')
    channel = paths[upstream_end][:paths[upstream_end].index(anchors[downstream_end])+1]
    report.update(
        downstream_endpoint=list(geo_line.coords[downstream_end*(len(geo_line.coords)-1)]),
        upstream_endpoint=list(geo_line.coords[upstream_end*(len(geo_line.coords)-1)]),
        endpoint_native_indices=anchors)

    # Cut at the downstream reach anchor for statistics. Cycles farther downstream
    # are immaterial; cycles inside the retained upstream range remain rejected.
    stats_direction = direction.copy()
    stats_direction.ravel()[anchors[downstream_end]] = 0
    stats_flow = pyflwdir.from_array(stats_direction, ftype='d8', transform=transform,
                                   latlon=inputs.crs.is_geographic)
    on_line = rasterize([(native_line, 1)], out_shape=direction.shape,
                        transform=transform, all_touched=True, dtype='uint8') > 0
    indices = np.array([i for i in reversed(channel) if on_line.ravel()[i] and area_valid.ravel()[i]], dtype=np.int64)
    count = stats_flow.accuflux(valid.astype(np.float64)).ravel()
    overlap = stats_flow.accuflux(inside.astype(np.float64)).ravel()
    pixel_area = stats_flow.area.astype(np.float64)/1e6
    total_area = stats_flow.accuflux(pixel_area).ravel()
    overlap_area = stats_flow.accuflux(np.where(inside, pixel_area, 0)).ravel()
    polygon_count = int(inside.sum())
    polygon_pixel_area = float(pixel_area[inside].sum())
    geod = Geod(ellps='WGS84')
    for index in indices:
        r, c = divmod(int(index), direction.shape[1])
        native_point = Point(transform*(c+.5, r+.5))
        lon, lat = project(native_point, inputs.crs, 4326).coords[0]
        _, _, offset = geod.inv(*report['downstream_endpoint'], lon, lat)
        if offset > config.outlet_search_radius_m:
            continue
        # A centre must lie within half a native pixel diagonal of the vector.
        distance = native_point.distance(native_line)
        if distance > np.hypot(transform.a, transform.e)/2*(1+1e-8):
            continue
        union = polygon_count+count[index]-overlap[index]
        iou = float(overlap[index]/max(1, union))
        size = float(total_area[index])
        entry = dict(native_index=int(index), row=r, col=c, lon=lon, lat=lat,
            downstream_endpoint_offset_m=float(offset), reach_distance_native_units=float(distance),
            on_corresponding_reach=True, polygon_d8_iou=iou, native_area_km2=size,
            extra_area_km2=float(max(0, size-overlap_area[index])),
            missing_area_km2=float(max(0, polygon_pixel_area-overlap_area[index])),
            relative_area_error=abs(size/(inputs.polygon_equal_area.area/1e6)-1),
            supplied_to_d8_area_ratio=float(area.ravel()[index]/size),
            is_downstream_endpoint=bool(index == anchors[downstream_end]),
            is_upstream_endpoint=bool(index == anchors[upstream_end]))
        entry['passes_metrics'] = (iou >= config.minimum_polygon_iou
            and entry['relative_area_error'] <= config.maximum_area_error
            and config.minimum_uparea_ratio <= entry['supplied_to_d8_area_ratio'] <= config.maximum_uparea_ratio)
        report['candidates'].append(entry)
    accepted = [entry for entry in report['candidates'] if entry['passes_metrics']]
    if not accepted:
        reject('No vector-reach outlet candidate passes polygon/D8 overlap and area checks')
    accepted.sort(key=lambda entry: (-entry['polygon_d8_iou'], entry['downstream_endpoint_offset_m'], entry['native_index']))
    best = accepted[0]
    near = [entry for entry in accepted if best['polygon_d8_iou']-entry['polygon_d8_iou'] <= config.outlet_ambiguity_iou_margin]
    # Same connected D8 chain gives nested catchments with a deterministic best
    # score. Equal best scores with different footprints require human review.
    tied = [entry for entry in near if abs(best['polygon_d8_iou']-entry['polygon_d8_iou']) < 1e-14]
    if len(tied) > 1:
        report['ambiguous_native_indices'] = [entry['native_index'] for entry in tied]
        reject('Multiple outlet candidates have indistinguishable best overlap', 'needs_review')
    terminal = best['native_index']
    routed_direction = direction.copy()
    routed_direction.ravel()[terminal] = 0
    flow = pyflwdir.from_array(routed_direction, ftype='d8', transform=transform,
                             latlon=inputs.crs.is_geographic)
    basin = flow.basins(idxs=np.array([terminal])) > 0
    if np.any(flow.rank[basin] < 0) or np.any(basin & ~valid) or np.any(basin & ~area_valid):
        reject('Selected upstream range contains cycles or missing native data')
    if basin[0].any() or basin[-1].any() or basin[:, 0].any() or basin[:, -1].any():
        reject('Selected upstream range touches the native window edge; source coverage is incomplete')
    terminals = np.flatnonzero(basin.ravel() & (flow.idxs_ds == np.arange(flow.size)))
    if terminals.tolist() != [terminal] or int(basin.sum()) != int(count[terminal]):
        reject('Retained native pixels do not all reach the specified outlet')
    report.update(status='passed', selected=best, near_best_native_indices=[entry['native_index'] for entry in near],
        selection_rule='maximum_IoU_on_verified_reach_D8_chain; downstream_offset_breaks_score_order',
        retained_pixels=int(basin.sum()), retained_terminals=terminals.tolist(),
        all_retained_pixels_reach_outlet=True, original_outlet_direction=int(direction.ravel()[terminal]),
        local_outlet_direction=0, original_direction_unchanged=True)
    return terminal, basin, flow, routed_direction, report


def upstream_domain(inputs, config, basin, transform):
    # Full pixel footprints, not an intersection with the comparison polygon.
    polygons = [make_valid(shape(geometry)) for geometry, value in
                shapes(basin.astype('uint8'), mask=basin, transform=transform) if value == 1]
    footprint = unary_union(polygons).segmentize(min(abs(transform.a), abs(transform.e)))
    geo = project(footprint, inputs.crs, 4326)
    equal_area = project(footprint, inputs.crs, 8857)
    if footprint.is_empty or not footprint.is_valid or not equal_area.is_valid:
        raise BuildError('Cannot represent the native upstream pixel footprint as valid geometry')
    derived = replace(inputs, polygon=footprint, polygon_crs=inputs.crs,
                      polygon_geographic=geo, polygon_equal_area=equal_area)
    domain = (native_pixel_domain(derived, config, basin, transform)
              if config.area_method == 'whole_native_pixels' else make_domain(derived, config))
    return domain, geo, equal_area.area/1e6


def footprint_boundary_links(inputs, domain, basin, transform, cells, area, missing):
    """Route a centreless coarse-cell fragment into its own native pixel centre.

    This is subpixel drainage within an existing retained D8 pixel, not a new
    native river crossing. Preserve every fractional source area and identify
    these coarse boundary approximations explicitly in the diagnostics.
    """
    links = {}
    nrow, ncol = basin.shape
    cols = len(domain['lon'])
    for cell_index in missing:
        cell_index = int(cell_index)
        r, c = divmod(cell_index, cols)
        lon, lat = domain['lon'][c], domain['lat'][r]
        cell = project(box(lon-.05, lat-.05, lon+.05, lat+.05), 4326, inputs.crs)
        left, bottom, right, top = cell.bounds
        c0, r0 = ~transform*(left, top)
        c1, r1 = ~transform*(right, bottom)
        for rr in range(max(0, int(np.floor(r0))-1), min(nrow, int(np.ceil(r1))+1)):
            for cc in range(max(0, int(np.floor(c0))-1), min(ncol, int(np.ceil(c1))+1)):
                if not basin[rr, cc]:
                    continue
                target = int(cells[rr, cc])
                if target < 0 or target == cell_index or not domain['mask'].ravel()[target]:
                    continue
                x0, y0 = transform*(cc, rr)
                x1, y1 = transform*(cc+1, rr+1)
                intersection = box(x0, y1, x1, y0).intersection(cell)
                if intersection.is_empty or intersection.area <= 0:
                    continue
                pixel = rr*ncol+cc
                key = (cell_index, target)
                if key not in links or area.ravel()[pixel] > links[key]['original_upstream_area_km2']:
                    links[key] = dict(native_boundary_pixel=pixel,
                        original_upstream_area_km2=float(area.ravel()[pixel]),
                        connection_basis='retained_native_pixel_footprint_to_its_center',
                        fragment_area_km2=float(project(intersection, inputs.crs, 8857).area/1e6))
    return links
