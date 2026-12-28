#!/usr/bin/env python3
"""
Generate VIC5 6-hourly meteorological forcing with MetSim.

This script uses the project-maintained src/metsim implementation. It reads
daily forcing files, creates MetSim forcing/state inputs, runs MetSim, writes
the VIC5-standard forcing files referenced by config/vic/global_param.txt, and
can validate existing forcing products without rerunning MetSim. MetSim writes
the final VIC files directly; there is no intermediate output conversion.
"""

from __future__ import annotations

import argparse
import configparser
from dataclasses import dataclass
from pathlib import Path
import re
from typing import Iterable

import numpy as np
import pandas as pd
import xarray as xr

from daily_units import validate_daily_units
from metsim_runtime import load_metsim


REQUIRED_VIC_VARS = {
    "AIR_TEMP": {"units": "C"},
    "PREC": {"units": "mm"},
    "SWDOWN": {"units": "W m-2"},
    "LWDOWN": {"units": "W m-2"},
    "VP": {"units": "kPa"},
    "PRESSURE": {"units": "kPa"},
    "WIND": {"units": "m s-1"},
}


@dataclass(frozen=True)
class Settings:
    daily_forcing_dir: Path
    daily_file_template: str
    domain_path: Path
    elev_source: Path | None
    elev_var: str
    work_dir: Path
    initial_state_path: Path | None
    final_forcing_dir: Path
    final_prefix: str
    start_year: int
    end_year: int
    time_step_minutes: int
    prec_type: str
    scheduler: str
    chunks_lon: int
    domain_mask: str
    source_vars: dict[str, str]
    prec_multiplier: float
    forcing_prec_mult: float
    forcing_temp_add: float
    global_param: Path
    source_name: str


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def resolve_path(raw: str, root: Path) -> Path:
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = root / path
    return path


def load_settings(config_path: Path, args: argparse.Namespace) -> Settings:
    root = repo_root()
    cp = configparser.ConfigParser()
    read_ok = cp.read(config_path, encoding="utf-8")
    if not read_ok:
        raise FileNotFoundError(f"Config file not found: {config_path}")

    paths = cp["paths"]
    time = cp["time"]
    metsim = cp["metsim"]
    source_vars = cp["source_vars"]
    units = cp["units"]
    vic = cp["vic"]
    if "vp_multiplier_to_kpa" in units:
        raise ValueError(
            "Remove [units] vp_multiplier_to_kpa: local MetSim now writes "
            "VP in kPa directly, with explicit daily/subdaily unit conversion. "
            "Regenerate forcing in a new attempt instead of converting old outputs."
        )

    elev_source_arg = getattr(args, "elev_source", None)
    daily_forcing_dir_arg = getattr(args, "daily_forcing_dir", None)
    daily_file_template_arg = getattr(args, "daily_file_template", None)
    domain_path_arg = getattr(args, "domain_path", None)
    source_name_arg = getattr(args, "source_name", None)
    elev_source_raw = (
        elev_source_arg
        if elev_source_arg is not None
        else paths.get("elev_source", "").strip()
    )
    initial_state_raw = paths.get("initial_state_path", "").strip()
    settings = Settings(
        daily_forcing_dir=resolve_path(
            daily_forcing_dir_arg or paths["daily_forcing_dir"], root
        ),
        daily_file_template=(
            daily_file_template_arg
            or paths.get("daily_file_template", "era5land_metsim_daily_{year}.nc")
        ),
        domain_path=resolve_path(domain_path_arg or paths["domain_path"], root),
        elev_source=resolve_path(elev_source_raw, root) if elev_source_raw else None,
        elev_var=paths.get("elev_var", "elev"),
        work_dir=resolve_path(args.work_dir or paths["work_dir"], root),
        initial_state_path=(
            resolve_path(initial_state_raw, root) if initial_state_raw else None
        ),
        final_forcing_dir=resolve_path(
            args.final_forcing_dir or paths["final_forcing_dir"], root
        ),
        final_prefix=args.final_prefix or paths.get(
            "final_prefix", "forcing_"
        ),
        start_year=args.start_year or time.getint("start_year"),
        end_year=args.end_year or time.getint("end_year"),
        time_step_minutes=metsim.getint("time_step_minutes", fallback=360),
        prec_type=metsim.get("prec_type", fallback="uniform"),
        scheduler=metsim.get("scheduler", fallback="threading"),
        chunks_lon=metsim.getint("chunks_lon", fallback=1),
        domain_mask=metsim.get("domain_mask", fallback="all_ones"),
        source_vars={
            "prec": source_vars.get("prec", "PREC"),
            "t_max": source_vars.get("t_max", "TMAX"),
            "t_min": source_vars.get("t_min", "TMIN"),
            "wind": source_vars.get("wind", "WIND"),
        },
        prec_multiplier=units.getfloat("prec_multiplier_to_mm_day"),
        forcing_prec_mult=float(args.forcing_prec_mult),
        forcing_temp_add=float(args.forcing_temp_add),
        global_param=resolve_path(
            vic.get("global_param", "config/vic/global_param.txt"), root
        ),
        source_name=source_name_arg or cp.get("source", "name", fallback="prepared daily forcing"),
    )
    if settings.start_year > settings.end_year:
        raise ValueError("start_year must be <= end_year")
    if settings.time_step_minutes != 360:
        raise ValueError("VIC forcing requires time_step_minutes = 360")
    return settings


def years(settings: Settings) -> range:
    return range(settings.start_year, settings.end_year + 1)


def ensure_dirs(settings: Settings) -> None:
    (settings.work_dir / "input").mkdir(parents=True, exist_ok=True)
    settings.final_forcing_dir.mkdir(parents=True, exist_ok=True)


def daily_source_path(settings: Settings, year: int) -> Path:
    try:
        filename = settings.daily_file_template.format(year=year)
    except KeyError as exc:
        raise ValueError(
            f"daily_file_template contains unsupported placeholder {exc!s}; "
            "only {year} is supported."
        ) from exc
    return settings.daily_forcing_dir / filename


def final_path(settings: Settings, year: int) -> Path:
    return settings.final_forcing_dir / f"{settings.final_prefix}{year}.nc"


def load_domain_for_metsim(settings: Settings) -> xr.Dataset:
    if not settings.domain_path.exists():
        raise FileNotFoundError(f"Domain file not found: {settings.domain_path}")

    with xr.open_dataset(settings.domain_path) as source:
        missing = {"lat", "lon", "mask"} - set(source.variables)
        if missing:
            raise ValueError(f"Domain is missing required variable(s): {sorted(missing)}")
        # The routing domain can contain large fields that MetSim never uses.
        fields = ["lat", "lon", "mask"]
        if "elev" in source:
            fields.append("elev")
        domain = source[fields].load()

    if "elev" not in domain:
        if not settings.elev_source:
            raise ValueError(
                f"{settings.domain_path} lacks elev. Set elev_source in "
                "config/metsim/metsim.ini."
            )
        elev = read_elevation(settings.elev_source, settings.elev_var)
        expected_shape = (domain.sizes["lat"], domain.sizes["lon"])
        if elev.shape != expected_shape:
            raise ValueError(
                f"Elevation shape {elev.shape} does not match domain {expected_shape}"
            )
        domain["elev"] = xr.DataArray(
            elev,
            coords={"lat": domain["lat"], "lon": domain["lon"]},
            dims=("lat", "lon"),
            attrs={"long_name": "grid cell elevation", "units": "m"},
        )

    if settings.domain_mask == "all_ones":
        domain["mask"] = xr.ones_like(domain["mask"])
    elif settings.domain_mask != "domain":
        raise ValueError("domain_mask must be either 'all_ones' or 'domain'")

    return domain[["elev", "mask"]]


def read_elevation(path: Path, varname: str) -> np.ndarray:
    if not path.exists():
        raise FileNotFoundError(f"Elevation source not found: {path}")
    if path.suffix.lower() in {".nc", ".nc4", ".cdf"}:
        with xr.open_dataset(path) as ds:
            if varname not in ds:
                raise ValueError(f"Elevation variable {varname!r} not found in {path}")
            return np.asarray(ds[varname].values)
    return np.loadtxt(path)


def write_metsim_domain(
    settings: Settings,
    lats: np.ndarray | None = None,
    lons: np.ndarray | None = None,
) -> Path:
    out_path = settings.work_dir / "input" / "domain_metsim.nc"
    domain = load_domain_for_metsim(settings)
    if lats is not None and lons is not None:
        expected_shape = (len(lats), len(lons))
        actual_shape = (domain.sizes["lat"], domain.sizes["lon"])
        if actual_shape != expected_shape:
            raise ValueError(
                f"Domain shape {actual_shape} does not match forcing {expected_shape}"
            )
        # MetSim selects forcing by exact coordinate labels, so keep the VIC
        # mask/elev data but use the forcing coordinate dtype/values.
        domain = domain.assign_coords(lat=lats, lon=lons)
    domain.to_netcdf(out_path)
    return out_path


def prepare_forcing(settings: Settings, year: int) -> tuple[Path, np.ndarray, np.ndarray]:
    src = daily_source_path(settings, year)
    if not src.exists():
        raise FileNotFoundError(f"Daily source forcing not found: {src}")

    out_path = settings.work_dir / "input" / f"forcing_{year}.nc"
    with xr.open_dataset(src, cache=False) as ds:
        check_source_vars(ds, settings)
        dates = pd.date_range(f"{year}-01-01", f"{year}-12-31")
        ds = select_daily_dates(ds, dates, src)
        lats = np.asarray(ds["lat"].values)
        lons = np.asarray(ds["lon"].values)
        coords = {"time": dates, "lat": lats, "lon": lons}
        forcing = xr.Dataset(coords=coords)
        prec = (
            ds[settings.source_vars["prec"]].values
            * settings.prec_multiplier
            * settings.forcing_prec_mult
        )
        t_max = (
            ds[settings.source_vars["t_max"]].values
            + settings.forcing_temp_add
        )
        t_min = (
            ds[settings.source_vars["t_min"]].values
            + settings.forcing_temp_add
        )
        forcing["prec"] = xr.DataArray(
            np.maximum(prec, 0.0),
            coords=coords,
            dims=("time", "lat", "lon"),
        )
        forcing["t_max"] = xr.DataArray(
            t_max,
            coords=coords,
            dims=("time", "lat", "lon"),
        )
        forcing["t_min"] = xr.DataArray(
            t_min,
            coords=coords,
            dims=("time", "lat", "lon"),
        )
        forcing["wind"] = xr.DataArray(
            ds[settings.source_vars["wind"]].values,
            coords=coords,
            dims=("time", "lat", "lon"),
        )

    for name, unit in {"prec": "mm day-1", "t_min": "degC",
                       "t_max": "degC", "wind": "m s-1"}.items():
        forcing[name].attrs["units"] = unit

    forcing["time"].attrs.update(standard_name="time", long_name="Time", axis="T")
    forcing["lat"].attrs.update(
        standard_name="latitude", long_name="Latitude", units="degrees_north", axis="Y"
    )
    forcing["lon"].attrs.update(
        standard_name="longitude", long_name="Longitude", units="degrees_east", axis="X"
    )
    forcing.to_netcdf(
        out_path,
        encoding={"time": {"units": "hours since 1900-01-01", "calendar": "standard"}},
    )
    return out_path, lats, lons


def check_source_vars(ds: xr.Dataset, settings: Settings) -> None:
    missing = [name for name in settings.source_vars.values() if name not in ds]
    for coord in ("time", "lat", "lon"):
        if coord not in ds:
            missing.append(coord)
    if missing:
        raise ValueError(f"Daily forcing is missing required variable(s): {missing}")
    validate_daily_units(
        {role: ds[name].attrs.get("units") for role, name in settings.source_vars.items()},
        settings.prec_multiplier,
        ds.encoding.get("source", "daily forcing"),
    )


def select_daily_dates(
    ds: xr.Dataset, dates: pd.DatetimeIndex, source: Path
) -> xr.Dataset:
    """Match the label's calendar date, preserving daily values and source files."""
    timestamps = pd.DatetimeIndex(ds["time"].values)
    source_dates = timestamps.normalize()
    if timestamps.hasnans or not timestamps.is_monotonic_increasing or source_dates.has_duplicates:
        raise ValueError(f"{source}: non-monotonic, missing or duplicate daily time")

    missing = dates.difference(source_dates)
    if len(missing):
        examples = ", ".join(missing[:3].strftime("%Y-%m-%d"))
        raise ValueError(f"{source}: missing daily date(s): {examples} ({len(missing)} total)")
    if len(timestamps) > 1 and not np.all(
        np.diff(timestamps.values) == np.timedelta64(24, "h")
    ):
        raise ValueError(f"{source}: daily source timestamps are not 24 hours apart")

    # Midnight is the output label for the same date, not a nearest-time target.
    return ds.assign_coords(time=source_dates).sel(time=dates)


def check_state_units(path: Path) -> Path:
    """Check explicit or resumed MetSim history without reading its data arrays."""
    with xr.open_dataset(path) as state:
        required = ("prec", "t_min", "t_max")
        missing = set(required) - set(state.data_vars)
        if missing:
            raise ValueError(f"{path}: MetSim state is missing variables {sorted(missing)}")
        validate_daily_units(
            {name: state[name].attrs.get("units") for name in required}, 1, str(path),
        )
    return path


def create_state_file(settings: Settings, year: int) -> Path:
    out_path = settings.work_dir / "input" / f"state_{year}.nc"
    if out_path.exists():
        return check_state_units(out_path)

    prev_year = year - 1
    src = daily_source_path(settings, prev_year)
    if not src.exists():
        if settings.initial_state_path and settings.initial_state_path.exists():
            return check_state_units(settings.initial_state_path)
        raise FileNotFoundError(
            f"Cannot create MetSim state for {year}: missing previous year source {src}. "
            "Set initial_state_path in config/metsim/metsim.ini if you need to run "
            "the first year without previous-year daily forcing."
        )

    dates = pd.date_range(f"{prev_year}-10-03", f"{prev_year}-12-31")
    with xr.open_dataset(src, cache=False) as ds:
        check_source_vars(ds, settings)
        ds = select_daily_dates(ds, dates, src)
        lats = np.asarray(ds["lat"].values)
        lons = np.asarray(ds["lon"].values)
        coords = {"time": dates, "lat": lats, "lon": lons}
        state = xr.Dataset(coords=coords)
        prec = (
            ds[settings.source_vars["prec"]].values
            * settings.prec_multiplier
            * settings.forcing_prec_mult
        )
        t_min = (
            ds[settings.source_vars["t_min"]].values
            + settings.forcing_temp_add
        )
        t_max = (
            ds[settings.source_vars["t_max"]].values
            + settings.forcing_temp_add
        )
        state["prec"] = xr.DataArray(
            np.maximum(prec, 0.0),
            coords=coords,
            dims=("time", "lat", "lon"),
        )
        state["t_min"] = xr.DataArray(
            t_min,
            coords=coords,
            dims=("time", "lat", "lon"),
        )
        state["t_max"] = xr.DataArray(
            t_max,
            coords=coords,
            dims=("time", "lat", "lon"),
        )

    for name, unit in {"prec": "mm day-1", "t_min": "degC", "t_max": "degC"}.items():
        state[name].attrs["units"] = unit

    state.to_netcdf(
        out_path,
        encoding={
            "time": {
                "units": f"days since {prev_year}-10-03 00:00:00",
                "calendar": "proleptic_gregorian",
            }
        },
    )
    return out_path


def run_metsim(
    settings: Settings,
    year: int,
    forcing_path: Path,
    domain_path: Path,
    state_path: Path,
    lats: np.ndarray,
    lons: np.ndarray,
) -> Path:
    MetSim = load_metsim()

    dates = pd.date_range(f"{year}-01-01", f"{year}-12-31")
    settings.final_forcing_dir.mkdir(parents=True, exist_ok=True)
    params = {
        "time_step": str(settings.time_step_minutes),
        "start": dates[0],
        "stop": dates[-1],
        "forcing": str(forcing_path),
        "domain": str(domain_path),
        "state": str(state_path),
        "forcing_fmt": "netcdf",
        "out_dir": str(settings.final_forcing_dir),
        "out_prefix": settings.final_prefix,
        "out_format": "vic5",
        "vic_source": settings.source_name,
        "forcing_prec_mult": settings.forcing_prec_mult,
        "forcing_temp_add": settings.forcing_temp_add,
        "scheduler": settings.scheduler,
        "chunks": {"lat": len(lats), "lon": settings.chunks_lon},
        "forcing_vars": {
            "prec": "prec",
            "t_max": "t_max",
            "t_min": "t_min",
            "wind": "wind",
        },
        "state_vars": {"prec": "prec", "t_max": "t_max", "t_min": "t_min"},
        "domain_vars": {"elev": "elev", "lat": "lat", "lon": "lon", "mask": "mask"},
        "prec_type": settings.prec_type,
    }
    ms = MetSim(params)
    ms.run()

    output = final_path(settings, year)
    if not output.is_file():
        raise FileNotFoundError(f"MetSim did not produce VIC forcing for {year}: {output}")
    return output


def process_year(settings: Settings, year: int) -> Path:
    forcing_path, lats, lons = prepare_forcing(settings, year)
    state_path = create_state_file(settings, year)
    domain_path = write_metsim_domain(settings, lats, lons)
    return run_metsim(settings, year, forcing_path, domain_path, state_path, lats, lons)



def parse_global_forcing_prefix(global_param: Path) -> str | None:
    if not global_param.exists():
        return None
    for line in global_param.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("FORCING1"):
            parts = stripped.split()
            return parts[1] if len(parts) > 1 else None
    return None


def global_param_forcing_prefix(settings: Settings) -> str:
    final_prefix_path = settings.final_forcing_dir / settings.final_prefix
    root = repo_root()
    if final_prefix_path.is_relative_to(root):
        return str(final_prefix_path.relative_to(root))

    forcings_link = root / "forcings"
    try:
        forcings_target = forcings_link.resolve(strict=True)
    except FileNotFoundError:
        forcings_target = None

    if forcings_target is not None:
        final_dir_target = settings.final_forcing_dir.resolve(strict=False)
        if final_dir_target.is_relative_to(forcings_target):
            rel_under_link = final_dir_target.relative_to(forcings_target)
            return str(Path("forcings") / rel_under_link / settings.final_prefix)

    return str(final_prefix_path)


def validate_outputs(settings: Settings, selected_years: Iterable[int]) -> list[str]:
    messages: list[str] = []
    with xr.open_dataset(settings.domain_path) as domain:
        domain_shape = (domain.sizes["lat"], domain.sizes["lon"])

    gp_prefix = parse_global_forcing_prefix(settings.global_param)
    expected_prefix = global_param_forcing_prefix(settings)
    if gp_prefix and gp_prefix != expected_prefix:
        messages.append(
            f"[WARN] global_param FORCING1 is {gp_prefix}, expected {expected_prefix}"
        )

    for year in selected_years:
        path = final_path(settings, year)
        if not path.exists():
            messages.append(f"[ERROR] missing {path}")
            continue

        with xr.open_dataset(path) as ds:
            shape = (ds.sizes.get("lat"), ds.sizes.get("lon"))
            if shape != domain_shape:
                messages.append(f"[ERROR] {path.name}: shape {shape} != domain {domain_shape}")
            for varname, attrs in REQUIRED_VIC_VARS.items():
                if varname not in ds:
                    messages.append(f"[ERROR] {path.name}: missing {varname}")
                    continue
                units = ds[varname].attrs.get("units")
                if units != attrs["units"]:
                    messages.append(
                        f"[WARN] {path.name}: {varname} units {units!r} != {attrs['units']!r}"
                    )
            is_leap = pd.Timestamp(year=year, month=12, day=31).is_leap_year
            expected_steps = 366 if is_leap else 365
            expected_steps *= 24 * 60 // settings.time_step_minutes
            actual_steps = ds.sizes.get("time")
            if actual_steps != expected_steps:
                messages.append(
                    f"[ERROR] {path.name}: time steps {actual_steps} != {expected_steps}"
                )
        if not any(line.startswith('[ERROR]') and path.name in line for line in messages):
            messages.append(f"[OK] {path}")
    return messages


def maybe_patch_global_param(settings: Settings) -> None:
    rel_prefix = global_param_forcing_prefix(settings)
    text = settings.global_param.read_text(encoding="utf-8")
    new_text = re.sub(r"(?m)^FORCING1\s+\S+", f"FORCING1      {rel_prefix}", text)
    if new_text == text:
        print(f"FORCING1 already points to {rel_prefix}")
        return
    settings.global_param.write_text(new_text, encoding="utf-8")
    print(f"Updated FORCING1 in {settings.global_param} -> {rel_prefix}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Prepare or validate VIC5 forcing from daily data via MetSim.",
    )
    parser.add_argument("--config", default="config/metsim/metsim.ini")
    parser.add_argument("--daily-forcing-dir", default=None)
    parser.add_argument("--daily-file-template", default=None)
    parser.add_argument("--domain-path", default=None)
    parser.add_argument("--elev-source", default=None)
    parser.add_argument("--source-name", default=None)
    parser.add_argument("--start-year", type=int, default=None)
    parser.add_argument("--end-year", type=int, default=None)
    parser.add_argument("--work-dir", default=None)
    parser.add_argument("--final-forcing-dir", default=None)
    parser.add_argument("--final-prefix", default=None)
    parser.add_argument(
        "--forcing-prec-mult",
        type=float,
        default=1.0,
        help="Multiply daily precipitation before MetSim disaggregation.",
    )
    parser.add_argument(
        "--forcing-temp-add",
        type=float,
        default=0.0,
        help="Add this Celsius offset to daily TMAX/TMIN before MetSim.",
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Validate existing final forcing files without running MetSim.",
    )
    parser.add_argument(
        "--convert-existing",
        default=None,
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--prepare-only",
        action="store_true",
        help="Only create MetSim input forcing/state/domain files.",
    )
    parser.add_argument(
        "--keep-metsim-output",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--patch-global-param",
        action="store_true",
        help="Update config/vic/global_param.txt FORCING1 to the configured final prefix.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.convert_existing is not None or args.keep_metsim_output:
        raise ValueError(
            "--convert-existing and --keep-metsim-output are retired: local MetSim "
            "writes VIC forcing directly. Regenerate forcing in a new attempt; "
            "use --check-only to inspect existing final VIC forcing."
        )
    settings = load_settings(resolve_path(args.config, repo_root()), args)
    selected_years = list(years(settings))

    if args.patch_global_param:
        maybe_patch_global_param(settings)

    if args.check_only:
        messages = validate_outputs(settings, selected_years)
        for line in messages:
            print(line)
        return 1 if any(line.startswith('[ERROR]') for line in messages) else 0

    ensure_dirs(settings)

    if args.prepare_only:
        for year in selected_years:
            forcing_path, lats, lons = prepare_forcing(settings, year)
            domain_path = write_metsim_domain(settings, lats, lons)
            state_path = create_state_file(settings, year)
            print(f"MetSim domain: {domain_path}")
            print(f"{year}: forcing={forcing_path} state={state_path}")
        return 0

    outputs = [process_year(settings, year) for year in selected_years]

    for path in outputs:
        print(f"Wrote {path}")
    # The native writer checks each active cell's values and timestamps before
    # writing them. --check-only remains available for separately supplied files.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
