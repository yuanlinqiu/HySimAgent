"""Read-only diagnostics and an opt-in local detached executor; no service install."""
from datetime import datetime, timezone
import fcntl
import os
from pathlib import Path
import subprocess
import sys

from engine_json import write_json
from request import read_json, require, stage_graph, digest


def alive(record):
    if not record.get('boot_id'):
        return False
    try:
        if record['boot_id'] != Path('/proc/sys/kernel/random/boot_id').read_text().strip():
            return False
        fields = (Path('/proc') / str(record['pid']) / 'stat').read_text().rsplit(')', 1)[1].split()
        return fields[0] != 'Z' and fields[19] == record['start_ticks']
    except (KeyError, OSError, IndexError):
        return False


def identity(pid):
    fields = (Path('/proc') / str(pid) / 'stat').read_text().rsplit(')', 1)[1].split()
    return dict(pid=pid, start_ticks=fields[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip())


def diagnose(task):
    task = Path(task).resolve()
    require(task.is_dir(), 'Task directory not found')
    state = read_json(task / 'state.json') if (task / 'state.json').is_file() else {'status': 'initialization_incomplete', 'stages': {}}
    locked = False
    lock = task / '.lock'
    if lock.is_file():
        with lock.open('r') as f:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                locked = True
    records, errors = [], []
    for p in task.glob('stages/*/*/logs/*.json'):
        try:
            r = read_json(p)
            if r.get('status') in ('running', 'starting'):
                candidates = [dict(pid=r.get('pid'), start_ticks=r.get('process_start_ticks'), boot_id=r.get('boot_id'))]
                candidates += [dict(x, boot_id=r.get('boot_id')) for x in r.get('descendants', [])]
                records += [x for x in candidates if alive(x)]
        except (OSError, ValueError) as exc:
            errors.append({'path': str(p), 'error': str(exc)})
    owner = state.get('owner', {})
    supervisor = read_json(task / 'supervisor.json') if (task / 'supervisor.json').is_file() else {}
    stored = state['status']
    unfinished = stored in ('pending', 'ready', 'planning', 'running', 'validating')
    active = locked or bool(records) or (unfinished and (alive(owner) or alive(supervisor)))
    effective = 'interrupted' if not active and stored in ('pending', 'ready', 'planning', 'running', 'validating') else stored
    stored_stages = {k: v['status'] for k, v in state.get('stages', {}).items()}
    stages = {k: ('interrupted' if not active and v in ('running', 'validating') else v) for k,v in stored_stages.items()}
    if state.get('request') and Path(state['request']).is_file():
        request = read_json(state['request'])
        names = stage_graph(request) if request.get('forcing') else {'routing': [], 'parameters': ['routing'], 'meteorology': ['routing'], 'simulation': ['routing', 'parameters', 'meteorology']}
        for name in names:
            dependencies = names[name] if isinstance(names, dict) else []
            stages.setdefault(name, 'ready' if all(stages.get(d) == 'complete' for d in dependencies) else 'pending')
    return dict(task_dir=str(task), stored_status=stored, effective_status=effective,
                active_executor=active, lock_held=locked, live_recorded_processes=records,
                stale_running=stored != effective, stored_stages=stored_stages, stages=stages, errors=errors,
                state_modified=False, resume_command=[sys.executable, str(Path(__file__).with_name('run_task.py')), '--resume', str(task)])


def launch(request, task):
    """Reserve a new task exclusively before launch; existing directories need resume."""
    task = Path(task).resolve()
    task.mkdir(parents=True, exist_ok=False)
    saved = task / 'request.json'
    write_json(saved, request)
    write_json(task / 'state.json', dict(schema_version=2, task_id=request['task_id'], comid=request['comid'],
                                        status='pending', created_utc=datetime.now(timezone.utc).isoformat(), request=str(saved), stages={}))
    argv = [sys.executable, '-B', str(Path(__file__).with_name('run_task.py')), '--resume', str(task), '--confirm', digest(request)]
    try:
        with (task / 'launcher.log').open('x') as log:
            child = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                     start_new_session=True, close_fds=True, cwd=Path(__file__).resolve().parents[2])
        try:
            record = identity(child.pid)
        except FileNotFoundError:
            record = {'pid': child.pid, 'exited_before_receipt': True, 'returncode': child.poll()}
        record.update(command=argv, log=str(task / 'launcher.log'),
                      host_lifetime='local host and execution environment must remain running')
        write_json(task / 'supervisor.json', record)
        return dict(status='launched', task_dir=str(task), **record)
    except BaseException as exc:
        write_json(task / 'state.json', dict(schema_version=2, task_id=request['task_id'], comid=request['comid'],
                                            status='interrupted', error=str(exc), request=str(saved), stages={}))
        raise
