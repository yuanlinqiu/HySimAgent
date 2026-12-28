"""Read configuration receipts for an explicitly selected workbench run."""
import configparser
import hashlib
import json
from pathlib import Path

from backend.run_evidence import MAX_JSON, _json, _safe, managed_record, saved_output_path


_VIC_FIELDS = set('MODEL_STEPS_PER_DAY SNOW_STEPS_PER_DAY RUNOFF_STEPS_PER_DAY STARTYEAR STARTMONTH '
                  'STARTDAY ENDYEAR ENDMONTH ENDDAY CALENDAR FROZEN_SOIL FULL_ENERGY SNOW_BAND BASEFLOW '
                  'JULY_TAVG_SUPPLIED ORGANIC_FRACT LAI_SRC NODES NLAYER FORCE_TYPE DOMAIN_TYPE OUTVAR '
                  'QUICK_FLUX QUICK_SOLVE EXP_TRANS IMPLICIT SPATIAL_FROST AERO_RESIST_CANSNOW '
                  'OUTFILE AGGFREQ OUT_FORMAT COMPRESS'.split())
_VIC_INPUTS = {'DOMAIN', 'PARAMETERS', 'INIT_STATE', 'FORCING1', 'FORCING2'}
_INI_FIELDS = {
    'metsim_configuration': {'source': ('name',), 'time': ('start_year', 'end_year'),
                             'source_vars': ('prec', 't_max', 't_min', 'wind'),
                             'paths': ('daily_file_template', 'elev_var'), 'metsim': ('time_step_minutes', 'prec_type', 'domain_mask'),
                             'units': ('prec_multiplier_to_mm_day',)},
    'rvic_parameters_configuration': {'OPTIONS': ('REMAP', 'AGGREGATE', 'SUBSET_DAYS', 'CONSTRAIN_FRACTIONS', 'SEARCH_FOR_CHANNEL'),
                                      'ROUTING': ('VELOCITY', 'DIFFUSION', 'OUTPUT_INTERVAL', 'BASIN_FLOWDAYS', 'CELL_FLOWDAYS',
                                                  'FLOW_DIRECTION_VAR', 'FLOW_DISTANCE_VAR', 'BASIN_ID_VAR', 'SOURCE_AREA_VAR'),
                                      'DOMAIN': ('LAND_MASK_VAR', 'FRACTION_VAR', 'AREA_VAR')},
    'rvic_convolution_configuration': {'OPTIONS': ('CALENDAR', 'RUN_TYPE', 'RUN_STARTDATE', 'STOP_OPTION'),
                                       'HISTORY': ('RVICHIST_NHTFRQ', 'RVICHIST_AVGFLAG', 'RVICHIST_UNITS'),
                                       'DOMAIN': ('LAND_MASK_VAR', 'FRACTION_VAR', 'AREA_VAR'),
                                       'INPUT_FORCINGS': ('DATL_START_DATE', 'DATL_END_DATE', 'DATL_LIQ_FLDS')},
}
_READABLE = {'vic_global', 'metsim_global', 'vic_file_list', 'vic_timing', *_INI_FIELDS}


def _configuration_path(task, raw, archive):
    path = Path(raw)
    if archive is not None and task in path.parents and path.resolve() != path:
        return _safe(archive, path.resolve(), size_limit=MAX_JSON)
    return _safe(task, path, size_limit=MAX_JSON)


def _verified_text(task, raw, expected, digest, archive=None):
    path = _configuration_path(task, raw, archive)
    archived = path != Path(raw)
    if not isinstance(expected, dict) or not {'size', 'mtime_ns'} <= expected.keys() or not isinstance(digest, str):
        raise ValueError('The configuration file has no fingerprint recorded at acceptance.')
    before = path.stat()
    data = path.read_bytes()
    after = path.stat()
    # Calibration copies are sealed by size and SHA-256. The copy has its own mtime.
    if (before.st_size != expected['size'] or (not archived and before.st_mtime_ns != expected['mtime_ns'])
            or (after.st_size, after.st_mtime_ns) != (before.st_size, before.st_mtime_ns)
            or ('sha256' in expected and expected['sha256'] != digest) or hashlib.sha256(data).hexdigest() != digest):
        raise ValueError('The configuration file does not match its acceptance fingerprint.')
    return data.decode('utf-8-sig')


def _display_path(path, task):
    path = Path(path)
    local = path.is_absolute() and task in path.parents and '..' not in path.parts
    return {'path': str(path.relative_to(task)) if local else path.name, 'external': not local}


def _settings(role, text, task):
    if role == 'vic_file_list':
        return [_display_path(name, task) for name in json.loads(text)]
    if role == 'vic_timing':
        timing = json.loads(text)
        values = {key: timing[key] for key in ('launch_mode', 'threads', 'started_utc', 'completed_utc', 'wall_seconds') if key in timing}
        if timing.get('binary'):
            values['binary'] = _display_path(timing['binary'], task)
        return values
    if role in ('vic_global', 'metsim_global'):
        values = {}
        for line in text.splitlines():
            parts = line.partition('#')[0].strip().split(None, 1)
            if len(parts) == 2 and parts[0] in _VIC_FIELDS:
                values.setdefault(parts[0], []).append(parts[1])
            elif len(parts) == 2 and parts[0] in _VIC_INPUTS:
                values.setdefault(parts[0], []).append(_display_path(parts[1], task))
        return values
    ini = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=('#', ';'))
    ini.read_string(text)
    return {section: {key: ini[section][key] for key in keys if key in ini[section]}
            for section, keys in _INI_FIELDS[role].items() if ini.has_section(section)}


def configuration_view(app, run_id, component, file_id=None):
    if component not in ('forcing', 'vic', 'parameters', 'convolution'):
        raise ValueError('Unknown model configuration stage.')
    record, root = managed_record(app.workflow, run_id)
    task = Path(record['task_dir'])
    state_path = task / 'state.json'
    relocation = record.get('_output_relocation')
    original_task = relocation[0] / task.relative_to(root) if relocation else task
    stages = _json(_safe(root, state_path)).get('stages', {}) if state_path.exists() else {}
    model = 'calibration' if record['contract'].get('purpose') == 'calibration' else 'simulation'
    sources = ('forcing', model) if component == 'forcing' else (model,)
    result = {'run_id': run_id, 'component': component, 'sources': {}}
    for source in sources:
        stage = stages.get(source, {})
        outputs = stage.get('outputs', {})
        raw = outputs.get('configuration_evidence')
        if stage.get('status') != 'complete' or (not raw and 'configuration_evidence_sha256' not in outputs):
            result['sources'][source] = {'status': 'unrecorded' if stage.get('status') == 'complete' else 'not_accepted',
                                         'stage_status': stage.get('status', 'unknown')}
            continue
        if not isinstance(raw, str):
            raise ValueError('The current stage has no verifiable configuration receipt.')
        original_path = Path(raw)
        path = saved_output_path(record, original_path)
        expected = stage.get('artifacts', {}).get(raw)
        if (not isinstance(expected, dict) or path.name != 'configuration_evidence.json'
                or task not in path.parents or '..' in path.parts):
            raise ValueError('The current stage has no verifiable configuration receipt.')
        best_rerun = source == 'calibration' and outputs.get('outcome') != 'simulation_fallback'
        archive = root / 'archive' if best_rerun else None
        evidence = json.loads(_verified_text(task, path, expected, outputs.get('configuration_evidence_sha256'), archive))
        model_dir = outputs.get('best_simulation') if best_rerun else outputs.get('run_dir')
        if (evidence.get('schema_version') != 1 or evidence.get('simulation_run') != str(original_path.parent)
                or (source != 'forcing' and model_dir != str(original_path.parent))):
            raise ValueError('The configuration receipt does not match the run directory registered for this stage.')
        details = evidence['stages'].get(component)
        if not details:
            result['sources'][source] = {'status': 'unrecorded'}
            continue
        rows = []
        for role, entries in details['files'].items():
            for entry in entries:
                original = Path(entry['path'])
                row = dict(_display_path(original, original_task), role=role, fingerprint=entry['fingerprint'])
                if 'year' in entry:
                    row['year'] = entry['year']
                if not row['external'] and role in _READABLE:
                    try:
                        _configuration_path(task, saved_output_path(record, original), archive)
                    except FileNotFoundError:
                        row['availability'] = 'missing'
                        rows.append(row)
                        continue
                    row['availability'] = 'present'
                    identity = hashlib.sha256(f"{source}/{role}/{original}/{entry.get('year', '')}".encode()).hexdigest()[:24]
                    row['file_id'] = identity
                    if file_id == identity:
                        fp = entry['fingerprint']
                        content = _verified_text(task, saved_output_path(record, original), fp, fp.get('sha256'), archive)
                        if _json(_safe(root, state_path))['stages'].get(source) != stage:
                            raise ValueError('The run configuration receipt changed while it was being read.')
                        return dict(row, run_id=run_id, source=source, component=component, settings=_settings(role, content, original_task))
                rows.append(row)
        result['sources'][source] = {'status': 'recorded', 'mode': details['mode'], 'files': rows}
        if details.get('unrecorded_years'):
            result['sources'][source]['unrecorded_years'] = details['unrecorded_years']
    if file_id is not None:
        raise ValueError('This file is not among the readable configurations registered for this Run.')
    return result
