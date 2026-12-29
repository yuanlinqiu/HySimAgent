from pathlib import Path
import hashlib
import json
import math
import os
import sys
import uuid

# Use the same standard-library guard as the standalone meteorology CLI.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'preprocessing/met_forcing_prep/src'))
from met_forcing_prep.output_paths import ensure_writable_output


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
