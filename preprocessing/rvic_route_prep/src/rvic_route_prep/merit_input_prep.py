"""Assemble local MERIT vectors and paired native windows without source edits."""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
import struct

import numpy as np
import pyogrio
from pyogrio.raw import read
from pyproj import CRS
import rasterio
from rasterio.transform import Affine
import shapely

from .basin_inputs import project
from .custom_snap_raster import _inventory, _intersects, _select, _read_layer
from .utils import BuildError, NativeWindowBudgetError, native_window_bytes, write_json


def require(condition, message):
    if not condition:
        raise BuildError(message)


def vector_records(path, columns, *, fids=None, geometry=False, missing_crs=None):
    require(len(pyogrio.list_layers(path)) == 1, f'Expected one vector layer: {path}')
    if Path(path).suffix.lower() == '.shp' and fids is None and not geometry:
        # MERIT's integer topology columns can be read in one DBF transfer.
        # Avoid OGR's per-record seeks over a mounted data disk, as in the
        # accepted batch preparer. Geometry still goes through GDAL by exact FID.
        data = dbf_integers(Path(path).with_suffix('.dbf'), columns)
        info = pyogrio.read_info(path)
        require(info['features'] == len(next(iter(data.values()))), 'MERIT geometry/DBF record count disagreement')
        recorded_crs = info['crs']
        crs = recorded_crs or missing_crs
        require(crs and CRS.from_user_input(crs) == CRS.from_epsg(4326),
                f'Expected WGS84 vector CRS; explicitly declare a missing source CRS: {path}')
        return np.arange(len(next(iter(data.values()))), dtype=np.int64), None, data, recorded_crs
    meta, identifiers, geometries, arrays = read(
        path, columns=columns, fids=fids, read_geometry=geometry,
        return_fids=True, force_2d=True)
    crs = meta.get('crs') or missing_crs
    require(crs and CRS.from_user_input(crs) == CRS.from_epsg(4326),
            f'Expected WGS84 vector CRS; explicitly declare a missing source CRS: {path}')
    return identifiers, geometries, dict(zip(meta['fields'], arrays)), meta.get('crs')


def dbf_integers(path, columns):
    payload = path.read_bytes()
    require(len(payload) >= 33, f'Truncated MERIT DBF: {path}')
    count = struct.unpack_from('<I', payload, 4)[0]
    header, width = struct.unpack_from('<HH', payload, 8)
    require(header >= 33 and width > 1 and len(payload) >= header + count*width
            and payload[header-1] == 13, f'Invalid MERIT DBF layout: {path}')
    deleted = np.ndarray((count,), dtype='S1', buffer=payload, offset=header, strides=(width,))
    require(np.all(deleted == b' '), 'Deleted MERIT DBF records require explicit handling')
    fields, offset = {}, 1
    for position in range(32, header-1, 32):
        require(position+32 <= header-1, 'Invalid MERIT DBF field descriptor')
        name = payload[position:position+11].split(b'\0')[0].decode('ascii')
        size, decimals = payload[position+16:position+18]
        require(size > 0 and offset+size <= width and name not in fields, 'Invalid MERIT DBF field widths/names')
        if name in columns:
            require(payload[position+11] == ord('N') and decimals == 0,
                    f'MERIT topology field must be an integer: {name}')
            values = np.ndarray((count,), dtype=f'S{size}', buffer=payload,
                                offset=header+offset, strides=(width,))
            fields[name] = values.astype(np.int64)
        offset += size
    require(offset == width and set(columns) <= set(fields), f'Missing MERIT topology fields: {path}')
    return {key: fields[key] for key in columns}


def integers(values, label):
    values = np.asarray(values)
    require(values.dtype.kind in 'iu', f'{label} must use integer attributes')
    require(values.dtype.kind != 'u' or np.all(values <= np.iinfo(np.int64).max),
            f'{label} exceeds signed 64-bit integer range')
    return values.astype(np.int64, copy=False)


def assemble_vectors(comid, sources, *, validate=True):
    """Assemble original upstream polygons, optionally running acceptance checks.

    Model preparation retains validation by default. Interactive extraction can
    follow the declared up1..up4 links and dissolve without the acceptance scan.
    """
    fields = ['COMID', 'NextDownID', 'up1', 'up2', 'up3', 'up4']
    tables = []
    for pair in sources['partitions']:
        fids, _, data, crs = vector_records(pair['rivers'], fields,
                                           missing_crs=sources.get('crs_if_missing'))
        require(set(fields) <= set(data), f'Missing MERIT topology fields: {pair["rivers"]}')
        table = {key: integers(data[key], key) for key in fields}
        table.update(fids=fids, pair=pair, source_crs=crs)
        tables.append(table)
    ids = np.concatenate([table['COMID'] for table in tables])
    downstream = np.concatenate([table['NextDownID'] for table in tables])
    upstream = np.column_stack([np.concatenate([t[key] for t in tables]) for key in fields[2:]])
    if validate:
        require(np.all(ids > 0) and np.unique(ids).size == ids.size,
                'Registered river partitions contain duplicate or invalid COMIDs')
    order = np.argsort(ids)
    sorted_ids = ids[order]

    def locate(value):
        index = int(np.searchsorted(sorted_ids, value))
        require(index < len(ids) and sorted_ids[index] == value,
                f'Missing upstream COMID {value}; register all required vector partitions')
        return int(order[index])

    if validate:
        reverse_order = np.argsort(downstream)
        sorted_downstream = downstream[reverse_order]
    pending, selected = [locate(comid)], set()
    while pending:
        index = pending.pop()
        if index in selected:
            require(not validate, 'Cycle or repeated branch in selected MERIT topology')
            continue
        selected.add(index)
        declared = upstream[index][upstream[index] > 0]
        if validate:
            require(np.unique(declared).size == len(declared), f'Duplicate upstream backlink: {ids[index]}')
            lo, hi = np.searchsorted(sorted_downstream, ids[index], side='left'), np.searchsorted(sorted_downstream, ids[index], side='right')
            actual = reverse_order[lo:hi]
            # Look up each declared upstream ID before comparing reverse edges.
            expected = {locate(int(value)) for value in declared}
            require(expected == set(map(int, actual)), f'Inconsistent upstream/NextDownID links: {ids[index]}')
            pending.extend(map(int, actual))
        else:
            pending.extend(locate(int(value)) for value in declared)
    chosen_ids = np.sort(ids[list(selected)])
    polygons, polygon_ids, catchment_crs = [], [], []
    offset = 0
    outlet_geometry = None
    published_area = None
    for table in tables:
        pair = table['pair']
        rows = [i - offset for i in sorted(selected) if offset <= i < offset + len(table['COMID'])]
        offset += len(table['COMID'])
        if not rows:
            continue
        expected = table['COMID'][rows]
        fids, _, data, crs = vector_records(pair['catchments'], ['COMID'],
                                            missing_crs=sources.get('crs_if_missing'))
        catch_ids = integers(data['COMID'], 'catchment COMID')
        mask = np.isin(catch_ids, expected)
        if validate:
            require(np.array_equal(np.sort(catch_ids[mask]), np.sort(expected)),
                    f'Missing or duplicate upstream catchment polygons: {pair["catchments"]}')
        _, geometry, attrs, _ = vector_records(pair['catchments'], ['COMID'],
            fids=fids[mask].tolist(), geometry=True, missing_crs=sources.get('crs_if_missing'))
        if validate:
            require(np.array_equal(np.sort(integers(attrs['COMID'], 'selected catchment COMID')), np.sort(expected)),
                    'Catchment feature selection changed while reading')
        polygons.extend(shapely.from_wkb(geometry))
        polygon_ids.extend(map(int, attrs['COMID']))
        catchment_crs.append(dict(path=pair['catchments'], recorded_crs=crs,
            explicit_missing_crs=sources.get('crs_if_missing') if crs is None else None))
        outlet = np.flatnonzero(table['COMID'] == comid)
        if outlet.size:
            _, geometry, data, _ = vector_records(pair['rivers'], ['COMID', 'uparea'],
                fids=table['fids'][outlet].tolist(), geometry=True,
                missing_crs=sources.get('crs_if_missing'))
            if validate:
                require(len(geometry) == 1 and int(data['COMID'][0]) == comid, 'Outlet identity changed')
            outlet_geometry = shapely.from_wkb(geometry[0])
            published_area = float(data['uparea'][0])
    if validate:
        require(polygons and all(p is not None and p.geom_type in ('Polygon', 'MultiPolygon')
                                and not p.is_empty and math.isfinite(p.area) and p.area > 0 for p in polygons),
                'Missing, empty or non-polygon source geometry')
        invalid_units = [dict(comid=cid, reason=shapely.is_valid_reason(p))
                         for cid,p in zip(polygon_ids,polygons) if not p.is_valid]
    # Match the accepted batch: direct union, then require a valid basin and
    # unchanged summed area. Do not apply make_valid, buffer(0), or precision
    # reduction. Some original MERIT units have self-touching rings which
    # disappear at shared internal boundaries during this ordinary dissolve.
    polygon = shapely.union_all(polygons)
    if validate:
        require(polygon.is_valid and polygon.geom_type in ('Polygon', 'MultiPolygon'), 'Invalid dissolved basin')
        summed = sum(p.area for p in polygons)
        require(summed > 0 and abs(polygon.area / summed - 1) <= 1e-10,
                'Overlapping source catchments change area during dissolution')
        require(outlet_geometry is not None and outlet_geometry.geom_type == 'LineString'
                and outlet_geometry.is_valid and not outlet_geometry.is_empty, 'Expected one valid outlet LineString')
        w, s, e, n = polygon.bounds
        require(-180 <= w < e <= 180 and -89 < s < n < 89 and e - w < 180,
                'Antimeridian-crossing or polar basins require a separate preparation')
    area = project(polygon, 4326, 8857).area / 1e6
    report = dict(comid=comid, upstream_comids=chosen_ids.tolist(), merged_unit_catchments=len(polygons),
        geographic_bounds=list(polygon.bounds), polygon_area_km2=area,
        published_uparea_km2=published_area, validation='not_run',
        method='Declared up1..up4 traversal; union without geometry repair',
        geometry_acceptance='not_evaluated',
        catchment_crs=catchment_crs, missing_crs_reason=sources.get('missing_crs_reason'))
    if validate:
        require(math.isfinite(published_area) and published_area > 0, 'Invalid published outlet uparea')
        error = abs(area / published_area - 1)
        require(error <= sources['maximum_area_relative_error'],
                f'Assembled/published basin area disagreement: {error:.6g}')
        report.update(validation='passed', area_relative_error=error,
            method='Reverse NextDownID traversal checked against up1..up4; union without geometry repair',
            geometry_acceptance='Valid direct union with conserved summed source area; no source geometry repair',
            invalid_source_unit_polygons=len(invalid_units), invalid_source_units=invalid_units,
            dissolution_area_relative_change=polygon.area/summed-1)
    return polygon, outlet_geometry, report


def local_tile_inventory(root, pattern, bounds):
    """Filter standard MERIT 5-degree names before opening distant tile headers."""
    root = Path(root)
    require(not Path(pattern).is_absolute() and '..' not in Path(pattern).parts,
            'Raster pattern must remain within its source root')
    paths = [root] if root.is_file() else sorted(root.glob(pattern))
    selected = _inventory(paths, merit_bounds=bounds)
    require(selected, f'No local raster covers the selected footprint: {root}')
    require(len({h['path'] for h in selected}) == len(selected), 'Duplicate source raster paths')
    return selected


def plan_dem(polygon, source):
    w, s, e, n = polygon.bounds
    # Preserve the earlier batch's one-degree margin around the basin. The
    # scientific CLIs still validate the actual domain and selected DEM pixels.
    bounds = (w-1, s-1, e+1, n+1)
    return dict(method='Shared originals through a basin-local VRT index; one-degree margin; no resampling',
                selection_bounds=list(bounds),
                tiles=local_tile_inventory(source['root'], source['pattern'], bounds))


def _require_official_upa(source):
    require(source.get('area_provenance') == 'official', 'MERIT Hydro upstream area requires area_provenance=official')
    path = source.get('upstream_area')
    require(isinstance(path, (str, Path)) and str(path).strip(), 'Missing official MERIT Hydro upa raster: hydro.upstream_area')
    require(Path(path).exists(), f'Missing official MERIT Hydro upa source: {path}')


def plan_native(polygon, source, policy):
    """Select complete, nonoverlapping native tiles before allocating any arrays."""
    _require_official_upa(source)
    buffered = project(project(polygon, 4326, 8857).buffer(policy['buffer_m']), 8857, 4326)
    # Include the later one-pixel halo when selecting candidate source tiles.
    w, s, e, n = buffered.bounds
    candidates = (w-.002, s-.002, e+.002, n+.002)
    inventories = {key: local_tile_inventory(source[key], source.get(key + '_pattern', '**/*.tif'), candidates)
                   for key in ('direction', 'upstream_area')}
    reference = next((h for h in inventories['direction'] if _intersects(h['bounds'], buffered.bounds)), None)
    require(reference is not None, 'No D8 tile intersects the basin')
    transform = Affine(*reference['transform'])
    dx, dy = transform.a, -transform.e
    w, s, e, n = buffered.bounds
    # One native pixel outside the routing buffer protects subsequent rounding.
    c0, c1 = math.floor((w-transform.c)/dx)-1, math.ceil((e-transform.c)/dx)+1
    r0, r1 = math.floor((transform.f-n)/dy)-1, math.ceil((transform.f-s)/dy)+1
    shape = (r1-r0, c1-c0)
    transform = transform * Affine.translation(c0, r0)
    bounds = (transform.c, transform.f-shape[0]*dy, transform.c+shape[1]*dx, transform.f)
    require(-180 <= bounds[0] < bounds[2] <= 180 and -89 < bounds[1] < bounds[3] < 89,
            'Buffered native window crosses the antimeridian or polar limit')
    pixels = shape[0] * shape[1]
    working_bytes = native_window_bytes(pixels, policy['max_native_pixels'], policy['max_memory_gb'])
    layers = {key: _select(headers, transform, bounds, shape, key, required_geometry=buffered)
              for key, headers in inventories.items()}
    require(not {h['path'] for h in layers['direction']} & {h['path'] for h in layers['upstream_area']},
            'Direction and upstream area must use distinct source rasters')
    # Selected tiles' destination_window reconstructs missing corners; never disguise unsourced pixels as valid directions or drainage areas.
    coverage = dict(required_region='complete_MERIT_upstream_with_registered_buffer',
                    buffer_m=policy['buffer_m'], required_bounds=list(buffered.bounds),
                    required_geometry_sha256=hashlib.sha256(buffered.wkb).hexdigest(),
                    halo_native_pixels=1, lattice_tolerance_pixels=1e-6,
                    uncovered_policy='NoData_only_outside_required_region_and_halo',
                    layers={key: dict(covered_window_pixels=sum(
                        item['destination_window'][2] * item['destination_window'][3] for item in selected),
                        uncovered_window_pixels=pixels-sum(
                        item['destination_window'][2] * item['destination_window'][3] for item in selected))
                        for key, selected in layers.items()})
    return dict(bounds=list(bounds), shape=list(shape), transform=list(transform)[:6], layers=layers,
                pixels=pixels, estimated_working_bytes=working_bytes, no_resampling=True,
                source_coverage=coverage)


def write_native(plan, source, output):
    _require_official_upa(source)
    shape, transform = tuple(plan['shape']), Affine(*plan['transform'])
    direction, valid, counts = _read_layer(plan['layers']['direction'], shape, 'direction', 1.)
    direction[~valid] = 247
    factor = {'km2': 1., 'm2': 1e-6, 'ha': .01}[source['area_units']]
    area, area_valid, area_counts = _read_layer(plan['layers']['upstream_area'], shape, 'upstream_area', factor)
    area[~area_valid] = -9999.
    require(np.any(valid & area_valid), 'No usable paired native pixels')
    output.mkdir()
    for name, values, nodata in [('direction.tif', direction, 247), ('upstream_area.tif', area, -9999.)]:
        with rasterio.open(output/name, 'w', driver='GTiff', count=1, height=shape[0], width=shape[1],
                           dtype=values.dtype, nodata=nodata, crs='EPSG:4326', transform=transform,
                           compress='deflate', tiled=True) as dataset:
            dataset.write(values, 1)
            dataset.update_tags(dataset_version=source['version'], area_provenance=source['area_provenance'],
                units='D8' if name == 'direction.tif' else 'km2', no_resampling='true')
    return dict(**plan, direction_counts=counts, area_counts=area_counts,
                area_provenance=source['area_provenance'], area_units='km2')


def write_vectors(output, comid, polygon, reach, report):
    for name, geometry in [('boundary.geojson', polygon), ('reach.geojson', reach)]:
        write_json(output/name, dict(type='FeatureCollection', features=[dict(type='Feature',
            properties={'COMID': comid}, geometry=shapely.geometry.mapping(geometry))]))
    write_json(output/'assembly.json', report)
