"""Validate custom station inputs and optional daily observations before delineation."""
from __future__ import annotations

import configparser
from datetime import date
import hashlib
import json
import math
import os
from pathlib import Path
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .config import ConfigError, _resolve_path
from .custom_observations import normalize_custom_daily, read_custom_daily
from .station_csv import read_station_csv
from .utils import BuildError, _sha256, write_json


_FIELDS = {
    'station': {'id', 'name', 'longitude', 'latitude', 'crs', 'drainage_area_km2'},
    'observations': {'path', 'format', 'date_column', 'discharge_column', 'station_column',
                     'units', 'frequency', 'aggregation', 'day_timezone', 'start', 'end',
                     'missing_values'},
    'source': {'dataset', 'version', 'direction', 'direction_pattern', 'upstream_area',
               'upstream_area_pattern', 'encoding', 'area_units', 'upstream_area_provenance'},
    'delineation': {'method', 'study_bounds', 'snap_radius_m', 'snap_policy', 'max_native_pixels', 'max_memory_gb',
                    'maximum_snap_area_relative_error', 'minimum_channel_area_km2', 'ambiguity_distance_m',
                    'maximum_delineation_area_relative_error', 'selected_reach', 'selected_reach_origin', 'reviewed_candidate'},
}


def load_custom_station_config(path: Path) -> dict:
    """Read the version-one declaration; source rasters are not opened or scanned."""
    path = Path(path).expanduser().resolve()
    parser = configparser.ConfigParser(interpolation=None)
    try:
        if not parser.read(path, encoding='utf-8'):
            raise ConfigError(f'Configuration file does not exist: {path}')
    except configparser.Error as exc:
        raise ConfigError(f'Invalid custom station configuration: {exc}') from exc
    if parser.defaults():
        raise ConfigError('Custom station configuration does not allow DEFAULT settings')
    required = set(_FIELDS) - {'observations'}
    if not required <= set(parser.sections()) <= set(_FIELDS):
        raise ConfigError(f'Expected sections: {sorted(required)}; observations is optional')
    for section, allowed in _FIELDS.items():
        if not parser.has_section(section):
            continue
        unknown = set(parser[section]) - allowed
        if unknown:
            raise ConfigError(f'Unknown [{section}] settings: {sorted(unknown)}')

    def value(section, key, default=None):
        result = parser.get(section, key, fallback=default)
        if result is None or not result.strip():
            raise ConfigError(f'Missing [{section}] {key}')
        return result.strip()

    def choice(section, key, allowed):
        result = value(section, key)
        if result not in allowed:
            raise ConfigError(f'[{section}] {key} must be one of {sorted(allowed)}')
        return result

    def number(section, key, minimum, maximum, *, positive=False, default=None):
        try:
            result = float(value(section, key, default))
        except ValueError as exc:
            raise ConfigError(f'[{section}] {key} must be numeric') from exc
        if (not math.isfinite(result) or not minimum <= result <= maximum
                or (positive and result <= 0)):
            raise ConfigError(f'Invalid [{section}] {key}')
        return result

    def source_path(section, key, *, file_only=False):
        raw = value(section, key)
        if re.search(r'\$(?:\w+|\{[^}]+\})', os.path.expandvars(raw)):
            raise ConfigError(f'Unresolved environment variable in [{section}] {key}')
        result = _resolve_path(raw, path.parent)
        if not (result.is_file() if file_only else result.is_file() or result.is_dir()):
            raise ConfigError(f'[{section}] {key} does not name an existing input: {result}')
        return str(result)

    station_id = value('station', 'id')
    if len(station_id) > 180 or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', station_id):
        raise ConfigError('station.id must be a simple nonempty identifier (up to 180 characters)')
    station = dict(station_id=station_id, name=value('station', 'name', station_id),
        longitude=number('station', 'longitude', -180, 180),
        latitude=number('station', 'latitude', -90, 90),
        crs=choice('station', 'crs', {'EPSG:4326'}), drainage_area_km2=None)
    if parser.get('station', 'drainage_area_km2', fallback='').strip():
        station['drainage_area_km2'] = number('station', 'drainage_area_km2', 0, math.inf, positive=True)

    observations = None
    if parser.has_section('observations'):
        observation_format = choice('observations', 'format', {'csv', 'csv_ymd'})
        fixed_csv = observation_format == 'csv_ymd'
        observations = dict(path=source_path('observations', 'path', file_only=True),
            format=observation_format,
            date_column=None if fixed_csv else value('observations', 'date_column'),
            discharge_column='discharge_m3_s' if fixed_csv else value('observations', 'discharge_column'),
            station_column=parser.get('observations', 'station_column', fallback='').strip() or None,
            units=value('observations', 'units', 'm3/s') if fixed_csv else choice('observations', 'units', {'m3/s'}),
            frequency=value('observations', 'frequency', 'daily') if fixed_csv else choice('observations', 'frequency', {'daily'}),
            aggregation=value('observations', 'aggregation', 'mean') if fixed_csv else choice('observations', 'aggregation', {'mean'}),
            day_timezone=value('observations', 'day_timezone'))
        fixed_records = None
        if fixed_csv:
            if any(parser.has_option('observations', key) for key in
                   ('date_column', 'discharge_column', 'station_column', 'missing_values')):
                raise ConfigError('csv_ymd uses fixed year,month,day,discharge_m3_s columns and blank missing discharge; '
                                  'do not declare column bindings or missing_values')
            if (observations['units'], observations['frequency'], observations['aggregation']) != ('m3/s', 'daily', 'mean'):
                raise ConfigError('csv_ymd requires daily mean discharge in m3/s')
            try:
                fixed_records, _ = read_station_csv(Path(observations['path']))
            except ValueError as exc:
                raise ConfigError(str(exc)) from exc
        try:
            ZoneInfo(observations['day_timezone'])
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ConfigError('observations.day_timezone must be an IANA timezone, e.g. UTC or Asia/Shanghai') from exc
        for key in ('start', 'end'):
            default = str(min(fixed_records) if key == 'start' else max(fixed_records)) if fixed_csv else None
            raw = value('observations', key, default)
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', raw):
                raise ConfigError(f'observations.{key} must use YYYY-MM-DD')
            try:
                date.fromisoformat(raw)
            except ValueError as exc:
                raise ConfigError(f'Invalid observations.{key}: {raw}') from exc
            observations[key] = raw
        days = (date.fromisoformat(observations['end']) - date.fromisoformat(observations['start'])).days + 1
        if not 1 <= days <= 73200:
            raise ConfigError('Observation period must contain between 1 and 73200 inclusive calendar days')
        try:
            missing_values = [''] if fixed_csv else json.loads(value('observations', 'missing_values'))
        except (ValueError, TypeError) as exc:
            raise ConfigError('observations.missing_values must be a JSON array of strings') from exc
        if (not isinstance(missing_values, list) or any(not isinstance(item, str) for item in missing_values)
                or len(set(missing_values)) != len(missing_values)):
            raise ConfigError('observations.missing_values must be a JSON array of unique strings')
        for marker in missing_values:
            try:
                numeric = float(marker)
            except ValueError:
                continue
            if math.isfinite(numeric) and numeric >= 0:
                raise ConfigError('Missing-value markers cannot mask valid nonnegative discharge, including zero')
        observations['missing_values'] = missing_values

    provenance = choice('source', 'upstream_area_provenance', {'official'})
    source = dict(dataset=choice('source', 'dataset', {'merit_hydro'}),
        version=value('source', 'version'), direction=source_path('source', 'direction'),
        direction_pattern=value('source', 'direction_pattern', '**/*.tif'),
        upstream_area=source_path('source', 'upstream_area'),
        upstream_area_pattern=value('source', 'upstream_area_pattern', '**/*.tif'),
        encoding=choice('source', 'encoding', {'arcgis'}),
        area_units=choice('source', 'area_units', {'km2', 'm2', 'ha'}),
        upstream_area_provenance=provenance)
    if source['version'].lower() in {'unknown', 'latest', 'unspecified', 'replace_with_fixed_local_snapshot'}:
        raise ConfigError('source.version must identify a fixed local snapshot')
    for key in ('direction_pattern', 'upstream_area_pattern'):
        if Path(source[key]).is_absolute() or '..' in Path(source[key]).parts:
            raise ConfigError(f'source.{key} must stay within its registered input directory')
    if source['direction'] == source['upstream_area'] and (
            Path(source['direction']).is_file() or source['direction_pattern'] == source['upstream_area_pattern']):
        raise ConfigError('Direction and upstream area must identify distinct inputs')

    try:
        bounds = [float(item.strip()) for item in value('delineation', 'study_bounds').split(',')]
        max_pixels = int(value('delineation', 'max_native_pixels'))
    except ValueError as exc:
        raise ConfigError('Invalid delineation bounds or pixel budget') from exc
    if (len(bounds) != 4 or not all(math.isfinite(item) for item in bounds)
            or not -180 <= bounds[0] < bounds[2] <= 180
            or not -90 <= bounds[1] < bounds[3] <= 90):
        raise ConfigError('study_bounds must be west,south,east,north in WGS84 without antimeridian crossing')
    if not (bounds[0] <= station['longitude'] <= bounds[2] and bounds[1] <= station['latitude'] <= bounds[3]):
        raise ConfigError('Station coordinate is outside delineation.study_bounds')
    if max_pixels <= 0:
        raise ConfigError('delineation.max_native_pixels must be positive')
    delineation = dict(method=choice('delineation', 'method', {'merit_hydro_d8'}),
        study_bounds=bounds, bounds_crs='EPSG:4326', max_native_pixels=max_pixels,
        max_memory_gb=number('delineation', 'max_memory_gb', 0, math.inf, positive=True, default='16'),
        snap_radius_m=number('delineation', 'snap_radius_m', 0, math.inf, positive=True),
        snap_policy=choice('delineation', 'snap_policy', {'review_candidates'}),
        maximum_snap_area_relative_error=number('delineation', 'maximum_snap_area_relative_error', 0, 1, default='0.1'),
        maximum_delineation_area_relative_error=number('delineation', 'maximum_delineation_area_relative_error', 0, 1, default='0.05'),
        ambiguity_distance_m=number('delineation', 'ambiguity_distance_m', 0, math.inf, default='100'),
        minimum_channel_area_km2=None)
    for key in ('maximum_snap_area_relative_error', 'maximum_delineation_area_relative_error'):
        if delineation[key] >= 1:
            raise ConfigError(f'delineation.{key} must be within [0,1)')
    if parser.get('delineation', 'minimum_channel_area_km2', fallback='').strip():
        delineation['minimum_channel_area_km2'] = number('delineation', 'minimum_channel_area_km2', 0, math.inf, positive=True)
    if parser.has_option('delineation', 'selected_reach'):
        reach = source_path('delineation', 'selected_reach', file_only=True)
        delineation['selected_reach'] = dict(path=reach, sha256=_sha256(Path(reach)))
    for field in ('reviewed_candidate', 'selected_reach_origin'):
        if parser.has_option('delineation', field):
            try:
                lon, lat = map(float, value('delineation', field).split(','))
            except ValueError as exc:
                raise ConfigError(f'{field} must be a longitude,latitude pair in WGS84') from exc
            if not -180 <= lon <= 180 or not -90 <= lat <= 90:
                raise ConfigError(f'{field} is outside the WGS84 coordinate range')
            delineation[field] = [lon, lat]
    if 'selected_reach_origin' in delineation and 'selected_reach' not in delineation:
        raise ConfigError('selected_reach_origin requires selected_reach')
    return dict(schema_version=1, basin_source='custom_station_d8', station=station,
        observations=observations, source=source, delineation=delineation)


def check_custom_station(config_path: Path, output_dir: Path | None = None, *, snap: bool = False) -> dict:
    """Check station inputs, optionally snap native pixels and save a new handoff."""
    if output_dir is not None:
        output_dir = Path(output_dir).expanduser().resolve()
        if output_dir.exists():
            raise FileExistsError(f'Station-check output directory already exists: {output_dir}')

    config_path = Path(config_path).expanduser().resolve()
    config_hash = _sha256(config_path)
    request = load_custom_station_config(config_path)
    obs = request['observations']
    daily_path = daily_hash = None
    daily_metadata = coverage = None
    if obs is not None:
        daily_path = Path(obs['path'])
        daily_hash = _sha256(daily_path)
        if obs['format'] == 'csv_ymd':
            try:
                records, daily_metadata = read_station_csv(daily_path)
            except ValueError as exc:
                raise BuildError(str(exc)) from exc
            daily_metadata.update(station_id=request['station']['station_id'],
                                  identity_verification='request_file_binding')
        else:
            records, daily_metadata = read_custom_daily(daily_path, date_column=obs['date_column'],
                discharge_column=obs['discharge_column'], missing_values=tuple(obs['missing_values']),
                station_id=request['station']['station_id'], station_column=obs['station_column'])
        if (daily_path is not None and _sha256(daily_path) != daily_hash) or _sha256(config_path) != config_hash:
            raise BuildError('Custom station inputs changed during validation; use a stable snapshot')
        start, end = (date.fromisoformat(obs[key]) for key in ('start', 'end'))
        coverage = normalize_custom_daily(records, start, end)
    source_inputs = {}
    for key in ('direction', 'upstream_area'):
        source_path = Path(request['source'][key])
        stat = source_path.stat()
        source_inputs[key] = dict(path=str(source_path),
            kind='file' if source_path.is_file() else 'directory', size_bytes=stat.st_size,
            mtime_ns=stat.st_mtime_ns, verification='path_exists_only')
    report = dict(schema_version=1, status='interface_validated',
        validation_scope='custom_station_configuration_and_daily_csv' if obs else 'custom_station_configuration', execution_ready=False,
        request=request,
        request_digest=hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest(),
        inputs=dict(configuration=dict(path=str(config_path), sha256=config_hash),
                    observations=dict(path=str(daily_path), sha256=daily_hash) if obs else None, hydrography=source_inputs),
        implementation={path.name: _sha256(path) for path in
                        (Path(__file__), Path(__file__).with_name('custom_observations.py'),
                         Path(__file__).with_name('station_csv.py'))},
        observations=dict(metadata=daily_metadata, coverage=coverage,
            availability=('available' if coverage['valid_days'] else 'no_valid_observations') if obs else 'not_provided',
            day_alignment='source_calendar_date_no_timezone_shift', model_day_alignment='not_evaluated'),
        stages=dict(configuration='validated', daily_csv='validated' if obs else 'not_provided', source_paths='validated',
                    source_rasters='not_checked', station_snapping='not_executed',
                    basin_delineation='not_executed', routing='not_executed',
                    simulation='not_executed', calibration='not_executed'),
        handoff=dict(station_id=request['station']['station_id'], basin_source='custom_station_d8',
                     snapped_outlet=None, basin_geometry=None, domain=None, routing_manifest=None),
        not_evaluated=['source raster coverage, pairing, CRS and D8 topology',
            'snap candidates and selected native outlet', 'complete upstream catchment and pixel budget',
            'independent basin area and boundary agreement',
            'declared observation units, aggregation and day boundary against original provider records',
            'observation quality, calibration eligibility and hydrological accuracy'], artifacts={})
    if snap:
        from .custom_snapping import snap_custom_station
        spatial = snap_custom_station(request)
        report.update(status=spatial['status'], snapping=spatial,
            validation_scope='custom_station_configuration_daily_csv_and_native_snapping' if obs else 'custom_station_configuration_and_native_snapping')
        report['stages'].update(source_rasters='validated_snap_window', station_snapping=spatial['status'])
        report['handoff']['snapped_outlet'] = spatial['selected']
        report['inputs']['hydrography_window'] = spatial['raster_window']
        for name in ('custom_snapping.py', 'custom_snap_raster.py', 'grdc_spatial.py'):
            report['implementation'][name] = _sha256(Path(__file__).with_name(name))
        if 'selected_reach_review' in spatial or 'selected_reach_check' in spatial:
            report['implementation']['custom_merit.py'] = _sha256(Path(__file__).with_name('custom_merit.py'))
        report['not_evaluated'][:2] = ['source coverage and D8 topology outside the local snapping window']
        if (daily_path is not None and _sha256(daily_path) != daily_hash) or _sha256(config_path) != config_hash:
            raise BuildError('Custom station inputs changed during snapping; use a stable snapshot')
    if _sha256(config_path) != config_hash:
        raise BuildError('Custom station configuration changed during validation')
    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=False)
        manifest = output_dir / 'manifest.json'
        try:
            write_json(manifest, dict(schema_version=1, status='checking'))
            if obs is not None:
                normalized = output_dir / 'observations.csv'
                normalize_custom_daily(records, start, end, normalized)
                report['artifacts']['observations'] = dict(path=str(normalized), sha256=_sha256(normalized))
            write_json(manifest, report)
        except Exception as exc:
            write_json(manifest, dict(schema_version=1, status='failed', error=str(exc), configuration=str(config_path)))
            raise
    return report
