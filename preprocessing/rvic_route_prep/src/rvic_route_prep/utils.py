"""Shared errors, checksums and atomic report writing for basin preparation."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any


class BuildError(RuntimeError):
    """Raised when inputs cannot safely produce validated routing products."""


class NativeWindowBudgetError(BuildError):
    """The aligned full window exceeds the registered pixel or memory budget."""

    def __init__(self, pixels, working_bytes, max_pixels, max_gib, window):
        self.pixels = pixels
        self.estimated_gib = working_bytes / 1024**3
        self.max_pixels = max_pixels
        self.max_gib = max_gib
        super().__init__(
            f'{window} needs {pixels:,} pixels and an estimated {self.estimated_gib:.3g} GiB; '
            f'limits: max_native_pixels={self.max_pixels:,}, max_memory_gb={self.max_gib:g}')


def native_window_bytes(pixels, max_pixels, max_gib, window='Native window'):
    """Check both ceilings before allocating native MERIT arrays."""
    working_bytes = pixels * 120
    if pixels > max_pixels or working_bytes > max_gib * 1024**3:
        raise NativeWindowBudgetError(pixels, working_bytes, max_pixels, max_gib, window)
    return working_bytes


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, payload: dict[str, Any]) -> None:
    """Write a report atomically within its destination directory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f'.{path.name}.tmp-{os.getpid()}')
    with temporary.open('w', encoding='utf-8') as stream:
        json.dump(payload, stream, indent=2, ensure_ascii=False)
        stream.write('\n')
    os.replace(temporary, path)
