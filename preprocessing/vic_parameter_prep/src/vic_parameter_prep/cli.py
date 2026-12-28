"""Command-line interface for VICGlobal parameter preprocessing."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Sequence

from .config import ConfigError, load_config
from .pipeline import BuildError, build, build_snow_bands, inventory_config, promote, validate_existing


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vic-parameter-prep",
        description="Create validated VIC5 Image candidates from read-only VICGlobal files.",
    )
    parser.add_argument("--verbose", action="store_true", help="Enable detailed logging.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    inventory = subparsers.add_parser(
        "inventory", help="Inspect source files and nearest mapping without writing products."
    )
    inventory.add_argument("config", type=Path)
    inventory.add_argument("--json", action="store_true", help="Print complete JSON.")
    inventory.add_argument(
        "--hash-source",
        action="store_true",
        help="Also stream SHA-256 over the large source files; this can take a long time.",
    )

    build_parser = subparsers.add_parser(
        "build", help="Build and validate an isolated parameter/domain candidate."
    )
    build_parser.add_argument("config", type=Path)
    build_parser.add_argument("--run-id", help="Optional unique run identifier.")
    snow = subparsers.add_parser("snow-bands", help="Diagnose DEM snow bands using the same implementation as build.")
    snow.add_argument("config", type=Path)
    snow.add_argument("--run-id", help="Optional unique run identifier.")

    validate = subparsers.add_parser("validate", help="Validate an existing candidate run.")
    validate.add_argument("config", type=Path)
    validate.add_argument("--run-dir", type=Path, required=True)

    promote_parser = subparsers.add_parser(
        "promote", help="Copy a passed candidate to a non-existing product destination."
    )
    promote_parser.add_argument("config", type=Path)
    promote_parser.add_argument("--run-dir", type=Path, required=True)
    promote_parser.add_argument(
        "--destination",
        type=Path,
        help="Override paths.promote_root; existing product targets are refused.",
    )
    return parser


def _print_inventory(payload: dict[str, object], as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return
    source = payload["source"]
    target = payload["target"]
    mapping = payload["mapping"]
    assert isinstance(source, dict) and isinstance(target, dict) and isinstance(mapping, dict)
    print(
        f"case={payload['case_id']} source={source['dataset']} {source['version']} "
        f"source_shape={source['shape']} target_shape={target['shape']}"
    )
    print(
        f"mapping={mapping['method']} max_distance_deg="
        f"({mapping['max_lat_distance_deg']}, {mapping['max_lon_distance_deg']})"
    )
    for name in ("parameters", "domain"):
        record = source[name]
        print(
            f"{name}: {record['path']} ({record['size_bytes']} bytes; "
            f"sha256={record['sha256'] or 'not computed'})"
        )


def main(argv: Sequence[str] | None = None) -> None:
    parser = _parser()
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )
    try:
        config = load_config(args.config)
        if args.command == "inventory":
            _print_inventory(
                inventory_config(config, hash_sources=args.hash_source), args.json
            )
            return
        if args.command == "build":
            manifest = build(config, run_id=args.run_id)
            print(f"run: {manifest['run_dir']}")
            print(f"product_id: {manifest['product_id']}")
            completion = manifest.get('build') or manifest['validation']
            print(f"build: {completion['status']}")
            print(f"manifest: {Path(manifest['run_dir']) / 'reports' / 'build_manifest.json'}")
            return
        if args.command == "snow-bands":
            manifest = build_snow_bands(config, run_id=args.run_id)
            print(f"run: {manifest['run_dir']}")
            print(f"snow bands: {manifest['validation']['status']}")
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
    except (ConfigError, BuildError, OSError, ValueError) as exc:
        logging.getLogger("vic_parameter_prep").error("%s", exc)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
