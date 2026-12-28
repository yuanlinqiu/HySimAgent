"""Command-line interface for MetSim input preparation."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Sequence

from .config import ConfigError, load_config
from .domain import DomainError
from .pipeline import BuildError, build, inventory_config, promote, validate_existing
from .sources import SourceError


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="met-forcing-prep",
        description="Prepare validated daily forcing, state, and MERIT domain inputs for MetSim.",
    )
    parser.add_argument(
        "--verbose", action="store_true", help="Enable detailed progress logging."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    inventory = subparsers.add_parser(
        "inventory", help="Read-only inventory of meteorology, domain, and MERIT inputs."
    )
    inventory.add_argument("config", type=Path)
    inventory.add_argument("--json", action="store_true", help="Print full JSON inventory.")

    build_parser = subparsers.add_parser(
        "build", help="Build and validate a new isolated MetSim input package."
    )
    build_parser.add_argument("config", type=Path)
    build_parser.add_argument(
        "--run-id",
        help="Optional unique run identifier; the command refuses an existing run directory.",
    )

    validate = subparsers.add_parser(
        "validate", help="Validate an existing MetSim input package."
    )
    validate.add_argument("config", type=Path)
    validate.add_argument("--run-dir", type=Path, required=True)

    promote_parser = subparsers.add_parser(
        "promote", help="Copy a validation-passed package to a non-existing product path."
    )
    promote_parser.add_argument("config", type=Path)
    promote_parser.add_argument("--run-dir", type=Path, required=True)
    promote_parser.add_argument(
        "--destination",
        type=Path,
        help="Override paths.promote_root with this exact non-existing destination.",
    )
    return parser


def _print_inventory(payload: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return
    source = payload["source"]
    elevation = payload["elevation"]
    print(
        f"case={payload['case_id']} dataset={source['dataset']} "
        f"grid={payload['grid_id']} shape={payload['domain']['shape']}"
    )
    print(
        f"meteorology: {source['start']}..{source['end']} "
        f"files={source['file_count']} size={source['total_size_bytes']} bytes"
    )
    print(
        f"MERIT: files={len(elevation['files'])} resolution={elevation['resolution']} "
        f"crs={elevation['crs']}"
    )
    for record in elevation["files"]:
        print(f"  {record['path']}")


def main(argv: Sequence[str] | None = None) -> None:
    parser = _parser()
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )
    # Rasterio's internal DEBUG stream is extremely noisy and does not describe
    # preprocessing progress. Keep it at warnings even when our CLI is verbose.
    logging.getLogger("rasterio").setLevel(logging.WARNING)
    try:
        config = load_config(args.config)
        if args.command == "inventory":
            _print_inventory(inventory_config(config), args.json)
            return
        if args.command == "build":
            manifest = build(config, run_id=args.run_id)
            print(f"run: {manifest['run_dir']}")
            print(f"product_id: {manifest['product_id']}")
            completion = manifest.get('build') or manifest['validation']
            print(f"build: {completion['status']}")
            print(f"manifest: {Path(manifest['run_dir']) / 'reports' / 'build_manifest.json'}")
            return
        if args.command == "validate":
            report = validate_existing(config, args.run_dir)
            print(
                f"validation: {report['status']} "
                f"({report['summary']['errors']} errors, "
                f"{report['summary']['warnings']} warnings)"
            )
            print(f"report: {args.run_dir / 'reports' / 'validation_report.json'}")
            if config.validation.strict and report["status"] != "passed":
                raise SystemExit(2)
            return
        destination = promote(config, args.run_dir, args.destination)
        print(f"promoted: {destination}")
    except (ConfigError, DomainError, SourceError, BuildError, OSError, ValueError) as exc:
        logging.getLogger("met_forcing_prep").error("%s", exc)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
