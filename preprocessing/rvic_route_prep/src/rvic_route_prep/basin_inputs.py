"""Published boundary selection, paired tile inventory and fractional domain."""
from __future__ import annotations

from contextlib import ExitStack
from dataclasses import dataclass
import math
from pathlib import Path

import numpy as np
import pyogrio
from pyogrio.raw import read as read_vector
from pyproj import CRS, Geod, Transformer
import rasterio
from rasterio.merge import merge
from shapely import from_wkb
from shapely.geometry import Polygon, box, mapping
from shapely.ops import transform as transform_geometry, unary_union

from .custom_snap_raster import check_merit_tile_geometry, check_upa_provenance, merit_tile_candidates
from .fixed_config import FixedBasinConfig
from .utils import BuildError, native_window_bytes


class NativeCoverageError(BuildError):
    """Registered paired rasters do not cover the requested native window."""


@dataclass
class BasinInputs:
    polygon: object
    polygon_crs: CRS
    polygon_equal_area: object
    polygon_geographic: object
    direction_files: list[Path]
    area_files: list[Path]
    crs: CRS
    resolution: tuple[float, float]
    bounds: tuple[float, float, float, float]
    shape: tuple[int, int]
    metadata: dict


def project(geometry, source, target):
    return transform_geometry(Transformer.from_crs(source, target, always_xy=True).transform, geometry)


def select_boundary(config: FixedBasinConfig):
    if not config.boundary.is_file():
        raise BuildError(f'Boundary does not exist: {config.boundary}')
    if config.boundary_layer is None and len(pyogrio.list_layers(config.boundary)) != 1:
        raise BuildError('A multi-layer boundary file requires basin.layer')
    info = pyogrio.read_info(config.boundary, layer=config.boundary_layer)
    where = None
    if config.boundary_id_field:
        if config.boundary_id_field not in info['fields']:
            raise BuildError(f'Boundary field {config.boundary_id_field!r} not found')
        index = list(info['fields']).index(config.boundary_id_field)
        if str(info['dtypes'][index]).startswith('float'):
            raise BuildError('Boundary identity must use an integer/string field, not a floating-point ID')
        field = config.boundary_id_field.replace('"', '""')
        value = config.boundary_id.replace("'", "''")
        # Attribute filtering uses the actual integer/string field, never the
        # float32 component-ID raster. SQL literals are escaped, not executed.
        where = f'"{field}" = \'{value}\''
    meta, _, geometries, _ = read_vector(
        config.boundary, layer=config.boundary_layer, where=where,
        columns=[config.boundary_id_field] if config.boundary_id_field else [],
        max_features=2, force_2d=True,
    )
    if geometries is None or len(geometries) != 1:
        raise BuildError('Select exactly one published complete basin polygon with basin.id_field/id')
    if not meta['crs']:
        raise BuildError('Boundary CRS is missing')
    polygon = from_wkb(geometries[0])
    if polygon.geom_type not in ('Polygon', 'MultiPolygon') or polygon.is_empty or not polygon.is_valid:
        raise BuildError('Boundary must be a valid nonempty Polygon/MultiPolygon; no automatic repair')
    crs = CRS.from_user_input(meta['crs'])
    equal_area = project(polygon, crs, 8857)
    geographic = project(polygon, crs, 4326)
    w, s, e, n = geographic.bounds
    if e-w >= 180 or not (-180 <= w < e <= 180 and -89 < s < n < 89):
        raise BuildError('Antimeridian-crossing and polar basins are not supported')
    return polygon, crs, equal_area, geographic


def _files(root: Path, pattern: str) -> list[Path]:
    files = [root] if root.is_file() else sorted(root.glob(pattern)) if root.is_dir() else []
    if not files:
        raise BuildError(f'No input rasters matching {pattern!r}: {root}')
    return files


def inventory_basin(config: FixedBasinConfig, *, native_bounds=None) -> BasinInputs:
    """Inventory a basin, optionally reading a separate window in the source CRS.

    An explicit read window does not change the selected basin polygon or grid.
    Source pairing, lattice, full coverage and pixel budgets still apply.
    """
    polygon, polygon_crs, equal_area, geographic = select_boundary(config)
    candidates = _files(config.direction, config.direction_pattern)
    with rasterio.open(candidates[0]) as src:
        if src.crs is None:
            raise BuildError('Direction raster CRS is missing')
        crs = CRS.from_user_input(src.crs)
        reference = src.transform
    if crs.to_epsg() != 8857 and not crs.is_geographic:
        raise BuildError('Supported native grids are EPSG:8857 or geographic D8')
    if reference.b or reference.d or reference.a <= 0 or reference.e >= 0:
        raise BuildError('Native raster must be north-up without rotation')
    if native_bounds is None:
        buffered = project(equal_area.buffer(config.buffer_m), 8857, crs)
        w, s, e, n = buffered.bounds
    else:
        if (len(native_bounds) != 4 or not all(math.isfinite(v) for v in native_bounds)
                or native_bounds[0] >= native_bounds[2] or native_bounds[1] >= native_bounds[3]):
            raise BuildError('Native read bounds must be finite west,south,east,north in the source CRS')
        w, s, e, n = native_bounds
    # Align to the source lattice, independent of where a tile happens to start.
    dx, dy = reference.a, -reference.e
    left = reference.c + math.floor((w-reference.c)/dx)*dx
    right = reference.c + math.ceil((e-reference.c)/dx)*dx
    bottom = reference.f + math.floor((s-reference.f)/dy)*dy
    top = reference.f + math.ceil((n-reference.f)/dy)*dy
    bounds = (left, bottom, right, top)
    requested = box(*bounds)
    selected = []
    layers = {}
    for key, choices in [('direction', candidates), ('upstream_area', _files(config.upstream_area, config.upstream_area_pattern))]:
        chosen = []
        footprints = []
        official_area = key == 'upstream_area' and config.dataset == 'merit_hydro'
        merit_bounds = bounds if official_area and crs.to_epsg() == 4326 else None
        for path, nominal in merit_tile_candidates(choices, merit_bounds):
            with rasterio.open(path) as src:
                if src.crs is None or CRS.from_user_input(src.crs) != crs:
                    raise BuildError(f'Inconsistent raster CRS: {path}')
                check_merit_tile_geometry(src, nominal)
                extent = box(*src.bounds)
                if not extent.intersects(requested) or extent.intersection(requested).area == 0:
                    continue
                if official_area:
                    check_upa_provenance(path, src.tags().get('area_provenance'))
                t = src.transform
                if (t.b or t.d or not np.allclose([t.a, t.e], [dx, -dy], rtol=0, atol=1e-9)
                        or not np.allclose([(t.c-reference.c)/dx, (t.f-reference.f)/dy],
                                           np.round([(t.c-reference.c)/dx, (t.f-reference.f)/dy]), atol=1e-6, rtol=0)):
                    raise BuildError(f'Raster does not share the native pixel lattice: {path}')
                if src.count != 1:
                    raise BuildError(f'Expected one-band raster: {path}')
                for previous in footprints:
                    if extent.intersection(previous).area > dx*dy*1e-6:
                        raise BuildError(f'Overlapping source tiles are ambiguous: {path}')
                footprints.append(extent)
                chosen.append(path.resolve())
        if not chosen or not unary_union(footprints).buffer(min(dx, dy)*1e-6).covers(requested):
            extent = 'requested native search window' if native_bounds is not None else 'basin and full requested buffer'
            raise NativeCoverageError(f'{key} tiles do not cover the {extent}')
        selected.append(chosen)
        layers[key] = [{'path': str(f), 'size_bytes': f.stat().st_size,
                        'mtime_ns': f.stat().st_mtime_ns} for f in chosen]
    if set(selected[0]).intersection(selected[1]):
        raise BuildError('Direction and upstream area must use distinct source rasters')
    shape = (round((top-bottom)/dy), round((right-left)/dx))
    pixels = shape[0]*shape[1]
    native_window_bytes(pixels, config.max_native_pixels, config.max_memory_gb)
    metadata = dict(boundary=str(config.boundary), boundary_layer=config.boundary_layer,
                    boundary_id_field=config.boundary_id_field, boundary_id=config.boundary_id,
                    polygon_area_km2=equal_area.area/1e6, geographic_bounds=list(geographic.bounds),
                    source_crs=crs.to_string(), source_resolution=[dx, dy],
                    native_bounds=list(bounds), native_shape=list(shape), native_pixels=pixels,
                    estimated_working_memory_gb=pixels*120/1e9, **layers)
    return BasinInputs(polygon, polygon_crs, equal_area, geographic,
                       selected[0], selected[1], crs, (dx, dy), bounds, shape, metadata)


def _read_direction(inputs: BasinInputs, config: FixedBasinConfig):
    codes = (0, 1, 2, 4, 8, 16, 32, 64, 128, 255)
    merit = config.dataset == 'merit_hydro'
    west, _, _, north = inputs.bounds
    dx, dy = inputs.resolution

    def copy_valid(destination, data, destination_mask, source_mask, *, index, roff, coff):
        raw = np.asarray(data.data).reshape(destination.shape[-2:])
        source = sources[index]
        if raw.dtype.kind not in 'iuf':
            raise BuildError(f'Expected real numeric ArcGIS D8 values: {source.name}; dtype={raw.dtype}')
        # MERIT's signed byte -9 is 247 when read as unsigned. Some Byte VRTs
        # declare -9 as NoData, but GDAL/Rasterio may return 247 unmasked.
        byte = raw.dtype in (np.dtype('int8'), np.dtype('uint8'))
        encoded = raw.view(np.uint8) if raw.dtype == np.dtype('int8') else raw
        valid = ~np.broadcast_to(source_mask, data.shape).reshape(raw.shape)
        if merit and byte:
            valid &= encoded != 247
        invalid = valid & ~np.isin(encoded, codes)
        count = np.count_nonzero(invalid)
        if count:
            row, col = divmod(int(invalid.argmax()), raw.shape[1])
            x = west + (coff + col + .5) * dx
            y = north - (roff + row + .5) * dy
            source_row, source_col = source.index(x, y)
            raise BuildError(
                f'Invalid ArcGIS D8 code before uint8 conversion: {source.name}; '
                f'{count} pixels in the selected source window; '
                f'first raw value {raw[row, col].item()!r} at source row {source_row}, col {source_col} '
                f'(zero-based), x={x:.10g}, y={y:.10g} ({source.crs}); '
                f'dtype={raw.dtype}, NoData={source.nodata!r}')
        np.copyto(destination[0], encoded, where=valid & destination_mask[0], casting='unsafe')

    with ExitStack() as stack:
        sources = [stack.enter_context(rasterio.open(p)) for p in inputs.direction_files]
        # Supply the destination NoData explicitly so merge never uses a
        # fallback of zero and masks a valid MERIT river mouth.
        direction, transform = merge(sources, bounds=inputs.bounds, indexes=[1],
                                     dtype='uint8', nodata=247, method=copy_valid)
    return direction.reshape(inputs.shape), transform


def read_native(inputs: BasinInputs, config: FixedBasinConfig):
    direction, transform = _read_direction(inputs, config)
    with ExitStack() as stack:
        sources = [stack.enter_context(rasterio.open(p)) for p in inputs.area_files]
        upstream, area_transform = merge(sources, bounds=inputs.bounds, indexes=[1],
                                         masked=True, method='first')
    if transform != area_transform:
        raise BuildError('Direction and upstream-area mosaics do not align')
    upstream = np.ma.asarray(upstream).reshape(inputs.shape)
    valid = direction != 247
    factor = {'km2': 1., 'm2': 1e-6, 'ha': .01}[config.area_units]
    area = np.asarray(upstream.filled(np.nan), dtype=np.float32)*factor
    area_valid = ~np.ma.getmaskarray(upstream) & np.isfinite(area) & (area >= 0)
    return direction, area, valid, area_valid, transform


def make_domain(inputs: BasinInputs, config: FixedBasinConfig):
    w, s, e, n = inputs.polygon_geographic.bounds
    res, ox, oy = config.resolution, config.edge_origin_lon, config.edge_origin_lat
    west = ox+math.floor((w-ox)/res)*res
    south = oy+math.floor((s-oy)/res)*res
    east = ox+math.ceil((e-ox)/res)*res
    north = oy+math.ceil((n-oy)/res)*res
    lon = np.round(west+(np.arange(round((east-west)/res))+.5)*res, 10)
    lat = np.round(south+(np.arange(round((north-south)/res))+.5)*res, 10)
    area = np.zeros((lat.size, lon.size))
    fraction = area.copy()
    transformer = Transformer.from_crs(4326, 8857, always_xy=True)
    for r, yy in enumerate(lat):
        for c, xx in enumerate(lon):
            t = np.linspace(-res/2, res/2, 51)
            xs = np.r_[xx+t, np.full(51, xx+res/2), xx+t[::-1], np.full(51, xx-res/2)]
            ys = np.r_[np.full(51, yy-res/2), yy+t, np.full(51, yy+res/2), yy+t[::-1]]
            px, py = transformer.transform(xs, ys)
            cell = Polygon(zip(px, py))
            area[r, c] = cell.area
            ratio = inputs.polygon_equal_area.intersection(cell).area/cell.area
            if not -1e-12 <= ratio <= 1+1e-12:
                raise BuildError('Invalid geometric fraction')
            fraction[r, c] = np.clip(ratio, 0, 1)
    mask = fraction > 1e-12
    represented_area = float(np.sum(area*fraction))
    if abs(represented_area/inputs.polygon_equal_area.area-1) > 1e-8:
        raise BuildError('Geographic grid does not reproduce the official polygon area')
    return dict(lat=lat, lon=lon, area=area, frac=fraction, mask=mask)


def native_pixel_domain(inputs, config, basin, transform, coordinates=None):
    """Assign entire WGS84 native pixels to VIC cells by centre, without clipping.

    The full-cell denominator uses the same centre ownership as the numerator.
    Thus an offset native lattice never creates fractions greater than one and
    parent/station domains share exactly the same physical area convention.
    """
    if inputs.crs != CRS.from_epsg(4326) or transform.b or transform.d:
        raise BuildError('whole_native_pixels requires an unrotated WGS84 native raster')
    if coordinates is None:
        w, s, e, n = inputs.polygon_geographic.bounds
        res, ox, oy = config.resolution, config.edge_origin_lon, config.edge_origin_lat
        west, south = ox+math.floor((w-ox)/res)*res, oy+math.floor((s-oy)/res)*res
        east, north = ox+math.ceil((e-ox)/res)*res, oy+math.ceil((n-oy)/res)*res
        lon = np.round(west+(np.arange(round((east-west)/res))+.5)*res, 10)
        lat = np.round(south+(np.arange(round((north-south)/res))+.5)*res, 10)
    else:
        lat, lon = np.asarray(coordinates['lat']), np.asarray(coordinates['lon'])
        res = config.resolution
        west, south = lon[0]-res/2, lat[0]-res/2
        east, north = lon[-1]+res/2, lat[-1]+res/2
    # Recover the same grid edges from either polygon bounds or saved centres.
    # MERIT centres can lie exactly on a VIC edge; binary roundoff must not
    # assign that pixel differently when a station reuses its parent's grid.
    west, south, east, north = (round(value, 10) for value in (west, south, east, north))
    dx, dy = transform.a, -transform.e
    # Include the full ownership lattice even where the loaded native window
    # covers only part of a coarse cell. Its area needs no invented D8 values.
    native_cols = np.arange(math.floor((west-transform.c)/dx)-2,
                            math.ceil((east-transform.c)/dx)+2)
    native_rows = np.arange(math.floor((transform.f-north)/dy)-2,
                            math.ceil((transform.f-south)/dy)+2)
    xx = np.round(transform.c+(native_cols+.5)*dx, 12)
    yy = np.round(transform.f-(native_rows+.5)*dy, 12)
    coarse_cols = np.floor(np.round((xx-west)/res, 10)).astype(int)
    coarse_rows = np.floor(np.round((yy-south)/res, 10)).astype(int)
    good_cols = (coarse_cols >= 0) & (coarse_cols < len(lon))
    good_rows = (coarse_rows >= 0) & (coarse_rows < len(lat))
    counts = np.bincount(coarse_cols[good_cols], minlength=len(lon))
    geod = Geod(ellps='WGS84')
    pixel_areas = np.array([abs(geod.polygon_area_perimeter(
        [0, dx, dx, 0], [y-dy/2, y-dy/2, y+dy/2, y+dy/2])[0]) for y in yy])
    full_area = np.zeros((len(lat), len(lon)))
    for row, size in zip(coarse_rows[good_rows], pixel_areas[good_rows]):
        full_area[row] += counts*size
    row_pixel_area = dict(zip(native_rows.tolist(), pixel_areas.tolist()))
    if not np.all(np.isfinite(full_area)) or np.any(full_area <= 0):
        raise BuildError('Native lattice does not represent every selected VIC coordinate cell')
    local_area = np.zeros_like(full_area)
    native_x = np.round(transform.c+(np.arange(basin.shape[1])+.5)*dx, 12)
    assigned_cols = np.floor(np.round((native_x-west)/res, 10)).astype(int)
    for r in range(basin.shape[0]):
        selected = np.flatnonzero(basin[r])
        if not len(selected):
            continue
        latitude = round(transform.f-(r+.5)*dy, 12)
        coarse_row = int(np.floor(round((latitude-south)/res, 10)))
        assigned = assigned_cols[selected]
        if not 0 <= coarse_row < len(lat) or np.any((assigned < 0) | (assigned >= len(lon))):
            raise BuildError('Native contributing pixels extend outside the VIC coordinate grid')
        pixel_area = row_pixel_area[r]
        local_area[coarse_row] += np.bincount(assigned, minlength=len(lon))*pixel_area
    fraction = local_area/full_area
    if np.any(fraction < 0) or np.any(fraction > 1):
        raise BuildError('Whole-native-pixel contributing area exceeds its centre-assigned full-cell area')
    return dict(lat=lat, lon=lon, area=full_area, frac=fraction, mask=local_area > 0)
