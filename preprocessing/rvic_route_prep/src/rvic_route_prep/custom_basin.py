"""Immutable delineation attempts from accepted custom station snapshots."""
from __future__ import annotations

from datetime import datetime, timezone
import importlib.metadata
import json
from pathlib import Path
import shutil

import numpy as np
import rasterio
from shapely.geometry import mapping

from .custom_station import check_custom_station
from .utils import BuildError, _sha256, write_json


def _verify_records(records):
    for record in records.values():
        if record is None:
            continue
        if isinstance(record, dict) and 'sha256' in record and 'path' in record:
            path = Path(record['path'])
            if not path.is_file() or _sha256(path) != record['sha256']:
                raise BuildError(f'Accepted station input or artifact changed: {path}')


def _accepted_station(path):
    saved = json.loads(path.read_text(encoding='utf-8'))
    if (saved.get('status') != 'snapped' or not saved.get('handoff', {}).get('snapped_outlet')
            or saved.get('request', {}).get('basin_source') != 'custom_station_d8'):
        raise BuildError('Delineation requires an accepted custom-station-check --snap manifest')
    _verify_records(saved['inputs'])
    _verify_records(saved['artifacts'])
    # Re-evaluate the exact saved configuration. This also rechecks raw window
    # hashes and file metadata, not merely the selected pixel's coordinate.
    current = check_custom_station(Path(saved['inputs']['configuration']['path']), snap=True)
    if (current['status'] != 'snapped' or current['request'] != saved['request']
            or current['request_digest'] != saved['request_digest']
            or current['snapping'] != saved['snapping']
            or current['implementation'] != saved['implementation']
            or current['handoff']['snapped_outlet'] != saved['handoff']['snapped_outlet']):
        raise BuildError('Station configuration, source window or snapping implementation changed; '
                         'create a new station-check attempt')
    return saved


def delineate_custom_basin(station_manifest: Path, output_dir: Path) -> dict:
    """Save a complete native footprint without requiring MERIT-Basins vectors."""
    from .custom_delineation import delineate_request
    from .custom_snap_raster import _verify_header

    station_manifest = Path(station_manifest).expanduser().resolve()
    if station_manifest.is_dir():
        station_manifest /= 'manifest.json'
    output_dir = Path(output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=False)
    manifest_path = output_dir / 'manifest.json'
    report = dict(schema_version=1, status='delineating', execution_ready=False,
                  started_utc=datetime.now(timezone.utc).isoformat(), artifacts={})
    write_json(manifest_path, report)
    try:
        parent_hash = _sha256(station_manifest)
        report['inputs'] = dict(station_manifest=dict(path=str(station_manifest), sha256=parent_hash))
        saved = _accepted_station(station_manifest)
        report.update(request=saved['request'], request_digest=saved['request_digest'],
                      observations=saved['observations'],
                      stages=dict(configuration='validated', station_snapping='snapped',
                                  basin_delineation='running', routing='not_executed',
                                  simulation='not_executed', calibration='not_executed'))
        request = saved['request']
        selected = saved['handoff']['snapped_outlet']
        result = delineate_request(request, selected)
        report['delineation'] = result['report']
        report['inputs']['hydrography_window'] = result['metadata']
        # Materialize one output layer at a time; the native arrays can be large.
        for name, key, valid_key, nodata in (
            ('native_upstream_mask.tif', 'mask', None, 0),
            ('native_direction.tif', 'direction', 'valid', 247),
            ('native_upstream_area.tif', 'area', 'area_valid', -9999.),
        ):
            if valid_key is None:
                data = result[key].astype('uint8')
            elif key == 'direction':
                data = np.where(result[valid_key], result[key], nodata).astype('uint8')
            else:
                data = np.where(result[valid_key], result[key], nodata)
            path = output_dir / name
            with rasterio.open(path, 'w', driver='GTiff', height=data.shape[0], width=data.shape[1],
                               count=1, dtype=data.dtype, crs=result['crs'], transform=result['transform'],
                               nodata=nodata, compress='DEFLATE') as dataset:
                dataset.write(data, 1)
            report['artifacts'][path.stem] = dict(path=str(path), sha256=_sha256(path))
            del data
        geometry = output_dir / 'basin.geojson'
        write_json(geometry, dict(type='FeatureCollection', features=[dict(type='Feature',
            properties=dict(station_id=request['station']['station_id'],
                            basin_source='custom_station_d8', basis='D8_pixel_footprints'),
            geometry=mapping(result['footprint']))]))
        report['artifacts']['basin_geometry'] = dict(path=str(geometry), sha256=_sha256(geometry))
        # Preserve the accepted check alongside the exact parent hash. The
        # original source and prior attempts are never edited.
        snapshot = output_dir / 'station_manifest.json'
        shutil.copyfile(station_manifest, snapshot)
        report['artifacts']['station_manifest'] = dict(path=str(snapshot), sha256=_sha256(snapshot))
        if 'observations' in saved['artifacts']:
            observations = output_dir / 'observations.csv'
            shutil.copyfile(saved['artifacts']['observations']['path'], observations)
            report['artifacts']['observations'] = dict(path=str(observations), sha256=_sha256(observations))
        for layer in result['metadata']['layers'].values():
            for source in layer:
                with rasterio.open(source['path']) as dataset:
                    _verify_header(Path(source['path']), dataset, source)
        _verify_records(saved['inputs'])
        _verify_records(saved['artifacts'])
        if _sha256(station_manifest) != parent_hash or _sha256(snapshot) != parent_hash:
            raise BuildError('Accepted station manifest changed during delineation')
        report['implementation'] = {name: _sha256(Path(__file__).with_name(name)) for name in (
            'custom_basin.py', 'custom_delineation.py', 'custom_snap_raster.py', 'custom_station.py',
            'custom_snapping.py', 'custom_observations.py',
            'grdc_spatial.py', 'config.py', 'utils.py')}
        report['software'] = {name: importlib.metadata.version(name)
                              for name in ('numpy', 'rasterio', 'pyproj', 'shapely')}
        report['handoff'] = dict(station_id=request['station']['station_id'], basin_source='custom_station_d8',
            snapped_outlet=selected, basin_geometry=str(geometry), domain=None, routing_manifest=None)
        report['not_evaluated'] = ['independent basin boundary agreement',
            'VIC parameter and meteorological coverage', 'simulation, calibration and hydrological accuracy']
        report['stages']['basin_delineation'] = 'validated'
        report.update(status='delineated', completed_utc=datetime.now(timezone.utc).isoformat())
        write_json(manifest_path, report)
        return report
    except Exception as exc:
        report.update(status='failed', error=str(exc), failed_utc=datetime.now(timezone.utc).isoformat())
        if hasattr(exc, 'delineation_report'):
            report['delineation'] = exc.delineation_report
        if 'stages' in report:
            report['stages']['basin_delineation'] = 'failed'
        report.pop('handoff', None)
        write_json(manifest_path, report)
        raise
