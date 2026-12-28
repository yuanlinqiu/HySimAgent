"""Explicit local smoke test of a saved point record through the fixed web tools.

Run with the registered routing interpreter, --job JOB_ID and optionally --start.
Does not call an LLM/provider, change configuration or retry an existing failure.
"""
import argparse
from datetime import date
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server import App, ROOT, registered_profile
from conversations import RecordWorkflow


def verify(result):
    import numpy as np
    from netCDF4 import Dataset
    if result['status'] != 'completed':
        raise ValueError('Point simulation is not complete')
    station = result['contract']['station']
    task = Path(result['task_dir'])
    routing = json.loads((task / 'stages/routing/work/manifest.json').read_text())
    assert routing['status'] == 'parameters_validated'
    outlet = routing['handoff']['snapped_outlet']
    assert all(outlet[k] == v for k, v in station['outlet'].items())
    report = json.loads(Path(result['results']['simulation']['report']).read_text())
    period = result['contract']['period']
    days = (date.fromisoformat(period['end']) - date.fromisoformat(period['start'])).days + 1
    assert report['days'] == days and report['stations'] == [station['id'] + '_OUTLET']
    records = 0
    for file in report['sources']['convolution']:
        with Dataset(file) as dataset:
            flow = dataset['streamflow'][:]
            assert dataset['streamflow'].units == 'm3/s'
            assert flow.shape[1] == 1 and not np.ma.getmaskarray(flow).any()
            assert np.isfinite(flow).all()
            records += flow.shape[0]
    assert records == days
    evidence = dict(status='passed', run_id=result['id'], station_id=station['id'], days=days,
        native_outlet=station['outlet'], rvic_grid_cell=routing['handoff']['rvic_outlet'],
        finite_daily_discharge=True, report=result['results']['simulation']['report'],
        not_evaluated=['hydrological accuracy', 'spin-up adequacy'])
    path = ROOT.parent / 'logs/frontend-preview' / ('point-result-' + result['id'] + '.json')
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')
    return dict(evidence, evidence=str(path))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--job', required=True)
    parser.add_argument('--start', action='store_true')
    parser.add_argument('--verify', action='store_true', help='Verify completed routing identity and daily discharge')
    args = parser.parse_args()
    config = registered_profile('spatial')
    app = App(json.loads(config.read_text(encoding='utf-8-sig')))
    try:
        saved = app.chat.configuration(args.job)
        context = app.chat.context(args.job, saved['revision'])
        if not context.get('basin', {}).get('station'):
            raise ValueError('This smoke test requires a saved custom point configuration')
        tools = RecordWorkflow(app.chat, args.job)
        plan = tools.call('basin_simulation_plan', {}, context)
        result = (tools.call('basin_simulation_start', {'run_id': plan['id']}, context)
                  if args.start else tools.call('basin_simulation_status', {'run_id': plan['id']}, context))
        print(json.dumps(verify(result) if args.verify else result, ensure_ascii=False))
    finally:
        app.chat.close()
        app.executor.shutdown(wait=True)


if __name__ == '__main__':
    main()
