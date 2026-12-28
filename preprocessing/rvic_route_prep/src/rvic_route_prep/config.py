"""Configuration and packaged data-catalog handling."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path


class ConfigError(ValueError):
    """Raised when a route-preparation configuration is invalid."""


@dataclass(frozen=True)
class DatasetSpec:
    name: str
    title: str
    kind: str
    pattern: str
    ftype: str
    supported: bool
    recommended: bool
    resolution: str
    license: str
    url: str
    notes: str


def load_catalog() -> dict[str, DatasetSpec]:
    catalog_path = files("rvic_route_prep").joinpath("catalog.toml")
    with catalog_path.open("rb") as stream:
        raw = tomllib.load(stream)
    return {
        name: DatasetSpec(name=name, **values)
        for name, values in raw["datasets"].items()
    }


def _resolve_path(value: str, base_dir: Path) -> Path:
    expanded = Path(os.path.expandvars(os.path.expanduser(value.strip())))
    if not expanded.is_absolute():
        expanded = base_dir / expanded
    return expanded.resolve()
