#!/usr/bin/env python3
"""Download configured ERA5-Land inputs, including state history.

Uses user-managed CDSAPI_RC / ~/.cdsapirc credentials. Raw responses and request
receipts are preserved. Existing targets are never overwritten. --dry-run does
not access credentials or issue network requests.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from met_forcing_prep.config import load_config
from met_forcing_prep.cds import download, request_plan


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('config', type=Path)
    parser.add_argument('--dry-run', action='store_true', help='Print requests without downloading')
    args = parser.parse_args()
    config = load_config(args.config)
    jobs = request_plan(config)
    if args.dry_run:
        print(json.dumps(jobs, indent=2))
        return
    import cdsapi
    download(config, jobs, cdsapi.Client())


if __name__ == '__main__':
    main()
