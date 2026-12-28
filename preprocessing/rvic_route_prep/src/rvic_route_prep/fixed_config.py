"""Configuration for a published basin and its paired native D8 hydrography."""
from __future__ import annotations

import configparser
from dataclasses import asdict, dataclass
import hashlib
import json
import math
from pathlib import Path
import re
import shlex

from .config import ConfigError, _resolve_path


@dataclass(frozen=True)
class FixedBasinConfig:
    config_path: Path
    case_id: str
    run_id: str
    output_root: Path
    boundary: Path
    boundary_layer: str | None
    boundary_id_field: str
    boundary_id: str
    direction: Path
    direction_pattern: str
    upstream_area: Path
    upstream_area_pattern: str
    dataset: str
    encoding: str
    area_units: str
    source_version: str
    source_url: str
    buffer_m: float
    max_native_pixels: int
    minimum_polygon_iou: float
    maximum_area_error: float
    minimum_uparea_ratio: float
    maximum_uparea_ratio: float
    max_unrepresented_fraction: float
    boundary_nodata_policy: str
    maximum_boundary_nodata_fraction: float
    resolution: float
    edge_origin_lon: float
    edge_origin_lat: float
    rvic_command: tuple[str, ...]
    uh_box: Path | None
    uh_header_lines: int
    velocity: float
    diffusion: float
    output_interval: int
    basin_flowdays: int
    cell_flowdays: int
    subset_days: int
    plots: bool
    outlet_mode: str = 'native_terminal'
    outlet_reach: Path | None = None
    outlet_reach_layer: str | None = None
    outlet_reach_id_field: str = ''
    outlet_reach_id: str = ''
    outlet_search_radius_m: float = 10000
    outlet_ambiguity_iou_margin: float = 1e-6
    recheck_products: bool = True
    outlet_longitude: float | None = None
    outlet_latitude: float | None = None
    area_method: str = 'polygon_intersection'
    outlet_boundary_mode: str = 'exact_footprint'
    max_memory_gb: float = 16

    @property
    def run_dir(self) -> Path:
        return self.output_root / self.case_id / self.run_id

    def as_dict(self) -> dict:
        result = json.loads(json.dumps(asdict(self), default=str))
        if self.recheck_products:
            result.pop('recheck_products')
        if self.area_method == 'polygon_intersection':
            result.pop('area_method')
        if self.outlet_boundary_mode == 'exact_footprint':
            result.pop('outlet_boundary_mode')
        for key in ('outlet_longitude', 'outlet_latitude'):
            if result[key] is None:
                result.pop(key)
        return result

    def fingerprint(self) -> str:
        data = self.as_dict()
        data.pop('config_path')
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def load_fixed_config(path: Path, run_id: str | None = None) -> FixedBasinConfig:
    path = path.expanduser().resolve()
    p = configparser.ConfigParser(interpolation=None)
    if not p.read(path, encoding='utf-8'):
        raise ConfigError(f'Configuration file does not exist: {path}')
    for section in ('case', 'basin', 'source'):
        if not p.has_section(section):
            raise ConfigError(f'Missing [{section}] section')
    base = path.parent
    def value(section, option, default=None):
        result = p.get(section, option, fallback=default)
        if result is None or not result.strip():
            raise ConfigError(f'Missing {section}.{option}')
        return result.strip()
    def pathname(section, option, default=None):
        return _resolve_path(value(section, option, default), base)
    try:
        dataset = value('source', 'dataset', 'merit_hydro')
        if dataset.startswith('merit') and dataset != 'merit_hydro':
            raise ConfigError('MERIT routing requires source.dataset=merit_hydro and official upstream area (upa)')
        encoding = value('source', 'encoding', 'arcgis')
        uh = p.get('rvic', 'uh_box', fallback='').strip()
        config = FixedBasinConfig(
            config_path=path, case_id=value('case', 'id'),
            run_id=run_id or value('case', 'run_id'),
            output_root=pathname('case', 'output_root', '../outputs'),
            boundary=pathname('basin', 'path'),
            boundary_layer=p.get('basin', 'layer', fallback='').strip() or None,
            boundary_id_field=p.get('basin', 'id_field', fallback='').strip(),
            boundary_id=p.get('basin', 'id', fallback='').strip(),
            direction=pathname('source', 'direction'),
            direction_pattern=value('source', 'direction_pattern', '**/*.tif'),
            upstream_area=pathname('source', 'upstream_area'),
            upstream_area_pattern=value('source', 'upstream_area_pattern', '**/*.tif'),
            dataset=dataset, encoding=encoding,
            area_units=value('source', 'area_units', 'km2'),
            source_version=value('source', 'version', 'unspecified'),
            source_url=p.get('source', 'url', fallback='').strip(),
            buffer_m=p.getfloat('build', 'buffer_m', fallback=10000),
            max_native_pixels=p.getint('build', 'max_native_pixels', fallback=150_000_000),
            max_memory_gb=p.getfloat('build', 'max_memory_gb', fallback=16),
            minimum_polygon_iou=p.getfloat('validation', 'minimum_polygon_iou', fallback=.99),
            maximum_area_error=p.getfloat('validation', 'maximum_area_relative_error', fallback=.01),
            minimum_uparea_ratio=p.getfloat('validation', 'minimum_uparea_ratio', fallback=.95),
            maximum_uparea_ratio=p.getfloat('validation', 'maximum_uparea_ratio', fallback=1.05),
            max_unrepresented_fraction=p.getfloat('validation', 'maximum_unrepresented_fraction', fallback=0),
            boundary_nodata_policy=value('validation', 'boundary_nodata_policy', 'error'),
            maximum_boundary_nodata_fraction=p.getfloat('validation', 'maximum_boundary_nodata_fraction', fallback=1e-5),
            resolution=p.getfloat('grid', 'resolution_deg', fallback=.1),
            edge_origin_lon=p.getfloat('grid', 'edge_origin_lon', fallback=0),
            edge_origin_lat=p.getfloat('grid', 'edge_origin_lat', fallback=0),
            rvic_command=tuple(shlex.split(value('rvic', 'command', 'conda run --no-capture-output -n rvic python'))),
            uh_box=_resolve_path(uh, base) if uh else None,
            uh_header_lines=p.getint('rvic', 'uh_header_lines', fallback=1),
            velocity=p.getfloat('rvic', 'velocity_m_s', fallback=1.5),
            diffusion=p.getfloat('rvic', 'diffusion_m2_s', fallback=800),
            output_interval=p.getint('rvic', 'output_interval_s', fallback=86400),
            basin_flowdays=p.getint('rvic', 'basin_flowdays', fallback=50),
            cell_flowdays=p.getint('rvic', 'cell_flowdays', fallback=5),
            subset_days=p.getint('rvic', 'subset_days', fallback=50),
            plots=p.getboolean('build', 'plots', fallback=True),
            outlet_mode=value('outlet', 'mode', 'native_terminal'),
            outlet_reach=pathname('outlet', 'reach') if p.get('outlet', 'reach', fallback='').strip() else None,
            outlet_reach_layer=p.get('outlet', 'layer', fallback='').strip() or None,
            outlet_reach_id_field=p.get('outlet', 'id_field', fallback='').strip(),
            outlet_reach_id=p.get('outlet', 'id', fallback='').strip(),
            outlet_search_radius_m=p.getfloat('outlet', 'search_radius_m', fallback=10000),
            outlet_ambiguity_iou_margin=p.getfloat('outlet', 'ambiguity_iou_margin', fallback=1e-6),
            recheck_products=p.getboolean('validation', 'recheck_products', fallback=True),
            outlet_longitude=p.getfloat('outlet', 'longitude', fallback=None),
            outlet_latitude=p.getfloat('outlet', 'latitude', fallback=None),
            area_method=value('grid', 'area_method', 'polygon_intersection'),
            outlet_boundary_mode=value('outlet', 'boundary_mode', 'exact_footprint'),
        )
    except (configparser.Error, ValueError) as exc:
        raise ConfigError(f'Invalid fixed-basin configuration: {exc}') from exc
    for name in ('case_id', 'run_id'):
        if (len(getattr(config, name)) > 180
                or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', getattr(config, name))):
            raise ConfigError(f'{name} must be a simple nonempty identifier')
    if config.encoding != 'arcgis':
        raise ConfigError('source.encoding must be arcgis')
    if config.area_method not in ('polygon_intersection', 'whole_native_pixels'):
        raise ConfigError('grid.area_method must be polygon_intersection or whole_native_pixels')
    if config.outlet_boundary_mode not in ('exact_footprint', 'published_polygon'):
        raise ConfigError('outlet.boundary_mode must be exact_footprint or published_polygon')
    if config.outlet_boundary_mode == 'published_polygon' and config.outlet_mode != 'native_pixel':
        raise ConfigError('outlet.boundary_mode=published_polygon requires outlet.mode=native_pixel')
    if config.area_method == 'whole_native_pixels' and config.outlet_mode == 'native_terminal':
        raise ConfigError('whole_native_pixels requires an explicit vector_reach or native_pixel outlet')
    if config.outlet_mode not in ('native_terminal', 'vector_reach', 'native_pixel'):
        raise ConfigError('outlet.mode must be native_terminal, vector_reach or native_pixel')
    if config.outlet_mode == 'native_pixel':
        if (config.outlet_longitude is None or config.outlet_latitude is None
                or not math.isfinite(config.outlet_longitude) or not math.isfinite(config.outlet_latitude)
                or not -180 < config.outlet_longitude < 180 or not -89 < config.outlet_latitude < 89):
            raise ConfigError('native_pixel requires finite interior WGS84 outlet.longitude/latitude')
        if config.outlet_reach is not None:
            raise ConfigError('native_pixel must not supply an outlet reach')
    if config.outlet_mode == 'vector_reach':
        if not config.outlet_reach or not config.outlet_reach_id_field or not config.outlet_reach_id:
            raise ConfigError('vector_reach requires outlet.reach/id_field/id')
        if config.outlet_reach_id != config.boundary_id:
            raise ConfigError('The outlet reach and vector basin must have the same identity')
        if not math.isfinite(config.outlet_search_radius_m) or not 0 < config.outlet_search_radius_m <= config.buffer_m:
            raise ConfigError('outlet.search_radius_m must be positive and no larger than build.buffer_m')
        if not 0 <= config.outlet_ambiguity_iou_margin <= .01:
            raise ConfigError('outlet.ambiguity_iou_margin must be within [0,0.01]')
    if config.area_units not in ('km2', 'm2', 'ha'):
        raise ConfigError('source.area_units must be km2, m2 or ha')
    if config.boundary_nodata_policy not in ('error', 'ignore_noncontributing'):
        raise ConfigError('validation.boundary_nodata_policy must be error or ignore_noncontributing')
    if bool(config.boundary_id_field) != bool(config.boundary_id):
        raise ConfigError('basin.id_field and basin.id must be supplied together')
    if config.resolution != .1:
        raise ConfigError('The fixed-basin workflow targets standard 0.1 degree grids')
    for name in ('buffer_m', 'velocity', 'diffusion', 'max_memory_gb'):
        if not math.isfinite(getattr(config, name)) or getattr(config, name) <= 0:
            raise ConfigError(f'{name} must be finite and positive')
    for name in ('minimum_polygon_iou', 'maximum_area_error', 'max_unrepresented_fraction',
                 'maximum_boundary_nodata_fraction'):
        if not 0 <= getattr(config, name) <= 1:
            raise ConfigError(f'{name} must be within [0,1]')
    if not (math.isfinite(config.minimum_uparea_ratio) and math.isfinite(config.maximum_uparea_ratio)
            and 0 < config.minimum_uparea_ratio <= 1 <= config.maximum_uparea_ratio):
        raise ConfigError('Upstream-area ratio bounds must bracket 1')
    if not (config.max_native_pixels > 0 and config.basin_flowdays > 0
            and 0 < config.cell_flowdays <= config.basin_flowdays
            and 0 < config.subset_days <= config.basin_flowdays):
        raise ConfigError('Invalid pixel budget or RVIC time horizon')
    if config.output_interval != 86400 or config.uh_header_lines < 0:
        raise ConfigError('RVIC output must be daily; UH header lines must be nonnegative')
    for origin in (config.edge_origin_lon, config.edge_origin_lat):
        if not math.isfinite(origin) or abs(origin/.1-round(origin/.1)) > 1e-8:
            raise ConfigError('Grid edge origins must be multiples of 0.1 degrees')
    if not config.rvic_command:
        raise ConfigError('rvic.command must name a Python interpreter command')
    return config
