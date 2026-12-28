"""Resolve this checkout's machine-specific storage directories."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

if __package__:
    from .engine_json import ensure_writable_output, read_config_json
else:
    from engine_json import ensure_writable_output, read_config_json


STORAGE_CONFIG = Path('config/tasks/storage.local.json')
DIRECTORIES = ('results_dir', 'archives_dir', 'cache_dir')


def storage_subdirectory(base, *parts):
    """Resolve a directory below a registered base, allowing directories yet to be created."""
    candidate = base.joinpath(*parts)
    ensure_writable_output(candidate)
    resolved = candidate.resolve()
    if base not in resolved.parents:
        raise ValueError(f'{candidate} resolves outside registered directory {base}')
    for ancestor in (candidate, *candidate.parents):
        if ancestor.is_dir():
            break
        if ancestor.exists() or ancestor.is_symlink():
            raise ValueError(f'Storage path is not an available directory: {ancestor}')
    return resolved


def load_storage(project, *, directories=None, config_path=None):
    """Validate the root and selected directories. By default, check the full registration."""
    path = Path(config_path) if config_path is not None else Path(project) / STORAGE_CONFIG
    try:
        raw = read_config_json(path, encoding='utf-8-sig')
    except FileNotFoundError:
        if config_path is None and not path.is_symlink():
            return None
        raise

    if not isinstance(raw, dict) or type(raw.get('schema_version')) is not int or raw['schema_version'] != 1:
        raise ValueError(f'{path}: storage registration requires schema_version=1')
    if directories is None:
        required = {'schema_version', 'storage_root', *DIRECTORIES}
        if not required <= raw.keys() <= required | {'agent_runs_dir'}:
            raise ValueError(f'{path}: storage registration requires the storage template fields')
        directories = (*DIRECTORIES, 'agent_runs_dir') if 'agent_runs_dir' in raw else DIRECTORIES
    root_value = raw.get('storage_root')
    if not isinstance(root_value, str) or not Path(root_value).is_absolute():
        raise ValueError(f'{path}: storage_root must be an absolute path')
    root = Path(root_value)
    ensure_writable_output(root)
    if not root.is_dir():
        raise ValueError(f'{path}: storage_root is not an available directory: {root}')
    root = root.resolve()

    resolved = {'storage_root': root}
    for field in directories:
        value = raw.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f'{path}: {field} must be a relative subdirectory of storage_root')
        relative = Path(value)
        if relative.is_absolute() or not relative.parts or '..' in relative.parts:
            raise ValueError(f'{path}: {field} must be a relative subdirectory of storage_root')
        try:
            resolved[field] = storage_subdirectory(root, relative)
        except ValueError as error:
            raise ValueError(f'{path}: {field}: {error}') from error
    return resolved


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, help='Read an alternate storage registration')
    args = parser.parse_args(argv)
    project = Path(__file__).resolve().parents[2]
    path = args.config if args.config is not None else project / STORAGE_CONFIG
    try:
        paths = load_storage(project, config_path=path)
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(2, f'{error}\n')
    print(json.dumps({field: str(directory) for field, directory in paths.items()}, indent=2, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
