"""Configuration for the VICGlobal parameter-preparation workflow."""

from __future__ import annotations

import configparser
import math
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


class ConfigError(ValueError):
    """Raised when a parameter-preparation configuration is invalid."""


SUPPORTED_METHODS = {"nearest_profile", "aggregate_by_variable"}
MASK_SOURCES = {"target", "source_nearest"}
NEAREST_VALID_PROFILE_5X5 = "nearest_valid_profile_5x5"


@dataclass(frozen=True)
class CaseConfig:
    case_id: str
    grid_id: str


@dataclass(frozen=True)
class PathsConfig:
    source_parameters: Path
    source_domain: Path
    target_grid: Path
    output_root: Path
    promote_root: Path | None


@dataclass(frozen=True)
class SourceConfig:
    dataset: str
    version: str
    parameters_sha256: str | None
    domain_sha256: str | None


@dataclass(frozen=True)
class DomainConfig:
    mode: str
    mask_source: str
    earth_radius_m: float


@dataclass(frozen=True)
class BuildConfig:
    method: str
    repair_integer_types: bool
    repair_root_fractions: bool
    integer_tolerance: float
    compression_level: int
    parameter_filename: str
    domain_filename: str


@dataclass(frozen=True)
class ValidationConfig:
    strict: bool
    coordinate_tolerance_deg: float
    fraction_tolerance: float
    recheck_products: bool = True


@dataclass(frozen=True)
class SnowBandConfig:
    mode: str = "vicglobal"
    dem_root: Path | None = None
    dem_pattern: str = "dem_tif_*/*_dem.tif"
    band_count: int = 5
    minimum_elevation_range_m: float = 40.0
    minimum_valid_fraction: float = 0.0
    dem_window_cache_max_mb: int = 256


@dataclass(frozen=True)
class SourceRepairConfig:
    mode: str = "disabled"
    max_distance_km: float = 15.0
    max_repaired_cell_fraction: float = 0.05

    def __post_init__(self):
        modes = {"disabled", "nearest_valid_profile", NEAREST_VALID_PROFILE_5X5}
        if self.mode not in modes:
            raise ConfigError(f"source_repair.mode must be one of {sorted(modes)}")
        if not math.isfinite(self.max_distance_km) or not 0 < self.max_distance_km <= 15:
            raise ConfigError("source_repair.max_distance_km must be within (0, 15]")
        if not math.isfinite(self.max_repaired_cell_fraction) or not 0 < self.max_repaired_cell_fraction <= 0.05:
            raise ConfigError("source_repair.max_repaired_cell_fraction must be within (0, 0.05]")


@dataclass(frozen=True)
class ParameterPrepConfig:
    config_path: Path
    case: CaseConfig
    paths: PathsConfig
    source: SourceConfig
    domain: DomainConfig
    build: BuildConfig
    validation: ValidationConfig
    snow_bands: SnowBandConfig = SnowBandConfig()
    source_repair: SourceRepairConfig = SourceRepairConfig()

    def as_dict(self) -> dict[str, Any]:
        value = asdict(self)
        if self.source_repair == SourceRepairConfig():
            value.pop("source_repair")
        if self.validation.recheck_products:
            value['validation'].pop('recheck_products')
        # An absent snow-band section retains the recorded legacy configuration.
        if self.snow_bands == SnowBandConfig():
            value.pop("snow_bands")

        def normalize(obj: Any) -> Any:
            if isinstance(obj, Path):
                return str(obj)
            if isinstance(obj, dict):
                return {key: normalize(item) for key, item in obj.items()}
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


def _optional_sha256(value: str, label: str) -> str | None:
    normalized = value.strip().lower()
    if not normalized:
        return None
    if len(normalized) != 64 or any(char not in "0123456789abcdef" for char in normalized):
        raise ConfigError(f"{label} must be an empty value or a 64-character SHA-256")
    return normalized


def _safe_id(value: str, label: str) -> str:
    normalized = value.strip()
    allowed = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
    if not normalized or any(char not in allowed for char in normalized):
        raise ConfigError(
            f"{label} must contain only letters, numbers, '-' or '_'; got {value!r}"
        )
    return normalized


def _safe_filename(value: str, label: str) -> str:
    name = Path(value.strip())
    if not name.name or name.name != str(name) or name.suffix != ".nc":
        raise ConfigError(f"{label} must be a plain .nc filename; got {value!r}")
    return name.name


def load_config(path: str | Path) -> ParameterPrepConfig:
    config_path = Path(path).expanduser().resolve()
    if not config_path.is_file():
        raise ConfigError(f"Configuration file does not exist: {config_path}")

    parser = configparser.ConfigParser(interpolation=None)
    parser.read(config_path, encoding="utf-8")
    required = {"case", "paths", "source", "domain", "build", "validation"}
    missing = sorted(required.difference(parser.sections()))
    if missing:
        raise ConfigError(f"Missing configuration section(s): {', '.join(missing)}")

    base_dir = config_path.parent
    case = CaseConfig(
        case_id=_safe_id(parser.get("case", "id"), "case.id"),
        grid_id=_safe_id(parser.get("case", "grid_id"), "case.grid_id"),
    )
    paths = PathsConfig(
        source_parameters=_resolve_path(
            parser.get("paths", "source_parameters"), base_dir
        ),
        source_domain=_resolve_path(parser.get("paths", "source_domain"), base_dir),
        target_grid=_resolve_path(parser.get("paths", "target_grid"), base_dir),
        output_root=_resolve_path(parser.get("paths", "output_root"), base_dir),
        promote_root=_optional_path(parser, "paths", "promote_root", base_dir),
    )
    source = SourceConfig(
        dataset=parser.get("source", "dataset").strip(),
        version=parser.get("source", "version").strip(),
        parameters_sha256=_optional_sha256(
            parser.get("source", "parameters_sha256", fallback=""),
            "source.parameters_sha256",
        ),
        domain_sha256=_optional_sha256(
            parser.get("source", "domain_sha256", fallback=""),
            "source.domain_sha256",
        ),
    )
    domain = DomainConfig(
        mode=parser.get("domain", "mode", fallback="target").strip().lower(),
        mask_source=parser.get(
            "domain", "mask_source", fallback="target"
        ).strip().lower(),
        earth_radius_m=parser.getfloat(
            "domain", "earth_radius_m", fallback=6_371_000.0
        ),
    )
    build = BuildConfig(
        method=parser.get(
            "build", "method", fallback="nearest_profile"
        ).strip().lower(),
        repair_integer_types=parser.getboolean(
            "build", "repair_integer_types", fallback=True
        ),
        repair_root_fractions=parser.getboolean(
            "build", "repair_root_fractions", fallback=True
        ),
        integer_tolerance=parser.getfloat(
            "build", "integer_tolerance", fallback=1e-6
        ),
        compression_level=parser.getint("build", "compression_level", fallback=3),
        parameter_filename=_safe_filename(
            parser.get("build", "parameter_filename", fallback="params_nearest.nc"),
            "build.parameter_filename",
        ),
        domain_filename=_safe_filename(
            parser.get("build", "domain_filename", fallback="domain_nearest.nc"),
            "build.domain_filename",
        ),
    )
    validation = ValidationConfig(
        strict=parser.getboolean("validation", "strict", fallback=True),
        recheck_products=parser.getboolean("validation", "recheck_products", fallback=True),
        coordinate_tolerance_deg=parser.getfloat(
            "validation", "coordinate_tolerance_deg", fallback=1e-8
        ),
        fraction_tolerance=parser.getfloat(
            "validation", "fraction_tolerance", fallback=1e-6
        ),
    )
    snow_bands = SnowBandConfig(
        mode=parser.get("snow_bands", "mode", fallback="vicglobal").strip().lower(),
        dem_root=_optional_path(parser, "snow_bands", "dem_root", base_dir),
        dem_pattern=parser.get("snow_bands", "dem_pattern", fallback="dem_tif_*/*_dem.tif").strip(),
        band_count=parser.getint("snow_bands", "band_count", fallback=5),
        minimum_elevation_range_m=parser.getfloat("snow_bands", "minimum_elevation_range_m", fallback=40.0),
        minimum_valid_fraction=parser.getfloat("snow_bands", "minimum_valid_fraction", fallback=0.0),
        dem_window_cache_max_mb=parser.getint("snow_bands", "dem_window_cache_max_mb", fallback=256),
    )
    if snow_bands.mode not in {"vicglobal", "merit_dem"}:
        raise ConfigError("snow_bands.mode must be vicglobal or merit_dem")
    if snow_bands.mode == "merit_dem":
        if snow_bands.dem_root is None:
            raise ConfigError("snow_bands.mode=merit_dem requires snow_bands.dem_root")
        if domain.mode != "target":
            raise ConfigError("MERIT snow bands require domain.mode=target")
    pattern = Path(snow_bands.dem_pattern)
    if not snow_bands.dem_pattern or pattern.is_absolute() or ".." in pattern.parts:
        raise ConfigError("snow_bands.dem_pattern must be a non-empty relative glob")
    if snow_bands.band_count != 5:
        raise ConfigError("The current VIC parameter schema requires snow_bands.band_count=5")
    if not math.isfinite(snow_bands.minimum_elevation_range_m) or snow_bands.minimum_elevation_range_m < 0:
        raise ConfigError("snow_bands.minimum_elevation_range_m must be finite and non-negative")
    if not math.isfinite(snow_bands.minimum_valid_fraction) or not 0 <= snow_bands.minimum_valid_fraction <= 1:
        raise ConfigError("snow_bands.minimum_valid_fraction must be within [0, 1]")
    if snow_bands.dem_window_cache_max_mb < 0:
        raise ConfigError("snow_bands.dem_window_cache_max_mb must be non-negative")

    if not source.dataset or not source.version:
        raise ConfigError("source.dataset and source.version must be non-empty")
    if domain.mask_source not in MASK_SOURCES:
        raise ConfigError(f"domain.mask_source must be one of {sorted(MASK_SOURCES)}")
    if domain.mode not in {"target", "source_nearest"}:
        raise ConfigError("domain.mode must be target or source_nearest")
    if domain.mode == "target" and domain.mask_source != "target":
        raise ConfigError("domain.mode=target requires domain.mask_source=target")
    if domain.earth_radius_m <= 0:
        raise ConfigError("domain.earth_radius_m must be positive")
    if build.method not in SUPPORTED_METHODS:
        raise ConfigError(f"build.method must be one of {sorted(SUPPORTED_METHODS)}")
    if build.integer_tolerance <= 0:
        raise ConfigError("build.integer_tolerance must be positive")
    if not 0 <= build.compression_level <= 9:
        raise ConfigError("build.compression_level must be within [0, 9]")
    if validation.coordinate_tolerance_deg <= 0:
        raise ConfigError("validation.coordinate_tolerance_deg must be positive")
    if validation.fraction_tolerance <= 0:
        raise ConfigError("validation.fraction_tolerance must be positive")

    repair_supported = domain.mode == "target" and snow_bands.mode == "merit_dem"
    default_repair_mode = NEAREST_VALID_PROFILE_5X5 if repair_supported else "disabled"
    source_repair = SourceRepairConfig(
        mode=parser.get("source_repair", "mode", fallback=default_repair_mode).strip().lower(),
        max_distance_km=parser.getfloat("source_repair", "max_distance_km", fallback=15),
        max_repaired_cell_fraction=parser.getfloat("source_repair", "max_repaired_cell_fraction", fallback=0.05),
    )
    if source_repair.mode != "disabled" and not repair_supported:
        raise ConfigError("Source repair requires domain.mode=target and snow_bands.mode=merit_dem")
    return ParameterPrepConfig(
        config_path=config_path,
        case=case,
        paths=paths,
        source=source,
        domain=domain,
        build=build,
        validation=validation,
        snow_bands=snow_bands,
        source_repair=source_repair,
    )
