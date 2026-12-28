from pathlib import Path
import hashlib
import json
import math
import os
import uuid


def ensure_writable_output(path, _seen=None):
    """The public W drive is an input source, never a result destination."""
    candidate = Path(path).absolute()
    public = Path('/mnt/w')
    if candidate.is_relative_to(public):
        raise ValueError('W is a read-only public data source; output refused: ' + str(path))
    # Resolve aliases before their suffix, so refusing a W destination never
    # needs a network lookup of a new result filename on the public disk.
    seen = set() if _seen is None else _seen
    for parent in reversed((candidate, *candidate.parents)):
        if parent.is_symlink():
            if parent in seen:
                raise ValueError('Output path contains a symlink loop: ' + str(path))
            target = parent.readlink()
            ensure_writable_output(target if target.is_absolute() else parent.parent/target, seen | {parent})
    if candidate.resolve().is_relative_to(public):
        raise ValueError('W is a read-only public data source; output refused: ' + str(path))


def read_config_json(path, *, encoding='utf-8', registrations=None):
    """Read user configuration without silently accepting duplicate or nonfinite values."""
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('Duplicate JSON key: ' + key)
            result[key] = value
        return result

    def invalid(value):
        raise ValueError('Non-finite JSON number: ' + value)

    def number(value):
        result = float(value)
        return result if math.isfinite(result) else invalid(value)

    try:
        content = Path(path).read_bytes()
        value = json.loads(content.decode(encoding), object_pairs_hook=pairs,
                           parse_constant=invalid, parse_float=number)
        if registrations is not None:
            registrations[str(Path(path).resolve())] = hashlib.sha256(content).hexdigest()
        return value
    except ValueError as exc:
        raise ValueError(f'{path}: {exc}') from exc


def write_json(path, value):
    path = Path(path)
    ensure_writable_output(path)
    temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        with temp.open('w') as f:
            json.dump(value, f, indent=2, ensure_ascii=False)
            f.write('\n')
            f.flush()
            os.fsync(f.fileno())
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def write_new_json(path, value):
    """Publish a complete record without replacing an existing attempt."""
    path = Path(path)
    ensure_writable_output(path)
    temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        with temp.open('x') as stream:
            json.dump(value, stream, indent=2, ensure_ascii=False, allow_nan=False)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def result_destination(path):
    if path is not None:
        path = Path(path)
        ensure_writable_output(path)
        if path.exists() or path.is_symlink() or not path.parent.is_dir():
            raise ValueError('--result-out requires a new file in an existing directory')


def emit_result(value, path=None):
    """Keep machine results separate from CLI progress and diagnostic logs."""
    if path is not None:
        write_new_json(path, value)
    print(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False))
