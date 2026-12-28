"""Bounded, read-only views over registered inputs and exact run receipts."""
from __future__ import annotations

import math
from pathlib import Path
import re
from backend.run_evidence import _json, _safe, accepted_analysis, accepted_stage_report, daily_flows, managed_record, saved_output_path
from backend.workbench_readiness import _NETCDF_LOCK, readiness_items
from backend.workbench_registration import load_workflow_settings
from backend.vicglobal import model_report
from backend.workflow import WORKBENCH_PURPOSES, validate_simulation_period


def parameter_summary(app, run_id, name):
    from engine import fingerprints
    from parameter_summary import summarize

    record, root = managed_record(app.workflow, run_id)
    if record['contract'].get('purpose') == 'calibration':
        raise ValueError('The best parameters for this calibration run require a separate check.')
    task = Path(record['task_dir'])
    state_path = _safe(root, task / 'state.json')
    stage = _json(state_path).get('stages', {}).get('parameters', {})
    if stage.get('status') != 'complete':
        raise ValueError('The parameter stage for this run is incomplete.')
    paths, evidence = {}, {}
    for role in ('parameters', 'domain'):
        raw = stage.get('outputs', {}).get(role)
        expected = stage.get('artifacts', {}).get(raw) if isinstance(raw, str) else None
        if not isinstance(expected, dict) or not {'size', 'mtime_ns'} <= expected.keys():
            raise ValueError('The parameter stage is missing its registered parameters, domain or output fingerprint.')
        path = _safe(task, saved_output_path(record, raw), size_limit=None)
        current = path.stat()
        if (current.st_size, current.st_mtime_ns) != (expected['size'], expected['mtime_ns']):
            raise ValueError('The parameter or domain fingerprint differs from the accepted fingerprint.')
        paths[role] = path
        evidence[role] = dict(path=str(path.relative_to(task)), fingerprint=expected)
    with _NETCDF_LOCK:
        summary = summarize(paths['parameters'], paths['domain'], name)
    for role, path in paths.items():
        expected = evidence[role]['fingerprint']
        full = 'sha256' in expected
        if fingerprints([path], full=full, metadata_only=not full)[str(path)] != expected:
            raise ValueError('The parameter or domain fingerprint differs from the accepted fingerprint.')
    if _json(state_path).get('stages', {}).get('parameters') != stage:
        raise ValueError('The parameter stage record changed while it was being read.')
    return dict(summary, run_id=run_id, period=record['contract']['period'], source_stage='parameters',
                artifacts=evidence)


def report_summary(app, run_id):
    """Read only the accepted JSON report for this run, on demand."""
    summary, report = accepted_stage_report(app.workflow, run_id)
    if summary['source_stage'] == 'calibration':
        summary['validation_used_for_selection'] = False
        summary['periods'] = {name: {key: report['periods'][name][key] for key in ('pairs', 'metrics')}
                              for name in ('calibration', 'validation')}
        return summary
    summary['streamflow'] = [{k: row[k] for k in ('station', 'units', 'min', 'mean', 'max', 'peak_date') if k in row}
                             for row in report['streamflow']]
    summary.update(units=report['units'], fields=report.get('fields', {}), days=report.get('days'),
                   temporal_mean=report.get('temporal_mean'), basin_weight=report.get('basin_weight'))
    if report.get('evaluation'):
        summary['evaluation'] = _evaluation_view(report['evaluation'])
    return summary


def _catalog(app, run_id):
    record, report_path, report, files, _ = accepted_analysis(app.workflow, run_id)
    return record, report_path, report, files


def artifact(app, run_id, file_id):
    if not isinstance(file_id, str) or not re.fullmatch('[0-9a-f]{24}', file_id):
        raise ValueError('The result file ID is invalid.')
    _, _, _, files = _catalog(app, run_id)
    if file_id not in files:
        raise ValueError('This file is not listed in the analysis results for this run.')
    path = files[file_id]
    mime = {'.csv': 'text/csv; charset=utf-8', '.png': 'image/png',
            '.pdf': 'application/pdf', '.svg': 'application/octet-stream', '.json': 'application/json; charset=utf-8'}[path.suffix.lower()]
    return path, mime, path.name


def _evaluation_view(evaluation):
    """Expose comparison values, never the private observation source registration."""
    titles = {'calibration': 'Calibration period', 'validation': 'Validation period', 'evaluation': 'Evaluation period'}
    reasons = {'no_valid_observations': 'No valid observation-paired days',
               'constant_or_insufficient_observations': 'Insufficient valid days or constant observed discharge',
               'undefined_kge_moments': 'Insufficient discharge mean or variation; KGE is undefined',
               'zero_observed_volume': 'Total observed discharge is zero', 'zero_observed_mean': 'Mean observed discharge is zero',
               'nonfinite_metric': 'The metric calculation did not produce a finite value',
               'insufficient_observation_coverage': 'Valid observation coverage is below the configured requirement'}
    labels = {'nse': 'NSE', 'kge_2009': 'KGE (2009)', 'pbias': 'PBIAS',
              'rmse': 'RMSE (m³/s)', 'mae': 'MAE (m³/s)', 'log_nse': 'log NSE',
              'volume_error_m3': 'Volume error (m3)'}
    selected = {key for evidence in evaluation.get('periods', {}).values() for key in evidence.get('metrics', {})}
    columns = [dict(key=key, label=label) for key, label in labels.items() if key in selected]
    periods = []
    for name, evidence in evaluation.get('periods', {}).items():
        metrics = []
        for column in columns:
            key, label = column['key'], column['label']
            metric = evidence.get('metrics', {}).get(key, {})
            value = metric.get('value')
            available = type(value) in (float, int) and math.isfinite(value) and metric.get('status') != 'unavailable'
            reason = str(metric.get('reason') or evidence.get('reason') or ('Insufficient valid pairs or undefined metric' if metric else 'This metric was not configured for this analysis'))
            metrics.append(dict(label=label, value=f'{value:.4f}' + ('%' if key == 'pbias' else '') if available else 'Unavailable',
                                reason='' if available else reasons.get(reason, reason)))
        fraction = evidence.get('valid_fraction')
        periods.append(dict(name=name, label=titles.get(name, name), start=evidence.get('start'), end=evidence.get('end'),
                            pairs=evidence.get('pairs', 0), total_days=evidence.get('total_days', 0),
                            coverage=f'{100*fraction:.1f}%' if type(fraction) in (float, int) and math.isfinite(fraction) else '—',
                            metrics=metrics))
    return dict(periods=periods, columns=columns,
                bias_note=('Positive PBIAS means overestimation; negative PBIAS means underestimation; ' if 'pbias' in selected else '') + 'All metrics use the same valid paired days within each period.',
                time_note='The observation day boundary has not been verified. Dates are paired as recorded; daily mean discharge has not been shifted.' if evaluation.get('time', {}).get('day_boundary_status') == 'unverified' else '')


def results(app, run_id):
    record, report_path, report, paths = _catalog(app, run_id)
    result = dict(status=record['status'], series=[], summary=[], files=[], units='m³/s')
    if report_path is None:
        return result
    station, rows = daily_flows(report, paths)
    result.update(station=station, total_rows=len(rows), missing_rows=sum(r['discharge_m3_s'] is None for r in rows))
    evaluation = report.get('evaluation')
    if evaluation:
        result['evaluation'] = _evaluation_view(evaluation)
        result['has_observations'] = True
    # The shared reader already bounds and validates the complete daily calendar.
    result['series'] = rows
    result['truncated'] = False
    precipitation = report.get('precipitation')
    if precipitation and rows:
        mean = math.fsum(row['precipitation_mm_day'] for row in rows) / len(rows)
        result['precipitation'] = {key: precipitation[key] for key in ('units', 'area_basis')}
        result['precipitation']['mean_mm_day'] = mean
    result['summary'] = [{'label': 'Simulation period', 'value': f'{report.get("start", "—")}–{report.get("end", "—")}'},
                         {'label': 'Daily records', 'value': str(len(rows))},
                         {'label': 'Purpose', 'value': {'calibration': 'Calibration', 'evaluation': 'Evaluation'}.get(record.get('contract', {}).get('purpose'), 'Trial simulation')}]
    acceptance = report.get('calibration_acceptance')
    if acceptance and not evaluation:
        for period, title in (('calibration', 'Calibration'), ('validation', 'Validation')):
            evidence = acceptance.get('periods', {}).get(period, {})
            if not evidence.get('pairs'):
                continue
            result['summary'].append({'label': title + ' valid days', 'value': str(evidence['pairs'])})
            for metric in ('kge', 'nse'):
                value = evidence.get('metrics', {}).get(metric)
                if isinstance(value, (float, int)) and math.isfinite(value):
                    result['summary'].append({'label': title + ' ' + metric.upper(), 'value': f'{value:.4f}'})
            bias = evidence.get('metrics', {}).get('volume_bias_percent')
            if type(bias) in (float, int) and math.isfinite(bias):
                result['summary'].append({'label': title + ' PBIAS (positive means overestimation)', 'value': f'{bias:.4f}%'})
    if acceptance:
        result['summary'].append({'label': 'Verification scope', 'value': 'Best-parameter rerun and metric recomputation passed; convergence and accuracy thresholds were not evaluated'})
    stats = next((x for x in report.get('streamflow', []) if x.get('station') == station), {})
    for field, label in (('min', 'Minimum daily discharge'), ('mean', 'Mean discharge'), ('max', 'Maximum daily discharge')):
        value = stats.get(field)
        if isinstance(value, (int, float)) and math.isfinite(value):
            result['summary'].append({'label': label, 'value': f'{value:.3f} m³/s'})
    if stats.get('peak_date'):
        result['summary'].append({'label': 'Peak date', 'value': str(stats['peak_date'])})
    if 'precipitation' in result:
        result['summary'].append({'label': 'Basin-mean daily precipitation', 'value': f'{mean:.3f} mm/day'})
    preferred = report.get('_preferred_figures', {})
    for key, path in paths.items():
        if preferred.get(path.name, key) != key:
            continue
        result['files'].append(dict(id=key, name=path.name,
            kind='image' if path.suffix == '.png' else 'csv' if path.suffix == '.csv' else 'report'))
    return result


def readiness(app, job_id, period=None, purpose=None, configuration=None):
    job = app.chat.job(job_id)
    saved = configuration if configuration is not None else app.chat.configuration(job_id).get('configuration')
    preview = purpose is not None
    purpose = purpose or (saved or {}).get('purpose', 'engineering')
    if purpose not in WORKBENCH_PURPOSES:
        raise ValueError('Select a trial run or calibration.')
    result = dict(status='unknown', items=[])
    def item(label, status, detail):
        result['items'].append(dict(label=label, status=status, detail=detail))
    period = period if period is not None else (saved or {}).get('period')
    if not period:
        item('Simulation period', 'unknown', 'Set the start and end dates first')
    else:
        validate_simulation_period(period, purpose)
        result['period'] = dict(period)
    try:
        settings = load_workflow_settings(app.workflow.config_path)
    except (OSError, ValueError):
        item('Local data', 'blocked', 'Local modeling data have not been registered')
        result['status'] = 'blocked'
        return result
    if purpose == 'calibration':
        if not preview:
            try:
                from calibration_api import check_configuration
                checked = check_configuration(app, job_id, saved)
                result['items'] = checked['items'] + result['items']
            except (OSError, ValueError, KeyError, TypeError) as error:
                item('Discharge observations', 'blocked', str(error))
    report = model_report(job.get('result', {}))
    registered = readiness_items(settings, job['comid'], period, purpose, report, getattr(app, 'config', None))
    result['items'].extend(registered['items'])
    if 'vicglobal_selection' in registered:
        result['vicglobal_selection'] = registered['vicglobal_selection']
    if 'meteorology_period' in registered:
        result['meteorology_period'] = registered['meteorology_period']
    # Reuse the exact current record/period routing receipt when available; no raster reprocessing.
    grid_blocked = any(x['label'] == 'Model grid' and x['status'] == 'blocked' for x in registered['items'])
    previous_runs = () if grid_blocked else app.chat.runs(job_id)
    for run_id in reversed(previous_runs):
        try:
            record, root = managed_record(app.workflow, run_id)
            if period and record.get('contract', {}).get('period') != period:
                continue
            state = _json(_safe(root, Path(record['task_dir']) / 'state.json'))
            route = state.get('stages', {}).get('routing', {})
            if route.get('status') != 'complete':
                continue
            manifest = _json(_safe(root, saved_output_path(record, route['manifest'])))
            handoff = manifest.get('handoff', {})
            model_manifest = handoff.get('model_routing_manifest', handoff.get('routing_manifest'))
            if model_manifest:
                manifest = _json(_safe(root, saved_output_path(record, model_manifest)))
            domain = manifest.get('domain', {})
            count = domain.get('active_cells')
            if isinstance(count, int) and count > 0:
                result['items'] = [x for x in result['items'] if x['label'] != 'Model grid']
                item('Model grid', 'ready', f'Built: {count} active grid cells (0.1 degrees)')
                break
        except (OSError, ValueError, KeyError):
            continue
    statuses = {x['status'] for x in result['items']}
    result['status'] = 'blocked' if 'blocked' in statuses else 'unknown' if 'unknown' in statuses else 'ready'
    return result
