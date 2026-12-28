"""Independent custom-gauge kernels on an unchanged MERIT parent VIC grid."""
from __future__ import annotations

import configparser
import json
from pathlib import Path
import re
import shlex
import shutil
import subprocess

from netCDF4 import Dataset
import numpy as np
import pyflwdir
import rasterio
from shapely.geometry import mapping

from .basin_inputs import inventory_basin, native_pixel_domain, read_native
from .fixed_config import load_fixed_config
from .fixed_pipeline import _utc, _write_domain, build_fixed, check_manifest
from .parameters import run_parameters
from .utils import BuildError, _sha256, write_json
from .vector_outlet import upstream_domain


def _record(path):
    path = Path(path).resolve()
    stat = path.stat()
    return dict(path=str(path), size_bytes=stat.st_size, mtime_ns=stat.st_mtime_ns,
                sha256=_sha256(path) if stat.st_size <= 16*1024*1024 else None)


def _verify(record):
    path = Path(record['path'])
    if not path.is_file():
        raise BuildError(f'Custom station input or artifact is missing: {path}')
    current = path.stat()
    if (('size_bytes' in record and current.st_size != record['size_bytes'])
            or ('mtime_ns' in record and current.st_mtime_ns != record['mtime_ns'])
            or (record.get('sha256') and _sha256(path) != record['sha256'])):
        raise BuildError(f'Custom station input or artifact changed: {path}; create a new attempt')


def _selection(path):
    from .custom_merit import verify_station_selection
    return verify_station_selection(path)


def _prepared_record(path, records):
    matches = [record for record in records if Path(record.get('path', '')).resolve() == path]
    if len(matches) != 1:
        raise BuildError(f'Prepared source association lacks one exact file fingerprint: {path}')
    record = dict(matches[0])
    if 'bytes' in record:
        record['size_bytes'] = record.pop('bytes')
    if not {'size_bytes', 'mtime_ns'} <= record.keys():
        raise BuildError(f'Prepared source association has incomplete file metadata: {path}')
    _verify(record)
    return record


def _source_association(parent, selection, selection_path):
    """Prove original or prepared source identity without rescanning rasters."""
    source = selection.get('resolved_request', {}).get('source', {})
    required = {'direction', 'upstream_area', 'dataset', 'encoding', 'area_units', 'version',
                'upstream_area_provenance'}
    if not required <= source.keys() or not source['upstream_area']:
        raise BuildError('Custom station selection lacks its resolved native-source association')
    provenance = source['upstream_area_provenance']
    if provenance != 'official':
        raise BuildError('Custom station routing requires official MERIT Hydro upstream area')
    if parent.dataset != source['dataset'] or parent.encoding != source['encoding'] or parent.source_version != source['version']:
        raise BuildError('Parent native-source dataset, encoding or version differs from the accepted station selection')
    direct = all(getattr(parent, key).resolve() == Path(source[key]).resolve()
                 and getattr(parent, key+'_pattern') == source.get(key+'_pattern', '**/*.tif')
                 for key in ('direction', 'upstream_area'))
    if direct:
        if parent.area_units != source['area_units']:
            raise BuildError('Parent original upstream-area units differ from the accepted station selection')
        return dict(mode='accepted_original_sources', area_provenance=provenance), []

    prepared = parent.direction.parent.parent
    direction = (prepared/'native/direction.tif').resolve()
    area = (prepared/'native/upstream_area.tif').resolve()
    manifest_path = (prepared/'manifest.json').resolve()
    if (parent.direction.resolve() != direction or parent.upstream_area.resolve() != area
            or not manifest_path.is_file()):
        raise BuildError('Parent native sources have no proven association with the accepted station selection')
    manifest = json.loads(manifest_path.read_text())
    if (manifest.get('status') != 'prepared' or str(manifest.get('comid')) != str(selection['comid'])
            or manifest.get('area_provenance') != provenance or parent.area_units != 'km2'):
        raise BuildError('Prepared native sources do not preserve the selected COMID and area provenance')
    native_path = (prepared/'native_inputs.json').resolve()
    records = [_record(manifest_path)]
    records += [_prepared_record(path, manifest.get('outputs', [])) for path in (direction, area, native_path)]
    records.append(_prepared_record(selection_path, manifest.get('plan', {}).get('source_records', [])))
    native = json.loads(native_path.read_text())
    if native.get('area_provenance') != provenance or native.get('area_units') != 'km2' or native.get('no_resampling') is not True:
        raise BuildError('Prepared native window has inconsistent area provenance or resampling metadata')
    accepted_layers = selection.get('inputs', {}).get('native_window', {}).get('layers', {})
    for name in ('direction', 'upstream_area'):
        accepted = {str(Path(item['path']).resolve()): item for item in accepted_layers.get(name, [])}
        current = native.get('layers', {}).get(name, [])
        if not current:
            raise BuildError(f'Prepared native source association has no original {name} tiles')
        for tile in current:
            original = accepted.get(str(Path(tile['path']).resolve()))
            if original is None or any(tile.get(key) != original.get(key) for key in ('size_bytes', 'mtime_ns')):
                raise BuildError(f'Prepared {name} tile differs from accepted station sources: {tile["path"]}')
    return dict(mode='accepted_prepared_window', preparation_manifest=str(manifest_path),
                native_inputs=str(native_path), area_provenance=provenance), records


def _domain(path):
    with Dataset(path) as nc:
        if getattr(nc, 'area_method', '') != 'whole_native_pixels':
            raise BuildError('Parent domain requires grid.area_method=whole_native_pixels; rebuild in a new attempt')
        return {key: np.asarray(nc[key][:]) for key in ('lat', 'lon', 'area', 'frac', 'mask')}


def partition_domain(inputs, config, parent, parent_mask, station_mask, transform):
    """Reject native-pixel overspill before computing any coarse fractions."""
    if parent_mask.shape != station_mask.shape or np.any(station_mask & ~parent_mask):
        raise BuildError('Station native contributing pixels extend beyond the accepted parent domain')
    rebuilt = native_pixel_domain(inputs, config, parent_mask, transform, coordinates=parent)
    for name in ('area', 'frac'):
        if not np.allclose(parent[name], rebuilt[name], rtol=1e-10, atol=1e-10):
            raise BuildError(f'Parent {name} does not use the accepted whole-native-pixel mapping')
    if not np.array_equal(parent['mask'] > 0, rebuilt['mask']):
        raise BuildError('Parent active cells differ from its accepted native-pixel ownership')
    station = native_pixel_domain(inputs, config, station_mask, transform, coordinates=parent)
    if np.any(station['frac'] > parent['frac']):
        raise BuildError('Station contributing fractions exceed parent fractions under the common area mapping')
    remainder = parent['frac']-station['frac']
    total = float(np.sum(parent['area']*parent['frac']))
    observed = float(np.sum(station['area']*station['frac']))
    transfer = float(np.sum(parent['area']*remainder))
    if total <= 0 or observed <= 0 or not np.isclose(observed+transfer, total, rtol=1e-12):
        raise BuildError('Station and remainder areas do not conserve the parent area')
    return station, remainder, dict(parent_area_km2=total/1e6, station_area_km2=observed/1e6,
        remainder_area_km2=transfer/1e6, remainder_area_fraction=transfer/total,
        station_native_pixels=int(station_mask.sum()), parent_native_pixels=int(parent_mask.sum()),
        station_cells=int(station['mask'].sum()), shared_cells=int(np.count_nonzero(
            (station['frac'] > 0) & (remainder > 0))), area_partition_relative_error=(observed+transfer-total)/total,
        area_method='whole_native_pixels',
        shared_cell_assumption='Spatially uniform VIC runoff depth within each coarse cell')


def _indices(values, coordinates):
    indices = np.rint((np.asarray(values)-coordinates[0])/.1).astype(int)
    if (np.any(indices < 0) or np.any(indices >= len(coordinates))
            or not np.allclose(coordinates[indices], values, rtol=0, atol=1e-8)):
        raise BuildError('Custom station parameters do not align with the parent VIC grid')
    return indices


def _remap(source, destination, domain):
    shutil.copyfile(source, destination)
    rows, cols = len(domain['lat']), len(domain['lon'])
    with Dataset(destination, 'r+') as nc:
        for prefix in ('source', 'outlet'):
            xx = _indices(nc[prefix+'_lon'][:], domain['lon'])
            yy = _indices(nc[prefix+'_lat'][:], domain['lat'])
            nc[prefix+'_x_ind'][:] = xx
            nc[prefix+'_y_ind'][:] = rows-1-yy
            nc[prefix+'_decomp_ind'][:] = yy*cols+xx
        root = int(yy[0]*cols+xx[0])
        nc.RvicDomainFile = 'domain.nc'
        nc.custom_station_grid_alignment = 'Unchanged parent VIC grid; custom station contributing pixels only'
        nc.custom_station_source_parameter = str(source)
    with Dataset(source) as original, Dataset(destination) as mapped:
        for name in ('unit_hydrograph', 'source_time_offset', 'source2outlet_ind',
                     'source_lon', 'source_lat', 'outlet_upstream_area'):
            if not np.array_equal(original[name][:], mapped[name][:]):
                raise BuildError(f'Custom station grid alignment changed {name}')
    return root


def _child_config(parent, run, station_id, footprint, accepted):
    boundary = run/'inputs/station_basin.geojson'
    write_json(boundary, dict(type='FeatureCollection', features=[dict(type='Feature',
        properties=dict(station_id=station_id, basis='original_D8_station_pixels'), geometry=mapping(footprint))]))
    settings = configparser.ConfigParser(interpolation=None)
    settings.read(parent.config_path, encoding='utf-8')
    settings['case'] = dict(id='CUSTOM_'+station_id, run_id='station_001', output_root=str(run/'build'))
    settings['basin'] = dict(path=str(boundary), id_field='station_id', id=station_id)
    settings['source']['direction'] = str(parent.direction)
    settings['source']['upstream_area'] = str(parent.upstream_area)
    settings['outlet'] = dict(mode='native_pixel', longitude=str(accepted['longitude']),
                               latitude=str(accepted['latitude']), boundary_mode='exact_footprint')
    for section in ('build', 'grid', 'validation', 'rvic'):
        if not settings.has_section(section):
            settings.add_section(section)
    settings['build']['plots'] = 'false'
    settings['grid']['area_method'] = 'whole_native_pixels'
    settings['validation'].update(maximum_unrepresented_fraction='0', boundary_nodata_policy='error',
                                  recheck_products='false')
    if parent.uh_box is None:
        raise BuildError('Custom station parameters require an explicit rvic.uh_box')
    settings['rvic']['uh_box'] = str(parent.uh_box)
    settings['rvic']['command'] = shlex.join(parent.rvic_command)
    path = run/'inputs/station_routing.ini'
    with path.open('w') as stream:
        settings.write(stream)
    return load_fixed_config(path)


def build_custom_station_parameters(parent_config: Path, station_manifest: Path, output_dir: Path) -> dict:
    """Build one independently identified station kernel; preserve parent inputs."""
    selection_path = Path(station_manifest).expanduser().resolve()
    if selection_path.is_dir():
        selection_path /= 'manifest.json'
    parent = load_fixed_config(Path(parent_config))
    run = Path(output_dir).expanduser().resolve()
    if run.exists():
        raise BuildError(f'Custom station parameter attempt exists: {run}; choose a new output directory')
    run.mkdir(parents=True, exist_ok=False)
    summary = dict(schema_version=1, status='building', started_utc=_utc(), station_source='custom',
        parent_routing_run=str(parent.run_dir), selection_manifest=str(selection_path),
        domain_scope='subset', sampling_policy='observed_station_only', artifacts={})
    write_json(run/'manifest.json', summary)
    try:
        selection = _selection(selection_path)
        station_id = selection['station_id']
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,172}', station_id):
            raise BuildError('Custom station identity cannot form a portable RVIC case name')
        if str(selection['comid']) != parent.boundary_id:
            raise BuildError('Parent routing COMID differs from the selected custom station COMID')
        if parent.area_method != 'whole_native_pixels':
            raise BuildError('Custom station MERIT routing requires grid.area_method=whole_native_pixels')
        accepted = selection['accepted_station']
        outlet = selection['domain_outlet']
        diagnostics = json.loads((parent.run_dir/'outputs/routing_diagnostics.json').read_text())
        if not np.allclose([diagnostics['outlet_lon'], diagnostics['outlet_lat']],
                           [outlet['longitude'], outlet['latitude']], rtol=0, atol=1e-9):
            raise BuildError('Parent native outlet differs from the selected MERIT domain outlet')
        parent_manifest = check_manifest(parent)
        # Inputs-once builds already checked their arrays. Verify their exact
        # recorded files here without requiring a separate full-validation run.
        for record in parent_manifest['sources']:
            _verify(record)
        association, association_records = _source_association(parent, selection, selection_path)
        records = [_record(parent.config_path), _record(parent.run_dir/'manifest.json'),
                   _record(selection_path), *association_records]
        for name, expected in parent_manifest.get('implementation_sha256', {}).items():
            code = Path(__file__).parent/name
            if name in {'fixed_config.py', 'fixed_pipeline.py', 'basin_inputs.py', 'native_graph.py',
                        'vector_outlet.py'} and (not code.is_file() or _sha256(code) != expected):
                raise BuildError(f'Parent routing implementation changed: {name}; create a new parent build')
        summary.update(station_id=station_id, outlet_name='CUSTOM_'+station_id+'_OUTLET',
            snapped_station=accepted, selection_manifest_fingerprint=records[2], source_association=association,
            observations=selection['observations'], parent_domain=str(parent.run_dir/'outputs/domain.nc'))
        for folder in ('inputs', 'outputs', 'reports', 'rvic/params'):
            (run/folder).mkdir(parents=True)
        inputs = inventory_basin(parent)
        direction, area, valid, area_valid, transform = read_native(inputs, parent)
        with rasterio.open(parent.run_dir/'outputs/native_upstream_mask.tif') as source:
            parent_mask = source.read(1) > 0
            if source.transform != transform or source.crs != inputs.crs or parent_mask.shape != direction.shape:
                raise BuildError('Accepted parent native mask does not align with the current sources')
        cc, rr = ~transform*(accepted['longitude'], accepted['latitude'])
        row, col = int(np.floor(rr)), int(np.floor(cc))
        if (not 0 <= row < direction.shape[0] or not 0 <= col < direction.shape[1]
                or not np.allclose([rr-row, cc-col], [.5, .5], rtol=0, atol=1e-6)
                or not valid[row, col] or not area_valid[row, col]):
            raise BuildError('Accepted station is not a valid native source-pixel centre')
        if (int(direction[row, col]) != accepted['original_d8_code']
                or not np.isclose(area[row, col], accepted['upstream_area_km2'], rtol=1e-6)):
            raise BuildError('Station native D8/upstream area differs from its accepted selection')
        routed = direction.copy()
        routed[row, col] = 0
        flow = pyflwdir.from_array(routed, ftype='d8', transform=transform, latlon=True)
        station_mask = flow.basins(idxs=np.array([row*direction.shape[1]+col])) > 0
        if (station_mask[0].any() or station_mask[-1].any() or station_mask[:, 0].any()
                or station_mask[:, -1].any() or np.any(station_mask & (~valid | ~area_valid))):
            raise BuildError('Incomplete native source coverage for the custom station upstream pixels')
        parent_domain = _domain(parent.run_dir/'outputs/domain.nc')
        domain, remainder, partition = partition_domain(inputs, parent, parent_domain, parent_mask,
                                                        station_mask, transform)
        _, footprint, _ = upstream_domain(inputs, parent, station_mask, transform)
        child = _child_config(parent, run, station_id, footprint, accepted)
        del direction, routed, flow, station_mask, parent_mask
        build_fixed(child)
        child_result = run_parameters(child)
        _write_domain(run/'outputs/domain.nc', domain, child, 'custom_station_subset_on_parent_VIC_grid')
        with Dataset(run/'outputs/domain.nc', 'r+') as nc:
            nc.parent_domain = str(parent.run_dir/'outputs/domain.nc')
            nc.station_id = station_id
            nc.station_source = 'custom'
        shutil.copyfile(child.run_dir/'inputs/Station.csv', run/'inputs/Station.csv')
        parameter = run/'rvic/params'/('CUSTOM_'+station_id+'.parent_grid.nc')
        root = _remap(Path(child_result['parameter_file']), parameter, domain)
        with Dataset(run/'outputs/region_partition.nc', 'w') as nc:
            for name in ('lat', 'lon'):
                nc.createDimension(name, len(domain[name]))
                nc.createVariable(name, 'f8', (name,))[:] = domain[name]
            for name, data in [('station_fraction', domain['frac']), ('remainder_fraction', remainder),
                               ('parent_fraction', parent_domain['frac']), ('cell_area_m2', domain['area'])]:
                variable = nc.createVariable(name, 'f8', ('lat', 'lon'), zlib=True)
                variable[:] = data
                variable.units = 'm2' if name == 'cell_area_m2' else '1'
            nc.area_method = 'whole_native_pixels'
            nc.fraction_definition = 'Station plus remainder equals parent fraction on the same native-pixel ownership lattice'
        job = dict(operation='validate', runtime=str(run/'rvic'), domain=str(run/'outputs/domain.nc'),
            station=str(run/'inputs/Station.csv'), root=root, report=str(run/'reports/rvic_validation.json'),
            pulse_csv=str(run/'reports/impulse.csv'))
        job_path = run/'reports/rvic_validate_job.json'
        write_json(job_path, job)
        command = [*parent.rvic_command, str(Path(__file__).with_name('rvic_worker.py')), str(job_path)]
        with (run/'reports/rvic_revalidate.log').open('w') as stream:
            process = subprocess.run(command, cwd=run, stdout=stream, stderr=subprocess.STDOUT, check=False)
        if process.returncode:
            raise BuildError('Custom station aligned parameter validation failed; see reports/rvic_revalidate.log')
        validation = json.loads(Path(job['report']).read_text())
        if validation.get('status') != 'passed':
            raise BuildError('Custom station aligned parameters did not pass validation')
        for record in records + parent_manifest['sources']:
            _verify(record)
        check_manifest(parent)
        _selection(selection_path)
        summary.update(status='parameters_validated', completed_utc=_utc(), inputs=records,
            station_build=str(child.run_dir), comparison_domain=str(run/'outputs/domain.nc'),
            parameter_file=str(parameter), partition=partition, rvic_validation=validation,
            executed_command=command, implementation_sha256={p.name: _sha256(p)
                for p in Path(__file__).parent.glob('*.py')},
            not_evaluated=['VIC_simulation', 'observed_flow_accuracy', 'calibration_convergence'],
            artifacts={str(p.relative_to(run)): _sha256(p) for p in [parameter,
                run/'inputs/Station.csv', run/'outputs/domain.nc', run/'outputs/region_partition.nc',
                run/'reports/rvic_validation.json']})
        write_json(run/'manifest.json', summary)
        return summary
    except Exception as exc:
        summary.update(status='failed', error=str(exc), failed_utc=_utc())
        write_json(run/'manifest.json', summary)
        raise
