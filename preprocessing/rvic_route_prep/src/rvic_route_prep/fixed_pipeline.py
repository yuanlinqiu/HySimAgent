"""Isolated fixed-basin build lifecycle and artifact validation."""
from __future__ import annotations

import csv
from datetime import datetime, timezone
import importlib.metadata
import json
import logging
import os
from pathlib import Path
import platform
import shutil

from netCDF4 import Dataset
import numpy as np
from pyproj import Geod
from shapely.geometry import mapping

from . import __version__
from .basin_inputs import inventory_basin, make_domain, read_native
from .fixed_config import FixedBasinConfig
from .native_graph import ARCGIS_SOUTH_UP, build_native_graph
from .utils import BuildError, _sha256, write_json

LOG = logging.getLogger(__name__)


def _utc():
    return datetime.now(timezone.utc).isoformat()


def _write_domain(path, domain, config, basis='published_vector_polygon'):
    tmp = path.with_suffix('.partial.nc')
    with Dataset(tmp, 'w') as nc:
        _coordinates(nc, domain)
        for name, dtype, units in [('area', 'f8', 'm2'), ('frac', 'f8', '1'), ('mask', 'i1', '1')]:
            variable = nc.createVariable(name, dtype, ('lat', 'lon'), zlib=True)
            variable[:] = domain[name]
            variable.units = units
        nc.title = ('Fractional geographic domain from an accepted native D8 footprint'
                    if config.outlet_mode == 'native_pixel' and config.outlet_boundary_mode == 'exact_footprint' else
                    'Fractional geographic domain from a published complete basin')
        nc.source_boundary = str(config.boundary)
        nc.source_basin_id = config.boundary_id or config.case_id
        nc.crs = 'EPSG:4326'
        nc.area_method = 'EPSG:8857 equal-area intersections with densified geographic cell edges'
        if config.area_method == 'whole_native_pixels' and basis != 'published_vector_polygon':
            nc.area_method = 'whole_native_pixels'
            nc.area_definition = ('WGS84 ellipsoid area of all full native pixels whose centres belong to '
                                  'each VIC cell; nominal coordinate-cell edges may cut native pixels')
            nc.fraction_definition = 'Contributing native-pixel area divided by all centre-assigned native-pixel area'
        nc.domain_basis = ('D8_derived_footprint_self_consistency'
                           if config.outlet_mode == 'native_pixel' and config.outlet_boundary_mode == 'exact_footprint'
                           and basis == 'published_vector_polygon' else basis)
        if config.outlet_mode == 'native_pixel' and config.outlet_boundary_mode == 'exact_footprint':
            nc.independent_boundary_validation = 'not_evaluated'
    os.replace(tmp, path)


def _coordinates(nc, domain):
    for name, units in [('lat', 'degrees_north'), ('lon', 'degrees_east')]:
        nc.createDimension(name, len(domain[name]))
        v = nc.createVariable(name, 'f8', (name,))
        v[:] = domain[name]
        v.units = units


def _write_routing(path, domain, products, config):
    tmp = path.with_suffix('.partial.nc')
    with Dataset(tmp, 'w') as nc:
        _coordinates(nc, domain)
        for name, data, dtype, units, fill in [
            ('flow_direction', products.direction, 'u1', '1', 247),
            ('flow_distance', products.distance, 'f8', 'm', -9999.),
            ('source_area', products.source_area, 'f8', 'km2', -9999.),
            ('original_upstream_area', products.original_area, 'f8', 'km2', -9999.),
            ('mask', domain['mask'].astype(np.int32), 'i4', '1', 0),
        ]:
            v = nc.createVariable(name, dtype, ('lat', 'lon'), fill_value=fill, zlib=True)
            v[:] = np.where(domain['mask'], data, fill)
            v.units = units
        nc['flow_direction'].long_name = 'ArcGIS D8 flow direction'
        nc['flow_direction'].encoding = 'arcgis'
        nc['flow_distance'].long_name = 'WGS84 distance between downstream coarse-cell centres; virtual neighbour at outlet'
        nc['source_area'].long_name = 'Accumulated geographic domain area times fraction'
        nc['original_upstream_area'].long_name = (
            'Companion native upstream area at the selected boundary pixel' if config.outlet_mode == 'native_pixel'
            else 'Published native upstream area at the selected boundary pixel')
        nc['mask'].long_name = 'Drainage basin identifier'
        nc.method = 'native_basin_crossings; not PyFlwDir IHU'
        nc.source_dataset = config.dataset
        nc.source_version = config.source_version
        nc.source_basin_id = config.boundary_id or config.case_id
        nc.flow_distance_method = 'coarse_cell_centres'
        nc.terminal_length_direction = products.routing_report['terminal_length_direction']['direction_code']
        nc.terminal_length_note = 'Terminal D8 remains zero; distance uses one virtual coarse neighbour oriented by the native outlet step'
    os.replace(tmp, path)


def _source_paths(config, inputs):
    paths = {config.config_path, config.boundary, *inputs.direction_files, *inputs.area_files}
    if config.outlet_mode == 'vector_reach':
        paths.add(config.outlet_reach)
        if config.outlet_reach.suffix.lower() == '.shp':
            paths.update(p for p in config.outlet_reach.parent.glob(config.outlet_reach.stem+'.*')
                         if p.suffix.lower() in ('.shx', '.dbf', '.prj', '.cpg'))
    if config.boundary.suffix.lower() == '.shp':
        paths.update(p for p in config.boundary.parent.glob(config.boundary.stem+'.*')
                     if p.suffix.lower() in ('.shx', '.dbf', '.prj', '.cpg'))
    return sorted(paths)


def build_fixed(config: FixedBasinConfig) -> dict:
    if config.run_dir.exists():
        raise BuildError(f'Run directory already exists: {config.run_dir}; choose a new case.run_id')
    inputs = inventory_basin(config)
    initial_stats = {p: (p.stat().st_size, p.stat().st_mtime_ns) for p in _source_paths(config, inputs)}
    # Atomic mkdir also prevents two simultaneous jobs from claiming this run.
    config.run_dir.mkdir(parents=True, exist_ok=False)
    run = config.run_dir
    (run/'reports').mkdir()
    (run/'inputs').mkdir()
    (run/'outputs').mkdir()
    manifest = dict(status='building', started_utc=_utc(), method='native_basin_crossings',
                    config=config.as_dict(), config_fingerprint=config.fingerprint(),
                    package_version=__version__, inventory=inputs.metadata)
    write_json(run/'manifest.json', manifest)
    try:
        shutil.copyfile(config.config_path, run/'inputs/source_config.ini')
        write_json(run/'inputs/basin.geojson', dict(type='FeatureCollection', features=[
            dict(type='Feature', properties={'basin_id': config.boundary_id or config.case_id},
                 geometry=mapping(inputs.polygon_geographic))]))
        domain = make_domain(inputs, config)
        original_area = float(np.sum(domain['area']*domain['frac'])/1e6)
        # Preserve full polygon-derived geometry even if an explicit tolerance
        # later permits omission of cells with no native representative.
        _write_domain(run/'outputs/domain_polygon.nc', domain, config)
        products = build_native_graph(inputs, domain, config)
        _write_domain(run/'outputs/domain.nc', domain, config,
                      products.native_report.get('domain_basis', 'published_vector_polygon'))
        if products.native_artifacts is not None:
            import rasterio
            artifacts = products.native_artifacts
            for name, data, nodata in [('native_upstream_mask.tif', artifacts['mask'].astype('uint8'), 0),
                                       ('native_routing_d8.tif', artifacts['direction'], 247)]:
                with rasterio.open(run/'outputs'/name, 'w', driver='GTiff', height=data.shape[0],
                                   width=data.shape[1], count=1, dtype='uint8', nodata=nodata,
                                   crs=artifacts['crs'], transform=artifacts['transform'], compress='DEFLATE') as dst:
                    dst.write(data, 1)
            write_json(run/'outputs/native_upstream.geojson', dict(type='FeatureCollection', features=[
                dict(type='Feature', properties={'basin_id': config.boundary_id, 'basis': 'D8_pixel_footprints'},
                     geometry=mapping(artifacts['footprint']))]))
            write_json(run/'reports/outlet_candidates.json', artifacts['outlet_candidates'])
        _write_routing(run/'outputs/rout_params.nc', domain, products, config)
        write_json(run/'reports/native_validation.json', products.native_report)
        write_json(run/'outputs/routing_diagnostics.json', products.routing_report)
        write_json(run/'outputs/river_segments.geojson', dict(type='FeatureCollection', features=products.river_lines))
        report = json.loads((run/'outputs/routing_diagnostics.json').read_text())
        with Dataset(run/'outputs/domain.nc') as nc:
            row, col = divmod(report['root'], len(nc.dimensions['lon']))
            outlet_lon = float(nc['lon'][col])
            outlet_lat = float(nc['lat'][row])
        with (run/'inputs/Station.csv').open('w', newline='', encoding='utf-8') as stream:
            writer = csv.writer(stream)
            writer.writerow(['lons', 'lats', 'names', 'expected_area_km2'])
            writer.writerow([outlet_lon, outlet_lat, config.case_id+'_OUTLET',
                             report['grid_fractional_area_km2']])
        manifest['domain'] = dict(shape=list(domain['mask'].shape), active_cells=int(domain['mask'].sum()),
                                  resolution_degrees=.1, polygon_area_km2=original_area,
                                  retained_area_km2=float(np.sum(domain['area']*domain['frac'])/1e6))
        manifest['sources'] = []
        for p, stat in initial_stats.items():
            if (p.stat().st_size, p.stat().st_mtime_ns) != stat:
                raise BuildError(f'Input changed during build: {p}')
            manifest['sources'].append(dict(path=str(p), size_bytes=stat[0], mtime_ns=stat[1],
                                           sha256=_sha256(p) if config.recheck_products else None))
        manifest['software'] = {'python': platform.python_version()}
        for package in ('numpy', 'rasterio', 'pyflwdir', 'pyproj', 'shapely', 'pyogrio', 'networkx', 'netCDF4'):
            manifest['software'][package] = importlib.metadata.version(package)
        manifest['implementation_sha256'] = {p.name: _sha256(p) for p in Path(__file__).parent.glob('*.py')}
        paths = [*sorted((run/'outputs').glob('*')), run/'inputs/Station.csv', run/'inputs/basin.geojson',
                 run/'inputs/source_config.ini', run/'reports/native_validation.json']
        if products.native_artifacts is not None:
            paths.append(run/'reports/outlet_candidates.json')
        manifest['artifacts'] = {str(p.relative_to(run)): _sha256(p) if config.recheck_products else None for p in paths}
        if not config.recheck_products:
            manifest['artifact_metadata'] = {str(p.relative_to(run)): {'size': p.stat().st_size,
                                                                      'mtime_ns': p.stat().st_mtime_ns} for p in paths}
        manifest['status'] = 'built'
        write_json(run/'manifest.json', manifest)
        validation = (validate_fixed(config) if config.recheck_products else
                      {'status': 'complete', 'active_cells': int(domain['mask'].sum())})
        if not config.recheck_products:
            write_json(run/'reports/build_report.json', validation)
        if config.recheck_products and validation['status'] != 'passed':
            raise BuildError(f'Built artifacts failed validation: {validation["issues"]}')
        if config.plots:
            from .fixed_plot import plot_run
            plot_run(run)
        manifest['status'] = 'validated' if config.recheck_products else 'built'
        manifest['completed_utc'] = _utc()
        write_json(run/'manifest.json', manifest)
        return manifest
    except Exception as exc:
        if hasattr(exc, 'outlet_candidate_report'):
            write_json(run/'reports/outlet_candidates.json', exc.outlet_candidate_report)
            manifest['outlet_candidate_report'] = 'reports/outlet_candidates.json'
        if hasattr(exc, 'native_nodata_report'):
            write_json(run/'reports/native_nodata.json', exc.native_nodata_report)
            manifest['native_nodata_report'] = 'reports/native_nodata.json'
        manifest.update(status='failed', failed_utc=_utc(), error=str(exc))
        write_json(run/'manifest.json', manifest)
        raise


def check_manifest(config: FixedBasinConfig) -> dict:
    path = config.run_dir/'manifest.json'
    if not path.is_file():
        raise BuildError(f'Build manifest not found: {path}')
    manifest = json.loads(path.read_text())
    if manifest['config_fingerprint'] != config.fingerprint():
        raise BuildError('Configuration differs from the build manifest; use the same configuration or a new run')
    if manifest['status'] not in ('built', 'validated', 'parameters_validated', 'parameters_generated'):
        raise BuildError(f'Run is not a completed build: {manifest["status"]}')
    for relative, expected in manifest['artifacts'].items():
        path = config.run_dir/relative
        if expected is None:
            record = manifest.get('artifact_metadata', {}).get(relative)
            changed = not record or not path.is_file() or {'size': path.stat().st_size,
                       'mtime_ns': path.stat().st_mtime_ns} != record
        else:
            changed = not path.is_file() or _sha256(path) != expected
        if changed:
            raise BuildError(f'Artifact missing or changed after build: {path}')
    return manifest


def validate_fixed(config: FixedBasinConfig) -> dict:
    manifest = check_manifest(config)
    run = config.run_dir
    issues = []
    def require(condition, message):
        if not condition:
            issues.append(message)
    with Dataset(run/'outputs/domain.nc') as d:
        lat, lon = np.asarray(d['lat'][:]), np.asarray(d['lon'][:])
        mask = np.asarray(d['mask'][:]) > 0
        area, frac = np.asarray(d['area'][:]), np.asarray(d['frac'][:])
    require(mask.any() and mask.shape == (len(lat), len(lon)), 'Invalid domain shape/mask')
    for coord in (lat, lon):
        require(np.isfinite(coord).all() and np.allclose(np.diff(coord), .1, rtol=0, atol=1e-8), 'Invalid 0.1 degree coordinates')
    require(np.all(np.isfinite(area)) and np.all(area > 0), 'Invalid cell areas')
    require(np.all(np.isfinite(frac)) and np.all((frac >= 0) & (frac <= 1)), 'Invalid fractions')
    with Dataset(run/'outputs/rout_params.nc') as d:
        require(np.array_equal(d['lat'][:], lat) and np.array_equal(d['lon'][:], lon), 'Routing coordinates differ from domain')
        require(np.array_equal(np.ma.asarray(d['mask'][:]).filled(0) > 0, mask), 'Routing mask differs from domain')
        direction = np.ma.asarray(d['flow_direction'][:]).filled(247)
        distance = np.ma.asarray(d['flow_distance'][:]).filled(-9999)
        upstream = np.ma.asarray(d['source_area'][:]).filled(-9999)
        require(d['flow_distance'].units == 'm' and d['source_area'].units == 'km2', 'Invalid routing units')
        require(getattr(d, 'flow_distance_method', '') == 'coarse_cell_centres', 'Unexpected flow-distance method')
        terminal_direction = int(getattr(d, 'terminal_length_direction', 0))
    require(np.isfinite(distance[mask]).all() and np.all(distance[mask] > 0), 'Nonpositive/nonfinite RVIC river length (including outlet)')
    rows, cols = mask.shape
    offsets = {code: delta for delta, code in ARCGIS_SOUTH_UP.items()}
    downstream = {}
    roots = []
    for r, c in zip(*np.where(mask)):
        i, code = int(r*cols+c), int(direction[r, c])
        if code == 0:
            roots.append(i)
            downstream[i] = i
        elif code in offsets:
            dr, dc = offsets[code]
            rr, cc = r+dr, c+dc
            if 0 <= rr < rows and 0 <= cc < cols and mask[rr, cc]:
                downstream[i] = int(rr*cols+cc)
            else:
                issues.append(f'Cell {i} flows outside the active basin')
        else:
            issues.append(f'Cell {i} has invalid D8 code {code}')
    require(len(roots) == 1, 'Expected exactly one terminal')
    require(terminal_direction in offsets, 'Missing/invalid native-derived outlet length direction')
    accumulation = np.zeros(mask.size)
    local = (area*frac).ravel()/1e6
    if not issues:
        geod = Geod(ellps='WGS84')
        expected_distance = np.zeros(mask.size)
        for i in np.flatnonzero(mask):
            r, c = divmod(int(i), cols)
            if i == roots[0]:
                dr, dc = offsets[terminal_direction]
                target_lon, target_lat = lon[c]+dc*.1, lat[r]+dr*.1
            else:
                rr, cc = divmod(downstream[int(i)], cols)
                target_lon, target_lat = lon[cc], lat[rr]
            _, _, expected_distance[i] = geod.inv(float(lon[c]), float(lat[r]), float(target_lon), float(target_lat))
        require(np.allclose(expected_distance[mask.ravel()], distance[mask], rtol=1e-10, atol=1e-6),
                'Flow distances do not match downstream coarse-cell centres / virtual outlet neighbour')
        for i in np.flatnonzero(mask):
            current, seen = int(i), set()
            while True:
                if current in seen:
                    issues.append(f'Cycle reachable from {i}')
                    break
                seen.add(current)
                accumulation[current] += local[i]
                if current == roots[0]:
                    break
                current = downstream[current]
        require(np.allclose(accumulation[mask.ravel()], upstream[mask], rtol=1e-10, atol=1e-8), 'Accumulated source_area does not match domain fractions')
    native = json.loads((run/'reports/native_validation.json').read_text())
    require(native['polygon_d8_iou'] >= config.minimum_polygon_iou, 'Native polygon/D8 overlap below threshold')
    if config.outlet_mode in ('vector_reach', 'native_pixel'):
        import pyflwdir
        import rasterio
        with rasterio.open(run/'outputs/native_routing_d8.tif') as src:
            native_direction = src.read(1)
            native_transform, native_crs = src.transform, src.crs
            native_flow = pyflwdir.from_array(native_direction, ftype='d8', transform=src.transform,
                                            latlon=src.crs.is_geographic)
        with rasterio.open(run/'outputs/native_upstream_mask.tif') as src:
            native_mask = src.read(1) > 0
        terminal = native['terminal_native_index']
        require(np.array_equal(native_direction != 247, native_mask), 'Native routing copy differs from upstream mask')
        require(native_direction.ravel()[terminal] == 0, 'Specified native outlet was not truncated')
        require(np.array_equal(native_flow.basins(idxs=np.array([terminal])) > 0, native_mask)
                and np.all(native_flow.rank[native_mask] >= 0), 'Retained native pixels do not all reach the specified outlet')
        require(native['outlet_selection']['status'] == 'passed', 'Outlet candidate selection did not pass')
        require(native['relative_area_error'] <= config.maximum_area_error,
                'Native upstream area differs from the comparison polygon')
        require(config.minimum_uparea_ratio <= native['supplied_to_d8_area_ratio'] <= config.maximum_uparea_ratio,
                'Companion upstream area differs from the retained D8 range')
        candidate = native['outlet_selection']['selected']
        if config.outlet_mode == 'vector_reach':
            require(candidate['on_corresponding_reach'] and candidate['downstream_endpoint_offset_m'] <= config.outlet_search_radius_m,
                    'Selected outlet is not a permitted vector-reach candidate')
        else:
            row, col = divmod(terminal, native_direction.shape[1])
            x, y = native_transform * (col+.5, row+.5)
            from pyproj import Transformer
            longitude, latitude = Transformer.from_crs(native_crs, 4326, always_xy=True).transform(x, y)
            require(np.allclose([longitude, latitude], [config.outlet_longitude, config.outlet_latitude],
                                rtol=0, atol=1e-9), 'Native outlet differs from the accepted pixel centre')
            if config.outlet_boundary_mode == 'exact_footprint':
                require(native.get('independent_boundary_validation') == 'not_evaluated',
                        'D8-derived footprint must not claim independent boundary validation')
        from .vector_outlet import upstream_domain
        inputs = inventory_basin(config)
        raw_direction, _, _, _, transform = read_native(inputs, config)
        require(transform == native_transform and inputs.crs == native_crs,
                'Native routing copy does not use the original native lattice')
        expected_direction = np.where(native_mask, raw_direction, 247).astype(np.uint8)
        expected_direction.ravel()[terminal] = 0
        require(np.array_equal(native_direction, expected_direction),
                'Native routing copy changed retained D8 directions beyond the specified outlet')
        expected_domain, _, footprint_area = upstream_domain(inputs, config, native_mask, transform)
        require(np.array_equal(mask, expected_domain['mask']) and np.array_equal(lat, expected_domain['lat'])
                and np.array_equal(lon, expected_domain['lon'])
                and np.allclose(area, expected_domain['area'], rtol=1e-10, atol=1e-5)
                and np.allclose(frac, expected_domain['frac'], rtol=1e-10, atol=1e-12),
                'Geographic domain is not derived from the retained native pixel footprint')
        require(np.isclose(footprint_area, native['footprint_equal_area_km2'], rtol=1e-10),
                'Retained native footprint area differs from its build report')
        expected_area = (np.sum(expected_domain['area']*expected_domain['frac'])/1e6
                         if config.area_method == 'whole_native_pixels' else native['footprint_equal_area_km2'])
        require(np.isclose(local.sum(), expected_area, rtol=1e-8),
                'Geographic domain area differs from the retained native pixel footprint')
    nodata = native['boundary_nodata']
    require(nodata['policy'] == config.boundary_nodata_policy, 'Native NoData policy differs from configuration')
    if nodata['missing_pixels']:
        require(config.boundary_nodata_policy == 'ignore_noncontributing', 'Native NoData exclusion was not enabled')
        require(nodata['missing_pixel_fraction'] <= config.maximum_boundary_nodata_fraction,
                'Native NoData fraction exceeds threshold')
        require(nodata['interior_missing_pixels'] == 0 and nodata['missing_pixels_in_selected_d8_basin'] == 0,
                'Native NoData exclusion includes interior or contributing pixels')
        require(nodata['excluded_pixel_count'] == len(nodata['pixels']) == nodata['missing_pixels'],
                'Native NoData exclusion inventory is incomplete')
    report = dict(status='passed' if not issues else 'failed', issues=issues,
                  shape=list(mask.shape), active_cells=int(mask.sum()), outlets=len(roots),
                  domain_area_km2=float(local.sum()), native_polygon_iou=native['polygon_d8_iou'],
                  method=manifest['method'], local_topology_error_is_diagnostic=True,
                  validated_utc=_utc())
    write_json(run/'reports/validation_report.json', report)
    return report
