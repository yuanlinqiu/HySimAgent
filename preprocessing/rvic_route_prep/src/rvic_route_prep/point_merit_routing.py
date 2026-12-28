"""Coordinate-only station kernels on a complete MERIT parent VIC domain.

The accepted D8 extraction remains the station identity.  No observation record
is required or manufactured to add a MERIT modelling domain around it.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess

from netCDF4 import Dataset
import numpy as np
import rasterio
from rasterio.windows import from_bounds

from .basin_inputs import inventory_basin, read_native
from .custom_merit_routing import _domain, _remap, partition_domain
from .custom_routing import _record, _verify_records, build_custom_routing
from .fixed_config import load_fixed_config
from .fixed_pipeline import _utc, _write_domain, build_fixed, check_manifest
from .utils import BuildError, _sha256, write_json


def aligned_mask(path, reference):
    """Copy whole native pixels between aligned windows, never resampling."""
    with rasterio.open(path) as source, rasterio.open(reference) as target:
        window = from_bounds(*target.bounds, source.transform)
        values = [window.col_off, window.row_off, window.width, window.height]
        if (source.crs != target.crs
                or not np.allclose(values, np.rint(values), rtol=0, atol=1e-6)
                or not source.window_transform(window).almost_equals(target.transform, precision=1e-10)):
            raise BuildError('Station and parent native windows do not share the accepted pixel lattice')
        window = window.round_offsets().round_lengths()
        mask = source.read(1, window=window, boundless=True, fill_value=0) > 0
        if mask.shape != (target.height, target.width) or int(mask.sum()) != int((source.read(1) > 0).sum()):
            raise BuildError('Station native contributing pixels extend beyond the MERIT parent window')
        return mask


def build_point_parent(delineation_manifest, station_config, parent_config, model_domain_path, output_dir):
    """Build the existing station route, then align its kernel with its parent."""
    model_domain_path = Path(model_domain_path).resolve()
    model_domain = json.loads(model_domain_path.read_text())
    parent = load_fixed_config(Path(parent_config))
    if model_domain.get('kind') != 'merit_unit_upstream' or str(model_domain.get('comid')) != parent.boundary_id:
        raise BuildError('Point MERIT model-domain identity differs from its routing configuration')
    for key, configured in [('geometry', parent.boundary), ('reach', parent.outlet_reach)]:
        path = Path(model_domain[key]).resolve()
        if path != configured.resolve() or _sha256(path) != model_domain[key+'_sha256']:
            raise BuildError('Accepted MERIT model-domain geometry changed: ' + key)
    if parent.area_method != 'whole_native_pixels':
        raise BuildError('Point MERIT parent routing requires whole_native_pixels')
    source = json.loads(Path(delineation_manifest).read_text())['request']['source']
    for key in ('direction', 'upstream_area'):
        if (Path(source[key]).resolve() != getattr(parent, key).resolve()
                or source.get(key+'_pattern', '**/*.tif') != getattr(parent, key+'_pattern')):
            raise BuildError('MERIT parent uses different native sources from the accepted point')
    if parent.area_units != source['area_units'] or parent.source_version != source['version']:
        raise BuildError('MERIT parent source units or version differ from the accepted point')

    records = [_record(model_domain_path), _record(parent.config_path)]
    records += [_record(Path(model_domain[key])) for key in ('geometry', 'reach')]
    run = Path(output_dir).resolve()
    summary = build_custom_routing(Path(delineation_manifest), Path(station_config), run)
    summary.update(status='building', model_domain=model_domain)
    summary['inputs']['model_domain'] = records
    write_json(run/'manifest.json', summary)
    try:
        build_fixed(parent)
        check_manifest(parent)
        inputs = inventory_basin(parent)
        _, _, _, _, transform = read_native(inputs, parent)
        parent_mask_path = parent.run_dir/'outputs/native_upstream_mask.tif'
        with rasterio.open(parent_mask_path) as dataset:
            parent_mask = dataset.read(1) > 0
            if not dataset.transform.almost_equals(transform, precision=1e-10):
                raise BuildError('Parent native mask differs from its accepted source window')
        station_run = Path(summary['handoff']['routing_manifest']).parent
        station_mask = aligned_mask(station_run/'outputs/native_upstream_mask.tif', parent_mask_path)
        parent_domain = _domain(parent.run_dir/'outputs/domain.nc')
        domain, remainder, partition = partition_domain(inputs, parent, parent_domain,
                                                        parent_mask, station_mask, transform)
        aligned = run/'parent_grid'
        aligned.mkdir()
        _write_domain(aligned/'domain.nc', domain, parent, 'station_D8_fraction_on_parent_VIC_grid')
        (aligned/'params').mkdir()
        parameter = aligned/'params/parameters.nc'
        root = _remap(Path(summary['handoff']['rvic_parameters']), parameter, domain)
        with Dataset(aligned/'region_partition.nc', 'w') as nc:
            for name in ('lat', 'lon'):
                nc.createDimension(name, len(domain[name]))
                nc.createVariable(name, 'f8', (name,))[:] = domain[name]
            for name, array in [('station_fraction', domain['frac']), ('remainder_fraction', remainder),
                                ('parent_fraction', parent_domain['frac']), ('cell_area_m2', domain['area'])]:
                variable = nc.createVariable(name, 'f8', ('lat', 'lon'), zlib=True)
                variable[:] = array
                variable.units = 'm2' if name == 'cell_area_m2' else '1'
            nc.area_method = 'whole_native_pixels'
        job = dict(operation='validate', runtime=str(aligned), domain=str(aligned/'domain.nc'),
            station=str(station_run/'inputs/Station.csv'), root=root,
            report=str(aligned/'validation.json'), pulse_csv=str(aligned/'impulse.csv'))
        job_path = aligned/'validate_job.json'
        write_json(job_path, job)
        command = [*parent.rvic_command, str(Path(__file__).with_name('rvic_worker.py')), str(job_path)]
        with (aligned/'validation.log').open('w') as stream:
            process = subprocess.run(command, cwd=run, stdout=stream, stderr=subprocess.STDOUT, check=False)
        validation = json.loads(Path(job['report']).read_text()) if Path(job['report']).is_file() else {}
        if process.returncode or validation.get('status') != 'passed':
            raise BuildError('Parent-aligned station RVIC impulse validation failed; see parent_grid/validation.log')
        _verify_records(records)
        check_manifest(parent)
        summary['handoff'].update(domain=str(aligned/'domain.nc'), rvic_parameters=str(parameter),
            model_domain=str(parent.run_dir/'outputs/domain.nc'), model_routing_config=str(parent.config_path),
            model_routing_manifest=str(parent.run_dir/'manifest.json'))
        rows, cols = domain['mask'].shape
        row, col = divmod(root, cols)
        summary['handoff']['rvic_outlet'].update(row=row, col=col, root=root,
            longitude=float(domain['lon'][col]), latitude=float(domain['lat'][row]))
        summary['artifacts'].update({name: _record(path) for name, path in {
            'domain': aligned/'domain.nc', 'rvic_parameters': parameter,
            'model_domain': parent.run_dir/'outputs/domain.nc',
            'model_routing_config': parent.config_path,
            'model_routing_manifest': parent.run_dir/'manifest.json',
            'region_partition': aligned/'region_partition.nc', 'aligned_validation': Path(job['report'])}.items()})
        summary.update(status='parameters_validated', completed_utc=_utc(), partition=partition,
            domain_scope='subset', rvic_validation=validation,
            implementation={p.name: _sha256(p) for p in Path(__file__).parent.glob('*.py')})
        write_json(run/'manifest.json', summary)
        return summary
    except Exception as exc:
        summary.update(status='failed', failed_utc=_utc(), error=str(exc))
        write_json(run/'manifest.json', summary)
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('delineation-manifest', 'station-config', 'parent-config', 'model-domain', 'output-dir'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build_point_parent(args.delineation_manifest, args.station_config,
        args.parent_config, args.model_domain, args.output_dir)))
