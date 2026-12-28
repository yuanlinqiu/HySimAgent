"""Resolve machine-local source registrations without changing saved task inputs."""
from copy import deepcopy
import os
from pathlib import Path
import re

if __package__:
    from .engine_json import read_config_json
else:
    from engine_json import read_config_json


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_SOURCES = ROOT / 'config/tasks/data-sources.local.json'
DEFAULT_VICGLOBAL_PROFILE = ROOT / '.venv/runtime.vic-parameter-prep.local.json'
WEATHER_VERSIONS = {'era5land': {'era5land'}, 'mswep_mswx': {'mswep', 'mswx'}}
WEATHER_VERSION_KEYS = set().union(*WEATHER_VERSIONS.values())
STATIC_VERSIONS = {'merit_basins', 'routing', 'merit_dem', 'vicglobal'}
SOURCE_PATHS = {
    'hydro': ('direction', 'upstream_area'),
    'merit_dem': ('root',),
    'vicglobal': ('root',),
    'era5land': ('root',),
    'mswep_mswx': ('root', 'mswx_root'),
}


def _object(value, label):
    if not isinstance(value, dict):
        raise ValueError(f'{label} must be a JSON object')
    return value


def _read_object(path, registrations=None):
    return _object(read_config_json(path, encoding='utf-8-sig', registrations=registrations), path)


def _path(value, directory, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{label} must be a nonempty path')
    expanded = os.path.expandvars(os.path.expanduser(value))
    if '$' in expanded:
        raise ValueError(f'{label} has an unresolved environment variable: {value}')
    return os.path.abspath(directory / expanded)


def _paths(mapping, keys, directory):
    for key in keys:
        if mapping.get(key) is not None:
            mapping[key] = _path(mapping[key], directory, key)


def _source_paths(sources, directory):
    for name, fields in SOURCE_PATHS.items():
        if name in sources:
            _paths(_object(sources[name], name), fields, directory)
    if 'merit_basins' in sources:
        vectors = _object(sources['merit_basins'], 'merit_basins')
        if 'partitions' in vectors:
            if not isinstance(vectors['partitions'], list):
                raise ValueError('merit_basins.partitions must be an array')
            for pair in vectors['partitions']:
                _paths(_object(pair, 'MERIT vector pair'), ('rivers', 'catchments'), directory)


def load_data_sources(settings, path, *, sections=None, registrations=None):
    """Read the explicit or checkout-default catalog and resolve its path fields."""
    if 'data_sources_profile' in settings:
        profile = Path(_path(settings['data_sources_profile'], Path(path).resolve().parent,
                             'data_sources_profile'))
    else:
        profile = DEFAULT_DATA_SOURCES
    try:
        catalog = _read_object(profile, registrations)
    except FileNotFoundError:
        if 'data_sources_profile' in settings:
            raise
        return {}
    object_sections = {'spatial', 'sources', 'data_versions', 'meteorology', 'calibration'}
    path_sections = {'vicglobal_profile', 'grdc_profile'}
    if type(catalog.get('schema_version', 1)) is not int or catalog.get('schema_version', 1) != 1:
        raise ValueError(f'Data source catalog schema_version must be 1: {profile}')
    unexpected = catalog.keys() - object_sections - path_sections - {'schema_version'}
    if unexpected:
        raise ValueError(f'Unknown data source catalog fields in {profile}: {", ".join(sorted(unexpected))}')
    if sections is not None:
        catalog = {name: value for name, value in catalog.items() if name in sections or name == 'schema_version'}
    for name in object_sections & catalog.keys():
        _object(catalog[name], name)
    directory = profile.resolve().parent
    _paths(catalog, path_sections, directory)
    _paths(catalog.get('spatial', {}), ('merit_root', 'grdc_stations', 'station_reference_areas'), directory)
    sources = catalog.get('sources', {})
    versions = catalog.get('data_versions', {})
    if sources.keys() & WEATHER_VERSIONS.keys() or versions.keys() & WEATHER_VERSION_KEYS:
        raise ValueError('Register weather sources and versions under meteorology in the data source catalog')
    _source_paths(sources, directory)
    for name, weather in catalog.get('meteorology', {}).items():
        _object(weather, f'meteorology.{name}')
        weather_sources = _object(weather.get('sources'), f'meteorology.{name}.sources')
        weather_versions = _object(weather.get('data_versions'), f'meteorology.{name}.data_versions')
        if len(weather_sources) != 1 or not weather_sources.keys() <= WEATHER_VERSIONS.keys():
            raise ValueError(f'meteorology.{name} must register one supported weather dataset')
        dataset = next(iter(weather_sources))
        if weather_versions.keys() != WEATHER_VERSIONS[dataset]:
            raise ValueError(f'meteorology.{name} must register the versions for {dataset}')
        _source_paths(weather_sources, directory)
    calibration = catalog.get('calibration', {})
    if 'observation_roots' in calibration:
        roots = calibration['observation_roots']
        if not isinstance(roots, list):
            raise ValueError('calibration.observation_roots must be an array of paths')
        calibration['observation_roots'] = [
            _path(root, directory, 'calibration.observation_roots') for root in roots
        ]
    return catalog


def _merge(defaults, overrides):
    result = deepcopy(defaults)
    for key, value in overrides.items():
        if isinstance(result.get(key), dict) and isinstance(value, dict):
            result[key] = _merge(result[key], value)
        else:
            result[key] = deepcopy(value)
    return result


def apply_preparation_sources(settings, catalog, meteorology_source=None):
    """Materialize source defaults. A named weather profile supplies one whole family."""
    result = deepcopy(_object(settings, 'input preparation'))
    result.pop('data_sources_profile', None)
    declared = result.pop('meteorology_source', None)
    selection = meteorology_source if meteorology_source is not None else declared
    explicit_sources = _object(result.get('sources', {}), 'sources')
    explicit_versions = _object(result.get('data_versions', {}), 'data_versions')
    sources = _merge(catalog.get('sources', {}), explicit_sources)
    versions = _merge(catalog.get('data_versions', {}), explicit_versions)
    explicit_vectors = explicit_sources.get('merit_basins')
    if isinstance(explicit_vectors, dict):
        for selected, other in (('partition_codes', 'partitions'), ('partitions', 'partition_codes')):
            if selected in explicit_vectors and other not in explicit_vectors:
                sources['merit_basins'].pop(other, None)
    if selection is not None:
        weather = catalog.get('meteorology', {})
        if not isinstance(selection, str) or selection not in weather:
            raise ValueError(f'Unknown meteorology_source: {selection!r}')
        sources = {name: value for name, value in sources.items() if name not in WEATHER_VERSIONS}
        versions = {name: value for name, value in versions.items() if name not in WEATHER_VERSION_KEYS}
        sources.update(deepcopy(weather[selection]['sources']))
        versions.update(deepcopy(weather[selection]['data_versions']))
    for name in SOURCE_PATHS.keys() | {'merit_basins'}:
        if name in sources:
            _object(sources[name], f'sources.{name}')
    request = result.get('request', {})
    if isinstance(request, dict) and 'station' in request:
        if result.get('grdc_profile') is None and result.get('grdc_stations') is None:
            if catalog.get('grdc_profile'):
                result['grdc_profile'] = catalog['grdc_profile']
            elif catalog.get('spatial', {}).get('grdc_stations'):
                result['grdc_stations'] = catalog['spatial']['grdc_stations']
    elif 'grdc' not in explicit_versions:
        versions.pop('grdc', None)
    if sources or 'sources' in result:
        result['sources'] = sources
    if versions or 'data_versions' in result:
        result['data_versions'] = versions
    return result


def apply_spatial_sources(settings, catalog):
    result = _merge(catalog.get('spatial', {}), settings)
    result.pop('data_sources_profile', None)
    return result


def apply_calibration_sources(settings, catalog):
    return _merge(catalog.get('calibration', {}), _object(settings, 'calibration'))


def _vicglobal_file(root, value):
    path = root / value
    try:
        resolved = path.resolve()
        # A registered regional directory can link to a different data disk.
        if path.is_relative_to(root) and '..' not in path.relative_to(root).parts:
            return resolved
        if resolved.is_relative_to(root.resolve()):
            return resolved
    except RuntimeError as error:
        raise ValueError(f'The VICGlobal file path cannot be resolved: {path}') from error
    raise ValueError(f'The VICGlobal file must be within the registered root directory: {path}')


def load_vicglobal_directories(profile_path, *, registrations=None):
    """Return canonical regional folders for a registered VICGlobal library."""
    profile = _read_object(profile_path, registrations)
    root = profile.get('vicglobal_root')
    pairs = profile.get('vicglobal_sources')
    if not isinstance(root, str) or not Path(root).is_absolute() or not isinstance(pairs, dict) or not pairs:
        raise ValueError(f'The VICGlobal registration must include an absolute root directory and regional file pairs: {profile_path}')
    root = Path(root)
    folders = {}
    for region, pair in pairs.items():
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*', region):
            raise ValueError(f'Invalid VICGlobal region name: {region}')
        if not isinstance(pair, dict) or any(not isinstance(pair.get(key), str) or not pair[key].strip()
                                             for key in ('parameters', 'domain')):
            raise ValueError(f'VICGlobal {region} requires parameters and domain registrations: {profile_path}')
        parameters = _vicglobal_file(root, pair['parameters'])
        domain = _vicglobal_file(root, pair['domain'])
        if (parameters.name != f'{region}_params.nc' or domain.name != f'{region}_domain.nc'
                or parameters.parent != domain.parent):
            raise ValueError(f'VICGlobal {region} file pairs must use standard filenames and be in the same directory: {profile_path}')
        folders[region] = str(parameters.parent)
    return folders


def _has_preparation_sources(settings):
    sources, versions = settings.get('sources'), settings.get('data_versions')
    if not isinstance(sources, dict) or not isinstance(versions, dict):
        return False
    weather = sources.keys() & WEATHER_VERSIONS.keys()
    if not STATIC_VERSIONS <= versions.keys() or len(weather) != 1:
        return False
    dataset = next(iter(weather))
    required = {
        'merit_basins': {'partitions'},
        'hydro': {'direction', 'upstream_area', 'area_units', 'area_provenance'},
        'merit_dem': {'root', 'pattern'},
        'vicglobal': {'root', 'region'},
        dataset: {'root', 'file_pattern'} if dataset == 'era5land' else {'root'},
    }
    if any(not isinstance(sources.get(name), dict) or not keys <= sources[name].keys()
           for name, keys in required.items()) or 'partition_codes' in sources['merit_basins']:
        return False
    request = settings.get('request')
    if isinstance(request, dict) and 'station' in request:
        if not (settings.get('grdc_stations') or settings.get('grdc_profile')) or 'grdc' not in versions:
            return False
    return WEATHER_VERSIONS[dataset] <= versions.keys()


def _merit_partitions(settings, spatial):
    codes = settings.pop('partition_codes')
    if 'partitions' in settings or not isinstance(codes, list) or not codes or any(
        not isinstance(code, str) or not re.fullmatch(r'[0-9]{2}', code) for code in codes
    ) or len(set(codes)) != len(codes):
        raise ValueError('merit_basins.partition_codes must list distinct two-digit strings in place of partitions')
    root = spatial.get('merit_root')
    if not root:
        raise ValueError('merit_basins.partition_codes requires catalog spatial.merit_root')
    pairs = []
    for code in codes:
        matches = []
        for river in sorted(Path(root).glob(f'riv_pfaf_{code}_*.shp')):
            catchment = river.with_name('cat_' + river.name[4:])
            if river.is_file() and catchment.is_file():
                matches.append(dict(rivers=str(river), catchments=str(catchment)))
        if len(matches) != 1:
            raise ValueError(f'Expected one paired MERIT shapefile set for partition {code} in {root}')
        pairs.extend(matches)
    settings['partitions'] = pairs
    for key in ('crs_if_missing', 'missing_crs_reason'):
        if key in spatial:
            settings.setdefault(key, spatial[key])


def resolve_preparation_sources(settings, path, *, registrations=None):
    """Resolve catalog-backed standalone input configs before module validation."""
    _object(settings, 'input preparation')
    if ({'data_sources_profile', 'meteorology_source'}.isdisjoint(settings)
            and _has_preparation_sources(settings)):
        return settings
    catalog = load_data_sources(settings, path, registrations=registrations, sections={
        'spatial', 'sources', 'data_versions', 'meteorology', 'vicglobal_profile', 'grdc_profile',
    })
    result = apply_preparation_sources(settings, catalog)
    sources = result.get('sources', {})
    vectors = sources.get('merit_basins')
    if isinstance(vectors, dict) and 'partition_codes' in vectors:
        _merit_partitions(vectors, catalog.get('spatial', {}))
    vicglobal = sources.get('vicglobal')
    if isinstance(vicglobal, dict) and vicglobal.get('region') and 'root' not in vicglobal:
        profile = catalog.get('vicglobal_profile') or DEFAULT_VICGLOBAL_PROFILE
        directories = load_vicglobal_directories(profile, registrations=registrations)
        region = vicglobal['region']
        if not isinstance(region, str) or region not in directories:
            raise ValueError(f'VICGlobal region is not registered: {region!r}')
        vicglobal['root'] = directories[region]
    return result
