"""Summarize recorded task evidence without running models or changing acceptance."""
from datetime import datetime, timezone
import hashlib
import html
import json
import os
from pathlib import Path
from urllib.parse import quote
import uuid

from engine_json import write_json
from lifecycle import diagnose


LIMITATIONS = ['hydrological accuracy', 'spin-up adequacy', 'optimizer convergence']
METRICS = {
    'routing': [('sources', 'Routing source cells'), ('outlet_upstream_area_km2', 'Outlet upstream area (km2)'),
                ('impulse_relative_volume_error', 'Unit-pulse relative volume error')],
    'parameters': [('domain.active_cells', 'Active parameter cells')],
    'meteorology': [('state.time_steps', 'MetSim history days')],
    'simulation': [('days', 'Discharge days'), ('min', 'Minimum discharge'), ('max', 'Maximum discharge'), ('units', 'Discharge units')],
    'evaluation': [('scoring', 'Scoring method')],
}


def field(data, key):
    for part in key.split('.'):
        if not isinstance(data, dict):
            return None
        data = data.get(part)
    return data


def meteorology_evidence(manifest, path):
    """Read source and gap policy from the producer's manifest, including older layouts."""
    source = field(manifest, 'inventory.source')
    if not isinstance(source, dict):
        return [], []
    dataset = source.get('dataset')
    dataset_field = 'inventory.source.dataset'
    if not dataset:
        recorded = source.keys() & {'era5land', 'mswep_mswx'}
        if len(recorded) != 1:
            return [], []
        dataset, = recorded
        dataset_field = 'inventory.source.' + dataset
    metrics = [dict(stage='meteorology', label='Actual meteorological source', field=dataset_field, source=path, value=dataset)]
    fields = []
    findings = []
    if dataset in ('era5land', 'mswep_mswx'):
        base = 'inventory.source.' + dataset
        method_key = base + '.gap_filling.method'
        if field(manifest, method_key) is None:
            method_key = 'transformations.' + dataset + '.gap_fill'
        fields.extend([(base + '.file_layout', 'Meteorological file layout'),
                       (method_key, 'Missing-data policy (error stops on missing values)'),
                       (base + '.gap_filling.affected_cells', 'Meteorological gap-filled cells')])
        if field(manifest, base + '.gap_filling.affected_cells'):
            findings.append(dict(level='warning', message='Meteorological gaps were filled; inspect donor and coverage details.', source=path))
    metrics.extend(dict(stage='meteorology', label=label, field=key, source=path, value=value)
                   for key, label in fields if (value := field(manifest, key)) is not None)
    return metrics, findings


def build_report(task, diagnostic=None):
    """Use the exact request/attempt references in state, never a newest directory."""
    task = Path(task).resolve()
    state_bytes = (task / 'state.json').read_bytes()
    state = json.loads(state_bytes)
    findings, evidence, metrics, products = [], [], [], []
    presence, documents = {}, {}

    def ref(raw, role, stage=None):
        if not raw:
            return None
        path = Path(raw)
        if not path.is_absolute():
            path = task / path
        relative = os.path.relpath(path, task)
        first = relative not in presence
        if first:
            presence[relative] = path.exists()
        item = dict(path=relative, role=role, stage=stage, exists=presence[relative])
        if item not in evidence:
            evidence.append(item)
            if first and not item['exists']:
                findings.append(dict(level='warning', message='Missing referenced evidence', source=relative))
        return relative

    def read(raw, role, stage=None):
        relative = ref(raw, role, stage)
        if relative is None:
            return {}
        if relative in documents:
            return documents[relative]
        try:
            data = json.loads((task / relative).read_text())
            if not isinstance(data, dict):
                raise ValueError('Expected a JSON object')
        except (OSError, ValueError) as exc:
            findings.append(dict(level='warning', message=str(exc), source=relative))
            data = {}
        documents[relative] = data
        return data

    def metric(data, key, label, source, stage):
        value = field(data, key)
        if value is not None:
            metrics.append(dict(stage=stage, label=label, value=value, source=source, field=key))

    ref(task / 'state.json', 'state')
    request_path = state.get('request') or str(task / 'request.json')
    request = read(request_path, 'saved_request')
    plan = read(task / 'plan.json', 'plan') if (task / 'plan.json').exists() else {}
    budget = read(task / 'budget.json', 'budget') if (task / 'budget.json').exists() else {}
    if diagnostic is None:
        diagnostic = diagnose(task)
    effective = diagnostic['effective_status']
    if diagnostic.get('stale_running'):
        findings.append(dict(level='warning', message='Recorded executor is no longer active; task is interrupted.', source='state.json'))
    for error in diagnostic.get('errors', []):
        findings.append(dict(level='warning', message=error['error'], source=ref(error['path'], 'diagnostic')))
    if state.get('error'):
        findings.append(dict(level='error', message=state['error'], source='state.json'))
    provenance = request.get('provenance', {})
    for name in ('request', 'registry'):
        ref(provenance.get(name), 'original_' + name)
    for name, path in provenance.get('profiles', {}).items():
        ref(path, 'original_profile', name)
    for name, path in request.get('templates', {}).items():
        ref(path, 'template_' + name)

    stages = []
    active = state.get('active_stages') or list(plan.get('stages', {})) or list(diagnostic.get('stages', {}))
    for name in active:
        entry = state.get('stages', {}).get(name, {})
        status = diagnostic.get('stages', {}).get(name, entry.get('status', 'pending'))
        row = dict(name=name, status=status, decision=field(plan, 'stages.' + name + '.decision'),
                   acceptance='not_recorded', validation_status=None, links={}, history_count=len(entry.get('history', [])))
        stages.append(row)
        if not entry.get('attempt'):
            continue
        attempt = Path(entry['attempt'])
        for key, path in [('config', attempt / 'config.ini'), ('logs', attempt / 'logs')]:
            row['links'][key] = ref(path, key, name)
        accepted_path = attempt / 'accepted.json'
        if accepted_path.exists() or entry.get('status') == 'complete':
            accepted = read(accepted_path, 'acceptance', name)
            row['links']['acceptance'] = os.path.relpath(accepted_path, task)
            matches = (entry.get('status') == accepted.get('status') == 'complete'
                       and bool(entry.get('accepted_digest')) and entry['accepted_digest'] == accepted.get('accepted_digest'))
            row['acceptance'] = 'recorded' if matches else 'inconsistent'
            if not matches:
                findings.append(dict(level='warning', message='Acceptance record does not match current stage state.', source=row['links']['acceptance']))
        if entry.get('error'):
            findings.append(dict(level='error', message=entry['error'], source=row['links']['logs']))
        for old in entry.get('history', []):
            old_path = ref(old.get('attempt'), 'previous_attempt', name)
            if old.get('status') in ('failed', 'interrupted', 'blocked'):
                findings.append(dict(level='warning', message='Previous attempt: ' + old['status'] + '. ' + old.get('error', ''), source=old_path))
        # Failed commands may not yet have been appended to state.commands.
        commands = set(entry.get('commands', [])) | {str(p) for p in (attempt / 'logs').glob('*.json')}
        for path in sorted(commands):
            command = read(path, 'command', name)
            log = ref(command.get('log'), 'command_log', name)
            if command.get('status') in ('failed', 'interrupted'):
                findings.append(dict(level='warning', message='Command ' + command['status'] + '; returncode=' + str(command.get('returncode')), source=log))
        if status != 'complete':
            continue
        report = read(entry.get('report'), 'validation_report', name)
        manifest = read(entry.get('manifest'), 'producer_manifest', name)
        for key in ('report', 'manifest'):
            row['links'][key] = ref(entry.get(key), key, name)
        row['validation_status'] = report.get('status')
        if report.get('status') in ('failed', 'blocked', 'interrupted', 'invalid') or report.get('valid') is False:
            findings.append(dict(level='warning', message='Completed stage references an unsuccessful validation report.', source=row['links']['report']))
        for key, label in METRICS.get(name, []):
            metric(report, key, label, row['links']['report'], name)
        for key in ('errors', 'warnings'):
            count = field(report, 'summary.' + key)
            if count:
                findings.append(dict(level='warning', message=f'{name}: {key}={count}', source=row['links']['report']))
        for issue in report.get('issues', []):
            findings.append(dict(level='warning', message=json.dumps(issue, ensure_ascii=False), source=row['links']['report']))
        for path in entry.get('artifacts', {}):
            ref(path, 'accepted_artifact', name)
        if name == 'meteorology':
            weather_metrics, weather_findings = meteorology_evidence(manifest, row['links']['manifest'])
            metrics.extend(weather_metrics)
            findings.extend(weather_findings)
        if name in ('simulation', 'calibration'):
            analysis = field(manifest, 'stages.analysis') or {}
            if analysis.get('status') == 'complete':
                for path in analysis.get('outputs', {}).get('files', []):
                    if Path(path).suffix in ('.png', '.pdf', '.csv'):
                        products.append(dict(label=Path(path).name, path=ref(path, 'analysis_product', name)))

    return dict(schema_version=1, generated_utc=datetime.now(timezone.utc).isoformat(),
                task_dir=str(task), state_sha256=hashlib.sha256(state_bytes).hexdigest(), state_updated_utc=state.get('updated_utc'),
                task_id=state.get('task_id', request.get('task_id')), comid=state.get('comid', request.get('comid')),
                stored_status=state['status'], effective_status=effective,
                configured=dict(task=request.get('task'), effective_task=state.get('effective_task'), period=request.get('period'),
                                time_policy=request.get('time_policy'), forcing=request.get('forcing'),
                                routing_dataset=field(request, 'profiles.routing.source.dataset'),
                                data_versions=request.get('data_versions', {}), resources=request.get('resources', {})),
                stages=stages, metrics=metrics, findings=findings, products=products, budget=budget, evidence=evidence,
                not_evaluated=sorted(set(LIMITATIONS + state.get('not_evaluated', []))),
                verification_scope='Recorded evidence and referenced-file presence only; no model execution, scientific revalidation or artifact hash verification.')


def text(value):
    if value is None:
        return 'Not recorded'
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    elif isinstance(value, float):
        value = format(value, '.6g')
    return html.escape(str(value)).replace('|', '&#124;').replace('\n', ' ')


def link(path, label):
    return f'[{text(label)}](<{quote(path, safe="/.-_")}>)' if path else 'Not recorded'


def render(report):
    c = report['configured']
    period = c.get('period') or {}
    policy = c.get('time_policy') or {}
    def dates(key):
        return 'None (explicit null)' if key in policy and policy[key] is None else text(policy.get(key))
    lines = ['# Modeling task overview', '',
             f'Task: {text(report["task_id"])}; COMID: {text(report["comid"])}.', '',
             f'Execution status: **{text(report["effective_status"])}**; Recorded status: {text(report["stored_status"])}.', '',
             f'Snapshot time (UTC): {report["generated_utc"]}. Refresh with `--report` after a state change; use `--status` for current diagnostics.', '',
             'This page summarizes recorded evidence and checks referenced-file presence. It does not rerun calculations, scientifically revalidate results or verify artifact hashes.', '',
             '## Configuration', '',
             f'- Period: {text(period.get("start"))} to {text(period.get("end"))}; Purpose: {text(policy.get("purpose"))}.',
             f'- Task: {text(c.get("task"))}; Effective task: {text(c.get("effective_task"))}.',
             f'- Warmup: {dates("warmup")}; Evaluation: {dates("evaluation")}.',
             f'- Forcing: {text(c.get("forcing"))}.',
             f'- Routing source: {text(c.get("routing_dataset"))}.',
             f'- Data versions: {text(c.get("data_versions"))}.', '',
             '## Execution and recorded acceptance', '',
             '| Stage | Status | Decision | Acceptance record | Report status | Evidence |', '| --- | --- | --- | --- | --- | --- |']
    for stage in report['stages']:
        refs = ' · '.join(link(p, label) for label, p in stage['links'].items())
        validation = text(stage['validation_status']) if stage['validation_status'] is not None else ('No separate status field' if stage['links'].get('report') else '—')
        lines.append('| ' + ' | '.join([text(stage['name']), text(stage['status']), text(stage['decision']), text(stage['acceptance']), validation, refs]) + ' |')
    lines += ['', '`recorded` means the state matches its acceptance record; this summary is not a new acceptance check. Some source reports have no separate status field.', '', '## Key results', '',
              '| Metric | Recorded value | Source |', '| --- | --- | --- |']
    for m in report['metrics']:
        lines.append(f'| {text(m["label"])} | {text(m["value"])} | {link(m["source"], m["stage"] + ": " + m["field"])} |')
    if not report['metrics']:
        lines.append('| No recorded results yet | — | — |')
    if report['products']:
        lines += ['', 'Plots and data: ' + ' · '.join(link(p['path'], p['label']) for p in report['products'])]
    lines += ['', '## Findings', '']
    if report['findings']:
        lines += [f'- {text(f["message"])} ({link(f.get("source"), "Evidence")})' for f in report['findings'][:20]]
        if len(report['findings']) > 20:
            lines.append(f'- The remaining {len(report["findings"]) - 20} findings are in evidence.json.')
    else:
        lines.append('No findings were identified in the structured records read. Full logs were not reviewed line by line.')
    lines += ['', '## Resources and interpretation limits', '']
    for key, label, divisor in [('active_seconds', 'Cumulative active time (minutes)', 60), ('peak_local_bytes', 'Peak task storage (MiB)', 1024**2), ('peak_rss_bytes', 'Peak process-tree RSS (GiB)', 1024**3)]:
        if key in report['budget']:
            lines.append(f'- {label}: {text(report["budget"][key] / divisor)} ({link("budget.json", "Budget record")}).')
    lines += ['- Storage and memory peaks are sampled records; this summary does not measure them again.',
              '- Not evaluated: ' + ', '.join(text(v) for v in report['not_evaluated']) + '.',
              '- Workflow completion does not establish hydrological accuracy, adequate spin-up or optimizer convergence.', '', '## Configuration and complete index', '']
    for e in report['evidence']:
        if e['role'] in ('saved_request', 'original_request', 'original_registry', 'original_profile', 'plan', 'state'):
            lines.append('- ' + link(e['path'], e['role'] + (': ' + e['stage'] if e['stage'] else '')))
    lines += ['- ' + link('evidence.json', 'Machine-readable evidence index (all findings and metric source fields)'), '',
              f'State snapshot SHA-256: `{report["state_sha256"]}`.', '']
    return '\n'.join(lines)


def publish_diagnostic_catalog(task, state):
    import sys
    project = Path(__file__).resolve().parents[2]
    if str(project) not in sys.path:
        sys.path.insert(0, str(project))
    from scripts.diagnostics.catalog import publish
    try:
        catalog, path = publish(dict(id=state.get('task_id') or Path(task).name,
            task_dir=str(Path(task).resolve()), status=state.get('status'),
            contract={k:state[k] for k in ('comid','period','station') if k in state}), project=project)
        return dict(path=path,version=catalog['version'])
    except (OSError, ValueError, KeyError, TypeError) as error:
        return dict(status='unavailable',reason=str(error))

def write_execution_report(task, state, diagnostic=None):
    """Summarize saved module records without rereading model products."""
    task = Path(task)
    diagnostic = diagnostic or {}
    effective_status = diagnostic.get('effective_status', state['status'])
    stages = {name: {key: entry.get(key) for key in
               ('status', 'started_utc', 'completed_utc', 'attempt', 'outputs', 'commands')}
              for name, entry in state['stages'].items()}
    for name, entry in stages.items():
        entry['status'] = diagnostic.get('stages', {}).get(name, entry['status'])
    evidence = {'status':effective_status, 'stored_status':state['status'],
                'effective_status':effective_status, 'comid':state['comid'], 'stages':stages}
    lines = ['# Basin execution', '', 'COMID: '+str(state['comid']), '',
             'Status: '+effective_status, '',
             '| Module | Status | Seconds |', '| --- | --- | ---: |']
    for name, entry in stages.items():
        began, ended = entry.get('started_utc'), entry.get('completed_utc')
        elapsed = f'{(datetime.fromisoformat(ended)-datetime.fromisoformat(began)).total_seconds():.1f}' if began and ended else '—'
        lines.append(f'| {name} | {entry["status"]} | {elapsed} |')
    weather = state['stages'].get('meteorology', {})
    if weather.get('status') == 'complete' and weather.get('manifest'):
        path = task / weather['manifest']
        source = os.path.relpath(path, task)
        try:
            metrics, findings = meteorology_evidence(json.loads(path.read_text()), source)
        except (OSError, ValueError) as error:
            evidence['findings'] = [dict(level='warning', source=source, message=str(error))]
            lines += ['', 'Cannot read meteorological manifest: ' + link(source, 'Producer record')]
        else:
            evidence.update(metrics=metrics, findings=findings)
            if metrics:
                lines.append('')
            for metric in metrics:
                lines.append(f'- {text(metric["label"])}: {text(metric["value"])} ({link(source, metric["field"])})')
            for finding in findings:
                lines.append('- ' + text(finding['message']))
    write_json(task/'evidence.json', evidence)
    simulation = state['stages'].get('simulation', {}).get('outputs', {})
    if simulation:
        lines += ['', 'Analysis: '+simulation.get('analysis',''), 'Results: '+simulation.get('run_dir','')]
    target = task/'REPORT.md'; temporary = target.with_name(target.name+'.'+uuid.uuid4().hex+'.tmp')
    temporary.write_text('\n'.join(lines)+'\n'); temporary.replace(target)
    catalog=publish_diagnostic_catalog(task,state)
    return {'diagnostic_catalog':catalog,'status':'reported','task_dir':str(task),'report':str(target),'evidence':str(task/'evidence.json'),
            'effective_status':effective_status,'model_executed':False}


def write_report(task, diagnostic=None):
    """Replace only the two derived summaries; callers serialize writes with the task lock."""
    task = Path(task).resolve()
    state = json.loads((task/'state.json').read_text())
    if state.get('execution_policy', {}).get('checks') == 'inputs_once':
        return write_execution_report(task, state, diagnostic)
    report = build_report(task, diagnostic)
    rendered = render(report)
    write_json(task / 'evidence.json', report)
    target = task / 'REPORT.md'
    temp = target.with_name(target.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        with temp.open('w', encoding='utf-8') as stream:
            stream.write(rendered)
            stream.flush()
            os.fsync(stream.fileno())
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)
    catalog=publish_diagnostic_catalog(task,state)
    return dict(diagnostic_catalog=catalog,status='reported', task_dir=str(task), report=str(target), evidence=str(task / 'evidence.json'),
                effective_status=report['effective_status'], findings=len(report['findings']), model_executed=False)
