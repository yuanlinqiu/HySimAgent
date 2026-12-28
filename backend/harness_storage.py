"""Atomic sanitized execution records, including Windows-mounted data volumes."""
import json
import os
from pathlib import Path
import uuid


def write_record(path, value):
    """Request owner-only mode; Windows volumes retain their own ACL semantics.

    Store no API keys or authorization tokens here. Native configuration and
    capability state belong in the private Linux control directory instead.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_name('.' + path.name + '.' + uuid.uuid4().hex + '.pending')
    try:
        descriptor = os.open(pending, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
            json.dump(value, stream, ensure_ascii=False, allow_nan=False, indent=2)
            stream.write('\n')
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)
