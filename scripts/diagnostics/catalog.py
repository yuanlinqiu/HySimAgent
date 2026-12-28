"""Build per-Run diagnostic catalogues from registered products; do not invoke preceding modules or select the newest directory."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import uuid

PROJECT = Path(__file__).resolve().parents[2]
TEXT = {'.json', '.md', '.txt', '.log', '.ini', '.cfg', '.csv', '.yaml', '.toml', '.py'}
PRODUCTS = TEXT | {'.nc', '.png', '.svg', '.pdf', '.geojson', '.tif'}
PRIVATE = re.compile(r'credential|secret|password|auth\.json|shared\.local|launcher\.local', re.I)
MAX_METADATA = 8 * 1024 * 1024


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def sha256(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     allow_nan=False).encode()).hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
    temporary.replace(path)


def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()
                if not any(x in k.lower() for x in ('api_key', 'secret', 'password', 'authorization', 'access_token'))}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value


def settings(project=PROJECT):
    project = Path(project).resolve()
    config = {'catalog': 'result/diagnostics/index.json'}
    for name in ('config/diagnostics.json', 'config/diagnostics.local.json'):
        path = project / name
        if path.is_file():
            config.update(read_json(path))
    path = Path(config['catalog'])
    config['catalog'] = str((project / path).resolve() if not path.is_absolute() else path.resolve())
    return config


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}', value):
        raise ValueError('Invalid diagnostic run ID')
    return value


def _inside(path, roots):
    return any(path == root or root in path.parents for root in roots)



def experiment_evidence(path):
    """Scheduler originals and final answers belong to external review; read scientific results from their numerical stages."""
    for parent in path.parents:
        if parent.name=='experiments' and parent.parent.name in ('results','result'):
            return True
        if parent.name=='runs' and parent.parent.name in ('results','result'):
            parts=path.relative_to(parent).parts
            if len(parts)>1 and re.fullmatch('[a-f0-9]{32}',parts[0]):
                return (parts[1] in ('agent','legacy-experiment','delivery')
                        or len(parts)==6 and parts[1]=='control' and parts[3]=='attempts' and parts[5]=='delivery.json')
    return False

def build(record, *, project=PROJECT):
    """The record must come from project registration or a file explicitly supplied by a standalone caller, never an arbitrary model-provided data path."""
    record = deepcopy(record)
    relocation = record.pop('_output_relocation', None)
    if relocation:
        from backend.run_evidence import remap_saved_paths
        record = remap_saved_paths(record, relocation)
    run_id = identifier(str(record.get('id') or record.get('task_id') or ''))
    roots = []
    for key in ('task_dir', 'output_dir', 'record_dir'):
        if record.get(key):
            path = Path(record[key])
            if not path.is_absolute():
                raise ValueError('Recorded data roots must be absolute')
            roots.append(path.resolve())
    # A standalone task may have only task_dir; additional archive roots must be explicitly declared in project configuration.
    source_roots = list(roots)
    config = settings(project)
    roots += [Path(p).resolve() for key in ('archive_roots', 'evidence_roots') for p in config.get(key, [])]
    contract = record.get('contract') if isinstance(record.get('contract'), dict) else {}
    catalog = dict(schema_version=1, run_id=run_id, status=record.get('status'),
                   identity=clean(contract), roots=[str(p) for p in roots],
                   source_roots=[str(p) for p in source_roots],
                   artifacts={}, missing=[], stages={}, not_evaluated=record.get('not_evaluated', []))
    if record.get('task_dir') and contract.get('purpose') == 'calibration':
        from .calibration_parameters import calibration_schema
        if schema := calibration_schema(record['task_dir'], relocation):
            catalog['calibration_parameters'] = schema
    if record.get('attempt'): catalog['attempt'] = record['attempt']
    experiments = Path(config['catalog']).parent.parent / 'experiments'
    pending, seen, cleanup_records, relative_bases = [], set(), [], {}

    def add(raw, module, role, origin, expected=None, state=None):
        if not isinstance(raw, str):
            return
        path = Path(raw)
        if not path.is_absolute():
            # Resolve relative references against the file registering them, not the process working directory.
            base = relative_bases.get(origin, Path(origin).parent if Path(origin).is_absolute() else None)
            if base is None:
                return
            path = base / path
        path = Path(os.path.abspath(path))
        # Check lexical scope first to avoid accessing NAS for every global source-manifest entry.
        if not _inside(path, roots) or PRIVATE.search(path.name) or path.suffix.lower() not in PRODUCTS:
            return
        key = 'a' + hashlib.sha256(str(path).encode()).hexdigest()[:16]
        if key in catalog['artifacts']:
            item = catalog['artifacts'][key]
            if item['module'] == 'task' and module != 'task':
                item['module'] = module
            if role not in item['roles']:
                item['roles'].append(role)
            if expected and not item.get('recorded_fingerprint'):
                item['recorded_fingerprint'] = expected
            return
        item = dict(id=key, path=str(path), module=module, roles=[role],
                    registration_source=origin, recorded_fingerprint=expected,
                    status='missing', stat=None)
        try:
            resolved = path.resolve()
            item['resolved_path'] = str(resolved)
            if (experiment_evidence(path) or experiment_evidence(resolved)
                    or path.is_relative_to(experiments) or resolved.is_relative_to(experiments.resolve())):
                return
            if not _inside(resolved, roots):
                item.update(status='inaccessible', reason='Archive/symlink target is outside declared data roots')
            elif path.is_file():
                st = path.stat()
                item.update(status='archived' if resolved != path else (state or 'available'),
                            stat={'size': st.st_size, 'mtime_ns': st.st_mtime_ns})
                if path.suffix.lower() == '.json' and st.st_size <= MAX_METADATA:
                    pending.append((path, module))
        except OSError as error:
            item.update(status='inaccessible', reason=type(error).__name__)
        catalog['artifacts'][key] = item

    def visit(value, module, origin, trail=''):
        if isinstance(value, dict):
            for key, item in value.items():
                if key in ('history', 'candidates', 'evaluations', 'trials', 'environment', 'diagnostic_catalog'):
                    continue
                role = module + '.' + str(key)
                if key in ('artifacts', 'fingerprint', 'fingerprints') and isinstance(item, dict):
                    for raw, meta in item.items():
                        if isinstance(meta, dict):
                            add(raw, module, module + '.artifact', origin, meta)
                elif key == 'stages' and isinstance(item, dict):
                    for stage, entry in item.items():
                        child = stage if module == 'task' else module + '.' + stage
                        if isinstance(entry, dict):
                            catalog['stages'][child] = entry.get('status')
                        visit(entry, child, origin)
                    continue
                elif isinstance(item, str):
                    if key not in ('prefix', 'binary', 'executable') and (Path(item).is_absolute() or
                            key in ('path', 'manifest', 'report', 'state', 'parameters', 'domain', 'file')):
                        add(item, module, role, origin)
                    if key in ('directory', 'run_dir', 'attempt', 'task_dir') and Path(item).is_absolute():
                        directory = Path(item)
                        if _inside(directory, roots):
                            # Supplement historical product records only from exact stage directories and known output names, never sibling attempts.
                            names = ('manifest.json', 'state.json', 'status.json', 'accepted.json',
                                     'case.json', 'global.txt', 'vic_timing.json', 'convolution.cfg',
                                     'vic_files.json', 'forcing.json', 'parameters.cfg', 'cleanup.json',
                                     'persistence.json', 'archive.json')
                            for name in names:
                                candidate = directory / name
                                if candidate.is_file():
                                    add(str(candidate), module, module + '.' + candidate.stem,
                                        origin, state='available_unregistered')
                            if 'forcing' in module:
                                for candidate in sorted(directory.glob('metsim_*.ini')):
                                    add(str(candidate), module, module + '.metsim_configuration', origin,
                                        state='available_unregistered')
                elif key in ('files', 'diagnostic_files', 'logs') and isinstance(item, list):
                    for raw in item:
                        add(raw, module, role, origin)
                visit(item, module, origin, trail + '.' + key)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, str):
                    add(item, module, module + '.files', origin)
                else:
                    visit(item, module, origin, trail)

    visit(record, 'task', record.get('record_path', 'bound run record'))
    for root in source_roots:
        for name in ('state.json', 'manifest.json', 'evidence.json', 'request.json', 'report.json', 'cleanup.json'):
            if (root / name).is_file():
                add(str(root / name), 'task', 'task.' + Path(name).stem, str(root / name))
    while pending:
        path, module = pending.pop(0)
        if str(path) in seen:
            continue
        seen.add(str(path))
        try:
            value = read_json(path)
            if relocation:
                value = remap_saved_paths(value, relocation)
            # When a build manifest declares run_dir, resolve its relative product paths against that directory.
            declared = value.get('run_dir') if isinstance(value,dict) else None
            if declared and Path(declared).is_absolute() and _inside(Path(declared), roots):
                relative_bases[str(path)] = Path(declared)
            elif path.name == 'build_report.json' and path.parent.name == 'reports':
                relative_bases[str(path)] = path.parent.parent
            if path.name == 'state.json' and module == 'task':
                catalog['status'] = value.get('status', catalog['status'])
                if not catalog['identity']:
                    catalog['identity'] = {k: value[k] for k in ('task_id', 'comid', 'period', 'station') if k in value}
                catalog['not_evaluated'] = value.get('not_evaluated', catalog['not_evaluated'])
            visit(value, module, str(path))
            if path.name == 'cleanup.json':
                cleanup_records.append((str(path), json.dumps(value)))
        except (OSError, ValueError) as error:
            catalog['missing'].append({'path': str(path), 'reason': type(error).__name__})
    for item in catalog['artifacts'].values():
        for receipt, contents in cleanup_records:
            if item['status'] == 'missing' and json.dumps(item['path']) in contents:
                item.update(status='cleaned', cleanup_record=receipt)
        item['roles'].sort()
    catalog['version'] = fingerprint(catalog)
    return catalog


def publish(record, *, project=PROJECT, index_path=None):
    """Write only the derived catalogue; never modify original state, manifests or numerical files."""
    index_path = Path(index_path or settings(project)['catalog']).resolve()
    catalog = build(record, project=project)
    directory = index_path.parent / 'runs' / catalog['run_id']
    path = directory / (catalog['version'] + '.json')
    if not path.exists():
        write_json(path, catalog)
    index_path.parent.mkdir(parents=True, exist_ok=True)
    with (index_path.parent / '.catalog.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        index = read_json(index_path) if index_path.is_file() else dict(schema_version=1, runs={})
        index['runs'][catalog['run_id']] = dict(path=str(path), version=catalog['version'],
            identity=catalog['identity'], status=catalog['status'])
        write_json(index_path, index)
    return catalog, str(path)


def load(index_path, run_id, version=None):
    index_path = Path(index_path).resolve()
    index = read_json(index_path)
    row = index['runs'][identifier(run_id)]
    if version is not None:
        if not re.fullmatch(r'[a-f0-9]{64}', version):
            raise ValueError('Invalid catalog version')
        path = index_path.parent / 'runs' / run_id / (version + '.json')
    else:
        path = Path(row['path'])
    if not path.resolve().is_relative_to(index_path.parent):
        raise ValueError('Catalog reference is outside its declared directory')
    catalog = read_json(path)
    expected = catalog.pop('version')
    if fingerprint(catalog) != expected or catalog['run_id'] != run_id:
        raise ValueError('Catalog identity/version changed')
    catalog['version'] = expected
    return catalog


def artifact(catalog, selector):
    rows = [item for key, item in catalog['artifacts'].items()
            if key == selector or selector in item['roles']]
    if len(rows) != 1:
        raise ValueError('Artifact must identify exactly one registered file; use its ID from the catalog')
    item = rows[0]
    if item['status'] not in ('available', 'available_unregistered', 'archived'):
        raise ValueError('Evidence unavailable: ' + item['status'])
    path = Path(item['path'])
    resolved = path.resolve()
    if experiment_evidence(path) or experiment_evidence(resolved):
        raise ValueError('Experiment answers and acceptance archives must be read through the designated batch-review entrypoint.')
    if str(resolved) != item['resolved_path'] or not path.is_file():
        raise ValueError('Artifact location changed or disappeared')
    st = path.stat()
    if dict(size=st.st_size, mtime_ns=st.st_mtime_ns) != item['stat']:
        raise ValueError('Artifact changed since catalog creation; refresh and identify the new version')
    digest = sha256(path)
    expected = item.get('recorded_fingerprint') or {}
    if expected.get('sha256') and expected['sha256'] != digest:
        raise ValueError('Artifact no longer matches its producer fingerprint')
    return path, dict(run_id=catalog['run_id'], catalog_version=catalog['version'],
                      artifact_id=item['id'], module=item['module'], path=str(path),
                      sha256=digest, producer_hash_verified=bool(expected.get('sha256')),
                      roles=item['roles'], identity=catalog['identity'])


def listing(catalog, module=None, offset=0, limit=40):
    rows = [dict(item) for item in catalog['artifacts'].values()
            if not module or item['module'].startswith(module)]
    if type(offset) is not int or type(limit) is not int or offset < 0 or not 1 <= limit <= 100:
        raise ValueError('Invalid catalog page')
    return dict(run_id=catalog['run_id'], identity=catalog['identity'], version=catalog['version'],
                **({'calibration_parameters': catalog['calibration_parameters']} if 'calibration_parameters' in catalog else {}),
                stages=catalog['stages'], artifacts=rows[offset:offset+limit],
                total=len(rows), next_offset=offset+limit if offset+limit < len(rows) else None,
                missing=catalog['missing'], not_evaluated=catalog['not_evaluated'])
