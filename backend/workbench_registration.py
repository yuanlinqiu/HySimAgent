"""Resolve the same spatial and workflow registration for web and native clients."""
from pathlib import Path

from .vicglobal import validate_source_settings
from scripts.orchestration.data_sources import (
    DEFAULT_VICGLOBAL_PROFILE, apply_calibration_sources, apply_preparation_sources,
    apply_spatial_sources, load_data_sources, load_vicglobal_directories,
)
from scripts.orchestration.engine_json import read_config_json
from scripts.orchestration.storage_registration import load_storage, storage_subdirectory


def read_object(path):
    if path.stat().st_size > 1024**2:
        raise ValueError(f'The configuration must be smaller than 1 MiB: {path}')
    value = read_config_json(path, encoding='utf-8-sig')
    if not isinstance(value, dict):
        raise ValueError(f'The configuration must be a JSON object: {path}')
    return value


def load_spatial_settings(path):
    settings = read_object(Path(path))
    return apply_spatial_sources(settings, load_data_sources(settings, path, sections={'spatial'}))


def load_routing_settings(path):
    """Read the native routing inputs needed for a spatial review."""
    settings = read_object(Path(path))
    catalog = load_data_sources(settings, path, sections={'sources', 'data_versions'})
    preparation = settings.get('input_preparation', {})
    if not isinstance(preparation, dict):
        raise ValueError('The workflow input_preparation must be a JSON object.')
    return apply_preparation_sources(
        {key: value for key, value in preparation.items() if key != 'meteorology_source'}, catalog)


def load_observation_settings(path):
    settings = read_object(Path(path))
    catalog = load_data_sources(settings, path, sections={'calibration'})
    if 'calibration' in settings or catalog.get('calibration'):
        settings['calibration'] = apply_calibration_sources(settings.get('calibration', {}), catalog)
    return settings


def load_workflow_settings(path, *, settings=None, registrations=None):
    """Materialize the inputs a run will use before readiness, planning and fingerprinting."""
    path = Path(path)
    settings = read_object(path) if settings is None else dict(settings)
    validate_source_settings(settings)
    catalog = load_data_sources(settings, path, registrations=registrations)
    # Standalone preparation can fix one region. The workbench selects its pair
    # from the reviewed basin extent and the installed regional library.
    catalog.get('sources', {}).pop('vicglobal', None)
    settings.pop('data_sources_profile', None)
    weather = settings.pop('meteorology_source', None)
    if 'input_preparation' in settings or weather is not None:
        settings['input_preparation'] = apply_preparation_sources(settings.get('input_preparation', {}), catalog, weather)
    if 'calibration' in settings or catalog.get('calibration'):
        settings['calibration'] = apply_calibration_sources(settings.get('calibration', {}), catalog)

    if 'vicglobal_profile' in settings:
        reference = settings.pop('vicglobal_profile')
        if not isinstance(reference, str) or not reference.strip() or 'vicglobal_sources' in settings:
            raise ValueError('vicglobal_profile must be a path and cannot be combined with inline vicglobal_sources.')
        profile_path = path.resolve().parent / reference
    elif 'vicglobal_sources' in settings:
        return settings
    elif catalog.get('vicglobal_profile'):
        profile_path = Path(catalog['vicglobal_profile'])
    else:
        profile_path = DEFAULT_VICGLOBAL_PROFILE
        if not profile_path.is_file():
            return settings
    settings['vicglobal_sources'] = load_vicglobal_directories(profile_path, registrations=registrations)
    return settings


def _registration(folder, registration):
    path = registration or folder/'workbench-execution.local.json'
    mapping = {}
    if registration is not None or path.is_file():
        mapping = read_object(path)
        fields = {'schema_version', 'control_root', 'spatial_config', 'workflow_config', 'task_archive_root'}
        if type(mapping.get('schema_version')) is not int or mapping['schema_version'] != 1 or mapping.keys() - fields:
            raise ValueError('The execution registration must use the fields in workbench-execution.example.json.')
    return path, mapping


def _registered_path(path, mapping, key):
    raw = mapping.get(key)
    if raw is None:
        return None
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError(f'The execution registration field {key} must be a path.')
    return (path.parent / raw).resolve()


def load_registration(project, *, registration=None, runtime=None, spatial_config=None, workflow_config=None):
    project = Path(project)
    folder = project/'config/tasks'
    path, mapping = _registration(folder, registration)

    def location(option, key, default, legacy=None):
        if option is not None:
            return option.resolve()
        registered = _registered_path(path, mapping, key)
        if registered is not None:
            return registered
        if legacy is not None and not default.is_file() and legacy.is_file():
            return legacy
        return default

    return (
        location(runtime, 'control_root', project/'backend/.cache/workbench'),
        location(spatial_config, 'spatial_config', folder/'workbench-spatial.local.json', project/'frontend/config.local.json'),
        location(workflow_config, 'workflow_config', folder/'workbench-workflow.local.json', project/'frontend/workflow.local.json'),
    )


def load_archive_root(project, *, registration=None):
    """Return the trusted archive setting, independently of frozen workflow profiles."""
    path, mapping = _registration(Path(project)/'config/tasks', registration)
    return _registered_path(path, mapping, 'task_archive_root')


def workbench_output_root(settings, project):
    explicit = settings.get('output_root')
    if explicit is not None:
        if not isinstance(explicit, str) or not explicit.strip():
            raise ValueError('The workbench output_root must be a nonempty path.')
        return Path(explicit).resolve()
    storage = load_storage(project, directories=('results_dir',))
    return storage_subdirectory(storage['results_dir'], 'workbench') if storage else None


def workbench_data_cache_default(settings, project):
    use_registered = settings.get('use_registered_data_cache', True)
    if type(use_registered) is not bool:
        raise ValueError('use_registered_data_cache must be a boolean.')
    if not use_registered or settings.get('data_cache_root') is not None:
        return None
    storage = load_storage(project, directories=('cache_dir',))
    if storage is None:
        return None
    return storage_subdirectory(storage['cache_dir'], 'frontend', 'merit')
