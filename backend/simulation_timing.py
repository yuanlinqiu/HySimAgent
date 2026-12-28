"""Build P3/P4 accounting from the exact simulation invocation's recorded clocks."""

from datetime import datetime
import math


RUNNING = {'queued', 'preparing', 'validating', 'running'}


def _seconds(value):
    return value if type(value) in (int, float) and math.isfinite(value) and value >= 0 else None


def _timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        stamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return stamp.timestamp() if stamp.tzinfo is not None else None
    except (ValueError, OverflowError):
        return None


def _stage_clock(entry, execution_id, not_before):
    if not isinstance(entry, dict) or entry.get('status') not in {'running', 'complete', 'failed', 'interrupted'}:
        return None
    timing = entry.get('timing')
    if not isinstance(timing, dict) or timing.get('execution_id') != execution_id:
        return None
    start_stamp = _timestamp(timing.get('started_utc'))
    start_offset = _seconds(timing.get('started_offset_s'))
    if start_stamp is None or start_offset is None or (not_before is not None and start_stamp < not_before):
        return None
    finish_stamp = _timestamp(timing.get('finished_utc'))
    finish_offset = _seconds(timing.get('finished_offset_s'))
    recorded_end = (entry['status'] != 'running' and finish_stamp is not None
                    and finish_stamp >= start_stamp and finish_offset is not None and finish_offset >= start_offset)
    return {
        'status': entry['status'], 'started_utc': timing['started_utc'], 'started_offset_s': start_offset,
        'finished_utc': timing['finished_utc'] if recorded_end else None,
        'finished_offset_s': finish_offset if recorded_end else None,
    }


def _measurement(status, start, end):
    start = start or {}
    end = end or {}
    first = start.get('started_offset_s')
    last = end.get('finished_offset_s')
    return {
        'status': status,
        'started_utc': start.get('started_utc'),
        'finished_utc': end.get('finished_utc'),
        'wall_seconds': round(last - first, 6) if first is not None and last is not None and last >= first else None,
        'input_tokens': 0,
        'output_tokens': 0,
        'token_total': 0,
        'token_basis': 'no_model_calls',
    }


def simulation_stage_metrics(manifest, *, outer_status, attempt_started=None):
    """Use only stages executed in the active invocation, excluding reused clocks."""
    execution_id = manifest.get('timing_execution_id')
    if not isinstance(execution_id, str) or not execution_id:
        return {}
    stages = manifest.get('stages') or {}
    not_before = _seconds(attempt_started)
    running = outer_status in RUNNING
    metrics = {}

    p3_stages = {name: clock for name in ('vic', 'parameters', 'convolution')
                 if (clock := _stage_clock(stages.get(name), execution_id, not_before)) is not None}
    if p3_stages:
        name = next(reversed(p3_stages))
        last = p3_stages[name]
        status = last['status']
        if status in {'failed', 'interrupted'} or (name == 'convolution' and status == 'complete'):
            end = last
        else:
            status, end = ('running' if running else 'interrupted'), None
        metrics['P3'] = _measurement(status, p3_stages.get('vic'), end)

    analysis = _stage_clock(stages.get('analysis'), execution_id, not_before)
    if analysis is not None:
        status = analysis['status']
        if status == 'running' and not running:
            status = 'interrupted'
        metrics['P4'] = _measurement(status, analysis, analysis)
    return metrics
