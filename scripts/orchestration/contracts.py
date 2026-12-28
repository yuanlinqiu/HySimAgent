"""Deterministic temporal contract; no inferred dates or scientific convergence claim."""
from datetime import date, timedelta


def check(condition, message):
    if not condition:
        raise ValueError(message)


def interval(raw, name):
    check(isinstance(raw, dict) and set(raw) == {'start', 'end'}, name + ' requires start/end')
    a, b = date.fromisoformat(raw['start']), date.fromisoformat(raw['end'])
    check(a <= b, name + ' has reversed dates')
    return a, b


def year_before(day):
    try:
        return day.replace(year=day.year - 1)
    except ValueError:
        return day.replace(year=day.year - 1, day=28)


def temporal_contract(period, policy, task):
    a, b = interval(period, 'period')
    check(a < b, 'Simulation requires start < end')
    check(isinstance(policy, dict), 'time_policy must be explicitly declared')
    allowed = {'purpose', 'warmup', 'evaluation', 'calibration', 'validation'}
    check(not set(policy) - allowed, 'Unknown time_policy fields')
    purpose = policy.get('purpose')
    check(purpose in ('engineering', 'evaluation', 'calibration'), 'Explicit purpose: engineering|evaluation|calibration')
    check(all(k in policy for k in ('warmup', 'evaluation')), 'Explicit warmup and evaluation declarations are required (null for engineering)')
    if purpose == 'engineering':
        check(task == 'simulate', 'Calibration cannot use an engineering time policy')
        check(all(policy.get(k) is None for k in allowed - {'purpose'}), 'Engineering policy cannot declare scoring or warmup')
        return dict(policy, calendar_gate='engineering_only', hydrological_sufficiency_assessed=False)
    check((task == 'calibrate') == (purpose == 'calibration'), 'Task and time_policy purpose disagree')
    evaluation = interval(policy['evaluation'], 'evaluation')
    ranges = [evaluation]
    if purpose == 'calibration':
        check('calibration' in policy and 'validation' in policy, 'Declare calibration and validation (null if omitted)')
        cal = interval(policy['calibration'], 'calibration')
        val = interval(policy['validation'], 'validation') if policy['validation'] is not None else None
        if val:
            check(max(cal[0], val[0]) > min(cal[1], val[1]), 'Calibration and validation overlap')
        ranges = [cal] + ([val] if val else [])
        check(evaluation == (min(x[0] for x in ranges), max(x[1] for x in ranges)), 'evaluation must be the exact envelope of calibration/validation')
    else:
        check(policy.get('calibration') is None and policy.get('validation') is None, 'Simulation evaluation cannot imply calibration')
    check(all(a <= x <= y <= b for x, y in ranges), 'Evaluation dates must be covered by simulation')
    warm = interval(policy['warmup'], 'warmup')
    check(warm == (a, evaluation[0] - timedelta(days=1)), 'Warmup must span simulation start through the day before evaluation')
    check(a <= year_before(evaluation[0]), 'A complete calendar year of VIC warmup is required before evaluation')
    return dict(policy, calendar_gate='one_calendar_year', excluded_from_scoring=True,
                hydrological_sufficiency_assessed=False)


def draft_issues(raw):
    """Collect user-visible missing fields before any filesystem-dependent normalization."""
    if not isinstance(raw, dict):
        return [{'field': '$', 'reason': 'Task draft must be an object'}]
    issues = []
    for key in ('schema_version', 'task', 'task_id', 'basin', 'period', 'registry', 'output_root', 'time_policy', 'forcing'):
        if key == 'output_root' and key not in raw:
            continue
        if key not in raw or raw[key] is None or raw[key] == '':
            issues.append({'field': key, 'reason': 'Explicit value required; no guessing'})
    allowed = {'schema_version', 'task', 'task_id', 'basin', 'period', 'registry', 'output_root',
               'time_policy', 'forcing', 'resources', 'calibration', 'execution_policy', 'station', 'analysis'}
    for key in sorted(set(raw) - allowed):
        issues.append({'field': key, 'reason': 'Unknown field; resolve ambiguity'})
    for section, keys in [('basin', ('comid',)), ('period', ('start', 'end')), ('time_policy', ('purpose', 'warmup', 'evaluation')), ('forcing', ('mode',))]:
        if isinstance(raw.get(section), dict):
            for key in keys:
                if key not in raw[section] or (key not in ('warmup', 'evaluation') and raw[section][key] in (None, '')):
                    issues.append({'field': section + '.' + key, 'reason': 'Explicit declaration required'})
    if raw.get('task') == 'calibrate':
        cal = raw.get('calibration', {})
        for key in ('station_id', 'missing_observations'):
            if not isinstance(cal, dict) or not cal.get(key):
                issues.append({'field': 'calibration.' + key, 'reason': 'Explicit declaration required'})
    return issues


def empty_draft(task='simulate'):
    check(task in ('simulate', 'calibrate'), 'Task must be simulate or calibrate')
    raw = dict(schema_version=2, task=task, task_id=None, basin={'comid': None},
               period={'start': None, 'end': None}, registry=None, output_root=None,
               time_policy={'purpose': None, 'warmup': None, 'evaluation': None}, forcing={'mode': None})
    if task == 'calibrate':
        raw['time_policy'].update(calibration=None, validation=None)
        raw['calibration'] = {'station_id': None, 'algorithm': 'cmaes', 'missing_observations': 'block'}
    return raw
