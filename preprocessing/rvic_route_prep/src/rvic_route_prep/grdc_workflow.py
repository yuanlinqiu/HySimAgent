"""Isolated, fingerprinted GRDC suitability checks for a prepared MERIT basin."""
from __future__ import annotations

from collections import Counter
import configparser
import csv
from dataclasses import asdict
import json
import logging
import math
from pathlib import Path
import shutil

from .basin_inputs import NativeCoverageError, inventory_basin, read_native
from .config import _resolve_path
from .fixed_config import load_fixed_config
from .fixed_pipeline import _utc, check_manifest
from .grdc_spatial import GEOD, NativeNetwork, SpatialPolicy
from .grdc_temporal import daily_source, load_temporal_config, prepare_observations, read_daily
from .utils import BuildError, _sha256, native_window_bytes, write_json

LOG = logging.getLogger(__name__)


def fingerprint(path, hash_content=False):
    path = Path(path).resolve()
    stat = path.stat()
    result = dict(path=str(path), size_bytes=stat.st_size, mtime_ns=stat.st_mtime_ns)
    if hash_content:
        result['sha256'] = _sha256(path)
    return result


def verify_fingerprints(records):
    for record in records:
        path = Path(record['path'])
        actual = fingerprint(path, 'sha256' in record)
        if actual != record:
            raise BuildError(f'Input changed since spatial check: {path}; create a new check')


def implementation():
    return {p.name: _sha256(p) for p in Path(__file__).parent.glob('*.py')}


def load_spatial_config(path):
    path = Path(path).expanduser().resolve()
    p = configparser.ConfigParser(interpolation=None)
    if not p.read(path, encoding='utf-8'):
        raise BuildError(f'Spatial configuration not found: {path}')
    def required(section, key):
        text = p.get(section, key, fallback='').strip()
        if not text:
            raise BuildError(f'Missing [{section}] {key}')
        return text
    route_path = _resolve_path(required('routing', 'config'), path.parent)
    config = load_fixed_config(route_path, p.get('routing', 'run_id', fallback=None))
    if not config.dataset.startswith('merit') and config.dataset != 'synthetic_d8':
        raise BuildError('GRDC spatial checks require a MERIT Hydro paired D8/area configuration')
    policy = SpatialPolicy(**{name: (p.getint if name == 'maximum_trace_steps' else p.getfloat)(
        'spatial', name, fallback=value) for name, value in asdict(SpatialPolicy()).items()})
    if p.has_section('spatial'):
        unknown = set(p['spatial'])-set(asdict(policy))
        if unknown:
            raise BuildError(f'Unknown spatial settings: {sorted(unknown)}')
    policy.validate()
    station_ids = [v.strip() for v in p.get('grdc', 'station_ids', fallback='').split(',') if v.strip()]
    accepted = p.get('grdc', 'accepted_outlet', fallback='').strip()
    if accepted and len(station_ids) != 1:
        raise BuildError('An accepted outlet requires exactly one explicit GRDC station ID')
    return dict(path=path, routing=config, policy=policy,
        temporal=load_temporal_config(p, path.parent),
        catalog=_resolve_path(required('grdc', 'stations'), path.parent),
        station_ids=station_ids, accepted_outlet=_resolve_path(accepted, path.parent) if accepted else None,
        output_dir=_resolve_path(required('case', 'output_dir'), path.parent))


def open_network(config):
    manifest = check_manifest(config)
    # The builder checks native inputs/arrays in both policies. inputs_once
    # records completion without the optional scan of its written products.
    report = config.run_dir / ('reports/validation_report.json' if config.recheck_products
                               else 'reports/build_report.json')
    expected = 'passed' if config.recheck_products else 'complete'
    if not report.is_file() or json.loads(report.read_text()).get('status') != expected:
        raise BuildError('The parent routing build lacks accepted ' + report.name)
    inputs = inventory_basin(config)
    files = [*inputs.direction_files, *inputs.area_files]
    recorded = {str(Path(r['path']).resolve()): r for r in manifest['sources']}
    for path in files:
        old = recorded.get(str(path.resolve()))
        if old is None or any(fingerprint(path)[k] != old[k] for k in ('size_bytes', 'mtime_ns')):
            raise BuildError(f'Native source differs from the accepted routing build: {path}')
    source_records = [fingerprint(f) for f in files]
    source_records += [fingerprint(config.config_path, True),
                       fingerprint(config.run_dir/'manifest.json', True), fingerprint(report, True)]
    network = NativeNetwork(*read_native(inputs, config), inputs.crs)
    diagnostic = json.loads((config.run_dir/'outputs/routing_diagnostics.json').read_text())
    outlet = network.pixel(diagnostic['outlet_lon'], diagnostic['outlet_lat'])
    if (not network.inside(outlet) or not network.valid[outlet]
            or not network.area_valid[outlet] or network.area[outlet] <= 0):
        raise BuildError('Accepted outlet is outside the valid original D8/area grid')
    lon, lat = network.coordinates(outlet)
    if GEOD.inv(lon, lat, diagnostic['outlet_lon'], diagnostic['outlet_lat'])[2] > .01:
        raise BuildError('Accepted outlet is not an original native pixel centre')
    verify_fingerprints(source_records)
    return inputs, network, outlet, source_records


def read_stations(path, station_ids):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        required = {'grdc_no', 'latitude', 'longitude', 'catchment_area_km2'}
        if not required.issubset(reader.fieldnames or []):
            raise BuildError(f'GRDC catalog must contain {sorted(required)}')
        rows = list(reader)
    ids = [row['grdc_no'] for row in rows]
    if any(not s or not s.isascii() or not s.isdigit() for s in ids) or len(set(ids)) != len(ids):
        raise BuildError('GRDC catalog requires unique numeric station identifiers')
    missing = set(station_ids)-set(ids)
    if missing:
        raise BuildError(f'Requested stations missing from catalog: {sorted(missing)}')
    return [r for r in rows if not station_ids or r['grdc_no'] in station_ids]


def snap_station(config, network, lon, lat, area, policy):
    """Read the full search window while retaining parent-network pixel indices."""
    snap = network.snap(lon, lat, area, policy)
    if snap.get('reason') != 'snap_window_outside_source_coverage':
        return snap, []
    r0, r1, c0, c1 = network.snap_window(lon, lat, policy)
    # snap_window bounds are inclusive. One extra pixel protects the halo from
    # floating-point rounding when the new window is aligned to the same grid.
    west, north = network.transform * (c0-1, r0-1)
    east, south = network.transform * (c1+2, r1+2)
    bounds = (west, south, east, north)
    try:
        inputs = inventory_basin(config, native_bounds=bounds)
    except NativeCoverageError as exc:
        return dict(snap, search_window=dict(requested_bounds=list(bounds),
                    source_crs=network.crs.to_string()),
                    detail=f'{exc}; provide paired native data covering the full station search radius and halo'), []
    pixels = math.prod(network.shape) + math.prod(inputs.shape)
    native_window_bytes(pixels, config.max_native_pixels, config.max_memory_gb, 'GRDC parent and station search windows')
    records = [fingerprint(path) for path in (*inputs.direction_files, *inputs.area_files)]
    search = NativeNetwork(*read_native(inputs, config), inputs.crs)
    snap = search.snap(lon, lat, area, policy)
    snap['search_window'] = inputs.metadata
    # grdc-parameters reopens the accepted parent window, so both selected and
    # candidate pixels must use that window's indices, never the auxiliary grid.
    for candidate in snap.get('candidates', []):
        candidate['pixel'] = list(network.pixel(candidate['longitude'], candidate['latitude']))
    selected = snap.get('selected')
    if selected:
        selected['pixel'] = list(network.pixel(selected['longitude'], selected['latitude']))
        if snap['status'] == 'snapped' and not network.inside(tuple(selected['pixel'])):
            snap.update(status='needs_review', reason='snapped_station_outside_parent_window',
                        detail='The nearest area-compatible station lies outside the accepted parent native window; '
                               'prepare a parent domain covering its complete upstream footprint')
    verify_fingerprints(records)
    return snap, records


def check_temporal_stations(settings, stations, run):
    """Evaluate the selected period independently of each station's spatial gate."""
    policy = settings['policy']
    fingerprints, artifacts = [], []
    for station in stations:
        row = station['catalog_record']
        source = daily_source(row, settings['data_root'])
        records, source_info, error = {}, {}, None
        source_status = 'no_daily_path' if source is None else 'daily_file_missing'
        if source is not None and source.is_file():
            fingerprints.append(fingerprint(source, True))
            try:
                records, source_info = read_daily(source, row['grdc_no'])
                source_status = 'loaded'
            except (BuildError, ValueError) as exc:
                source_status, error = 'invalid_daily_source', str(exc)
        if row.get('metadata_conflict', '').lower() not in ('', '0', 'false'):
            records, source_status = {}, 'station_metadata_conflict'
            error = 'Resolve conflicting station metadata before selecting observations'
        name = f'observations/{row["grdc_no"]}.csv'
        report = prepare_observations(records, policy, run/name,
            missing_reason='date_absent_from_source' if source_status == 'loaded' else source_status)
        report.update(source_status=source_status, source_path=str(source) if source else None,
            source=source_info, observation_file=name, policy=policy.report())
        supported = report['calibration']['coverage_passed']
        suitability = 'needs_review' if error else 'supported' if supported else 'unsupported'
        report['reason'] = (source_status if error or source_status != 'loaded' else
                            'calibration_coverage_passed' if supported else 'insufficient_calibration_coverage')
        if error:
            report['error'] = error
        station.update(temporal_suitability=suitability, temporal=report,
            spatial_temporal_eligible=(suitability == 'supported' and
                                      station['spatial_status'] == 'upstream_routing_candidate'))
        artifacts.append(name)
    return fingerprints, artifacts


def check_stations(path):
    settings = load_spatial_config(path)
    config, policy, run = settings['routing'], settings['policy'], settings['output_dir']
    if run.exists():
        raise BuildError(f'Spatial attempt already exists: {run}; choose a new output_dir')
    run.mkdir(parents=True, exist_ok=False)
    state = dict(status='running', started_utc=_utc(), spatial_config=str(settings['path']),
                 routing_config=str(config.config_path), routing_run_id=config.run_id,
                 routing_run=str(config.run_dir.resolve()), policy=asdict(policy),
                 calibration_ready=False, temporal_suitability='not_evaluated')
    write_json(run/'manifest.json', state)
    try:
        shutil.copyfile(settings['path'], run/'spatial_config.ini')
        records = [fingerprint(settings['catalog'], True), fingerprint(settings['path'], True)]
        rows = read_stations(settings['catalog'], settings['station_ids'])
        if settings['temporal'] and any('daily_path' not in row for row in rows):
            raise BuildError('Temporal checks require the daily_path column in the GRDC catalog')
        inputs, network, outlet, raw_records = open_network(config)
        records += raw_records
        ox, oy = network.coordinates(outlet)
        state.update(inputs=records, implementation_sha256=implementation(),
            outlet=dict(pixel=list(outlet), longitude=ox, latitude=oy,
                        upstream_area_km2=float(network.area[outlet])),
            native_inventory=inputs.metadata,
            mapping_basis='recomputed_from_catalog_coordinates_and_original_native_D8_and_area',
            distance_method='WGS84_geodesic_straight_line')
        results, invalid_coordinates, outside_radius = [], 0, 0
        for row in rows:
            item = dict(grdc_no=row['grdc_no'], station_name=row.get('station_name', ''),
                        catalog_record=row, spatial_status='needs_review',
                        calibration_ready=False, temporal_suitability='not_evaluated',
                        spatial_temporal_eligible=None)
            try:
                lon, lat = float(row['longitude']), float(row['latitude'])
                if not (-180 <= lon <= 180 and -90 < lat < 90):
                    raise ValueError('coordinates out of bounds')
            except ValueError:
                invalid_coordinates += 1
                if settings['station_ids']:
                    results.append(dict(item, reason='invalid_station_coordinates'))
                continue
            distance = float(GEOD.inv(lon, lat, ox, oy)[2])
            if distance > policy.upstream_distance_m+policy.snap_radius_m:
                outside_radius += 1
                if settings['station_ids']:
                    results.append(dict(item, spatial_status='unsupported', reason='outside_search_radius'))
                continue
            LOG.info('Checking GRDC %s against %s', row['grdc_no'], config.case_id)
            try:
                area = float(row['catchment_area_km2'])
                if not math.isfinite(area) or area <= 0:
                    raise ValueError('invalid station area')
            except ValueError:
                results.append(dict(item, reason='missing_or_invalid_reported_area'))
                continue
            if row.get('metadata_conflict', '').lower() not in ('', '0', 'false'):
                results.append(dict(item, reason='station_metadata_conflict'))
                continue
            item['original'] = dict(longitude=lon, latitude=lat, area_km2=area)
            if settings.get('accepted_outlet'):
                from .grdc_accepted import accepted_outlet
                snap, search_records = accepted_outlet(settings['accepted_outlet'], settings['catalog'],
                                                       row, config, network, policy)
                state['mapping_basis'] = 'accepted_native_outlet_verified_against_catalogue_and_parent_D8'
            else:
                snap, search_records = snap_station(config, network, lon, lat, area, policy)
            records += search_records
            item['snap'] = snap
            if snap['status'] != 'snapped':
                item.update(spatial_status='needs_review' if snap['status'] == 'needs_review' else 'unsupported',
                            reason=snap['reason'])
            else:
                try:
                    item.update(network.relationship(tuple(snap['selected']['pixel']), outlet, policy))
                except BuildError as exc:
                    item.update(spatial_status='needs_review', reason=str(exc))
            results.append(item)
        observation_artifacts = []
        if settings['temporal']:
            temporal_records, observation_artifacts = check_temporal_stations(settings['temporal'], results, run)
            records += temporal_records
            state.update(temporal_suitability='evaluated', temporal_policy=settings['temporal']['policy'].report(),
                temporal_status_counts=dict(Counter(r['temporal_suitability'] for r in results)),
                spatial_temporal_eligible_stations=[r['grdc_no'] for r in results if r['spatial_temporal_eligible']])
        verify_fingerprints(records)
        write_json(run/'stations.json', dict(stations=results))
        features = []
        for row in results:
            for kind, point in [('original', row.get('original')),
                                ('snapped', row.get('snap', {}).get('selected'))]:
                if point:
                    features.append(dict(type='Feature', properties=dict(grdc_no=row['grdc_no'],
                        kind=kind, spatial_status=row['spatial_status']), geometry=dict(type='Point',
                        coordinates=[point['longitude'], point['latitude']])))
        features.append(dict(type='Feature', properties=dict(kind='model_native_outlet'),
                             geometry=dict(type='Point', coordinates=[ox, oy])))
        write_json(run/'locations.geojson', dict(type='FeatureCollection', features=features))
        state.update(status='complete', completed_utc=_utc(), checked_stations=len(results),
            catalog_stations=len(rows), skipped_invalid_coordinates=invalid_coordinates,
            skipped_outside_radius=outside_radius,
            spatial_status_counts=dict(Counter(r['spatial_status'] for r in results)),
            artifacts={name: _sha256(run/name) for name in
                       ['stations.json', 'locations.geojson', 'spatial_config.ini', *observation_artifacts]},
            not_evaluated=([] if settings['temporal'] else ['flow_record_coverage']) +
                ['observation_quality_beyond_daily_validity_and_coverage', 'observation_model_day_boundary',
                 'reservoir_and_diversion_effects', 'parameter_transfer', 'calibration', 'hydrological_accuracy'])
        write_json(run/'manifest.json', state)
        return state
    except Exception as exc:
        state.update(status='failed', error=str(exc), failed_utc=_utc())
        write_json(run/'manifest.json', state)
        raise


def verified_spatial_run(path):
    run = Path(path).resolve()
    state = json.loads((run/'manifest.json').read_text())
    if state['status'] != 'complete':
        raise BuildError('Spatial check did not complete')
    if state['implementation_sha256'] != implementation():
        raise BuildError('Implementation changed since spatial check; run a fresh check')
    verify_fingerprints(state['inputs'])
    for name, checksum in state['artifacts'].items():
        if _sha256(run/name) != checksum:
            raise BuildError(f'Spatial artifact changed: {name}')
    return state, json.loads((run/'stations.json').read_text())['stations']
