"""Build a standalone routing domain from an accepted custom D8 delineation."""
from __future__ import annotations

import configparser
import hashlib
import json
import os
from pathlib import Path
import re
import shutil

from netCDF4 import Dataset
import numpy as np
import rasterio
from rasterio.windows import from_bounds

from .basin_inputs import inventory_basin
from .config import _resolve_path
from .fixed_config import load_fixed_config
from .fixed_pipeline import _utc, build_fixed
from .parameters import run_parameters
from .utils import BuildError, _sha256, write_json


_OPTIONS = {
    'build': {'buffer_m', 'max_native_pixels', 'max_memory_gb', 'plots'},
    'validation': {'minimum_polygon_iou', 'maximum_area_relative_error',
                   'minimum_uparea_ratio', 'maximum_uparea_ratio',
                   'maximum_unrepresented_fraction', 'boundary_nodata_policy',
                   'maximum_boundary_nodata_fraction', 'recheck_products'},
    'grid': {'resolution_deg', 'edge_origin_lon', 'edge_origin_lat', 'area_method'},
    'rvic': {'command', 'uh_box', 'uh_header_lines', 'velocity_m_s', 'diffusion_m2_s',
             'output_interval_s', 'basin_flowdays', 'cell_flowdays', 'subset_days'},
}


def _record(path):
    path = Path(path).resolve()
    return dict(path=str(path), sha256=_sha256(path))


def _verify_records(value):
    """Verify every fingerprint record, including the parent handoff provenance."""
    if isinstance(value, dict):
        if 'path' in value and 'sha256' in value:
            path = Path(value['path'])
            checksum = value['sha256']
            if (not path.is_absolute() or not isinstance(checksum, str)
                    or not re.fullmatch(r'[a-f0-9]{64}', checksum)
                    or not path.is_file() or _sha256(path) != checksum):
                raise BuildError(f'Custom delineation input or artifact is missing or changed: {path}')
        for child in value.values():
            _verify_records(child)
    elif isinstance(value, list):
        for child in value:
            _verify_records(child)


def _accepted_manifest(path):
    path = Path(path).expanduser().resolve()
    if path.is_dir():
        path /= 'manifest.json'
    try:
        manifest = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise BuildError(f'Cannot read custom delineation manifest: {path}: {exc}') from exc
    if (manifest.get('schema_version') != 1 or manifest.get('status') != 'delineated'
            or manifest.get('handoff', {}).get('basin_source') != 'custom_station_d8'):
        raise BuildError('Custom routing requires an accepted custom_station_d8 delineation manifest')
    if not isinstance(manifest.get('request'), dict) or not isinstance(manifest.get('delineation'), dict):
        raise BuildError('Custom delineation requires its normalized request and delineation report')
    if manifest['request'].get('source', {}).get('upstream_area_provenance') != 'official':
        raise BuildError('Custom routing requires official MERIT Hydro upstream area')
    parent_station = manifest.get('inputs', {}).get('station_manifest')
    if not isinstance(parent_station, dict) or not {'path', 'sha256'} <= parent_station.keys():
        raise BuildError('Custom delineation requires a fingerprinted parent station manifest')
    artifacts = manifest.get('artifacts', {})
    if not isinstance(artifacts, dict) or not artifacts:
        raise BuildError('Custom delineation manifest has no fingerprinted artifacts')
    for record in artifacts.values():
        if not isinstance(record, dict) or not {'path', 'sha256'} <= record.keys():
            raise BuildError('Custom delineation artifacts require absolute path and SHA256 records')
    _verify_records(artifacts)
    _verify_records(manifest.get('inputs', {}))
    implementation = manifest.get('implementation')
    if not isinstance(implementation, dict) or not implementation:
        raise BuildError('Custom delineation requires implementation fingerprints')
    for name, expected in implementation.items():
        if not isinstance(name, str) or Path(name).name != name or '/' in name or '\\' in name:
            raise BuildError('Custom delineation implementation entries must name local module files')
        code = Path(__file__).parent/name
        if not code.is_file() or _sha256(code) != expected:
            raise BuildError(f'Custom delineation implementation changed: {name}; delineate in a new attempt')
    request_digest = manifest.get('request_digest')
    if request_digest != hashlib.sha256(
            json.dumps(manifest.get('request'), sort_keys=True).encode()).hexdigest():
        raise BuildError('Custom delineation request does not match its recorded fingerprint')
    paths = {}
    for name in ('basin.geojson', 'native_upstream_mask.tif', 'native_direction.tif',
                 'native_upstream_area.tif'):
        matches = [Path(record['path']).resolve() for record in artifacts.values()
                   if Path(record['path']).name == name]
        if len(matches) != 1:
            raise BuildError(f'Custom delineation must contain exactly one fingerprinted {name}')
        paths[name] = matches[0]
    handoff = manifest['handoff']
    station_id = handoff.get('station_id', '')
    if (not isinstance(station_id, str) or len(station_id) > 180
            or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', station_id)
            or manifest.get('request', {}).get('station', {}).get('station_id') != station_id):
        raise BuildError('Custom delineation station identity is inconsistent')
    if Path(handoff.get('basin_geometry', '')).resolve() != paths['basin.geojson']:
        raise BuildError('Custom delineation basin geometry is not its fingerprinted artifact')
    snap = handoff.get('snapped_outlet')
    if not isinstance(snap, dict) or not {'longitude', 'latitude', 'original_d8_code', 'upstream_area_km2'} <= snap.keys():
        raise BuildError('Custom delineation has no complete accepted native outlet')
    selected = manifest.get('delineation', {}).get('selected_outlet')
    if selected != snap:
        raise BuildError('Custom delineation report and handoff specify different native outlets')

    snapshots = set()
    def check_parent_snap(value):
        if isinstance(value, dict):
            if 'path' in value and 'sha256' in value and Path(value['path']).suffix == '.json':
                snapshot = json.loads(Path(value['path']).read_text(encoding='utf-8'))
                if 'snapped_outlet' in snapshot.get('handoff', {}):
                    if (snapshot.get('status') != 'snapped' or snapshot['handoff']['snapped_outlet'] != snap
                            or snapshot.get('request') != manifest.get('request')
                            or snapshot.get('observations') != manifest.get('observations')):
                        raise BuildError('Custom delineation differs from its accepted parent station snapshot')
                    snapshots.add(str(Path(value['path']).resolve()))
            for child in value.values():
                check_parent_snap(child)
        elif isinstance(value, list):
            for child in value:
                check_parent_snap(child)
    check_parent_snap([manifest.get('inputs', {}), artifacts])
    copied_snapshots = {str(Path(record['path']).resolve()) for record in artifacts.values()
                        if Path(record['path']).name == 'station_manifest.json'
                        and record['sha256'] == parent_station['sha256']}
    if not snapshots.intersection(copied_snapshots):
        raise BuildError('Custom delineation requires a fingerprinted accepted station_manifest.json snapshot')
    return path, manifest, paths


def _settings(path):
    path = Path(path).expanduser().resolve()
    parser = configparser.ConfigParser(interpolation=None)
    try:
        if not parser.read(path, encoding='utf-8'):
            raise BuildError(f'Custom routing configuration does not exist: {path}')
        if parser.defaults():
            raise BuildError('Custom routing configuration does not support DEFAULT options')
        for section in parser.sections():
            if section not in _OPTIONS or set(parser[section]) - _OPTIONS[section]:
                raise BuildError(f'Unsupported custom routing section or option: [{section}]')
        command = parser.get('rvic', 'command', fallback='').strip()
        uh_box = parser.get('rvic', 'uh_box', fallback='').strip()
        if not command or not uh_box:
            raise BuildError('Custom routing requires explicit rvic.command and rvic.uh_box')
        command = os.path.expandvars(command)
        if re.search(r'\$\{?\w+', command):
            raise BuildError('Custom routing rvic.command contains an unset environment variable')
        parser['rvic']['command'] = command
        parser['rvic']['uh_box'] = str(_resolve_path(uh_box, path.parent))
        if not parser.has_section('validation'):
            parser.add_section('validation')
        if not parser.getboolean('validation', 'recheck_products', fallback=True):
            raise BuildError('Custom routing requires validation.recheck_products=true')
        if parser.getfloat('validation', 'maximum_unrepresented_fraction', fallback=0) != 0:
            raise BuildError('Custom routing must preserve every accepted domain fraction')
        parser['validation']['recheck_products'] = 'true'
        parser['validation']['maximum_unrepresented_fraction'] = '0'
        if parser.get('validation', 'boundary_nodata_policy', fallback='error') != 'error':
            raise BuildError('Custom routing requires validation.boundary_nodata_policy=error')
    except (configparser.Error, ValueError) as exc:
        raise BuildError(f'Invalid custom routing configuration: {exc}') from exc
    return path, parser


def _compare_mask(expected_path, actual_path):
    with rasterio.open(expected_path) as expected, rasterio.open(actual_path) as actual:
        window = from_bounds(*actual.bounds, expected.transform)
        if (expected.crs != actual.crs
                or not np.allclose([window.col_off, window.row_off, window.width, window.height],
                                   np.rint([window.col_off, window.row_off, window.width, window.height]),
                                   rtol=0, atol=1e-6)):
            raise BuildError('Routing native mask does not use the accepted delineation lattice')
        window = window.round_offsets().round_lengths()
        if (window.col_off < 0 or window.row_off < 0 or window.col_off+window.width > expected.width
                or window.row_off+window.height > expected.height
                or not expected.window_transform(window).almost_equals(actual.transform, precision=1e-10)):
            raise BuildError('Routing native window extends beyond the accepted delineation window')
        accepted = expected.read(1, window=window) > 0
        selected = actual.read(1) > 0
        if (not np.array_equal(accepted, selected)
                or int((expected.read(1) > 0).sum()) != int(selected.sum())):
            raise BuildError('Routing changed the accepted delineated upstream pixel mask')


def build_custom_routing(delineation_manifest: Path, config_path: Path, output_dir: Path) -> dict:
    """Create a new attempt and generate real RVIC parameters without a COMID."""
    parent_path, parent, paths = _accepted_manifest(delineation_manifest)
    config_path, settings = _settings(config_path)
    parent_record, config_record = _record(parent_path), _record(config_path)
    run = Path(output_dir).expanduser().resolve()
    if run.exists():
        raise BuildError(f'Custom routing attempt already exists: {run}; use a new output directory')
    run.mkdir(parents=True, exist_ok=False)
    (run/'inputs').mkdir()
    station_id = parent['handoff']['station_id']
    summary = dict(schema_version=1, status='building', started_utc=_utc(), execution_ready=False,
        basin_id=station_id, basin_source='custom_station_d8',
        inputs=dict(delineation_manifest=parent_record, routing_config=config_record),
        parent_provenance=dict(inputs=parent.get('inputs', {}), artifacts=parent['artifacts'],
                               delineation=parent.get('delineation', {}),
                               implementation=parent.get('implementation', {})),
        request=parent['request'], handoff=dict(parent['handoff']),
        stages=dict(delineation='accepted', routing='not_executed', rvic_parameters='not_executed',
                    vic_parameters='not_executed', forcing='not_executed', simulation='not_executed'),
        not_evaluated=['independent_boundary_validation', 'VIC_simulation', 'hydrological_accuracy'])
    write_json(run/'manifest.json', summary)
    try:
        shutil.copyfile(config_path, run/'inputs/source_custom_routing.ini')
        snap = parent['handoff']['snapped_outlet']
        source = parent['request']['source']
        settings['case'] = dict(id=station_id, run_id='routing_001', output_root=str(run/'routing'))
        settings['basin'] = dict(path=str(paths['basin.geojson']), id_field='station_id', id=station_id)
        settings['source'] = dict(dataset='merit_hydro', direction=str(paths['native_direction.tif']),
            upstream_area=str(paths['native_upstream_area.tif']), encoding='arcgis', area_units='km2',
            version=source['version'], url=source.get('url', ''))
        settings['outlet'] = dict(mode='native_pixel', longitude=str(snap['longitude']), latitude=str(snap['latitude']))
        if not settings.has_section('build'):
            settings.add_section('build')
        settings['build'].setdefault('plots', 'false')
        # Routing configuration may tighten limits, never relax the registered basin-window budget.
        limits = parent['request']['delineation']
        build = settings['build']
        pixel_limit = int(limits['max_native_pixels'])
        memory_limit = float(limits.get('max_memory_gb', 16))
        build['max_native_pixels'] = str(min(pixel_limit, build.getint('max_native_pixels', pixel_limit)))
        build['max_memory_gb'] = str(min(memory_limit, build.getfloat('max_memory_gb', memory_limit)))
        routing_config = run/'inputs/routing.ini'
        with routing_config.open('w', encoding='utf-8') as stream:
            settings.write(stream)
        config = load_fixed_config(routing_config)
        summary['routing_attempt'] = str(config.run_dir)
        try:
            inventory = inventory_basin(config)
        except BuildError as exc:
            raise BuildError(f'Custom routing inventory failed within the saved study window: {exc}. '
                             'Use a compatible build.buffer_m or delineate again with wider study_bounds.') from exc
        write_json(run/'inputs/routing_inventory.json', inventory.metadata)
        build_fixed(config)
        native = json.loads((config.run_dir/'reports/native_validation.json').read_text())
        if (native['outlet_selection']['original_outlet_direction'] != snap['original_d8_code']
                or not np.isclose(native['original_upstream_area_at_terminal_km2'], snap['upstream_area_km2'],
                                  rtol=1e-6, atol=1e-8)):
            raise BuildError('Routing native outlet differs from the accepted snapping data')
        _compare_mask(paths['native_upstream_mask.tif'], config.run_dir/'outputs/native_upstream_mask.tif')
        with Dataset(config.run_dir/'outputs/domain.nc') as dataset:
            if len(dataset.dimensions['lon']) < 2:
                raise BuildError('RVIC parameter generation currently requires at least two longitude columns '
                                 'on the 0.1 degree grid. The accepted delineated basin geometry remains usable; '
                                 'no inactive padding or basin enlargement is applied.')
        summary['stages']['routing'] = 'validated'
        write_json(run/'manifest.json', summary)
        rvic = run_parameters(config)
        _verify_records([parent_record, config_record, parent['artifacts'], parent.get('inputs', {})])
        diagnostics = json.loads((config.run_dir/'outputs/routing_diagnostics.json').read_text())
        with Dataset(config.run_dir/'outputs/domain.nc') as dataset:
            row, col = divmod(diagnostics['root'], len(dataset.dimensions['lon']))
            coarse_outlet = dict(longitude=float(dataset['lon'][col]), latitude=float(dataset['lat'][row]),
                                 row=row, col=col, root=diagnostics['root'], basis='RVIC_coarse_cell_centre')
        summary['handoff'].update(domain=str(config.run_dir/'outputs/domain.nc'),
                                  routing_config=str(routing_config), routing_manifest=str(config.run_dir/'manifest.json'),
                                  rvic_parameters=rvic['parameter_file'], rvic_outlet=coarse_outlet)
        summary['stages']['rvic_parameters'] = 'validated'
        summary.update(status='parameters_validated', completed_utc=_utc(),
                       implementation={p.name: _sha256(p) for p in Path(__file__).parent.glob('*.py')},
                       artifacts={name: _record(path) for name, path in {
                           'routing_config': routing_config, 'routing_manifest': config.run_dir/'manifest.json',
                           'domain': config.run_dir/'outputs/domain.nc', 'rvic_parameters': Path(rvic['parameter_file']),
                           'rvic_validation': config.run_dir/'reports/rvic_validation.json'}.items()})
        write_json(run/'manifest.json', summary)
        return summary
    except Exception as exc:
        for key in ('domain', 'routing_config', 'routing_manifest', 'rvic_parameters', 'rvic_outlet'):
            summary['handoff'][key] = None
        stage = 'rvic_parameters' if summary['stages']['routing'] == 'validated' else 'routing'
        summary['stages'][stage] = 'failed'
        summary.update(status='failed', failed_utc=_utc(), error=str(exc))
        write_json(run/'manifest.json', summary)
        raise
