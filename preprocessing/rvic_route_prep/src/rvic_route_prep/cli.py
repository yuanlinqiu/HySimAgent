"""Command-line interface for the route-preparation subproject."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Sequence

from .config import ConfigError, load_catalog
from .utils import BuildError
from .fixed_config import load_fixed_config


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rvic-route-prep",
        description="Prepare basin domains, geographic D8 and validated RVIC unit-hydrograph parameters.",
    )
    parser.add_argument(
        "--verbose", action="store_true", help="Enable detailed progress logging."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    catalog = subparsers.add_parser(
        "catalog", help="List supported and reference hydrography datasets."
    )
    catalog.add_argument("--json", action="store_true", help="Print JSON.")

    inventory = subparsers.add_parser(
        "inventory", help="Inspect the basin/domain and paired source tiles without building."
    )
    inventory.add_argument("config", type=Path)
    inventory.add_argument("--json", action="store_true", help="Print JSON.")

    build_parser = subparsers.add_parser(
        "build", help="Build an RVIC routing NetCDF and run all quality gates."
    )
    build_parser.add_argument("config", type=Path)

    validate = subparsers.add_parser(
        "validate", help="Validate an existing configured routing NetCDF."
    )
    validate.add_argument("config", type=Path)
    validate.add_argument('--parameters', action='store_true', help='Also recheck generated RVIC parameters.')
    for command, help_text in [('parameters', 'Generate and validate RVIC unit-hydrograph parameters for a built fixed-basin run.'),
                               ('run', 'Build the fixed-basin domain/routing and execute RVIC parameter preparation.')]:
        child = subparsers.add_parser(command, help=help_text)
        child.add_argument('config', type=Path)
    for child in (inventory, build_parser, validate, subparsers.choices['parameters'], subparsers.choices['run']):
        child.add_argument('--run-id', help='Override the configured isolated run identifier.')
    spatial = subparsers.add_parser('grdc-check', help='Check GRDC spatial suitability and optional daily observation coverage.')
    spatial.add_argument('config', type=Path, help='Separate GRDC-check INI; the parent routing run is read-only.')
    station = subparsers.add_parser('grdc-parameters', help='Build observed-station-only parameters on the parent VIC grid.')
    station.add_argument('spatial_run', type=Path)
    station.add_argument('--station-id', required=True, help='GRDC identifier selected from the completed spatial check.')
    station.add_argument('--output-dir', type=Path, required=True, help='New isolated parameter-attempt directory.')
    return parser


def _fixed_command(args):
    from .basin_inputs import inventory_basin
    from .fixed_pipeline import build_fixed, validate_fixed
    from .parameters import _check_uh, run_parameters
    config = load_fixed_config(args.config, args.run_id)
    if args.command == 'inventory':
        payload = inventory_basin(config).metadata
        if args.json:
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            print(f"basin: {config.boundary_id or config.case_id}; area={payload['polygon_area_km2']:.3f} km2")
            print(f"native: {payload['source_crs']}; shape={payload['native_shape']}; estimated memory={payload['estimated_working_memory_gb']:.2f} GB")
            for layer in ('direction', 'upstream_area'):
                for item in payload[layer]:
                    print(f"{layer}: {item['path']}")
            print(f'run directory: {config.run_dir}')
        return
    if args.command in ('build', 'run'):
        if args.command == 'run':
            _check_uh(config)
        build_fixed(config)
        print(f'domain/routing complete: {config.run_dir}')
    if args.command in ('parameters', 'run'):
        report = run_parameters(config)
        print(f"RVIC parameters: {report['parameter_file']}")
        if config.recheck_products:
            print(f"validation: {report['status']}; {report['sources']} sources; {report['outlets']} outlet(s)")
        else:
            print('RVIC parameter generation complete')
    if args.command == 'validate':
        report = validate_fixed(config)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if report['status'] != 'passed':
            raise SystemExit(2)
        if args.parameters:
            report = run_parameters(config, validate_only=True)
            print(f"RVIC validation: {report['status']}")


def _print_catalog(as_json: bool) -> None:
    catalog = load_catalog()
    if as_json:
        print(
            json.dumps(
                {name: vars(spec) for name, spec in catalog.items()},
                indent=2,
                ensure_ascii=False,
            )
        )
        return
    for name, spec in catalog.items():
        status = "build" if spec.supported else "reference"
        recommendation = " recommended" if spec.recommended else ""
        print(f"{name:18s} {status:9s}{recommendation}")
        print(f"  {spec.title} | {spec.resolution}")
        print(f"  {spec.notes}")
        print(f"  {spec.url}")


def main(argv: Sequence[str] | None = None) -> None:
    parser = _parser()
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )
    try:
        if args.command == "catalog":
            _print_catalog(args.json)
            return
        if args.command == 'grdc-check':
            from .grdc_workflow import check_stations
            report = check_stations(args.config)
            print(json.dumps({k: report[k] for k in ('status', 'checked_stations', 'spatial_status_counts',
                'temporal_suitability', 'temporal_status_counts', 'spatial_temporal_eligible_stations')
                if k in report}, indent=2))
            return
        if args.command == 'grdc-parameters':
            from .grdc_parameters import build_station_parameters
            report = build_station_parameters(args.spatial_run, args.station_id, args.output_dir)
            print(json.dumps({k: report[k] for k in ('status', 'parameter_file', 'comparison_domain', 'partition')}, indent=2))
            return

        _fixed_command(args)
    except (ConfigError, BuildError, OSError, ValueError) as exc:
        logging.getLogger("rvic_route_prep").error("%s", exc)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
