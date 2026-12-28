"""Locked execution with independent preprocessing, immutable attempts and reuse."""
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import uuid
import time

import adapters
from engine_json import write_json
from budgets import TaskBudget, TaskWallTimeout, remaining_wall_seconds, verified_sources, process_tree, stop_tree
from lifecycle import identity, alive
from reporting import write_report, write_execution_report
from request import ROOT, STAGES, DEPENDENCIES, MODULES, configs, digest, plan, read_json, require, source_files, write_ini, stage_graph, execution_batches, simulation_config, calibration_threads, meteorology_version_keys, evaluation_api, TaskBlocked


def now():
    return datetime.now(timezone.utc).isoformat()


def save_state(path, state):
    write_json(path, state)
    try:
        if state.get('execution_policy', {}).get('checks') == 'inputs_once':
            if state['status'] == 'complete':
                write_execution_report(Path(path).parent, state)
            return
        # This executor owns the lock; no need to rescan process liveness here.
        write_report(Path(path).parent, dict(effective_status=state['status'], stages={}))
    except Exception as exc:
        # A derived overview must not mask a model failure or change acceptance.
        print('WARNING: task overview refresh failed: ' + str(exc), file=sys.stderr, flush=True)


def fingerprints(paths, full=False, metadata_only=False):
    records = {}
    for raw in sorted(set(map(str, paths))):
        p = Path(raw)
        require(p.is_file(), 'Missing file: ' + raw)
        before = p.stat()
        record = {'size': before.st_size, 'mtime_ns': before.st_mtime_ns}
        if not metadata_only and (full or before.st_size <= 4 * 1024**2):
            h = hashlib.sha256()
            with p.open('rb') as f:
                for block in iter(lambda: f.read(8 * 1024**2), b''):
                    h.update(block)
            record['sha256'] = h.hexdigest()
        after = p.stat()
        require((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), 'File changed while fingerprinting: ' + raw)
        records[raw] = record
    return records


def signature(request, stage, upstream, cache=None):
    inputs_once = request.get('execution_policy', {}).get('checks') == 'inputs_once'
    for name, entry in upstream.items():
        expected = ({p: {k: r[k] for k in ('size', 'mtime_ns')} for p,r in entry['artifacts'].items()}
                    if inputs_once else entry['artifacts'])
        require(fingerprints(entry['artifacts'], full=not inputs_once, metadata_only=inputs_once) == expected,
                'Accepted upstream products changed during execution: ' + name)
    code = list(Path(__file__).parent.glob('*.py'))
    bases = ['src/rvic'] if stage == 'routing' else []
    if stage in ('grdc', 'station_routing'):
        bases += ['preprocessing/rvic_route_prep/src', 'src/rvic']
    if stage == 'calibration':
        bases += ['scripts/calibration']
    if stage in MODULES:
        bases += ['preprocessing/' + MODULES[stage] + '/src']
    else:
        bases += ['scripts/workflow', 'scripts/metsim', 'scripts/rvic', 'src/rvic', 'src/metsim']
    for base in bases:
        code.extend((ROOT / base).rglob('*.py'))
    if stage in ('simulation', 'evaluation') and request.get('analysis'):
        api = evaluation_api()
        code.extend(api.code_paths(api.load_config(request['analysis']['evaluation_config'])))
    runtime_keys = [stage + '_python'] if stage in MODULES else ['python', 'metsim_python', 'vic_binary']
    if stage == 'routing':
        runtime_keys.append('python')
    if stage in ('grdc', 'station_routing'):
        runtime_keys.append('routing_python')
    if stage == 'calibration':
        runtime_keys.append('calibration_python')
    runtime = {k: request['runtime'][k] for k in runtime_keys}
    environment = []
    for key, executable in runtime.items():
        environment.append(Path(executable))
        if key != 'vic_binary':
            environment.extend((Path(executable).parent.parent / 'conda-meta').glob('*.json'))
            history = Path(executable).parent.parent / 'conda-meta/history'
            if history.is_file():
                environment.append(history)
    # Runtime extensions affect RVIC even when Python source is unchanged.
    if stage in ('routing', 'station_routing', 'simulation', 'calibration'):
        environment.extend(ROOT.glob('rvic_convolution*.so'))
        environment.extend((ROOT / 'src/rvic').rglob('*.so'))
    weather_versions = meteorology_version_keys(request.get('profiles', {}).get('meteorology', {}).get('source', {}))
    configuration = configs(request, stage, '/TASK_ATTEMPT', {k: v['outputs'] for k, v in upstream.items()})
    return {'configuration': configuration,
            'artifact_verification': 'metadata' if inputs_once else 'sha256',
            'threads': request['resources']['threads'],
            **({'candidate_model_threads': calibration_threads(request)}
               if stage == 'calibration' and 'calibration' in configuration else {}),
            'sources': (verified_sources(source_files(request, stage), request['source_verification'], cache, fingerprints)
                        if cache is not None else fingerprints(source_files(request, stage))),
            'data_versions': {k: request['data_versions'][k] for k in {
                'routing': ('routing',), 'parameters': ('vicglobal', 'merit_dem'),
                'meteorology': weather_versions + ('merit_dem',), 'forcing': ('forcing',) if request['forcing']['mode'] != 'run' else weather_versions,
                'grdc': ('grdc',), 'station_routing': ('routing', 'grdc'),
                'calibration': ('grdc',), 'simulation': (), 'evaluation': ()}[stage]}, 'source_verification': request['source_verification'],
            'time_policy': request['time_policy'] if stage in ('simulation', 'calibration', 'evaluation') else None, 'code': fingerprints(code, full=True),
            'runtime': runtime, 'environment': fingerprints(environment),
            'upstream': {k: v['accepted_digest'] for k, v in upstream.items()}}


@contextmanager
def task_lock(task):
    with (Path(task) / '.lock').open('a') as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError('This task still has an active executor or child process') from exc
        yield f.fileno()


def route_proj_data(executable, env):
    """Use only the actual registered route interpreter's verified Conda database."""
    try:
        probe = subprocess.run([str(executable), '-I', '-B', '-c',
                                'import json,sys; print(json.dumps({"prefix": sys.prefix}))'],
                               env=env, capture_output=True, text=True, check=True, timeout=10)
        raw = json.loads(probe.stdout).get('prefix')
        require(isinstance(raw, str) and Path(raw).is_absolute(), 'Interpreter returned no absolute sys.prefix')
        prefix = Path(raw).resolve()
        require((prefix / 'conda-meta').is_dir(), 'Actual route interpreter is not a Conda environment: ' + str(prefix))
        data = prefix / 'share/proj'
        database = data / 'proj.db'
        require(database.is_file(), 'Missing route-prep proj.db: ' + str(database))
        require(prefix in database.resolve().parents, 'Route PROJ database resolves outside its actual interpreter environment: ' + str(database))
        connection = sqlite3.connect(database.as_uri() + '?mode=ro', uri=True)
        try:
            require(connection.execute('PRAGMA quick_check').fetchall() == [('ok',)], 'Invalid route-prep PROJ database: ' + str(database))
            metadata = dict(connection.execute('SELECT key,value FROM metadata'))
            require(bool(metadata.get('PROJ.VERSION')) and bool(metadata.get('DATABASE.LAYOUT.VERSION.MAJOR')),
                    'Missing PROJ database metadata: ' + str(database))
        finally:
            connection.close()
        return str(data)
    except (OSError, ValueError, AttributeError, sqlite3.Error, subprocess.SubprocessError) as exc:
        raise TaskBlocked('route-prep PROJ environment check failed; no fallback database selected: ' + str(exc)) from exc


def runtime_env(request, executable):
    env = os.environ.copy()
    for key in ('PYTHONPATH', 'PYTHONHOME', 'PROJ_DATA', 'PROJ_LIB', 'GDAL_DATA'):
        env.pop(key, None)
    env.update(PATH=str(Path(executable).parent) + os.pathsep + env.get('PATH', ''),
               OMP_NUM_THREADS=str(request['resources']['threads']), OPENBLAS_NUM_THREADS='1',
               MKL_NUM_THREADS='1', NUMEXPR_NUM_THREADS='1', PYTHONUNBUFFERED='1')
    # Match the registered CLI role, not a resolved shared binary used by another role.
    route = request.get('runtime', {}).get('routing_python')
    if route and os.path.abspath(executable) == os.path.abspath(route):
        env['PROJ_DATA'] = route_proj_data(executable, env)
    return env


def command(request, attempt, label, argv, lock_fd, budget=None):
    """Run one command synchronously using the same cancellable process monitor."""
    return run_steps(command_steps(request, attempt, label, argv, lock_fd, budget))


def run_steps(runner):
    """Drive one stage or command with the shared cancellable polling loop."""
    try:
        while True:
            try:
                pending = next(runner)
            except StopIteration as done:
                return done.value
            wait_for_commands([pending])
    finally:
        runner.close()


def wait_for_commands(pending):
    """Wake on a command exit or the nearest polling deadline."""
    if any(item is None for item in pending):
        return  # All stage preparation must finish before launching the batch.
    process, delay = min(pending, key=lambda item: item[1])
    try:
        process.wait(timeout=delay)
    except subprocess.TimeoutExpired:
        pass


def command_steps(request, attempt, label, argv, lock_fd, budget=None, *, deadline_epoch=None):
    """Yield between polls so the owner can monitor multiple CLI processes."""
    logs = Path(attempt) / 'logs'
    logs.mkdir(exist_ok=True)
    stem = label + '-' + uuid.uuid4().hex[:8]
    log = logs / (stem + '.log')
    record_path = logs / (stem + '.json')
    record = {'command': argv, 'log': str(log), 'status': 'starting', 'started_utc': now()}
    if isinstance(budget, TaskBudget):
        deadline_epoch = budget.deadline_epoch
    if deadline_epoch is not None:
        remaining_wall_seconds(deadline_epoch)
    timeout = request['resources']['command_timeout_seconds'] if deadline_epoch is None else None
    write_json(record_path, record)
    with log.open('w') as out:
        launch_argv = ([argv[0], '-B', str(ROOT / 'scripts/orchestration/limit_exec.py'),
                        str(int(request['resources'].get('max_file_gb', 5) * 1024**3))] + argv)
        # The direct CLI inherits the single-task lock and runs in an independent process group.
        env = runtime_env(request, argv[0])
        if deadline_epoch is not None:
            env['VIC_RUN_DEADLINE_EPOCH'] = str(deadline_epoch)
        process = subprocess.Popen(launch_argv, cwd=ROOT, env=env,
                                   stdout=out, stderr=subprocess.STDOUT, start_new_session=True,
                                   pass_fds=(lock_fd,))
        try:
            record.update(status='running', pid=process.pid, process_group=process.pid,
                          boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip())
            try:
                record['process_start_ticks'] = (Path('/proc') / str(process.pid) / 'stat').read_text().rsplit(')', 1)[1].split()[19]
            except FileNotFoundError:
                pass  # A very short command may already have exited.
            write_json(record_path, record)
            started = time.monotonic()
            while process.poll() is None:
                remaining = (remaining_wall_seconds(deadline_epoch) if deadline_epoch is not None
                             else timeout - (time.monotonic() - started))
                if remaining <= 0:
                    raise subprocess.TimeoutExpired(argv, timeout)
                if budget:
                    budget.check(os.getpid())
                record['descendants'] = process_tree(process.pid)
                write_json(record_path, record)
                yield process, min(request['resources'].get('check_interval_seconds', 1), remaining)
            if deadline_epoch is not None:
                remaining_wall_seconds(deadline_epoch)
            code = process.returncode
            if budget:
                budget.check(os.getpid())
            record.update(status='complete' if code == 0 else 'failed', returncode=code, completed_utc=now())
            write_json(record_path, record)
            require(code == 0, f'{label} exited {code}; see {log}')
        except BaseException:
            # Capture descendants even when a model created its own process session.
            stop_tree(process.pid)
            # A failed CLI may have exited and reparented previously observed workers.
            for child in record.get('descendants', []):
                if alive(dict(child, boot_id=record.get('boot_id'))):
                    stop_tree(child['pid'])
            # Terminate the entire CLI tree before releasing the task lock.
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
            # The CLI leader can exit before a worker which ignored SIGTERM.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
            record.update(status='failed' if record.get('status') == 'failed' else 'interrupted',
                          completed_utc=now(), returncode=process.returncode)
            write_json(record_path, record)
            raise
    return str(record_path)


def reusable(entry, wanted):
    if not entry or entry.get('status') != 'complete' or entry.get('signature') != wanted:
        return False
    try:
        metadata_only = wanted.get('artifact_verification') == 'metadata'
        return fingerprints(entry['artifacts'], full=not metadata_only, metadata_only=metadata_only) == entry['artifacts']
    except (ValueError, OSError):
        return False


def guard_resources(request, task):
    free = shutil.disk_usage(task).free / 1024**3
    require(free >= request['resources']['min_free_gb'], f'Insufficient free space: {free:.2f} GiB; require {request["resources"]["min_free_gb"]} GiB')


def invalidate_descendants(state, stage, graph=None):
    affected = {stage}
    graph = graph or DEPENDENCIES
    for name in graph:
        if affected.intersection(graph[name]):
            affected.add(name)
            if name in state['stages']:
                state['stages'][name].update(status='stale', invalidated_by=stage)


def can_resume_simulation(previous, wanted):
    if not previous or previous.get('signature') != wanted:
        return False
    attempt = Path(previous['attempt'])
    try:
        return ((attempt / 'receipt.json').is_file()
                and fingerprints([attempt / 'config.ini'], full=True) == previous.get('config_fingerprint'))
    except (ValueError, OSError):
        return False


def guard_process_groups(task):
    """Also guard orphan workers whose immediate CLI parent no longer holds the lock."""
    boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    groups = set()
    for record in Path(task).glob('stages/*/*/logs/*.json'):
        data = read_json(record)
        if data.get('status') in ('running', 'starting') and data.get('boot_id') == boot:
            if data.get('process_group'):
                leader = Path('/proc') / str(data['process_group']) / 'stat'
                try:
                    ticks = leader.read_text().rsplit(')', 1)[1].split()[19]
                    if data.get('process_start_ticks') and ticks != data['process_start_ticks']:
                        continue  # The PID was reused by an unrelated process.
                except FileNotFoundError:
                    pass  # Original orphan workers may still hold this process group.
                groups.add(data['process_group'])
            for child in data.get('descendants', []):
                if alive(dict(child, boot_id=data.get('boot_id'))):
                    raise ValueError('A recorded CLI descendant is still active: ' + str(child['pid']))
    if not groups:
        return
    for process in Path('/proc').iterdir():
        if not process.name.isdigit():
            continue
        try:
            fields = (process / 'stat').read_text().rsplit(')', 1)[1].split()
            if fields[0] != 'Z' and int(fields[2]) in groups:
                raise ValueError('A recorded CLI process group is still active: ' + fields[2])
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue


def guard_unchanged_resume(request, task, state):
    """Managed runs resume only the frozen request and its recorded attempts."""
    saved = read_json(state['request'])
    require(digest(saved) == digest(request), 'Managed resume cannot change the frozen request')
    graph = stage_graph(request)
    for stage, entry in state['stages'].items():
        upstream = {name: state['stages'][name] for name in graph[stage]}
        wanted = signature(request, stage, upstream, task/'source_hash_cache.json')
        require(entry.get('signature') == wanted, 'Managed resume inputs, code or environment changed: ' + stage)
        recorded_files = entry['config_fingerprint']
        require(fingerprints(recorded_files, full=True) == recorded_files,
                'Managed resume configuration changed: ' + stage)
        if entry['status'] == 'complete':
            require(reusable(entry, wanted), 'Managed resume accepted products changed: ' + stage)


def stage_steps(request, task, stage, graph, state, current_plan, lock_fd, budget, defer_start=False):
    """Advance one stage on the owning thread; only its CLI runs concurrently."""
    state_path = task / 'state.json'
    try:
        guard_resources(request, task)
        budget.check(os.getpid())
        upstream = {k: state['stages'][k] for k in graph[stage]}
        require(all(v['status'] == 'complete' for v in upstream.values()), 'Upstream acceptance is missing')
        wanted = signature(request, stage, upstream, task / 'source_hash_cache.json')
        previous = state['stages'].get(stage)
        if reusable(previous, wanted):
            current_plan['stages'][stage]['decision'] = 'reuse'
            write_json(task / 'plan.json', current_plan)
            print('[reuse] ' + stage, flush=True)
            return
        invalidate_descendants(state, stage, graph)
        continuing = stage in ('simulation', 'calibration') and can_resume_simulation(previous, wanted)
        if stage == 'calibration' and previous and previous.get('signature') == wanted:
            a = Path(previous['attempt'])
            if (a / 'work/manifest.json').is_file() and 'calibration' in configs(request, stage, a, {k:v['outputs'] for k,v in upstream.items()}):
                continuing = fingerprints([a / 'config.ini', a / 'simulation.ini'], full=True) == previous.get('config_fingerprint')
        if continuing:
            entry = previous
            entry['status'] = 'running'
            entry.pop('error', None)
            attempt = Path(entry['attempt'])
        else:
            attempt = task / 'stages' / stage / uuid.uuid4().hex[:12]
            attempt.mkdir(parents=True)
            write_ini(attempt / 'config.ini', configs(request, stage, attempt, {k: v['outputs'] for k, v in upstream.items()}))
            if stage == 'calibration' and 'calibration' in configs(request, stage, attempt, {k:v['outputs'] for k,v in upstream.items()}):
                write_ini(attempt / 'simulation.ini', simulation_config(request, attempt,
                    {k:v['outputs'] for k,v in upstream.items()}, calibrate=True))
            if stage == 'forcing' and previous and previous.get('signature') == wanted:
                histories = list(previous.get('history', [])) + [previous]
                write_json(attempt / 'forcing_history.json', [str(Path(x['attempt']) / 'work') for x in histories
                                                            if x.get('signature') == wanted and (Path(x['attempt']) / 'work/forcing.json').is_file()])
            history = list(previous.get('history', [])) if previous else []
            if previous:
                history.append({k: v for k, v in previous.items() if k != 'history'})
            entry = {'status': 'running', 'attempt': str(attempt), 'signature': wanted,
                     'history': history, 'commands': [], 'started_utc': now(),
                     'config_fingerprint': fingerprints([attempt / 'config.ini'] + ([attempt / 'simulation.ini'] if (attempt / 'simulation.ini').is_file() else []), full=True)}
        state['stages'][stage] = entry
        if defer_start:
            entry.update(status='ready', prepared_utc=entry.pop('started_utc'))
        state.update(status=entry['status'], stage=stage, updated_utc=now())
        current_plan['stages'][stage]['decision'] = 'resume' if continuing else 'build'
        write_json(task / 'plan.json', current_plan)
        save_state(state_path, state)
        if defer_start:
            # Metadata checks on mounted disks can outlast the other CLI. Finish
            # both preparations first so this latency cannot consume the overlap.
            yield None
            entry.update(status='running', started_utc=now())
        print(f'[run] {stage}: {attempt}', flush=True)
        for label, argv in adapters.commands(request, stage, attempt, continuing):
            entry['status'] = 'validating' if label in ('preflight', 'validate', 'check') else 'running'
            state.update(status=entry['status'], stage=stage, updated_utc=now())
            write_json(state_path, state)
            record = yield from command_steps(request, attempt, label, argv, lock_fd,
                                              deadline_epoch=budget.deadline_epoch)
            entry['commands'].append(record)
            write_json(state_path, state)
        entry['status'] = 'validating'
        state.update(status='validating', stage=stage, updated_utc=now())
        write_json(state_path, state)
        result = adapters.collect(request, stage, attempt)
        require(signature(request, stage, upstream, task / 'source_hash_cache.json') == wanted, 'Inputs, code or environment changed during execution; attempt cannot be accepted')
        artifacts = fingerprints(result['files'], full=request.get('execution_policy', {}).get('checks') != 'inputs_once',
                                 metadata_only=request.get('execution_policy', {}).get('checks') == 'inputs_once')
        accepted = dict(entry, status='complete', outputs=result['outputs'], artifacts=artifacts,
                        manifest=result['manifest'], report=result['report'], completed_utc=now(),
                        accepted_digest=digest({'signature': wanted, 'artifacts': artifacts}))
        # This is the publication boundary: downstream consumes only this verified record.
        write_json(attempt / 'accepted.json', {k: v for k, v in accepted.items() if k != 'history'})
        entry.update(accepted)
        save_state(state_path, state)
    except BaseException as exc:
        entry = state['stages'].get(stage)
        if entry and entry.get('status') in ('ready', 'running', 'validating'):
            status = ('interrupted' if isinstance(exc, (KeyboardInterrupt, GeneratorExit)) else
                      'blocked' if isinstance(exc, TaskBlocked) else 'failed')
            entry.update(status=status, error=str(exc) or 'Cancelled with the active preprocessing batch')
        raise


def execute(request, task, resume=False, strict_resume=False):
    task = Path(task).resolve()
    if not resume:
        require(not task.exists(), 'Task directory already exists; use --resume ' + str(task)
                + ' (also pass --request if initialization was interrupted)')
        task.mkdir(parents=True, exist_ok=False)
    require(task.is_dir(), 'Task directory does not exist')
    with task_lock(task) as lock_fd:
        guard_process_groups(task)
        state_path = task / 'state.json'
        has_state = state_path.is_file()
        if resume and not has_state:
            unexpected = [p.name for p in task.iterdir() if p.name not in ('.lock', 'revisions')
                          and not re.fullmatch(r'state\.json\.[a-f0-9]+\.tmp', p.name)]
            require(not unexpected, 'Missing state.json with unexplained task content; preserve this directory and create a new task: ' + ', '.join(unexpected))
        state = read_json(state_path) if has_state else {'schema_version': 2, 'stages': {}, 'created_utc': now()}
        if has_state:
            require(state['task_id'] == request['task_id'] and state['comid'] == request['comid'], 'Resume cannot change task identity or COMID; create a new task')
        if strict_resume:
            guard_unchanged_resume(request, task, state)
        state.pop('error', None)
        state.pop('outcome_reason', None)
        state.update(schema_version=2, task_id=request['task_id'], comid=request['comid'], status='planning',
                     execution_policy=request.get('execution_policy', {'checks':'full'}), owner=identity(os.getpid()))
        graph = stage_graph(request)
        state['active_stages'] = list(graph)
        budget = TaskBudget(request, task)
        revision = task / 'revisions' / digest(request)
        revision.mkdir(parents=True, exist_ok=True)
        if not (revision / 'request.json').exists():
            write_json(revision / 'request.json', request)
        state.update(request=str(revision / 'request.json'), updated_utc=now())
        save_state(state_path, state)
        current_stage = None
        running = {}
        try:
            guard_resources(request, task)
            budget.check()
            current_plan = plan(request)
            write_json(task / 'plan.json', current_plan)
            if current_plan['status'] != 'planned':
                raise TaskBlocked('Task plan blocked: ' + json.dumps(current_plan['blockers']))
            write_json(task / 'request.json', request)
            # Fingerprints, state and acceptance are written only by this owner.
            for batch in execution_batches(request):
                running = {stage: stage_steps(request, task, stage, graph, state, current_plan, lock_fd, budget,
                                             defer_start=len(batch) > 1)
                           for stage in batch}
                while running:
                    pending = []
                    for stage, runner in list(running.items()):
                        current_stage = stage
                        try:
                            pending.append(next(runner))
                        except StopIteration:
                            del running[stage]
                    # One aggregate budget covers both independent CLI trees.
                    budget.check(os.getpid())
                    if running:
                        wait_for_commands(pending)
            budget.check()
            state.update(status='complete', updated_utc=now(), not_evaluated=current_plan['not_evaluated'],
                         effective_task=(state['stages']['calibration']['outputs']['outcome'] if request['task'] == 'calibrate' else 'simulate'))
            save_state(state_path, state)
            return state
        except BaseException as exc:
            # Closing a suspended stage terminates its CLI before releasing the lock.
            # Stop every sibling even if one cleanup fails; preserve the original error.
            for runner in running.values():
                try:
                    runner.close()
                except BaseException as cleanup_error:
                    print('WARNING: CLI cleanup failed: ' + str(cleanup_error), file=sys.stderr, flush=True)
            if current_stage and state['stages'].get(current_stage, {}).get('status') in ('running', 'validating'):
                state['stages'][current_stage].update(status='blocked' if isinstance(exc, TaskBlocked) else 'interrupted' if isinstance(exc, KeyboardInterrupt) else 'failed', error=str(exc))
            state.update(status='blocked' if isinstance(exc, TaskBlocked) else 'interrupted' if isinstance(exc, KeyboardInterrupt) else 'failed',
                         stage=current_stage, error=str(exc), updated_utc=now())
            if isinstance(exc, TaskWallTimeout):
                state['outcome_reason'] = 'wall_budget_exhausted'
            elif isinstance(exc, subprocess.TimeoutExpired):
                state['outcome_reason'] = 'command_timeout'
            save_state(state_path, state)
            raise
