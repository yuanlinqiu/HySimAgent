"""Close state owned by a cancelled worker after its execution tree has exited."""

from contextlib import ExitStack
from datetime import datetime, timezone
import fcntl
import hashlib
import json
from pathlib import Path
import re

from .codex_bridge import write_private

TASK_ACTIVE = {'queued', 'starting', 'preparing', 'ready', 'planning', 'validating', 'running'}


def state_version(path):
    try:
        stat = path.stat()
        return stat.st_dev, stat.st_ino, stat.st_mtime_ns
    except FileNotFoundError:
        return None


def _read_local(path):
    if path.resolve() != path:
        raise ValueError('The cancellation finalization file is outside this task directory.')
    value = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(value, dict):
        raise ValueError('Invalid cancellation finalization state format.')
    return value


def _lock(stack, path):
    if path.resolve() != path:
        raise ValueError('The cancellation finalization lock is outside this task directory.')
    fd = stack.enter_context(path.open('a'))
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


def _start_time(value):
    if isinstance(value, str):
        stamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if stamp.tzinfo is None:
            raise ValueError('The cancellation finalization start time is missing a time zone.')
        return stamp.timestamp()
    if type(value) in (float, int):
        return value
    raise ValueError('The cancellation finalization start time is invalid.')


def _calibration_updates(stack, task, stage, finished, error):
    if stage.get('status') not in TASK_ACTIVE:
        return []
    stage_root = task/'stages/calibration'
    attempt = Path(stage.get('attempt') or stage_root)
    if (attempt != stage_root and attempt.parent != stage_root) or attempt.resolve() != attempt:
        raise ValueError('The calibration directory does not match this task record.')
    work = attempt/'work'
    manifest_path = work/'manifest.json'
    if not manifest_path.exists():
        return []
    _lock(stack, work/'.lock')
    manifest = _read_local(manifest_path)
    if manifest.get('schema_version') != 2 or manifest.get('configuration') != str(attempt/'config.ini'):
        raise ValueError('The calibration manifest does not match this attempt.')
    stamp = datetime.fromtimestamp(finished, timezone.utc).isoformat()
    updates = []
    if manifest.get('status') in TASK_ACTIVE | {'finalizing'}:
        updates.append((manifest_path, dict(manifest, status='interrupted', failed_utc=stamp, error=error)))

    ledger_path = work/'attempts.json'
    if not ledger_path.is_file():
        return updates  # The optimizer may not have initialized its trial ledger yet.
    context = hashlib.sha256(json.dumps(manifest['preflight'], sort_keys=True, allow_nan=False).encode()).hexdigest()
    if _read_local(ledger_path).get('context') != context:
        raise ValueError('The calibration trial ledger does not match the input identity in this manifest.')
    started = _start_time(stage.get('started', stage.get('started_utc')))
    groups = set()
    for subdir, pattern, purpose in [('trials', r'[0-9]{6}', 'search'),
                                     ('best', r'full_[0-9]{6}', 'best_full_rerun')]:
        for path in (work/subdir).glob('*/trial.json'):
            if not re.fullmatch(pattern, path.parent.name) or path.resolve() != path:
                continue  # Archive links and external paths are always read-only.
            trial = _read_local(path)
            if trial.get('status') != 'running' or trial.get('context') != context or trial.get('purpose') != purpose:
                continue
            process = path.with_name('model_process.json')
            owned_process = _read_local(process) if process.is_file() else {}
            if owned_process.get('status') == 'running':
                group = owned_process.get('process_group')
                if type(group) is not int or group <= 1:
                    raise ValueError('The calibration trial has no valid process group record.')
                groups.add(group)
            if _start_time(trial.get('started_utc')) >= started:
                updates.append((path, dict(trial, status='interrupted', interrupted_utc=stamp, error=error)))
                if owned_process.get('status') == 'running':
                    updates.append((process, dict(owned_process, status='interrupted', completed_utc=stamp, error=error)))
    if groups:
        # Orphaned model children may have outlived the optimizer; only zombies can no longer write products.
        for process in Path('/proc').iterdir():
            if not process.name.isdigit():
                continue
            try:
                fields = (process/'stat').read_text().rsplit(')', 1)[1].split()
                if fields[0] != 'Z' and int(fields[2]) in groups:
                    raise ValueError('Calibration model process groups are still active; the underlying records are retained for verification.')
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                continue
    return updates


def close_cancelled_task(task, previous_state, finished, error):
    from engine import guard_process_groups

    state_path = task/'state.json'
    version = state_version(state_path)
    if version is None or version == previous_state:
        return False
    with ExitStack() as locks:
        _lock(locks, task/'.lock')
        state = _read_local(state_path)
        if state.get('status') not in TASK_ACTIVE:
            return False
        guard_process_groups(task)
        stages = state.get('stages', {})
        if not isinstance(stages, dict) or any(not isinstance(stage, dict) for stage in stages.values()):
            raise ValueError('Invalid task stage format for cancellation finalization.')
        for path, value in _calibration_updates(locks, task, stages.get('calibration', {}), finished, error):
            write_private(path, value)
        for stage in stages.values():
            if stage.get('status') in TASK_ACTIVE:
                stage.update(status='interrupted', finished=finished, error=error)
        state.update(status='interrupted', finished=finished, outcome_reason='cancelled_by_user', error=error)
        write_private(state_path, state)
        return True
