"""Observed-station routing on the parent VIC grid, with fractional regions."""
from __future__ import annotations

import configparser
import csv
import json
from pathlib import Path
import shlex
import shutil
import subprocess

from netCDF4 import Dataset
import numpy as np
import pyflwdir
from shapely.geometry import mapping

from .fixed_config import load_fixed_config
from .fixed_pipeline import _utc, _write_domain, build_fixed
from .grdc_spatial import SpatialPolicy
from .grdc_workflow import (fingerprint, implementation, open_network,
                            verified_spatial_run, verify_fingerprints)
from .parameters import run_parameters
from .utils import BuildError, _sha256, write_json
from .vector_outlet import upstream_domain


def grid_indices(values, coordinates):
    values, coordinates = np.asarray(values), np.asarray(coordinates)
    indices = np.rint((values-coordinates[0])/.1).astype(int)
    if (np.any(indices < 0) or np.any(indices >= len(coordinates))
            or not np.allclose(coordinates[indices], values, rtol=0, atol=1e-8)):
        raise BuildError('Station grid does not align with the parent VIC grid')
    return indices


def align_domain(parent_path, station_path):
    with Dataset(parent_path) as p, Dataset(station_path) as s:
        parent = {k: np.asarray(p[k][:]) for k in ('lat', 'lon', 'area', 'frac', 'mask')}
        sy = grid_indices(s['lat'][:], parent['lat'])
        sx = grid_indices(s['lon'][:], parent['lon'])
        where = np.ix_(sy, sx)
        if not np.allclose(parent['area'][where], s['area'][:], rtol=1e-10, atol=1e-5):
            raise BuildError('Parent and station full-cell areas differ')
        fraction = np.zeros_like(parent['frac'])
        fraction[where] = s['frac'][:]
    if np.any(fraction > parent['frac']+1e-10):
        raise BuildError('Station contributing footprint extends beyond the accepted parent domain')
    if np.any((fraction > 0) & (parent['mask'] == 0)):
        raise BuildError('Station sources include cells absent from parent VIC output')
    remainder = np.maximum(0, parent['frac']-fraction)
    domain = dict(parent, frac=fraction, mask=fraction > 0)
    total = float(np.sum(parent['area']*parent['frac']))
    station = float(np.sum(parent['area']*fraction))
    transfer = float(np.sum(parent['area']*remainder))
    if not np.isclose(station+transfer, total, rtol=1e-10):
        raise BuildError('Station and transfer fractions do not conserve parent basin area')
    return domain, remainder, dict(parent_area_km2=total/1e6, station_area_km2=station/1e6,
        transfer_area_km2=transfer/1e6, transfer_area_fraction=transfer/total,
        station_cells=int(np.count_nonzero(fraction)), transfer_cells=int(np.count_nonzero(remainder)),
        shared_cells=int(np.count_nonzero((fraction > 0) & (remainder > 1e-10))),
        area_partition_relative_error=(station+transfer-total)/total,
        shared_cell_assumption='Spatially uniform VIC runoff depth within each coarse cell',
        parameter_transfer='not_executed')


def remap_parameter(source, destination, domain):
    """Change grid indices only; all response weights and timings are preserved."""
    shutil.copyfile(source, destination)
    rows, cols = len(domain['lat']), len(domain['lon'])
    with Dataset(destination, 'r+') as p:
        for prefix in ('source', 'outlet'):
            xs = grid_indices(p[prefix+'_lon'][:], domain['lon'])
            ys = grid_indices(p[prefix+'_lat'][:], domain['lat'])
            p[prefix+'_x_ind'][:] = xs
            p[prefix+'_y_ind'][:] = rows-1-ys
            # RVIC cell_ids originate in the south-up on-disk domain before
            # read_domain flips its arrays to north-up for parameter generation.
            p[prefix+'_decomp_ind'][:] = ys*cols+xs
        p.RvicDomainFile = 'domain.nc'
        p.grdc_grid_alignment = 'Parent VIC coordinates and indices; station-only source fractions'
        p.grdc_source_parameter = str(source)
        root = int(ys[0]*cols+xs[0])
    with Dataset(source) as a, Dataset(destination) as b:
        for name in ('unit_hydrograph', 'source_time_offset', 'source2outlet_ind',
                     'source_lon', 'source_lat', 'outlet_upstream_area'):
            if not np.array_equal(a[name][:], b[name][:]):
                raise BuildError(f'Grid alignment unexpectedly changed {name}')
    return root


def _derived_config(parent, run, station_id, footprint, upstream, station):
    inputs = run/'inputs'
    inputs.mkdir()
    boundary, reach = inputs/'station_basin.geojson', inputs/'station_reach.geojson'
    for path, geometry in [(boundary, mapping(footprint)),
                           (reach, dict(type='LineString', coordinates=[upstream, station]))]:
        write_json(path, dict(type='FeatureCollection', features=[dict(type='Feature',
            properties=dict(grdc_no=station_id, basis='derived_original_D8_station_footprint'), geometry=geometry)]))
    p = configparser.ConfigParser(interpolation=None)
    p.read(parent.config_path, encoding='utf-8')
    # Every path is resolved explicitly; no interpretation relative to the new INI.
    p['case'] = dict(id='GRDC_'+station_id, run_id='station_001', output_root=str(run/'build'))
    p['basin'] = dict(path=str(boundary), id_field='grdc_no', id=station_id)
    p['source']['direction'] = str(parent.direction)
    p['source']['upstream_area'] = str(parent.upstream_area)
    p['outlet'] = dict(mode='vector_reach', reach=str(reach), id_field='grdc_no', id=station_id,
                       search_radius_m=str(min(1000, parent.buffer_m)), ambiguity_iou_margin='0.000001')
    if not p.has_section('build'):
        p.add_section('build')
    p['build']['plots'] = 'false'
    if not p.has_section('rvic'):
        p.add_section('rvic')
    if parent.uh_box is None:
        raise BuildError('Station parameters require an explicit rvic.uh_box')
    p['rvic']['uh_box'] = str(parent.uh_box)
    p['rvic']['command'] = shlex.join(parent.rvic_command)
    if not p.has_section('validation'):
        p.add_section('validation')
    p['validation']['maximum_unrepresented_fraction'] = '0'
    path = inputs/'station_routing.ini'
    with path.open('w') as stream:
        p.write(stream)
    return load_fixed_config(path)


def build_station_parameters(spatial_run, station_id, output_dir):
    state, stations = verified_spatial_run(spatial_run)
    matches = [s for s in stations if s['grdc_no'] == station_id]
    if len(matches) != 1 or matches[0]['spatial_status'] != 'upstream_routing_candidate':
        raise BuildError('Select one station classified as upstream_routing_candidate')
    selected = matches[0]
    parent = load_fixed_config(Path(state['routing_config']), state['routing_run_id'])
    run = Path(output_dir).expanduser().resolve()
    if run.exists():
        raise BuildError(f'Station parameter attempt exists: {run}; use a new output directory')
    run.mkdir(parents=True, exist_ok=False)
    manifest = dict(status='running', started_utc=_utc(), grdc_no=station_id,
        parent_routing_run=state['routing_run'], spatial_run=str(Path(spatial_run).resolve()),
        spatial_manifest=fingerprint(Path(spatial_run)/'manifest.json', True),
        implementation_sha256=implementation(), calibration_ready=False,
        sampling_policy='observed_station_only', snapped_station=selected['snap']['selected'],
        temporal_suitability=selected.get('temporal_suitability', 'not_evaluated'),
        spatial_temporal_eligible=selected.get('spatial_temporal_eligible'),
        parameter_transfer='not_executed')
    write_json(run/'manifest.json', manifest)
    try:
        inputs, network, outlet, records = open_network(parent)
        pixel = tuple(selected['snap']['selected']['pixel'])
        policy = SpatialPolicy(**state['policy'])
        fresh = network.relationship(pixel, outlet, policy)
        if fresh.get('relation') == 'downstream':
            raise BuildError('Station is downstream of the parent outlet; prepare a parent basin covering '
                             'the station upstream footprint instead of substituting the MERIT outlet')
        if fresh['spatial_status'] != 'upstream_routing_candidate':
            raise BuildError('Station no longer satisfies the station routing criteria')
        # Every gauge needs its own snapped footprint/kernel, even near the outlet.
        # Stop a copy at the parent outlet; never add it as a second sampling point.
        direction = network.direction.copy()
        direction[outlet] = 0
        flow = pyflwdir.from_array(direction, ftype='d8', transform=network.transform,
                                  latlon=inputs.crs.is_geographic)
        index = pixel[0]*network.shape[1]+pixel[1]
        basin = flow.basins(idxs=np.array([index])) > 0
        if (basin[0].any() or basin[-1].any() or basin[:, 0].any() or basin[:, -1].any()
                or np.any(basin & (~network.valid | ~network.area_valid))):
            raise BuildError('Incomplete source coverage for the station upstream footprint')
        _, footprint, _ = upstream_domain(inputs, parent, basin, network.transform)
        candidates = network.incoming(pixel)
        if not candidates:
            raise BuildError('Station has no upstream pixel for its derived reach')
        previous = max(candidates, key=lambda p: float(network.area[p]))
        child = _derived_config(parent, run, station_id, footprint,
                                network.coordinates(previous), network.coordinates(pixel))
        # Drop the large native arrays before the existing builder reads its window.
        del basin, flow, direction, network
        build_fixed(child)
        candidate = json.loads((child.run_dir/'reports/outlet_candidates.json').read_text())['selected']
        snap = selected['snap']['selected']
        if not np.allclose([candidate['lon'], candidate['lat']],
                           [snap['longitude'], snap['latitude']], rtol=0, atol=1e-9):
            raise BuildError('Station routing selected a different native outlet')
        domain, remainder, partition = align_domain(parent.run_dir/'outputs/domain.nc',
                                                     child.run_dir/'outputs/domain.nc')
        if partition['transfer_area_fraction'] > policy.maximum_transfer_area_fraction:
            raise BuildError('Exact fractional transfer area exceeds policy; station build retained for review')
        child_report = run_parameters(child)
        for folder in ('outputs', 'reports', 'rvic/params'):
            (run/folder).mkdir(parents=True)
        _write_domain(run/'outputs/domain.nc', domain, child, 'station_D8_fraction_on_parent_VIC_grid')
        with Dataset(run/'outputs/domain.nc', 'r+') as d:
            d.title = 'Station contributing fractions on the unchanged parent VIC grid'
            d.parent_domain = str(parent.run_dir/'outputs/domain.nc')
        shutil.copyfile(child.run_dir/'inputs/Station.csv', run/'inputs/Station.csv')
        parameter = run/'rvic/params'/('GRDC_'+station_id+'.parent_grid.nc')
        root = remap_parameter(Path(child_report['parameter_file']), parameter, domain)
        with Dataset(run/'outputs/region_partition.nc', 'w') as d:
            for name in ('lat', 'lon'):
                d.createDimension(name, len(domain[name]))
                d.createVariable(name, 'f8', (name,))[:] = domain[name]
            for name, data in [('station_fraction', domain['frac']), ('transfer_fraction', remainder),
                               ('cell_area_m2', domain['area'])]:
                variable = d.createVariable(name, 'f8', ('lat', 'lon'), zlib=True)
                variable[:] = data
                variable.units = 'm2' if name == 'cell_area_m2' else '1'
            d.fraction_definition = 'Fraction of full cell area; station plus transfer equals parent fraction'
            d.parameter_transfer = 'not executed; shared cells cannot carry two VIC parameter sets'
        job = dict(operation='validate', runtime=str(run/'rvic'), domain=str(run/'outputs/domain.nc'),
            station=str(run/'inputs/Station.csv'), root=root,
            report=str(run/'reports/rvic_validation.json'), pulse_csv=str(run/'reports/impulse.csv'))
        job_path = run/'reports/rvic_validate_job.json'
        write_json(job_path, job)
        command = [*parent.rvic_command, str(Path(__file__).with_name('rvic_worker.py')), str(job_path)]
        with (run/'reports/rvic_revalidate.log').open('w') as stream:
            process = subprocess.run(command, cwd=run, stdout=stream, stderr=subprocess.STDOUT, check=False)
        if process.returncode:
            raise BuildError('Aligned station parameters failed validation; see reports/rvic_revalidate.log')
        report = json.loads(Path(job['report']).read_text())
        if report['status'] != 'passed':
            raise BuildError('Aligned station parameter validation did not pass')
        verify_fingerprints(records)
        verify_fingerprints([manifest['spatial_manifest']])
        # This also detects changes to the station catalog and accepted report.
        verified_spatial_run(spatial_run)
        manifest.update(status='parameters_validated', completed_utc=_utc(), inputs=records,
            station_build=str(child.run_dir), parameter_file=str(parameter),
            comparison_domain=str(run/'outputs/domain.nc'), partition=partition,
            rvic_validation=report, executed_command=command,
            not_evaluated=['flow_record_coverage', 'reservoir_and_diversion_effects',
                           'parameter_transfer', 'VIC_simulation', 'hydrological_accuracy'],
            artifacts={str(p.relative_to(run)): _sha256(p) for p in
                [parameter, run/'outputs/domain.nc', run/'outputs/region_partition.nc',
                 run/'inputs/Station.csv', run/'reports/rvic_validation.json']})
        write_json(run/'manifest.json', manifest)
        return manifest
    except Exception as exc:
        manifest.update(status='failed', error=str(exc), failed_utc=_utc())
        write_json(run/'manifest.json', manifest)
        raise
