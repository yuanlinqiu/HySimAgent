"""Read-only acceptance of saved workbench numerical results."""
from __future__ import annotations

import csv
from datetime import date
import hashlib
import json
import math
import re
from pathlib import Path
import stat

MAX_JSON = 16 * 1024**2
MAX_ARTIFACT = 64 * 1024**2


def _json(path):
    path = Path(path)
    if path.stat().st_size > MAX_JSON:
        raise ValueError('The results index exceeds the read limit.')
    value = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(value, dict):
        raise ValueError('The results index has an invalid format.')
    return value


def _safe(root, value, *, base=None, checked=None, size_limit=MAX_ARTIFACT):
    root = Path(root).absolute()
    path = Path(value)
    if not path.is_absolute():
        path = (base or root) / path
    path = path.absolute()
    if '..' in path.parts or root not in path.parents:
        raise ValueError('The result path is outside this task or contains a symbolic link.')
    # Reuse directory checks only within this one request. Re-walking every NAS
    # ancestor for every image is costly; no filesystem trust survives requests.
    checked = checked if checked is not None else set()
    if root not in checked:
        if root.resolve() != root:
            raise ValueError('The result path is outside this task or contains a symbolic link.')
        checked.add(root)
    for parent in path.parents:
        if parent in checked:
            break
        if not stat.S_ISDIR(parent.lstat().st_mode):
            raise ValueError('The result path is outside this task or contains a symbolic link.')
        checked.add(parent)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode):
        raise ValueError('The result path is outside this task or contains a symbolic link.')
    if size_limit is not None and info.st_size > size_limit:
        raise ValueError('The result file is missing or exceeds the read limit.')
    return path


def relocate_output_path(value, roots):
    """Translate an original output reference to its verified archive copy."""
    if not roots:
        return Path(value)
    old, archived = roots
    path = Path(value)
    if '..' not in path.parts and path.is_relative_to(old):
        return archived / path.relative_to(old)
    return path


def saved_output_path(record, value):
    return relocate_output_path(value, record.get('_output_relocation'))


def remap_saved_paths(value, roots):
    """Relocate references on read without rewriting archived evidence."""
    if isinstance(value, str):
        path = relocate_output_path(value, roots)
        return str(path) if path != Path(value) else value
    if isinstance(value, list):
        return [remap_saved_paths(item, roots) for item in value]
    if isinstance(value, dict):
        return {remap_saved_paths(key, roots): remap_saved_paths(item, roots)
                for key, item in value.items()}
    return value


def historical_output(workflow, record_path, record, old=None):
    """Return trusted old and new numeric roots for a switched historical run."""
    marker = record_path.parent / 'legacy-archive.json'
    preview = getattr(workflow, '_migration_preview', None)
    if preview is not None and preview.get('run_id') == record['id']:
        selected = preview
    elif marker.exists() or marker.is_symlink():
        selected = _json(_safe(record_path.parent, marker, size_limit=MAX_JSON))
    else:
        return None

    from .workflow import managed_output_directory
    if old is None:
        old = managed_output_directory(record_path, record)
    archive_root = getattr(workflow, 'archive_root', None)
    logical = selected.get('logical_task_id')
    if (archive_root is None or not isinstance(logical, str)
            or not re.fullmatch(r'[a-f0-9]{32}', logical)
            or selected.get('schema_version') != 1 or selected.get('run_id') != record['id']
            or selected.get('source_output') != str(old)
            or selected.get('config_hash') != record['config_hash']
            or selected.get('attempt') != record.get('attempt')
            or record['status'] not in ('completed', 'failed', 'cancelled', 'timed_out', 'interrupted')):
        raise ValueError('The historical run archive switch receipt does not match this finished task.')
    archive_root = Path(archive_root).absolute()
    folder = archive_root / logical
    destination = folder / old.name
    task = _json(_safe(archive_root, folder / 'task.json', size_limit=MAX_JSON))
    if (task.get('schema_version') != 1 or task.get('logical_task_id') != logical
            or destination.resolve() != destination or not destination.is_dir()):
        raise ValueError('The historical run archive directory is unavailable.')
    return old, destination


def managed_record(workflow, run_id):
    from .workflow import managed_output_directory
    record_path = workflow.record_path(run_id)
    record = _json(record_path)
    if record.get('id') != run_id:
        raise ValueError('The run index ID does not match the run record.')
    if record.get('status') in ('cleared', 'clearing', 'cleanup_failed'):
        raise ValueError('The results for this run have been cleared or are being cleared.')
    root = managed_output_directory(record_path, record)
    relocation = historical_output(workflow, record_path, record, root)
    if relocation is not None:
        record = dict(record, task_dir=str(relocate_output_path(record['task_dir'], relocation)),
                      output_dir=str(relocation[1]), _output_relocation=relocation)
        root = relocation[1]
    return record, root


def _completed_result_stage(record, state_path):
    state = _json(state_path)
    kind = 'calibration' if record.get('contract', {}).get('purpose') == 'calibration' else 'simulation'
    stage = state.get('stages', {}).get(kind, {})
    if record.get('status') != 'completed' or state.get('status') != 'complete' or stage.get('status') != 'complete':
        raise ValueError('This run has no accepted results report yet.')
    return kind, stage


def _require_calibration_replay(report, outputs):
    if (report.get('status') != 'passed' or report.get('validation_used_for_selection') is not False
            or not outputs.get('best_simulation') or report.get('simulation_run') != outputs['best_simulation']):
        raise ValueError('The calibration report lacks a matching verification of the best-parameter rerun.')


def accepted_stage_report(workflow, run_id):
    """Return the stage report's provenance and contents without scanning other products."""
    record, root = managed_record(workflow, run_id)
    target = record['contract']
    task = Path(record['task_dir'])
    state_path = _safe(root, task / 'state.json')
    kind, stage = _completed_result_stage(record, state_path)
    outputs = stage.get('outputs', {})
    raw = outputs.get('report')
    expected = stage.get('artifacts', {}).get(raw)
    if (not raw or ('report' in stage and raw != stage['report'])
            or not isinstance(expected, dict) or not {'size', 'mtime_ns'} <= expected.keys()):
        raise ValueError('This stage lacks an accepted fingerprint for the results report.')
    path = _safe(task, saved_output_path(record, raw), size_limit=MAX_JSON)
    before = path.stat()
    data = path.read_bytes()
    after = path.stat()
    stamp = (expected['size'], expected['mtime_ns'])
    if (stamp != (before.st_size, before.st_mtime_ns) or stamp != (after.st_size, after.st_mtime_ns)
            or len(data) != expected['size']
            or ('sha256' in expected and hashlib.sha256(data).hexdigest() != expected['sha256'])
            or _json(state_path).get('stages', {}).get(kind) != stage):
        raise ValueError('The results report differs from its accepted fingerprint.')
    report = json.loads(data)
    if kind == 'calibration':
        if outputs.get('outcome') != 'calibration':
            raise ValueError('The calibration report lacks a matching verification of the best-parameter rerun.')
        _require_calibration_replay(report, outputs)
    elif (report.get('units') != 'm3/s' or
            any(report.get(key) != target['period'][key] for key in ('start', 'end'))):
        raise ValueError('The discharge units or dates in the report differ from this run.')
    provenance = dict(run_id=run_id, period=target['period'], purpose=target['purpose'], source_stage=kind,
                      report=str(path.relative_to(task)), fingerprint=expected, scope=report.get('scope'))
    if kind == 'calibration':
        from scripts.diagnostics.calibration_parameters import calibration_schema
        if schema := calibration_schema(task, record.get('_output_relocation')):
            provenance['calibration_parameters'] = schema
    return provenance, report


def _same_evaluation(first, second):
    if not first or not second:
        return not first and not second
    first, second = first['periods'], second['periods']
    if first.keys() != second.keys():
        return False
    for name, expected in first.items():
        candidate = second[name]
        keys = ('start', 'end', 'total_days', 'pairs', 'mask_sha256')
        if any(expected.get(k) != candidate.get(k) for k in keys):
            return False
        if expected['metrics'].keys() != candidate['metrics'].keys():
            return False
        for metric, value in expected['metrics'].items():
            other = candidate['metrics'][metric]
            if any(value.get(k) != other.get(k) for k in ('status', 'reason', 'units', 'sign')):
                return False
            x, y = value.get('value'), other.get('value')
            if (x is None) != (y is None) or x is not None and not math.isclose(x, y, rel_tol=1e-10, abs_tol=1e-12):
                return False
    return True


def _presentation_exports(record, root, simulation, report, files):
    """Optional analysis-only figures for intact, already accepted historical runs."""
    directory = root / 'result_figures'
    index = directory / 'manifest.json'
    if not index.is_file():
        return
    checked = {root}
    manifest = _json(_safe(root, index, checked=checked))
    if manifest.get('status') != 'complete' or saved_output_path(record, manifest['run_dir']).resolve() != simulation.resolve():
        raise ValueError('The additional plots directory does not match the accepted simulation.')
    outputs = manifest['outputs']
    report_path = _safe(root, saved_output_path(record, outputs['report']), checked=checked)
    if report_path != directory/'report.json' or outputs['report'] not in outputs['files']:
        raise ValueError('The additional analysis report is not registered.')
    names = {p.name for p in files.values() if p.suffix in ('.png', '.pdf', '.svg')}
    wanted = names | {'precipitation.csv', 'report.json'}
    permitted = {}
    for raw in outputs['files']:
        candidate = Path(raw)
        if candidate.name not in wanted:
            continue
        path = _safe(root, saved_output_path(record, candidate), checked=checked)
        if path.parent not in (directory, directory / 'evaluation') or path.name in permitted:
            raise ValueError('An additional plot has an invalid file path or name.')
        expected = manifest['fingerprints'][raw]
        st = path.stat()
        if (expected.get('size') != st.st_size or expected.get('mtime_ns') != st.st_mtime_ns or
                ('sha256' in expected and hashlib.sha256(path.read_bytes()).hexdigest() != expected['sha256'])):
            raise ValueError('The additional plot outputs differ from their registered fingerprints.')
        permitted[path.name] = path
    presentation = _json(report_path)
    if (any(report.get(k) != presentation.get(k) for k in ('case', 'start', 'end', 'stations', 'units'))
            or not _same_evaluation(report.get('evaluation'), presentation.get('evaluation'))):
        raise ValueError('The dates, station or observation scores for the additional plots differ from this run.')
    precip = presentation['precipitation']
    path = permitted['precipitation.csv']
    if saved_output_path(record, precip['file']) != path:
        raise ValueError('Precipitation data for the additional plots are not registered.')
    report['precipitation'] = dict(precip, file=str(path))
    report['_preferred_figures'] = {}
    for name, path in permitted.items():
        if name == 'report.json':
            continue
        identity = hashlib.sha256(str(path.relative_to(root)).encode()).hexdigest()[:24]
        files[identity] = path
        report['_preferred_figures'][name] = identity


def _catalog_data(workflow, run_id):
    record, root = managed_record(workflow, run_id)
    if record.get('status') != 'completed':
        return record, None, {}, {}, {}
    checked = {root}  # managed_record has just verified this root.
    def safe(value):
        return _safe(root, saved_output_path(record, value), checked=checked)
    kind, stage = _completed_result_stage(record, safe(Path(record['task_dir']) / 'state.json'))
    calibrated = kind == 'calibration'
    outputs = stage.get('outputs', {})
    acceptance, acceptance_path = None, None
    if calibrated:
        acceptance_path = safe(outputs['report'])
        acceptance = _json(acceptance_path)
        _require_calibration_replay(acceptance, outputs)
        best = _json(safe(Path(outputs['run_dir']) / 'best/manifest.json'))
        if (best.get('status') != 'verified' or best.get('full_trial') != acceptance.get('full_trial')
                or best.get('acceptance_sha256') != hashlib.sha256(acceptance_path.read_bytes()).hexdigest()):
            raise ValueError('The best-parameter rerun differs from the independent verification record.')
        # Calibration archives may replace a trial with a link inside this run's
        # own output root. Resolve it, then apply the usual file boundary checks.
        def safe(value):
            original = saved_output_path(record, value)
            if not original.is_absolute() or '..' in original.parts or root not in original.parents:
                raise ValueError('The calibration results path does not belong to this task.')
            return _safe(root, original.resolve(), checked=checked)
        model_status_path = safe(Path(outputs['best_simulation']) / 'status.json')
    else:
        model_status_path = safe(outputs['status'])
    model_status = _json(model_status_path)
    model_manifest = _json(safe(model_status_path.parent / 'manifest.json'))
    analysis = model_manifest.get('stages', {}).get('analysis', {})
    if model_status.get('status') != 'complete' or analysis.get('status') != 'complete':
        raise ValueError('The fixed analysis is still incomplete.')
    report_path = safe(model_status['report'])
    analysis_outputs = analysis.get('outputs', {})
    if safe(analysis_outputs.get('report', '')) != report_path:
        raise ValueError('The analysis report does not match the current model run receipt.')
    report = _json(report_path)
    evaluation = report.get('evaluation')
    evaluation_files = []
    if evaluation is not None:
        if not isinstance(evaluation, dict) or evaluation.get('schema_version') != 1 or evaluation.get('status') != 'complete':
            raise ValueError('The discharge evaluation does not yet have a complete results receipt.')
        evaluation_files = evaluation.get('files', [])
        if (not isinstance(evaluation_files, list) or not evaluation_files
                or any(raw not in analysis_outputs.get('files', []) for raw in evaluation_files)
                or evaluation.get('paired_daily') not in evaluation_files):
            raise ValueError('The analysis manifest does not list all evaluation outputs.')
    files = {}
    for raw in analysis_outputs.get('files', []):
        # Only producer-listed products of this exact analysis attempt are exposed.
        candidate = Path(raw)
        if candidate.suffix.lower() not in ('.csv', '.png', '.pdf', '.svg', '.json'):
            continue
        path = safe(raw)
        if path.parent != report_path.parent and not (raw in evaluation_files and path.parent == report_path.parent / 'evaluation'):
            raise ValueError('The analysis output points to a different run directory.')
        if calibrated:
            expected = acceptance.get('full_products', {}).get('analysis', {}).get(raw)
            if not expected or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError('The calibration analysis output differs from the independent verification fingerprint.')
        identity = hashlib.sha256(str(path.relative_to(root)).encode()).hexdigest()[:24]
        files[identity] = path
    if report_path not in files.values():
        raise ValueError('The analysis file manifest does not list the report.')
    if evaluation is not None:
        paired = safe(evaluation['paired_daily'])
        if paired not in files.values() or paired.suffix.lower() != '.csv':
            raise ValueError('The analysis manifest does not list the daily observation pairs table.')
        report['evaluation'] = dict(evaluation, paired_daily=str(paired))
    if report.get('precipitation'):
        info = report['precipitation']
        precipitation = safe(info['file'])
        if precipitation not in files.values() or precipitation.name != 'precipitation.csv':
            raise ValueError('The analysis manifest does not list the daily precipitation table.')
        report['precipitation'] = dict(info, file=str(precipitation))
    else:
        _presentation_exports(record, root, model_status_path.parent, report, files)
    if calibrated:
        report['calibration_acceptance'] = acceptance
        identity = hashlib.sha256(str(acceptance_path.relative_to(root)).encode()).hexdigest()[:24]
        files[identity] = acceptance_path
    receipts = dict(simulation_status=str(model_status_path), analysis_report=str(report_path))
    if acceptance_path is not None:
        receipts['calibration_report'] = str(acceptance_path)
    return record, report_path, report, files, receipts


def accepted_analysis(workflow, run_id):
    """Verify release of results using the exact simulation or accepted best replay."""
    try:
        return _catalog_data(workflow, run_id)
    except (OSError, KeyError, TypeError) as error:
        raise ValueError('The analysis receipt or registered results could not be read. Check the outputs for this run.') from error


def _attach_observations(rows, evaluation, paths, station):
    if evaluation.get('station', {}).get('outlet') != station:
        raise ValueError('The discharge evaluation uses a different outlet from this simulation.')
    paired = Path(evaluation['paired_daily'])
    if paired not in paths.values():
        raise ValueError('The analysis manifest does not list the daily observation pairs table.')
    indexed = {row['date']: row for row in rows}
    for row in rows:
        row['observed_m3_s'] = None
    previous, paired_days = None, 0
    with paired.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        if not {'date', 'Q_sim_m3_s', 'Q_obs_m3_s'} <= set(reader.fieldnames or []):
            raise ValueError('Required columns are missing from the daily observation pairs table.')
        for source in reader:
            day = date.fromisoformat(source['date']).isoformat()
            if day not in indexed or (previous is not None and day <= previous):
                raise ValueError('Dates in the daily observation pairs table are duplicated, unsorted or outside the simulation period.')
            previous = day
            paired_days += 1
            simulation = float(source['Q_sim_m3_s']) if source['Q_sim_m3_s'].strip() else None
            actual = indexed[day]['discharge_m3_s']
            if simulation is not None and not math.isfinite(simulation):
                simulation = None
            if ((simulation is None) != (actual is None)
                    or simulation is not None and not math.isclose(simulation, actual, rel_tol=1e-10, abs_tol=1e-10)):
                raise ValueError('Simulated values in the daily observation pairs table differ from the current discharge results.')
            observed = float(source['Q_obs_m3_s']) if source['Q_obs_m3_s'].strip() else None
            if observed is not None and (not math.isfinite(observed) or observed < 0):
                raise ValueError('The daily observation pairs table contains invalid observed discharge.')
            indexed[day]['observed_m3_s'] = observed
    if paired_days != len(rows):
        raise ValueError('The daily observation pairs table must include all simulation dates, including days with missing observations.')


def _attach_precipitation(rows, info, paths):
    if not isinstance(info, dict) or info.get('units') != 'mm/day' or info.get('area_basis') not in {'station_upstream', 'model_domain'}:
        raise ValueError('The daily precipitation units or area basis are invalid.')
    path = Path(info.get('file', ''))
    if path not in paths.values() or path.name != 'precipitation.csv':
        raise ValueError('The analysis manifest does not list the daily precipitation table.')
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ['date', 'precipitation_mm_day']:
            raise ValueError('Required fields are missing from the daily precipitation table.')
        for row in rows:
            source = next(reader, None)
            if source is None or source['date'] != row['date']:
                raise ValueError('Precipitation and discharge dates do not match.')
            value = float(source['precipitation_mm_day'])
            if not math.isfinite(value) or value < 0:
                raise ValueError('Daily precipitation contains invalid values.')
            row['precipitation_mm_day'] = value
        if next(reader, None) is not None:
            raise ValueError('Daily precipitation extends beyond the discharge dates.')


def daily_flows(report, paths):
    """Read and verify the single-outlet daily series and any observation pairing."""
    if report.get('units') != 'm3/s':
        raise ValueError('Discharge must be in m³/s.')
    stations = report.get('stations', [])
    if not isinstance(stations, list) or len(stations) != 1:
        raise ValueError('These results require exactly one discharge outlet.')
    station = stations[0]
    csv_paths = [p for p in paths.values() if p.name == 'streamflow.csv']
    if len(csv_paths) != 1:
        raise ValueError('The analysis must register exactly one daily discharge table.')
    rows, previous = [], None
    with csv_paths[0].open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or 'date' not in reader.fieldnames or station not in reader.fieldnames:
            raise ValueError('The discharge table and report refer to different stations.')
        for row in reader:
            day = date.fromisoformat(row['date'])
            if previous is not None and day <= previous:
                raise ValueError('Discharge dates are duplicated or unsorted.')
            previous = day
            value = float(row[station]) if row[station].strip() else None
            if value is not None and not math.isfinite(value):
                value = None
            rows.append(dict(date=day.isoformat(), discharge_m3_s=value))
            if len(rows) > 50000:
                raise ValueError('The daily discharge table exceeds the read limit. Open the original results.')
    if report.get('evaluation'):
        _attach_observations(rows, report['evaluation'], paths, station)
    if report.get('precipitation'):
        _attach_precipitation(rows, report['precipitation'], paths)
    return station, rows
