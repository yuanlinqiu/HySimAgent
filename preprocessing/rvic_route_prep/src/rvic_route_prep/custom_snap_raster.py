"""Read a bounded, paired MERIT Hydro window for custom station snapping."""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
import re

import numpy as np
from pyproj import Geod
import rasterio
from rasterio.crs import CRS
from rasterio.transform import Affine
from rasterio.windows import Window
import shapely
from shapely.affinity import affine_transform

from .utils import BuildError, native_window_bytes


_D8_CODES = (0, 1, 2, 4, 8, 16, 32, 64, 128, 255)
_WGS84 = CRS.from_epsg(4326)
_HALO_PIXELS = 2
_MERIT_TILE_NAME = re.compile(r'([ns])(\d{2})([ew])(\d{3})_(?:dir|upa|dem)\.(?:tif|vrt)')


def _search_bounds(longitude: float, latitude: float, radius: float) -> tuple:
    """Conservatively bound the geodesic circle, without crossing a pole or seam."""
    if (not all(math.isfinite(v) for v in (longitude, latitude, radius))
            or not -180 < longitude < 180 or not -90 < latitude < 90 or radius <= 0):
        raise BuildError('Station snapping requires finite interior WGS84 coordinates and a positive radius')
    geod = Geod(ellps='WGS84')
    pole_distance = min(geod.inv(longitude, latitude, longitude, pole)[2] for pole in (-90, 90))
    if radius >= pole_distance:
        raise BuildError('Polar station snapping windows are not supported')
    azimuth = np.arange(3600, dtype=np.float64) / 10
    longitudes, latitudes, _ = geod.fwd(
        np.full(azimuth.size, longitude), np.full(azimuth.size, latitude),
        azimuth, np.full(azimuth.size, radius))
    longitudes = longitude + (longitudes - longitude + 180) % 360 - 180
    # Bound the distance to an unsampled bearing by its half-step arc length.
    # The minimum WGS84 curvature radius makes this angular padding conservative.
    pad_m = radius * math.radians(.05) * 1.01 + .001
    latitude_pad = math.degrees(pad_m / 6335439.0)
    extreme_latitude = max(abs(float(latitudes.min())), abs(float(latitudes.max()))) + latitude_pad
    if extreme_latitude >= 90:
        raise BuildError('Polar station snapping windows are not supported')
    longitude_pad = latitude_pad / math.cos(math.radians(extreme_latitude))
    bounds = (float(longitudes.min()) - longitude_pad, float(latitudes.min()) - latitude_pad,
              float(longitudes.max()) + longitude_pad, float(latitudes.max()) + latitude_pad)
    if bounds[0] <= -180 or bounds[2] >= 180:
        raise BuildError('Antimeridian-crossing station snapping windows are not supported')
    return bounds


def _files(root: str, pattern: str, *, merit_bounds=None) -> list[Path]:
    root = Path(root).expanduser().resolve()
    if Path(pattern).is_absolute() or '..' in Path(pattern).parts:
        raise BuildError('Raster patterns must remain within the registered input directory')
    paths = [root] if root.is_file() else root.glob(pattern)
    files = sorted(p for p, _ in merit_tile_candidates(paths, merit_bounds) if p.is_file())
    if not files:
        raise BuildError(f'No input rasters matching {pattern!r}: {root}')
    resolved = [path.resolve() for path in files]
    if len(resolved) != len(set(resolved)):
        raise BuildError(f'Duplicate raster paths in input inventory: {root}')
    return resolved


def _nodata_json(value):
    if value is None or math.isfinite(value):
        return value
    return str(value)


def check_upa_provenance(path, provenance):
    """Original MERIT Hydro tiles can omit the project-specific provenance tag."""
    if provenance is not None and provenance.strip().casefold() != 'official':
        raise BuildError(f'Expected official MERIT Hydro upa, but {path} declares area_provenance={provenance!r}')


def _header(path: Path, dataset) -> dict:
    stat = path.stat()
    return dict(path=str(path), size_bytes=stat.st_size, mtime_ns=stat.st_mtime_ns,
                transform=list(dataset.transform)[:6], width=dataset.width,
                height=dataset.height, crs=dataset.crs.to_string() if dataset.crs else None,
                count=dataset.count, dtype=dataset.dtypes[0], nodata=_nodata_json(dataset.nodata),
                area_provenance=dataset.tags().get('area_provenance'))


def merit_tile_candidates(paths, bounds):
    """Exclude distant standard MERIT tiles before opening their GeoTIFF or VRT."""
    for path in paths:
        nominal = None
        match = _MERIT_TILE_NAME.fullmatch(path.name) if bounds is not None else None
        if match:
            south = int(match[2]) * (1 if match[1] == 'n' else -1)
            west = int(match[4]) * (1 if match[3] == 'e' else -1)
            nominal = (west, south, west+5, south+5)
            # MERIT Hydro and DEM differ by half a native pixel at tile edges.
            if not _intersects((west-.001, south-.001, west+5+.001, south+5+.001), bounds):
                continue
        yield path, nominal


def check_merit_tile_geometry(dataset, nominal):
    if nominal is not None and (dataset.height != 6000 or dataset.width != 6000 or
            any(abs(actual-expected) > .0011 for actual, expected in zip(dataset.bounds, nominal))):
        raise BuildError(f'Standard MERIT tile name and raster geometry disagree: {dataset.name}')


def _inventory(paths, *, merit_bounds=None) -> list[dict]:
    headers = []
    for path, nominal in merit_tile_candidates(paths, merit_bounds):
        path = path.resolve()
        with rasterio.open(path) as dataset:
            if dataset.crs != _WGS84:
                raise BuildError(f'Station snapping requires WGS84 EPSG:4326 rasters: {path}')
            transform = dataset.transform
            if (not all(math.isfinite(v) for v in transform) or transform.b or transform.d
                    or transform.a <= 0 or transform.e >= 0):
                raise BuildError(f'Native raster must be north-up without rotation: {path}')
            if dataset.count != 1 or dataset.width <= 0 or dataset.height <= 0:
                raise BuildError(f'Expected a nonempty one-band raster: {path}')
            check_merit_tile_geometry(dataset, nominal)
            if nominal is not None and not _intersects(dataset.bounds, merit_bounds):
                continue
            header = _header(path, dataset)
            header['bounds'] = list(dataset.bounds)
            headers.append(header)
    return headers


def _intersects(first, second) -> bool:
    return max(first[0], second[0]) < min(first[2], second[2]) and max(first[1], second[1]) < min(first[3], second[3])


def _area_headers(source, bounds):
    paths = _files(source['upstream_area'], source.get('upstream_area_pattern', '**/*.tif'), merit_bounds=bounds)
    return _inventory(paths, merit_bounds=bounds)


def _select(headers: list[dict], reference: Affine, bounds: tuple, shape: tuple, key: str,
            *, required_geometry=None) -> list[dict]:
    chosen = []
    rectangles = []
    left, _, _, top = bounds
    height, width = shape
    dx, dy = reference.a, -reference.e
    covered_pixels = 0
    for header in headers:
        if not _intersects(header['bounds'], bounds):
            continue
        if key == 'upstream_area':
            check_upa_provenance(header['path'], header['area_provenance'])
        transform = Affine(*header['transform'])
        offsets = ((transform.c - reference.c) / dx, (transform.f - reference.f) / dy)
        if (not np.allclose([transform.a, transform.e], [dx, -dy], rtol=1e-10, atol=0)
                or not np.allclose(offsets, np.rint(offsets), rtol=0, atol=1e-6)):
            raise BuildError(f'Raster does not share the native pixel lattice: {header["path"]}')
        tile_col = round((transform.c - left) / dx)
        tile_row = round((top - transform.f) / dy)
        c0, r0 = max(0, tile_col), max(0, tile_row)
        c1, r1 = min(width, tile_col + header['width']), min(height, tile_row + header['height'])
        rectangle = (c0, r0, c1, r1)
        for previous in rectangles:
            if _intersects(previous, rectangle):
                raise BuildError(f'Overlapping {key} source tiles are ambiguous: {header["path"]}')
        rectangles.append(rectangle)
        covered_pixels += (c1 - c0) * (r1 - r0)
        item = dict(header)
        item['read_window'] = [c0 - tile_col, r0 - tile_row, c1 - c0, r1 - r0]
        item['destination_window'] = [c0, r0, c1 - c0, r1 - r0]
        chosen.append(item)
    if covered_pixels != height * width:
        if required_geometry is None:
            raise BuildError(f'{key} tiles do not cover the complete snapping window and two-pixel halo')
        # Only native basin assembly may exclude irrelevant missing corners of its bounding rectangle; snapping and delineation still require full-window coverage by default.
        if required_geometry.is_empty or not required_geometry.is_valid:
            raise BuildError('Native coverage requires a nonempty valid buffered basin')
        required_pixels = affine_transform(required_geometry, [1/dx, 0, 0, -1/dy, -left/dx, top/dy])
        window = shapely.box(0, 0, width, height)
        if not window.covers(required_pixels):
            raise BuildError('Required buffered basin extends outside the native window')
        uncovered = window.difference(shapely.union_all([shapely.box(*rectangle) for rectangle in rectangles]))
        # Expand by one pixel in integer grid coordinates, rejecting even touching cells; use the grid-alignment tolerance for small numerical margins.
        if uncovered.buffer(1 + 1e-6, join_style=2).intersects(required_pixels):
            raise BuildError(f'{key} tiles do not cover the required buffered MERIT basin and one-pixel halo')
    return chosen


def _verify_header(path: Path, dataset, expected: dict):
    actual = _header(path, dataset)
    if any(actual[key] != expected[key] for key in actual):
        raise BuildError(f'Source raster changed while reading the snapping window: {path}')


def _read_layer(selected: list[dict], shape: tuple, key: str, area_factor: float) -> tuple:
    direction_layer = key == 'direction'
    result = np.zeros(shape, dtype=np.uint8 if direction_layer else np.float64)
    valid = np.zeros(shape, dtype=bool)
    nodata_pixels = invalid_pixels = encoded_undefined_pixels = 0
    for item in selected:
        path = Path(item['path'])
        with rasterio.open(path) as dataset:
            _verify_header(path, dataset, item)
            raw = dataset.read(1, window=Window(*item['read_window']), masked=True)
            _verify_header(path, dataset, item)
        mask = np.ma.getmaskarray(raw)
        data = np.asarray(raw.data)
        if data.dtype.kind not in 'iuf':
            raise BuildError(f'Expected real numeric {key} values: {path}')
        unmasked = ~mask
        nodata_pixels += int(mask.sum())
        # Hash the same C-order bytes without allocating a second full raster.
        item['data_sha256'] = hashlib.sha256(memoryview(np.ascontiguousarray(data))).hexdigest()
        item['mask_sha256'] = hashlib.sha256(memoryview(np.ascontiguousarray(mask))).hexdigest()
        item['read_dtype'] = data.dtype.str
        item['read_nodata_pixels'] = int(mask.sum())
        col, row, width, height = item['destination_window']
        target = np.s_[row:row + height, col:col + width]
        if direction_layer:
            # Official MERIT Hydro stores one-byte D8 codes: 0 is a river
            # mouth, -1/255 an inland depression and -9/247 undefined ocean.
            # GeoTIFFs may omit the nodata tag. Preserve the raw bytes/mask
            # hashes above; reinterpret signed bytes only for actual int8.
            # https://global-hydrodynamics.github.io/MERIT_Hydro/#flow-direction-local-drainage-direction
            if data.dtype == np.dtype('int8'):
                encoded = data.view(np.uint8)
                item['direction_encoding'] = 'MERIT_Hydro_signed_byte_reinterpreted_as_uint8'
            else:
                encoded = data
                item['direction_encoding'] = 'explicit_ArcGIS_D8_codes'
            undefined = (unmasked & (encoded == 247) if data.dtype in (np.dtype('int8'), np.dtype('uint8'))
                         else np.zeros(data.shape, dtype=bool))
            supported = unmasked & ~undefined
            bad = supported & ~np.isin(encoded, _D8_CODES)
            if bad.any():
                raise BuildError(f'Invalid raw ArcGIS D8 code before uint8 conversion: {path}; '
                                 f'{int(bad.sum())} pixels, first value {data[bad][0]!r}')
            values = np.where(supported, encoded, 0).astype(np.uint8)
            item['read_encoded_undefined_pixels'] = int(undefined.sum())
            item['encoded_undefined_policy'] = 'MERIT_Hydro_byte_247_is_unknown_D8_even_without_nodata_tag'
            encoded_undefined_pixels += int(undefined.sum())
            result[target] = values
        else:
            values = result[target]
            with np.errstate(over='ignore', invalid='ignore'):
                np.multiply(data, area_factor, out=values, dtype=np.float64)
            supported = unmasked & np.isfinite(values) & (values > 0)
            invalid_pixels += int((unmasked & ~supported).sum())
            values[~supported] = 0
        valid[target] = supported
        item['read_valid_pixels'] = int(supported.sum())
    counts = dict(valid_pixels=int(valid.sum()), nodata_pixels=nodata_pixels,
                  invalid_value_pixels=invalid_pixels)
    if direction_layer:
        counts['encoded_undefined_pixels'] = encoded_undefined_pixels
    return result, valid, counts


def load_snap_window(request: dict) -> dict:
    """Read only the search circle bounding box and a two-native-pixel halo.

    Every selected source uses one WGS84 north-up native lattice. Missing tile
    coverage and ambiguous overlaps fail before array allocation; raster nodata
    remains represented by separate direction/area validity masks.
    """
    station, source, delineation = (request[key] for key in ('station', 'source', 'delineation'))
    search = _search_bounds(station['longitude'], station['latitude'], delineation['snap_radius_m'])
    try:
        inventories = {'direction': _inventory(_files(source['direction'], source.get('direction_pattern', '**/*.tif')))}
        reference_header = next((header for header in inventories['direction']
                                 if _intersects(header['bounds'], search)), None)
        if reference_header is None:
            raise BuildError('No direction raster covers the station snapping search area')
        reference = Affine(*reference_header['transform'])
        dx, dy = reference.a, -reference.e
        first_col = math.floor((search[0] - reference.c) / dx) - _HALO_PIXELS
        last_col = math.ceil((search[2] - reference.c) / dx) + _HALO_PIXELS
        first_row = math.floor((reference.f - search[3]) / dy) - _HALO_PIXELS
        last_row = math.ceil((reference.f - search[1]) / dy) + _HALO_PIXELS
        shape = (last_row - first_row, last_col - first_col)
        pixels = shape[0] * shape[1]
        native_window_bytes(pixels, delineation['max_native_pixels'], delineation.get('max_memory_gb', 16),
                            'Snapping window')
        transform = reference * Affine.translation(first_col, first_row)
        bounds = (transform.c, transform.f - shape[0] * dy,
                  transform.c + shape[1] * dx, transform.f)
        if bounds[0] <= -180 or bounds[2] >= 180 or bounds[1] <= -90 or bounds[3] >= 90:
            raise BuildError('Polar or antimeridian snapping windows including their halo are not supported')
        study = delineation['study_bounds']
        tolerance = min(dx, dy) * 1e-6
        if (bounds[0] < study[0] - tolerance or bounds[1] < study[1] - tolerance
                or bounds[2] > study[2] + tolerance or bounds[3] > study[3] + tolerance):
            raise BuildError('delineation.study_bounds must contain the full snapping window and two-pixel halo')
        inventories['upstream_area'] = _area_headers(source, bounds)
        layers = {key: _select(headers, reference, bounds, shape, key)
                  for key, headers in inventories.items()}
        if set(item['path'] for item in layers['direction']) & set(item['path'] for item in layers['upstream_area']):
            raise BuildError('Direction and upstream area must use distinct source rasters')
        area_factor = {'km2': 1., 'm2': 1e-6, 'ha': .01}.get(source['area_units'])
        if area_factor is None:
            raise BuildError('Unsupported upstream area units')
        direction, valid, direction_counts = _read_layer(layers['direction'], shape, 'direction', area_factor)
        area, area_valid, area_counts = _read_layer(layers['upstream_area'], shape, 'upstream_area', area_factor)
        # Recheck every selected source after both layers have been read.
        for selected in layers.values():
            for item in selected:
                path = Path(item['path'])
                with rasterio.open(path) as dataset:
                    _verify_header(path, dataset, item)
    except (OSError, rasterio.errors.RasterioError) as exc:
        raise BuildError(f'Cannot read paired station snapping rasters: {exc}') from exc
    metadata = dict(
        crs=_WGS84.to_string(), no_resampling=True, area_units='km2', source_area_units=source['area_units'],
        search=dict(geodesic_bbox=list(search), halo_native_pixels=_HALO_PIXELS,
                    circle_sample_step_degrees=.1, bounding_method='sampled_WGS84_geodesic_circle_with_conservative_padding'),
        window=dict(bounds=list(bounds), shape=list(shape), transform=list(transform)[:6], pixels=pixels),
        layers=layers, counts=dict(direction=direction_counts, upstream_area=area_counts,
                                  paired_valid_pixels=int((valid & area_valid).sum())),
        fingerprint_scope='selected_file_metadata_and_raw_window_data_and_masks')
    return dict(direction=direction, area=area, valid=valid, area_valid=area_valid,
                transform=transform, crs=_WGS84, metadata=metadata)


def load_study_window(request: dict, *, direction_only: bool = False, reach_bounds=None) -> dict:
    """Read complete native pixels wholly inside the explicit study bounds.

    Bounds are aligned inward; no halo or automatic expansion is applied. The
    caller must reject a catchment touching the resulting window boundary.
    Inventory, pairing, raw-value checks and window fingerprints use the same
    implementation as station snapping, without resampling either source.
    """
    source, policy = request['source'], request['delineation']
    study = tuple(policy['study_bounds'])
    if (len(study) != 4 or not all(math.isfinite(v) for v in study)
            or not -180 <= study[0] < study[2] <= 180
            or not -90 < study[1] < study[3] < 90):
        raise BuildError('Delineation requires finite nonpolar WGS84 study_bounds without antimeridian crossing')
    budget = policy['max_native_pixels']
    if not isinstance(budget, int) or isinstance(budget, bool) or budget <= 0:
        raise BuildError('Delineation max_native_pixels must be a positive integer')

    def aligned_index(value, rounding):
        nearest = round(value)
        return nearest if abs(value - nearest) <= 1e-7 else rounding(value)

    try:
        inventories = {'direction': _inventory(_files(source['direction'], source.get('direction_pattern', '**/*.tif')))}
        reference_header = next((header for header in inventories['direction']
                                 if _intersects(header['bounds'], study)), None)
        if reference_header is None:
            raise BuildError('No direction raster covers delineation.study_bounds')
        reference = Affine(*reference_header['transform'])
        dx, dy = reference.a, -reference.e
        first_col = aligned_index((study[0] - reference.c) / dx, math.ceil)
        last_col = aligned_index((study[2] - reference.c) / dx, math.floor)
        first_row = aligned_index((reference.f - study[3]) / dy, math.ceil)
        last_row = aligned_index((reference.f - study[1]) / dy, math.floor)
        if reach_bounds is not None:
            west, south, east, north = reach_bounds
            if not (study[0] <= west <= east <= study[2] and study[1] <= south <= north <= study[3]):
                raise BuildError('Selected MERIT reach extends outside the native study bounds')
            first_col = max(first_col, math.floor((west-reference.c)/dx) - _HALO_PIXELS)
            last_col = min(last_col, math.floor((east-reference.c)/dx) + 1 + _HALO_PIXELS)
            first_row = max(first_row, math.floor((reference.f-north)/dy) - _HALO_PIXELS)
            last_row = min(last_row, math.floor((reference.f-south)/dy) + 1 + _HALO_PIXELS)
        shape = (last_row - first_row, last_col - first_col)
        if min(shape) <= 0:
            raise BuildError('Delineation study_bounds contain no complete native pixels')
        pixels = shape[0] * shape[1]
        native_window_bytes(pixels, budget, policy.get('max_memory_gb', 16), 'Delineation window')
        transform = reference * Affine.translation(first_col, first_row)
        bounds = (transform.c, transform.f - shape[0] * dy,
                  transform.c + shape[1] * dx, transform.f)
        if not direction_only:
            inventories['upstream_area'] = _area_headers(source, bounds)
        layers = {key: _select(headers, reference, bounds, shape, key)
                  for key, headers in inventories.items()}
        if not direction_only and set(item['path'] for item in layers['direction']) & set(item['path'] for item in layers['upstream_area']):
            raise BuildError('Direction and upstream area must use distinct source rasters')
        area_factor = 1. if direction_only else {'km2': 1., 'm2': 1e-6, 'ha': .01}.get(source['area_units'])
        if area_factor is None:
            raise BuildError('Unsupported upstream area units')
        direction, valid, direction_counts = _read_layer(layers['direction'], shape, 'direction', area_factor)
        area = area_valid = area_counts = None
        if not direction_only:
            area, area_valid, area_counts = _read_layer(layers['upstream_area'], shape, 'upstream_area', area_factor)
        for selected in layers.values():
            for item in selected:
                path = Path(item['path'])
                with rasterio.open(path) as dataset:
                    _verify_header(path, dataset, item)
    except (OSError, rasterio.errors.RasterioError) as exc:
        raise BuildError(f'Cannot read paired station delineation rasters: {exc}') from exc
    metadata = dict(crs=_WGS84.to_string(), no_resampling=True, area_units='km2',
        source_area_units=None if direction_only else source['area_units'], requested_study_bounds=list(study),
        alignment='complete_native_pixels_inside_study_bounds', halo_native_pixels=0,
        window=dict(bounds=list(bounds), shape=list(shape), transform=list(transform)[:6], pixels=pixels),
        layers=layers, counts=dict(direction=direction_counts, upstream_area=area_counts,
                                  paired_valid_pixels=None if direction_only else int((valid & area_valid).sum())),
        fingerprint_scope='selected_file_metadata_and_raw_window_data_and_masks')
    if reach_bounds is not None:
        metadata['requested_reach_bounds'] = list(reach_bounds)
    return dict(direction=direction, area=area, valid=valid, area_valid=area_valid,
                transform=transform, crs=_WGS84, metadata=metadata)
