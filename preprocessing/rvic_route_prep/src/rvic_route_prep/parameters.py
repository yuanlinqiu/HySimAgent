"""Execute RVIC in its configured environment and verify real parameter files."""
from __future__ import annotations

from configparser import ConfigParser
import json
import logging
from pathlib import Path
import shutil
import subprocess

import numpy as np

from .fixed_config import FixedBasinConfig
from .fixed_pipeline import _utc, check_manifest, validate_fixed
from .utils import BuildError, _sha256, write_json

LOG = logging.getLogger(__name__)


def _rvic_number(value):
    # The deployed RVIC parser classifies integral floats as integers, then
    # calls int(original_text), so strings such as "800.0" are rejected.
    return str(int(value)) if float(value).is_integer() else str(value)


def _check_uh(config):
    if config.uh_box is None or not config.uh_box.is_file():
        raise BuildError('rvic.uh_box must point to an existing time,UHBOX CSV')
    try:
        values = np.loadtxt(config.uh_box, delimiter=',', skiprows=config.uh_header_lines)
    except ValueError as exc:
        raise BuildError(f'Cannot read UH box: {exc}') from exc
    if values.ndim != 2 or values.shape[1] != 2 or len(values) < 2 or not np.isfinite(values).all():
        raise BuildError('UH box requires at least two finite time/weight rows')
    time, weights = values.T
    delta = np.diff(time)
    if (time[0] != 0 or delta[0] <= 0 or not np.allclose(delta, delta[0])
            or config.output_interval % delta[0] != 0
            or np.any(weights < 0) or not np.isclose(weights.sum(), 1, rtol=1e-7)):
        raise BuildError('UH box must start at 0, have regular steps dividing one day, and nonnegative weights summing to 1')
    if time[-1] >= config.basin_flowdays*86400:
        raise BuildError('UH box extends beyond basin_flowdays')


def _prepare(config, manifest):
    run = config.run_dir
    runtime = run/'rvic'
    if runtime.exists():
        raise BuildError(f'RVIC attempt already exists: {runtime}; inspect failure or start a new run')
    _check_uh(config)
    runtime.mkdir()
    # Sources are deliberately outside RVIC's reserved runtime/inputs directory.
    shutil.copyfile(config.uh_box, run/'inputs/UH_box.csv')
    settings = ConfigParser(interpolation=None)
    settings.optionxform = str
    settings['OPTIONS'] = dict(LOG_LEVEL='INFO', VERBOSE='False', CLEAN='False',
        CASEID=config.case_id, GRIDID=config.case_id+'_0p1', CASE_DIR=str(runtime),
        TEMP_DIR=str(runtime/'temp'), REMAP='False', AGGREGATE='False', AGG_PAD='25',
        NETCDF_FORMAT='NETCDF4', NETCDF_ZLIB='False', NETCDF_COMPLEVEL='4', NETCDF_SIGFIGS='None',
        SUBSET_DAYS=str(config.subset_days), CONSTRAIN_FRACTIONS='True', SEARCH_FOR_CHANNEL='False')
    settings['POUR_POINTS'] = dict(FILE_NAME=str(run/'inputs/Station.csv'))
    settings['UH_BOX'] = dict(FILE_NAME=str(run/'inputs/UH_box.csv'), HEADER_LINES=str(config.uh_header_lines))
    settings['ROUTING'] = dict(FILE_NAME=str(run/'outputs/rout_params.nc'),
        LONGITUDE_VAR='lon', LATITUDE_VAR='lat', FLOW_DISTANCE_VAR='flow_distance',
        FLOW_DIRECTION_VAR='flow_direction', BASIN_ID_VAR='mask', SOURCE_AREA_VAR='source_area',
        VELOCITY=_rvic_number(config.velocity), DIFFUSION=_rvic_number(config.diffusion),
        OUTPUT_INTERVAL=str(config.output_interval), BASIN_FLOWDAYS=str(config.basin_flowdays),
        CELL_FLOWDAYS=str(config.cell_flowdays))
    settings['DOMAIN'] = dict(FILE_NAME=str(run/'outputs/domain.nc'), LONGITUDE_VAR='lon',
        LATITUDE_VAR='lat', LAND_MASK_VAR='mask', FRACTION_VAR='frac', AREA_VAR='area')
    with (runtime/'parameters.cfg').open('w') as stream:
        settings.write(stream)
    manifest['rvic'] = dict(status='running', started_utc=_utc(),
        config=str(runtime/'parameters.cfg'), uh_box_source=str(config.uh_box),
        uh_box_sha256=_sha256(config.uh_box), velocity=config.velocity, diffusion=config.diffusion,
        command=list(config.rvic_command), worker_sha256=_sha256(Path(__file__).with_name('rvic_worker.py')))
    write_json(run/'manifest.json', manifest)


def run_parameters(config: FixedBasinConfig, validate_only=False) -> dict:
    manifest = check_manifest(config)
    if (validate_only or config.recheck_products) and validate_fixed(config)['status'] != 'passed':
        raise BuildError('Routing/domain validation failed before RVIC')
    run = config.run_dir
    runtime = run/'rvic'
    if validate_only:
        if manifest.get('rvic', {}).get('status') not in ('passed', 'complete'):
            raise BuildError('No successfully generated RVIC parameter set to validate')
        for relative, checksum in manifest['rvic']['artifacts'].items():
            path = run/relative
            record = manifest['rvic'].get('artifact_metadata', {}).get(relative)
            changed = (not path.is_file() or _sha256(path) != checksum) if checksum is not None else (
                not record or not path.is_file() or {'size': path.stat().st_size, 'mtime_ns': path.stat().st_mtime_ns} != record)
            if changed:
                raise BuildError(f'RVIC artifact missing or changed: {path}')
    else:
        _prepare(config, manifest)
    diagnostics = json.loads((run/'outputs/routing_diagnostics.json').read_text())
    job = dict(operation='validate' if validate_only else 'parameters', runtime=str(runtime),
               config=str(runtime/'parameters.cfg'), domain=str(run/'outputs/domain.nc'),
               station=str(run/'inputs/Station.csv'), root=diagnostics['root'],
               report=str(run/'reports/rvic_validation.json'), pulse_csv=str(run/'reports/impulse.csv'))
    job['recheck_products'] = validate_only or config.recheck_products
    if not job['recheck_products']:
        job['report'] = str(run/'reports/rvic_generation.json')
    job_path = run/'reports'/('rvic_validate_job.json' if validate_only else 'rvic_job.json')
    write_json(job_path, job)
    command = [*config.rvic_command, str(Path(__file__).with_name('rvic_worker.py')), str(job_path)]
    log_path = run/'reports'/('rvic_revalidate.log' if validate_only else 'rvic_process.log')
    LOG.info('Running RVIC worker; log: %s', log_path)
    try:
        with log_path.open('w') as stream:
            process = subprocess.run(command, cwd=run, stdout=stream, stderr=subprocess.STDOUT, check=False)
        if process.returncode:
            raise BuildError(f'RVIC worker exited {process.returncode}; see {log_path}')
        report = json.loads(Path(job['report']).read_text())
        if report.get('status') != ('passed' if job['recheck_products'] else 'complete'):
            raise BuildError(f'RVIC produced invalid parameters: {report}')
        # Ensure the worker did not modify any accepted hydrological inputs.
        check_manifest(config)
        if not validate_only:
            paths = [Path(report['parameter_file']), runtime/'parameters.cfg', run/'inputs/UH_box.csv']
            manifest['rvic'].update(status='passed' if config.recheck_products else 'complete',
                completed_utc=_utc(), returncode=process.returncode,
                executed_command=command, artifacts={str(p.relative_to(run)): _sha256(p) if config.recheck_products else None for p in paths})
            if not config.recheck_products:
                manifest['rvic']['artifact_metadata'] = {str(p.relative_to(run)): {'size': p.stat().st_size,
                                                                                 'mtime_ns': p.stat().st_mtime_ns} for p in paths}
            manifest['status'] = 'parameters_validated' if config.recheck_products else 'parameters_generated'
            write_json(run/'manifest.json', manifest)
        if config.plots and config.recheck_products:
            from .fixed_plot import plot_run
            plot_run(run)
        return report
    except Exception as exc:
        if not validate_only:
            manifest['rvic'].update(status='failed', failed_utc=_utc(), error=str(exc), executed_command=command)
            write_json(run/'manifest.json', manifest)
        raise
