"""Configuration loading for the MetSim input-preparation workflow."""

from __future__ import annotations

import configparser
import os
import math
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Any


class ConfigError(ValueError):
    """Raised when an input-preparation configuration is invalid."""


SUPPORTED_DATASETS = {"era5land", "mswep_mswx"}
MASK_MODES = {"all_ones", "domain"}
TIME_BASES = {"source_native", "local", "utc"}
DAILY_VARIABLES = ("tp", "tmin", "tmax", "wind")


@dataclass(frozen=True)
class CaseConfig:
    case_id: str
    grid_id: str


@dataclass(frozen=True)
class PathsConfig:
    domain: Path
    output_root: Path
    promote_root: Path | None
    elevation_root: Path


@dataclass(frozen=True)
class SourceConfig:
    dataset: str
    root: Path
    time_basis: str
    day_boundary_hour: int
    allow_metadata_override: bool
    file_pattern: str
    spatial_method: str
    precipitation_mode: str
    accumulation_tolerance_m: float
    temporal_mode: str
    gap_fill: str
    gap_fill_max_distance_km: float
    gap_fill_max_fraction: float
    daily_file_patterns: dict[str, str] = field(default_factory=dict)
    file_layout: str = 'daily'
    mswx_root: Path | None = None
    time_reference_source: str = ''


@dataclass(frozen=True)
class PeriodConfig:
    start: date
    end: date


@dataclass(frozen=True)
class DomainConfig:
    mask_mode: str
    elevation_pattern: str
    elevation_dataset: str
    elevation_method: str


@dataclass(frozen=True)
class BuildConfig:
    state_days: int
    compression_level: int
    hourly_cache_max_mb: int = 256
    year_workers: int = 2


@dataclass(frozen=True)
class ValidationConfig:
    strict: bool
    coordinate_tolerance_deg: float
    temperature_min_c: float
    temperature_max_c: float
    wind_max_ms: float
    elevation_min_m: float
    elevation_max_m: float
    recheck_products: bool = True


@dataclass(frozen=True)
class MetForcingConfig:
    config_path: Path
    case: CaseConfig
    paths: PathsConfig
    source: SourceConfig
    period: PeriodConfig
    domain: DomainConfig
    build: BuildConfig
    validation: ValidationConfig

    def as_dict(self) -> dict[str, Any]:
        value = asdict(self)
        if self.source.file_layout == 'daily':
            for key in ('mswx_root', 'time_reference_source'):
                value['source'].pop(key)
            if self.source.dataset == 'era5land':
                value['source'].pop('file_layout')
        if not self.source.daily_file_patterns:
            value['source'].pop('daily_file_patterns')
        if self.validation.recheck_products:
            value['validation'].pop('recheck_products')

        def normalize(obj: Any) -> Any:
            if isinstance(obj, Path):
                return str(obj)
            if isinstance(obj, date):
                return obj.isoformat()
            if isinstance(obj, dict):
                return {key: normalize(item) for key, item in obj.items()}
            if isinstance(obj, list):
                return [normalize(item) for item in obj]
            return obj

        return normalize(value)


def _resolve_path(value: str, base_dir: Path) -> Path:
    expanded = Path(os.path.expandvars(os.path.expanduser(value.strip())))
    if not expanded.is_absolute():
        expanded = base_dir / expanded
    return expanded.resolve()


def _optional_path(
    parser: configparser.ConfigParser,
    section: str,
    option: str,
    base_dir: Path,
) -> Path | None:
    value = parser.get(section, option, fallback="").strip()
    return _resolve_path(value, base_dir) if value else None


def _parse_date(raw: str, label: str) -> date:
    try:
        return date.fromisoformat(raw.strip())
    except ValueError as exc:
        raise ConfigError(f"{label} must use YYYY-MM-DD; got {raw!r}") from exc


def _safe_id(value: str, label: str) -> str:
    value = value.strip()
    allowed = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
    if not value or any(char not in allowed for char in value):
        raise ConfigError(
            f"{label} must contain only letters, numbers, '-' or '_'; got {value!r}"
        )
    return value


def check_output_path(config: MetForcingConfig, path: Path) -> None:
    """Keep public sources read-only, including destinations reached by symlinks."""
    if path.expanduser().absolute().is_relative_to(Path('/mnt/w')):
        raise ConfigError(f"W is a read-only public data source; output refused: {path}")
    destination = path.expanduser().resolve()
    if destination.is_relative_to(Path('/mnt/w')):
        raise ConfigError(f"W is a read-only public data source; output refused: {path}")
    if config.source.dataset == 'mswep_mswx' and destination.is_relative_to(config.source.root):
        raise ConfigError(f"Output must be outside source.root: {path}")
    if config.source.mswx_root and destination.is_relative_to(config.source.mswx_root):
        raise ConfigError(f"Output must be outside source.mswx_root: {path}")


def load_config(path: str | Path) -> MetForcingConfig:
    config_path = Path(path).expanduser().resolve()
    if not config_path.is_file():
        raise ConfigError(f"Configuration file does not exist: {config_path}")

    parser = configparser.ConfigParser(interpolation=None)
    parser.read(config_path, encoding="utf-8")
    required = {"case", "paths", "source", "period", "domain", "build", "validation"}
    missing = sorted(required.difference(parser.sections()))
    if missing:
        raise ConfigError(f"Missing configuration section(s): {', '.join(missing)}")
    if parser.has_option("domain", "merit_pattern"):
        raise ConfigError("domain.merit_pattern is no longer supported; use domain.elevation_pattern")

    if parser.get('source','dataset').strip().lower()=='mswep_mswx' and not parser.has_option('source','file_layout'):
        raise ConfigError('MSWEP/MSWX requires explicit file_layout; project default is yearly')
    base_dir = config_path.parent
    case = CaseConfig(
        case_id=_safe_id(parser.get("case", "id"), "case.id"),
        grid_id=_safe_id(parser.get("case", "grid_id"), "case.grid_id"),
    )
    paths = PathsConfig(
        domain=_resolve_path(parser.get("paths", "domain"), base_dir),
        output_root=_resolve_path(parser.get("paths", "output_root"), base_dir),
        promote_root=_optional_path(parser, "paths", "promote_root", base_dir),
        elevation_root=_resolve_path(parser.get("paths", "elevation_root"), base_dir),
    )
    source = SourceConfig(
        dataset=parser.get("source", "dataset").strip().lower(),
        root=_resolve_path(parser.get("source", "root"), base_dir),
        time_basis=parser.get("source", "time_basis").strip().lower(),
        day_boundary_hour=parser.getint("source", "day_boundary_hour", fallback=0),
        allow_metadata_override=parser.getboolean(
            "source", "allow_metadata_override", fallback=False
        ),
        file_pattern=parser.get("source", "file_pattern", fallback="{variable}/era5land_{variable}_{year:04d}{month:02d}.nc").strip(),
        spatial_method=parser.get("source", "spatial_method", fallback="exact").strip().lower(),
        precipitation_mode=parser.get("source", "precipitation_mode", fallback="").strip().lower(),
        accumulation_tolerance_m=parser.getfloat("source", "accumulation_tolerance_m", fallback=1e-7),
        temporal_mode=parser.get("source", "temporal_mode", fallback="hourly").strip().lower(),
        gap_fill=parser.get("source", "gap_fill", fallback="error").strip().lower(),
        gap_fill_max_distance_km=parser.getfloat("source", "gap_fill_max_distance_km", fallback=15.0),
        gap_fill_max_fraction=parser.getfloat("source", "gap_fill_max_fraction", fallback=0.01),
        daily_file_patterns={name: parser.get("source", name + "_file_pattern").strip()
                             for name in DAILY_VARIABLES
                             if parser.has_option("source", name + "_file_pattern")},
        file_layout=parser.get("source", "file_layout", fallback="daily").strip().lower(),
        mswx_root=_optional_path(parser, "source", "mswx_root", base_dir),
        time_reference_source=parser.get("source", "time_reference_source", fallback="").strip(),
    )
    period = PeriodConfig(
        start=_parse_date(parser.get("period", "start"), "period.start"),
        end=_parse_date(parser.get("period", "end"), "period.end"),
    )
    domain = DomainConfig(
        mask_mode=parser.get("domain", "mask_mode", fallback="all_ones").strip().lower(),
        elevation_pattern=parser.get("domain", "elevation_pattern", fallback="dem_tif_*/*_dem.tif").strip(),
        elevation_dataset=parser.get("domain", "elevation_dataset", fallback="MERIT").strip().upper(),
        elevation_method=parser.get(
            "domain", "elevation_method", fallback="average"
        ).strip().lower(),
    )
    build = BuildConfig(
        state_days=parser.getint("build", "state_days", fallback=90),
        compression_level=parser.getint("build", "compression_level", fallback=3),
        hourly_cache_max_mb=parser.getint("build", "hourly_cache_max_mb", fallback=256),
        year_workers=parser.getint("build", "year_workers", fallback=2),
    )
    validation = ValidationConfig(
        strict=parser.getboolean("validation", "strict", fallback=True),
        recheck_products=parser.getboolean("validation", "recheck_products", fallback=True),
        coordinate_tolerance_deg=parser.getfloat(
            "validation", "coordinate_tolerance_deg", fallback=1e-6
        ),
        temperature_min_c=parser.getfloat(
            "validation", "temperature_min_c", fallback=-90.0
        ),
        temperature_max_c=parser.getfloat(
            "validation", "temperature_max_c", fallback=65.0
        ),
        wind_max_ms=parser.getfloat("validation", "wind_max_ms", fallback=100.0),
        elevation_min_m=parser.getfloat(
            "validation", "elevation_min_m", fallback=-500.0
        ),
        elevation_max_m=parser.getfloat(
            "validation", "elevation_max_m", fallback=9000.0
        ),
    )

    if source.dataset not in SUPPORTED_DATASETS:
        raise ConfigError(
            f"source.dataset must be one of {sorted(SUPPORTED_DATASETS)}; "
            "retired regional adapters are available only in the historical archive"
        )
    if source.dataset == "mswep_mswx":
        if (source.temporal_mode != "daily" or source.precipitation_mode != "daily_total"
                or source.time_basis != "utc" or source.day_boundary_hour != 0
                or source.allow_metadata_override):
            raise ConfigError("MSWEP/MSWX requires daily, daily_total, utc, day_boundary_hour=0 and allow_metadata_override=false")
        if source.gap_fill != "error":
            raise ConfigError("MSWEP/MSWX requires gap_fill=error; missing data are not filled")
        if source.spatial_method not in {"exact", "nearest"}:
            raise ConfigError("MSWEP/MSWX spatial_method must be exact or nearest")
        if source.file_layout == 'yearly':
            from . import annual_layout
            try:
                annual_layout.validate(parser['source'])
            except ValueError as exc:
                raise ConfigError(str(exc)) from exc
        elif source.file_layout != 'daily' or source.mswx_root is not None:
            raise ConfigError("Use file_layout=daily with one shared root, or file_layout=yearly with two roots")
        elif set(source.daily_file_patterns) != set(DAILY_VARIABLES):
            raise ConfigError("MSWEP/MSWX requires tp/tmin/tmax/wind_file_pattern")
        for name, pattern in source.daily_file_patterns.items():
            try:
                sample = Path(pattern.format(variable=name, year=2000, month=1, day=1, doy=1))
            except (KeyError, ValueError, IndexError) as exc:
                raise ConfigError("Invalid MSWEP/MSWX file_pattern placeholders") from exc
            if not pattern or sample.is_absolute() or ".." in sample.parts:
                raise ConfigError("source file_pattern must be a relative path below source.root")
            role = {"tmin": "Tmin", "tmax": "Tmax", "wind": "Wind"}.get(name)
            suffix = ('MSWX', 'V100', 'Past', role, 'Daily') if role else ('MSWEP', 'V280', 'Past', 'Daily')
            if (source.root / sample).parent.parts[-len(suffix):] != suffix:
                raise ConfigError(f"MSWEP/MSWX {name} must preserve its native {'/'.join(suffix)} directory")
    if source.time_basis not in TIME_BASES:
        raise ConfigError(f"source.time_basis must be one of {sorted(TIME_BASES)}")
    if not 0 <= source.day_boundary_hour <= 23:
        raise ConfigError("source.day_boundary_hour must be within [0, 23]")
    if source.dataset == "era5land":
        if source.file_layout != 'daily' or source.mswx_root is not None:
            raise ConfigError('The MSWEP/MSWX annual layout cannot be used with ERA5-Land')
        if source.gap_fill not in {"error", "nearest_valid"}:
            raise ConfigError("source.gap_fill must be error or nearest_valid")
        if not math.isfinite(source.gap_fill_max_distance_km) or source.gap_fill_max_distance_km <= 0:
            raise ConfigError("source.gap_fill_max_distance_km must be finite and positive")
        if not math.isfinite(source.gap_fill_max_fraction) or not 0 < source.gap_fill_max_fraction <= 1:
            raise ConfigError("source.gap_fill_max_fraction must be within (0, 1]")
        if source.temporal_mode not in {"hourly", "daily"}:
            raise ConfigError("ERA5-Land temporal_mode must be hourly or daily")
        if source.temporal_mode == "daily":
            if source.precipitation_mode != "daily_total":
                raise ConfigError("daily requires precipitation_mode=daily_total (date labels the represented UTC day)")
        elif source.daily_file_patterns:
            raise ConfigError("Per-variable file patterns require temporal_mode=daily")
        if source.time_basis != "utc" or source.day_boundary_hour != 0:
            raise ConfigError("ERA5-Land requires time_basis=utc and day_boundary_hour=0")
        if source.allow_metadata_override:
            raise ConfigError("ERA5-Land requires allow_metadata_override=false")
        if source.temporal_mode != "daily" and source.precipitation_mode not in {"forecast_accumulated", "hourly_increment"}:
            raise ConfigError("ERA5-Land requires explicit precipitation_mode=forecast_accumulated or hourly_increment")
        if not math.isfinite(source.accumulation_tolerance_m) or source.accumulation_tolerance_m < 0:
            raise ConfigError("source.accumulation_tolerance_m must be finite and nonnegative")
        if source.spatial_method not in {"exact", "nearest"}:
            raise ConfigError("ERA5-Land spatial_method must be exact or nearest")
        for pattern in (source.file_pattern, *source.daily_file_patterns.values()):
            try:
                sample = Path(pattern.format(variable="tp", year=2000, month=1))
            except (KeyError, ValueError, IndexError) as exc:
                raise ConfigError("Invalid source file_pattern placeholders") from exc
            if not pattern or sample.is_absolute() or ".." in sample.parts:
                raise ConfigError("source file_pattern must be a relative path below source.root")
    if period.start > period.end:
        raise ConfigError("period.start must be on or before period.end")
    if domain.mask_mode not in MASK_MODES:
        raise ConfigError(f"domain.mask_mode must be one of {sorted(MASK_MODES)}")
    if domain.elevation_method != "average":
        raise ConfigError("Only domain.elevation_method=average is supported")
    if domain.elevation_dataset != "MERIT":
        raise ConfigError("domain.elevation_dataset must be MERIT")
    if not domain.elevation_pattern:
        raise ConfigError("domain.elevation_pattern must not be empty")
    if build.state_days < 1:
        raise ConfigError("build.state_days must be positive")
    if not 0 <= build.compression_level <= 9:
        raise ConfigError("build.compression_level must be within [0, 9]")
    if build.hourly_cache_max_mb < 0:
        raise ConfigError("build.hourly_cache_max_mb must be non-negative")
    if build.year_workers < 1:
        raise ConfigError("build.year_workers must be positive")
    if validation.coordinate_tolerance_deg <= 0:
        raise ConfigError("validation.coordinate_tolerance_deg must be positive")

    config = MetForcingConfig(
        config_path=config_path,
        case=case,
        paths=paths,
        source=source,
        period=period,
        domain=domain,
        build=build,
        validation=validation,
    )
    check_output_path(config, paths.output_root)
    if paths.promote_root is not None:
        check_output_path(config, paths.promote_root)
    return config
