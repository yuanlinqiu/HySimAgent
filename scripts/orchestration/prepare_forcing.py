#!/usr/bin/env python3
"""Prepare/recheck forcing with the existing workflow implementation, without VIC."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/workflow'))
import run_simulation as workflow
from engine import write_json, fingerprints


def prepare(config, work, history=None):
    c = workflow.load_case(config)
    preflight = workflow.preflight(c)
    state = {'preflight': preflight, 'stages': {'forcing': {'history': [{'directory': d} for d in (history or [])]}}}
    work = Path(work).absolute()
    work.mkdir(parents=True, exist_ok=False)
    outputs = workflow.stage_forcing(c, state, work)
    workflow.validate_stage('forcing', c, {}, outputs)
    inputs_once = c.get('execution', {}).get('checks') == 'inputs_once'
    records = fingerprints(outputs['files'], full=not inputs_once, metadata_only=inputs_once)
    evidence = workflow.configuration_receipt(work, {'forcing': outputs.pop('configuration')})
    outputs.update(evidence)
    manifest = dict(status='complete', inputs_checked=True, outputs=outputs, preflight=preflight,
                    output_fingerprints=records,
                    model_executed=False, implementation='scripts/workflow/run_simulation.py:stage_forcing')
    if not inputs_once:
        manifest.update(validated=True, outputs_sha256={p:r['sha256'] for p,r in records.items()})
    write_json(work.parent / 'forcing_manifest.json', manifest)
    return manifest


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--work', type=Path, required=True)
    p.add_argument('--history', type=Path)
    args = p.parse_args()
    history = json.loads(args.history.read_text()) if args.history else []
    print(json.dumps(prepare(args.config, args.work, history), indent=2))
