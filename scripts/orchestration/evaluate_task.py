#!/usr/bin/env python3
"""Export explicitly declared evaluation dates; engineering runs make no score claim."""
import argparse
import csv
from datetime import date, timedelta
from pathlib import Path
import json

from request import ini, read_json, require
from engine import write_json


def evaluate(config, output):
    c = ini(config)['evaluation']
    run = Path(c['run_dir'])
    require(read_json(run / 'status.json')['status'] == 'complete', 'Evaluation requires completed simulation')
    report = dict(status='complete', purpose=c['purpose'], run_dir=str(run),
                  hydrological_accuracy_assessed=False, spinup_sufficiency_assessed=False, files=[])
    if c.get('station_id'):
        report['routing_target'] = dict(station_source=c['station_source'], station_id=c['station_id'],
            vic_parent_comid=c['parent_comid'], rvic_extent='station_upstream_on_parent_grid',
            sampling='snapped_station', station_parameters=c['station_parameters'])
    if c['purpose'] == 'engineering':
        report.update(scoring='skipped', reason='Explicit engineering-only policy')
    else:
        a, b = date.fromisoformat(c['start']), date.fromisoformat(c['end'])
        analysis = read_json(run / 'manifest.json')['stages']['analysis']
        require(analysis['status'] == 'complete', 'Analysis not complete')
        candidates = [Path(p) for p in analysis['outputs']['files'] if Path(p).name == 'streamflow.csv']
        require(len(candidates) == 1, 'Manifest must identify exactly one streamflow.csv')
        with candidates[0].open(newline='') as f:
            reader = csv.DictReader(f)
            names = reader.fieldnames
            if c.get('station_id'):
                require(names is not None and len(names) == 2 and names[1] == 'GRDC_' + c['station_id'] + '_OUTLET',
                        'Evaluation streamflow must contain only the selected GRDC station')
            date_key = names[0]
            rows = [row for row in reader if c['start'] <= row[date_key][:10] <= c['end']]
        expected = [(a + timedelta(days=i)).isoformat() for i in range((b-a).days+1)]
        require([row[date_key][:10] for row in rows] == expected, 'Evaluation coverage must preserve every requested day')
        target = output / 'evaluation_streamflow.csv'
        with target.open('x', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=names)
            writer.writeheader(); writer.writerows(rows)
        report.update(start=c['start'], end=c['end'], days=len(rows), warmup_excluded=True,
                      scoring='descriptive_only_without_observations', files=[str(target)])
    if c.get('metrics_reference'):
        require(read_json(c['metrics_reference'])['status'] == 'passed', 'Independent calibration metrics not accepted')
        report.update(scoring='independently_accepted_calibration', metrics_reference=c['metrics_reference'])
    if c.get('evaluation_config'):
        require(c['purpose'] == 'evaluation' and not c.get('metrics_reference'),
                'Observed-flow analysis requires a normal evaluation task')
        outputs = analysis['outputs']
        analysis_report = Path(outputs['report'])
        registered = set(map(str, outputs['files']))
        require(str(analysis_report) in registered, 'Analysis report must be a recorded product')
        evaluation = read_json(analysis_report).get('evaluation')
        require(isinstance(evaluation, dict) and evaluation.get('status') == 'complete',
                'Requested observed-flow analysis is not complete')
        config_path = evaluation.get('provenance', {}).get('configuration', {}).get('config_path')
        require(config_path is not None and Path(config_path).resolve() == Path(c['evaluation_config']).resolve(),
                'Analysis evaluation must use the requested evaluation configuration')
        files = evaluation.get('files', [])
        metrics = [str(p) for p in files if Path(p).name == 'metrics.json']
        require(len(metrics) == 1 and set(files) <= registered and all(Path(p).is_file() for p in files),
                'Evaluation metrics must be recorded products of this analysis attempt')
        periods = evaluation.get('periods', {})
        scored = any(value.get('status') == 'scored' for value in periods.values())
        report.update(evaluation=evaluation, metrics_reference=metrics[0],
                      scoring='observed_flow_metrics' if scored else 'observed_flow_metrics_unavailable')
        report['observation_spatial_support'] = c.get('observation_spatial_support', 'not_assessed')
    write_json(output / 'evaluation_report.json', report)
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    print(json.dumps(evaluate(args.config, args.output), indent=2))
