"""Both execution report formats use the accepted weather source and its gap policy."""
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts/orchestration'))
from reporting import write_report


@pytest.mark.parametrize('checks,dataset,method,count', [
    ('full', 'mswep_mswx', 'error', 0),
    ('inputs_once', 'era5land', 'nearest_valid', 2),
])
def test_accepted_weather_manifest_controls_report(tmp_path, checks, dataset, method, count):
    attempt = tmp_path/'stages/meteorology/accepted'
    (attempt/'logs').mkdir(parents=True)
    (attempt/'config.ini').write_text('[source]\n')
    recorded = {'file_layout': 'yearly'} if dataset == 'mswep_mswx' else {}
    recorded['gap_filling'] = {'method': method, 'affected_cells': count}
    manifest = {'inventory': {'source': {'dataset': dataset, dataset: recorded}}}
    path = attempt/'manifest.json'
    path.write_text(json.dumps(manifest))
    (attempt/'accepted.json').write_text(json.dumps({'status': 'complete', 'accepted_digest': 'fixture'}))
    requested = 'era5land' if dataset == 'mswep_mswx' else 'mswep_mswx'
    (tmp_path/'request.json').write_text(json.dumps({'profiles': {'meteorology': {'source': {'dataset': requested}}}}))
    stage = {'status': 'complete', 'manifest': str(path), 'attempt': str(attempt), 'accepted_digest': 'fixture'}
    state = {'comid': 123, 'status': 'complete', 'active_stages': ['meteorology'],
             'execution_policy': {'checks': checks}, 'stages': {'meteorology': stage}}
    (tmp_path/'state.json').write_text(json.dumps(state))

    write_report(tmp_path, {'effective_status': 'complete'})
    report = json.loads((tmp_path/'evidence.json').read_text())
    metrics = {item['field']: item['value'] for item in report['metrics']}
    assert metrics['inventory.source.dataset'] == dataset
    assert metrics.get(f'inventory.source.{dataset}.file_layout') == recorded.get('file_layout')
    assert all(item['source'] == str(path.relative_to(tmp_path)) for item in report['metrics'])
    gap = f'inventory.source.{dataset}.gap_filling'
    assert metrics[gap+'.method'] == method
    assert metrics[gap+'.affected_cells'] == count
    text = (tmp_path/'REPORT.md').read_text()
    assert dataset in text and method in text
    assert any('gaps were filled' in item['message'] for item in report['findings']) == bool(count)
