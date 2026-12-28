#!/usr/bin/env python3
"""Prepare registered basin inputs from local MERIT sources, then hand off to run_task."""
from __future__ import annotations

import argparse
import configparser
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import re
import shlex
import shutil
import sys

from engine_json import emit_result, result_destination, read_config_json
from contracts import temporal_contract
from data_sources import resolve_preparation_sources
from request import (DEFAULTS, ROOT, analysis_input_paths, check_meteorology_output_paths, digest, ini,
                     meteorology_source_patterns, meteorology_version_keys, metsim_daily_source, normalize, normalize_analysis,
                     plan as task_plan, resolve, validate_station_target, write_ini)
from storage_registration import STORAGE_CONFIG, load_storage, storage_subdirectory


PROFILE_FILES = {
    'routing': ROOT/'preprocessing/rvic_route_prep/configs/merit_vector_basin.ini',
    'parameters': ROOT/'preprocessing/vic_parameter_prep/configs/vicglobal_target.ini',
    'meteorology': ROOT/'preprocessing/met_forcing_prep/configs/era5land_target.ini',
}
MSWEP_MSWX_PROFILE = ROOT/'preprocessing/met_forcing_prep/configs/mswep_mswx_target.ini'
MODEL_FILES = {'vic_global': ROOT/'config/vic/global_param.txt',
               'metsim': ROOT/'config/metsim/metsim.ini', 'convolution': ROOT/'config/rvic/convolution.cfg'}
OVERRIDE_SECTIONS = {'routing': {'validation', 'rvic'},
                     'parameters': {'build', 'snow_bands', 'source_repair'},
                     'meteorology': {'build', 'source'}}
PROTECTED_FIELDS = {'command', 'uh_box', 'uh_header_lines', 'dem_root', 'dem_pattern',
                    'file_layout', 'mswx_root', 'mswep_version', 'mswx_version', 'time_reference', 'time_reference_source',
                    'root', 'file_pattern', 'dataset', 'temporal_mode', 'precipitation_mode',
                    'time_basis', 'day_boundary_hour', 'allow_metadata_override', 'state_days',
                    'tp_file_pattern', 'tmin_file_pattern', 'tmax_file_pattern', 'wind_file_pattern'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def dump(path, value):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write('\n')


def record(path):
    path = Path(path).resolve()
    stat = path.stat()
    value = dict(path=str(path), bytes=stat.st_size, mtime_ns=stat.st_mtime_ns)
    if stat.st_size <= 4 * 1024**2:
        value['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
    return value


def object_keys(value, allowed, label, required=()):
    require(isinstance(value, dict), label + ' must be an object')
    require(not set(value)-set(allowed), label + ' has unknown fields: ' + ', '.join(sorted(set(value)-set(allowed))))
    require(set(required) <= set(value), label + ' is missing: ' + ', '.join(sorted(set(required)-set(value))))


def resolve_hydro_source(hydro, base):
    object_keys(hydro, {'direction', 'direction_pattern', 'upstream_area', 'upstream_area_pattern',
                        'area_units', 'area_provenance'}, 'hydro',
                {'direction', 'upstream_area', 'area_units', 'area_provenance'})
    require(hydro['area_provenance'] == 'official', 'MERIT Hydro upstream area requires area_provenance=official')
    require(hydro['area_units'] in ('km2', 'm2', 'ha'), 'Invalid upstream area units')
    require(bool(hydro['upstream_area']), 'Missing official MERIT Hydro upa raster: hydro.upstream_area')
    for key in ('direction', 'upstream_area'):
        hydro[key] = resolve(hydro[key], base)
        require(Path(hydro[key]).exists(), f'Missing hydro.{key} source: {hydro[key]}')


def resolve_output_paths(config, base):
    request = config['request']
    task_id = request['task_id']
    require(isinstance(task_id, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,100}', task_id),
            'Invalid task_id')
    missing = []
    for document, field in ((config, 'output_dir'), (request, 'output_root')):
        if field in document:
            document[field] = resolve(document[field], base)
        else:
            missing.append(field)
    if not missing:
        return
    directories = ('results_dir',) if 'output_root' in missing else ()
    storage = load_storage(ROOT, directories=directories)
    require(storage is not None,
            f'Missing {", ".join(missing)}; set paths explicitly or register storage in {STORAGE_CONFIG}')
    if 'output_dir' in missing:
        config['output_dir'] = str(storage_subdirectory(storage['storage_root'], 'input_preparation', task_id))
    if 'output_root' in missing:
        storage_subdirectory(storage['results_dir'], task_id)
        request['output_root'] = str(storage['results_dir'])


def read_config(path, *, content=None):
    path = Path(path).resolve()
    config = deepcopy(content) if content is not None else read_config_json(path)
    registrations = {}
    config = resolve_preparation_sources(config, path, registrations=registrations)
    keys = {'schema_version', 'output_dir', 'request', 'sources', 'runtime', 'data_versions',
            'preparation', 'profile_overrides', 'model_templates', 'grdc_profile', 'grdc_stations'}
    object_keys(config, keys, 'input preparation', keys-{'output_dir', 'preparation', 'profile_overrides',
        'model_templates', 'grdc_profile', 'grdc_stations'})
    require(config['schema_version'] == 1, 'Input preparation schema_version must be 1')
    request = config['request']
    request_keys = {'schema_version', 'task', 'task_id', 'basin', 'period', 'time_policy',
                    'forcing', 'output_root', 'resources', 'execution_policy', 'calibration', 'station', 'analysis'}
    object_keys(request, request_keys, 'request', request_keys-{'output_root', 'resources', 'execution_policy',
        'calibration', 'station', 'analysis'})
    if 'station' in request:
        validate_station_target(request['station'])
        profile_path, catalog = config.get('grdc_profile'), config.get('grdc_stations')
        require((profile_path is None) != (catalog is None), 'GRDC simulation requires one of grdc_profile or grdc_stations')
        if profile_path is not None:
            profile_path = Path(resolve(profile_path, path.parent))
            require(profile_path.is_file(), 'GRDC simulation requires grdc_profile')
            config['grdc_profile'] = str(profile_path)
            catalog = resolve(ini(profile_path).get('grdc', {}).get('stations'), profile_path.parent)
        else:
            catalog = config['grdc_stations'] = resolve(catalog, path.parent)
        require(Path(catalog).is_file(), 'Missing GRDC station catalog')
    else:
        require(not (config.get('grdc_profile') or config.get('grdc_stations')),
                'grdc_profile and grdc_stations require an explicit request.station')
    require(request['schema_version'] == 2 and request['task'] == 'simulate',
            'Preparation requires schema_version=2 and task=simulate')
    object_keys(request['basin'], {'comid'}, 'basin', {'comid'})
    require(re.fullmatch(r'[1-9][0-9]*', str(request['basin']['comid'])), 'Positive integer COMID required')
    resolve_output_paths(config, path.parent)
    temporal_contract(request['period'], request['time_policy'], request['task'])
    require(request['forcing'] == {'mode': 'run'},
            'Input preparation generates forcing=run tasks; use the registered/prepared input path for forcing reuse')
    checks_policy = 'inputs_once'
    require(request.get('execution_policy', {'checks': checks_policy}) == {'checks': checks_policy},
            'Input preparation requires ' + checks_policy + ' checks for this task')
    limits = {**DEFAULTS, **request.get('resources', {})}
    require(not limits.keys() - DEFAULTS.keys(), 'Unknown task resource field')
    for key, value in limits.items():
        require(isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0,
                'Invalid task resource: ' + key)
    require(type(limits['threads']) is int and limits['check_interval_seconds'] <= 10
            and limits['max_log_mb'] <= limits['max_file_gb']*1024 <= limits['max_task_gb']*1024,
            'Invalid thread, interval or log/file/task budget relationship')
    request['resources'] = limits
    request['execution_policy'] = {'checks': checks_policy}
    if 'analysis' in request:
        request['analysis'] = normalize_analysis(request['analysis'], path.parent, request['task'],
            request['time_policy'], request['basin']['comid'],
            station=request.get('station'))
    require(not request.get('calibration'), 'Simulation cannot declare a calibration profile')
    sources = config['sources']
    object_keys(sources, {'merit_basins', 'hydro', 'merit_dem', 'vicglobal', 'era5land', 'mswep_mswx'}, 'sources',
                {'merit_basins', 'hydro', 'merit_dem', 'vicglobal'})
    weather_keys = set(sources) & {'era5land', 'mswep_mswx'}
    require(len(weather_keys) == 1, 'Select exactly one meteorological source: era5land or mswep_mswx')
    weather_key = weather_keys.pop()
    vectors = sources['merit_basins']
    object_keys(vectors, {'partitions', 'crs_if_missing', 'missing_crs_reason'}, 'merit_basins', {'partitions'})
    require(isinstance(vectors['partitions'], list) and vectors['partitions'], 'Register vector partitions')
    require(not vectors.get('crs_if_missing') or bool(vectors.get('missing_crs_reason')),
            'An explicit missing CRS declaration requires missing_crs_reason')
    for pair in vectors['partitions']:
        object_keys(pair, {'rivers', 'catchments'}, 'vector partition', {'rivers', 'catchments'})
        for key in pair:
            pair[key] = resolve(pair[key], path.parent)
            require(Path(pair[key]).is_file(), 'Missing vector: ' + pair[key])
    hydro = sources['hydro']
    resolve_hydro_source(hydro, path.parent)
    allowed_sources = {'merit_dem': {'root', 'pattern'}, 'vicglobal': {'root', 'region'},
                       weather_key: ({'root', 'file_pattern'} if weather_key == 'era5land' else
                                     {'root', 'tp_file_pattern', 'tmin_file_pattern', 'tmax_file_pattern', 'wind_file_pattern'})}
    yearly = weather_key == 'mswep_mswx' and sources[weather_key].get('file_layout') == 'yearly'
    if yearly:
        allowed_sources[weather_key] = {'root', 'mswx_root', 'file_pattern', 'time_reference', 'time_reference_source'}
    for key, allowed in allowed_sources.items():
        optional = {'temporal_mode', 'precipitation_mode', 'tp_file_pattern', 'tmin_file_pattern',
                    'tmax_file_pattern', 'wind_file_pattern'} if key == weather_key else set()
        if key == 'mswep_mswx':
            optional |= {'dataset', 'file_pattern', 'file_layout', 'spatial_method', 'time_basis',
                         'day_boundary_hour', 'allow_metadata_override', 'gap_fill'}
            if yearly:
                optional |= {'mswep_version', 'mswx_version'}
        object_keys(sources[key], allowed | optional, key, allowed)
        sources[key]['root'] = resolve(sources[key]['root'], path.parent)
        require(Path(sources[key]['root']).is_dir(), 'Missing source root: ' + sources[key]['root'])
    weather = sources[weather_key]
    if yearly:
        weather['mswx_root'] = resolve(weather['mswx_root'], path.parent)
        require(Path(weather['mswx_root']).is_dir(), 'Missing MSWX source root: ' + weather['mswx_root'])
    if weather_key == 'mswep_mswx':
        require(weather.get('dataset', weather_key) == weather_key, 'MSWEP/MSWX source dataset must be mswep_mswx')
        weather['dataset'] = weather_key
    weather.setdefault('temporal_mode', 'daily' if weather_key == 'mswep_mswx' else 'hourly')
    weather.setdefault('precipitation_mode', 'daily_total' if weather['temporal_mode'] == 'daily' else 'forecast_accumulated')
    meteorology_source_patterns(weather)
    archive = request.get('calibration', {}).get('archive_root')
    check_meteorology_output_paths(weather, config['output_dir'], request['output_root'],
                                   resolve(archive, path.parent) if archive else None)
    region = sources['vicglobal']['region']
    require(region in ('africa', 'australia', 'eurasia', 'greenland', 'kamchatka', 'namerica', 'oceania', 'samerica'),
            'Select an explicit VICGlobal regional pair')
    for suffix in ('params', 'domain'):
        require((Path(sources['vicglobal']['root'])/f'{region}_{suffix}.nc').is_file(), 'Missing regional VICGlobal ' + suffix)
    dem = sources['merit_dem']
    require(not Path(dem['pattern']).is_absolute() and '..' not in Path(dem['pattern']).parts, 'DEM pattern must remain within its root')
    require(any(Path(dem['root']).glob(dem['pattern'])), 'No matching MERIT DEM tiles')
    versions = config['data_versions']
    version_keys = {'merit_basins', 'routing', 'vicglobal', 'merit_dem', *meteorology_version_keys(weather)}
    if request.get('station'):
        version_keys.add('grdc')
    object_keys(versions, version_keys, 'data_versions', version_keys)
    for key, value in versions.items():
        require(isinstance(value, str) and value.strip().lower() not in ('', 'unknown', 'latest', 'unspecified')
                and not value.startswith('REPLACE_'), 'Explicit source snapshot required: ' + key)
    hydro['version'] = versions['routing']
    runtime_keys = {'routing_python', 'parameters_python', 'meteorology_python', 'python', 'metsim_python', 'vic_binary'}
    object_keys(config['runtime'], runtime_keys, 'runtime', runtime_keys)
    for key, value in config['runtime'].items():
        value = resolve(value, path.parent)
        require(Path(value).is_file() and os.access(value, os.X_OK), 'Missing executable: ' + value)
        config['runtime'][key] = value
    prep_defaults = dict(buffer_m=10000, max_native_pixels=150_000_000, max_memory_gb=16,
                         min_free_gb=5, max_output_gb=2, maximum_area_relative_error=.01)
    object_keys(config.get('preparation', {}), set(prep_defaults), 'preparation')
    policy = {**prep_defaults, **config.get('preparation', {})}
    for key, value in policy.items():
        require(isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0,
                'Invalid preparation setting: ' + key)
    require(type(policy['max_native_pixels']) is int and policy['maximum_area_relative_error'] < 1,
            'Invalid native pixel budget or area tolerance')
    config['preparation'] = policy
    object_keys(config.get('model_templates', {}), set(MODEL_FILES), 'model_templates')
    config['model_templates'] = {key: resolve(config.get('model_templates', {}).get(key, str(value)), path.parent)
                                 for key, value in MODEL_FILES.items()}
    for value in config['model_templates'].values():
        require(Path(value).is_file(), 'Missing model template: ' + value)
    if registrations:
        config['source_registrations'] = registrations
    config['config_path'] = str(path)
    return config


def profiles(config):
    result = {}
    overrides = config.get('profile_overrides', {})
    object_keys(overrides, set(PROFILE_FILES), 'profile_overrides')
    for stage, path in profile_files(config).items():
        cp = configparser.ConfigParser(interpolation=None)
        cp.read(path)
        if stage == 'meteorology' and config['sources'].get('mswep_mswx', {}).get('file_layout') == 'yearly':
            for variable in ('tp', 'tmin', 'tmax', 'wind'):
                cp.remove_option('source', variable + '_file_pattern')
        stage_overrides = overrides.get(stage, {})
        object_keys(stage_overrides, OVERRIDE_SECTIONS[stage], stage + ' overrides')
        for section, fields in stage_overrides.items():
            object_keys(fields, set(cp[section])-PROTECTED_FIELDS, stage + '.' + section)
            for key, value in fields.items():
                require(isinstance(value, (str, int, float, bool)), 'Profile override must be a scalar')
                cp[section][key] = str(value).lower() if isinstance(value, bool) else str(value)
        result[stage] = cp
    require(config['preparation']['buffer_m'] >= float(result['routing']['outlet']['search_radius_m']),
            'Preparation buffer must cover the routing outlet search radius')
    return result


def profile_files(config):
    result = dict(PROFILE_FILES)
    if 'mswep_mswx' in config['sources']:
        result['meteorology'] = MSWEP_MSWX_PROFILE
    return result


def source_records(config):
    paths = {Path(config['config_path']), *profile_files(config).values(), *(Path(v) for v in config['model_templates'].values())}
    paths.add(ROOT/'preprocessing/rvic_route_prep/unit_hydrographs/UH_all.txt')
    if config['request'].get('analysis'):
        paths.update(map(Path, analysis_input_paths(config['request']['analysis'])))
    if config.get('grdc_profile'):
        profile = Path(config['grdc_profile'])
        paths.update((profile, Path(resolve(ini(profile)['grdc']['stations'], profile.parent))))
    elif config.get('grdc_stations'):
        paths.add(Path(config['grdc_stations']))
    for pair in config['sources']['merit_basins']['partitions']:
        for value in pair.values():
            p = Path(value)
            paths.update(p.parent.glob(p.stem + '.*') if p.suffix.lower() == '.shp' else [p])
    return [record(p) for p in sorted(paths) if p.is_file()]


def make_plan(config):
    from rvic_route_prep.merit_input_prep import assemble_vectors, plan_native, plan_dem
    profiles(config)
    recorded = source_records(config)
    vectors = {**config['sources']['merit_basins'],
               'maximum_area_relative_error': config['preparation']['maximum_area_relative_error']}
    comid = int(config['request']['basin']['comid'])
    polygon, reach, assembly = assemble_vectors(comid, vectors)
    native = plan_native(polygon, config['sources']['hydro'], config['preparation'])
    dem = plan_dem(polygon, config['sources']['merit_dem'])
    require(all(record(r['path']) == r for r in recorded), 'Vector/template inputs changed during preparation planning')
    estimated = native['pixels'] * 16 + len(assembly['upstream_comids']) * 4096 + 1024**2
    require(estimated <= config['preparation']['max_output_gb'] * 1024**3, 'Estimated prepared input size exceeds max_output_gb')
    view = dict(schema_version=1, status='planned', comid=comid, output_dir=config['output_dir'],
        request=config['request'], area_provenance=config['sources']['hydro']['area_provenance'],
        assembly=assembly, native_window=native, dem_index=dem, source_records=recorded,
        source_registrations=config.get('source_registrations', {}),
        estimated_output_bytes=estimated, config_digest=digest(config),
        scientific_validation='not_executed; downstream build and simulation preflight remain required')
    return view, polygon, reach


def copy_model_templates(config, directory):
    directory.mkdir()
    paths = {}
    for key, source in config['model_templates'].items():
        path = directory / (key + Path(source).suffix)
        if key == 'metsim' and 'mswep_mswx' in config['sources']:
            weather = metsim_daily_source('mswep_mswx')
            template = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=('#',))
            template.optionxform = str
            with Path(source).open(encoding='utf-8') as stream:
                template.read_file(stream)
            if not template.has_section('source'):
                template.add_section('source')
            for section, key_name, value in [('paths', 'daily_file_template', weather['daily_template']),
                                             ('source', 'name', weather['source_name'])]:
                # Runtime sets these two names in lowercase. Leave custom options in their original case.
                for existing in template.options(section):
                    if existing != key_name and existing.lower() == key_name:
                        template.remove_option(section, existing)
                template[section][key_name] = value
            with path.open('x', encoding='utf-8') as stream:
                template.write(stream)
        else:
            shutil.copyfile(source, path)
        paths[key] = str(path)
    return paths


def generate_configs(config, output):
    prepared_profiles = profiles(config)
    routing, parameters, meteorology = (prepared_profiles[key] for key in ('routing', 'parameters', 'meteorology'))
    cid = str(config['request']['basin']['comid'])
    sources, versions = config['sources'], config['data_versions']
    routing['case'].update(id='merit'+cid, run_id='candidate', output_root=str(output/'routing_work'))
    routing['basin'].update(path=str(output/'boundary.geojson'), id=cid)
    routing['outlet'].update(reach=str(output/'reach.geojson'), id=cid)
    routing['source'].update(dataset='merit_hydro', version=versions['routing'],
        direction=str(output/'native/direction.tif'), upstream_area=str(output/'native/upstream_area.tif'), area_units='km2')
    routing['build'].update(buffer_m=str(config['preparation']['buffer_m']),
        max_native_pixels=str(config['preparation']['max_native_pixels']),
        max_memory_gb=str(config['preparation'].get('max_memory_gb', 16)), plots='false')
    routing['rvic'].update(command=shlex.quote(config['runtime']['python']),
                           uh_box=str(output/'templates/UH_all.txt'))
    vg = sources['vicglobal']
    parameters['case']['id'] = 'merit'+cid
    parameters['paths'].update(source_parameters=str(Path(vg['root'])/(vg['region']+'_params.nc')),
        source_domain=str(Path(vg['root'])/(vg['region']+'_domain.nc')),
        output_root=str(output/'parameters_work'), promote_root='')
    parameters['paths'].pop('target_grid', None)
    parameters['source'].update(dataset='VICGlobal_'+vg['region'], version=versions['vicglobal'])
    parameters['snow_bands'].update(dem_root=str(output/'dem_index'), dem_pattern='*.vrt')
    meteorology['case']['id'] = 'merit'+cid
    meteorology['paths'].pop('domain', None)
    meteorology['paths'].update(output_root=str(output/'meteorology_work'),
                                promote_root='', elevation_root=str(output/'dem_index'))
    weather = sources['mswep_mswx'] if 'mswep_mswx' in sources else sources['era5land']
    # Remove only data-layout fields from the template; preserve explicitly configured processing options.
    for key in ('file_layout', 'file_pattern', 'mswx_root', 'mswep_version', 'mswx_version',
                'time_reference', 'time_reference_source', 'tp_file_pattern', 'tmin_file_pattern',
                'tmax_file_pattern', 'wind_file_pattern'):
        meteorology['source'].pop(key, None)
    meteorology['source']['dataset'] = 'mswep_mswx' if 'mswep_mswx' in sources else 'era5land'
    meteorology['source'].update({key: str(value).lower() if isinstance(value, bool) else str(value)
                                for key, value in weather.items()})
    meteorology['domain']['elevation_pattern'] = '*.vrt'
    meteorology['period'].update(config['request']['period'])
    for name, cp in [('routing', routing), ('parameters', parameters), ('meteorology', meteorology)]:
        with (output/(name+'.local.ini')).open('x') as stream:
            cp.write(stream)
    template_paths = copy_model_templates(config, output/'templates')
    shutil.copyfile(ROOT/'preprocessing/rvic_route_prep/unit_hydrographs/UH_all.txt', output/'templates/UH_all.txt')
    registry = dict(schema_version=2, vicglobal_root=vg['root'],
        basins={cid: {stage: str(output/(stage+'.local.ini')) for stage in PROFILE_FILES}},
        runtime=config['runtime'], templates=template_paths, data_versions=versions,
        source_verification={'mode': 'metadata'}, input_preparation=str(output/'manifest.json'))
    if config.get('grdc_profile'):
        registry['basins'][cid]['grdc'] = config['grdc_profile']
    elif config.get('grdc_stations'):
        grdc_profile = output/'grdc.local.ini'
        write_ini(grdc_profile, {'grdc': {'stations': config['grdc_stations']}})
        registry['basins'][cid]['grdc'] = str(grdc_profile)
    dump(output/'registry.local.json', registry)
    request = deepcopy(config['request'])
    request['registry'] = str(output/'registry.local.json')
    dump(output/'request.local.json', request)
    return output/'request.local.json'


def prepare(config):
    from rasterio.shutil import copy as raster_copy
    from rvic_route_prep.merit_input_prep import write_native, write_vectors
    from rvic_route_prep.basin_inputs import inventory_basin
    from rvic_route_prep.fixed_config import load_fixed_config
    from rvic_route_prep.utils import write_json
    output = Path(config['output_dir'])
    require(not output.exists(), 'Preparation output already exists; preserve the attempt and choose a new output_dir')
    view, polygon, reach = make_plan(config)
    ancestor = output.parent
    while not ancestor.exists():
        ancestor = ancestor.parent
    require(shutil.disk_usage(ancestor).free >= view['estimated_output_bytes'] + config['preparation']['min_free_gb']*1024**3,
            'Insufficient free space for prepared inputs and min_free_gb reserve')
    output.mkdir(parents=True, exist_ok=False)
    manifest = dict(schema_version=1, status='preparing', comid=view['comid'], started_utc=datetime.now(timezone.utc).isoformat(),
        plan=view, source_config=config['config_path'], area_provenance=view['area_provenance'],
        not_evaluated=['model execution', 'hydrological accuracy', 'VIC spinup sufficiency'])
    write_json(output/'manifest.json', manifest)
    try:
        snapshot = deepcopy(config)
        snapshot.pop('config_path')
        snapshot.pop('source_registrations', None)  # Parsed provenance is already recorded in the plan.
        snapshot['sources']['hydro'].pop('version')
        dump(output/'preparation.config.json', snapshot)
        dump(output/'plan.json', view)
        write_vectors(output, view['comid'], polygon, reach, view['assembly'])
        native = write_native(view['native_window'], config['sources']['hydro'], output/'native')
        dump(output/'native_inputs.json', native)
        (output/'dem_index').mkdir()
        for tile in view['dem_index']['tiles']:
            # A tiny VRT references unchanged original pixels and also works on
            # data disks that prohibit symlinks. No copy, warp or resampling.
            source = Path(tile['path'])
            require(source.stat().st_size == tile['size_bytes'] and source.stat().st_mtime_ns == tile['mtime_ns'],
                    'Selected DEM source changed during preparation')
            target = output/'dem_index'/(source.stem+'.vrt')
            require(not target.exists(), 'Duplicate DEM index basename: ' + target.name)
            raster_copy(source, target, driver='VRT')
        dump(output/'dem_index.json', view['dem_index'])
        request_path = generate_configs(config, output)
        inventory = inventory_basin(load_fixed_config(output/'routing.local.ini'))
        dump(output/'routing_inventory.json', inventory.metadata)
        normalized = normalize(request_path)
        downstream = task_plan(normalized)
        require(downstream['status'] == 'planned' and not downstream['blockers'],
                'Generated task is blocked: ' + str(downstream['blockers']))
        dump(output/'task_plan.json', downstream)
        require(all(record(r['path']) == r for r in view['source_records']), 'Source configuration/vector/template changed during build')
        products = [record(p) for p in sorted(output.rglob('*'))
                    if not p.is_symlink() and p.is_file() and p.name != 'manifest.json']
        require(sum(p['bytes'] for p in products) <= config['preparation']['max_output_gb']*1024**3,
                'Prepared inputs exceed max_output_gb; retain this failed attempt')
        software = {key: importlib.metadata.version(key) for key in ('numpy', 'pyogrio', 'rasterio', 'shapely', 'pyproj')}
        from rvic_route_prep import merit_input_prep, custom_snap_raster
        implementation = [record(p) for p in (Path(__file__), Path(merit_input_prep.__file__),
            Path(custom_snap_raster.__file__), ROOT/'scripts/orchestration/data_sources.py',
            ROOT/'scripts/orchestration/request.py',
            ROOT/'scripts/orchestration/storage_registration.py')]
        manifest.update(status='prepared', completed_utc=datetime.now(timezone.utc).isoformat(),
            outputs=products, software=software, implementation=implementation,
            handoff=dict(request=str(request_path), registry=str(output/'registry.local.json'),
                         request_digest=downstream['request_digest'], plan=str(output/'task_plan.json')),
            validation=dict(vector_topology='passed', native_inventory='passed', task_plan='passed',
                            routing_build='not_executed', simulation_preflight='not_executed'))
        write_json(output/'manifest.json', manifest)
        return dict(status='prepared', manifest=str(output/'manifest.json'), **manifest['handoff'])
    except Exception as exc:
        manifest.update(status='failed', error=str(exc), failed_utc=datetime.now(timezone.utc).isoformat())
        write_json(output/'manifest.json', manifest)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True, type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--plan', action='store_true', help='Read-only assembly/native-window plan (default)')
    mode.add_argument('--prepare', action='store_true', help='Create one new input attempt; launches no model')
    parser.add_argument('--result-out', type=Path, help='Write the structured result to a new JSON file, separately from progress output')
    args = parser.parse_args(argv)
    try:
        result_destination(args.result_out)
        require(Path(sys.prefix).resolve() == (ROOT/'.venv/route-prep').resolve(),
                'Use this checkout .venv/route-prep/bin/python for input preparation')
        # Only this CLI process receives its own GIS database environment.
        for key in ('PROJ_DATA', 'PROJ_LIB', 'GDAL_DATA'):
            os.environ.pop(key, None)
        os.environ['PROJ_DATA'] = str(Path(sys.prefix)/'share/proj')
        os.environ['GDAL_DATA'] = str(Path(sys.prefix)/'share/gdal')
        config = read_config(args.config)
        result = prepare(config) if args.prepare else make_plan(config)[0]
        emit_result(result, args.result_out)
        return 0
    except Exception as exc:
        print(json.dumps(dict(status='blocked', error=str(exc)), ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
