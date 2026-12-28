"""Internal subprocess for simulations owned by a task stage or calibration trial."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import run_simulation as workflow


def bound_paths(directory):
    # Calibration creates the trial record before preparing its model inputs.
    trial = directory / 'trial.json'
    if trial.is_file():
        if json.loads(trial.read_text()).get('status') != 'running':
            raise ValueError('Calibration trial is not running')
        return directory / 'simulation.ini', directory / 'simulation_receipt.json', directory / 'simulation'

    # Point jobs register a fixed stage directory. MERIT tasks register a specific attempt.
    point_stage = directory.parent.name == 'stages'
    stage = directory if point_stage else directory.parent
    if stage.parent.name != 'stages' or stage.name not in ('simulation', 'calibration'):
        raise ValueError('Expected a registered simulation attempt')
    state = json.loads((stage.parent.parent / 'state.json').read_text())
    entry = state['stages'][stage.name]
    if entry.get('status') not in ('validating', 'running'):
        raise ValueError('Simulation stage is not active')
    expected = Path(entry['attempt']).resolve() if 'attempt' in entry else stage
    if expected != directory:
        raise ValueError('Simulation attempt differs from the active task')
    return directory / 'config.ini', directory / 'receipt.json', directory / 'work'


def dispatch(operation, directory):
    directory = Path(directory).resolve()
    if operation == 'stage':
        stage = directory.parent.name
        run = directory.parents[2]
        state = json.loads((run / 'manifest.json').read_text())
        entry = state['stages'][stage]
        if (directory.parents[1].name != 'stages' or stage not in workflow.STAGES
                or entry['status'] != 'running' or Path(entry['directory']).resolve() != directory):
            raise ValueError('Stage attempt differs from the active simulation')
        case = json.loads((run / 'case.json').read_text())
        outputs = getattr(workflow, 'stage_' + stage)(case, state, directory)
        workflow.json_write(directory / 'outputs.json', outputs)
        return

    config, receipt, output_root = bound_paths(directory)
    case = workflow.load_case(config)
    if Path(case['case']['output_root']).resolve() != output_root:
        raise ValueError('Simulation output root differs from its owning attempt')
    if operation == 'resume':
        run = Path(json.loads(receipt.read_text())['run_dir']).resolve()
        if run.parent != output_root / case['case']['id']:
            raise ValueError('Simulation receipt points outside its owning attempt')
        workflow.execute(run)
        return
    if operation == 'execute' and receipt.exists():
        raise ValueError('Refusing to overwrite simulation receipt: ' + str(receipt))
    report = workflow.preflight(case)
    if operation == 'preflight':
        print(json.dumps({k: v for k, v in report.items() if k != 'inputs'}, indent=2))
        print(f'PASS: {len(report["inputs"])} input/code files checked; mode={case["forcing"]["mode"]}')
        return
    run = workflow.initialize(case, report)
    workflow.json_write(receipt, {'schema_version': 1, 'run_dir': str(run), 'case': case['case']['id']})
    print(f'Run directory: {run}', flush=True)
    workflow.execute(run, initial_report=report)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=('preflight', 'execute', 'resume', 'stage'))
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    try:
        dispatch(args.operation, args.directory)
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        if isinstance(exc, subprocess.CalledProcessError) and exc.stderr:
            print(exc.stderr, file=sys.stderr)
        raise SystemExit(1)
