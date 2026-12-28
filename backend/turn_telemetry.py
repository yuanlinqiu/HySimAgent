"""Per-turn product measurements. Keep provider scopes and store no conversation content."""
import hashlib
import json
import re
import time
from threading import Lock
from pathlib import Path

from .harness_storage import write_record
from .tool_contracts import tool

QUERY = tool('session_telemetry', 'Query telemetry for earlier turns in the current session. The default is an overview; provide turn_id or request_id to expand tool, Skill and script execution details. Missing data means unknown.',
             {'turn_id': {'type': 'string'}, 'limit': {'type': 'integer', 'minimum': 1, 'maximum': 20}})
COUNTERS = ('input_tokens', 'cached_input_tokens', 'cache_write_input_tokens', 'output_tokens',
            'reasoning_output_tokens', 'total_tokens')
ALIASES = dict(zip(('inputTokens', 'cachedInputTokens', 'cacheWriteInputTokens', 'outputTokens',
                    'reasoningOutputTokens', 'totalTokens'), COUNTERS))
ALIASES.update(cache_read_input_tokens='cached_input_tokens', cache_creation_input_tokens='cache_write_input_tokens',
               prompt_tokens='input_tokens', completion_tokens='output_tokens', cache_read_tokens='cached_input_tokens',
               cacheReadTokens='cached_input_tokens', cacheWriteTokens='cache_write_input_tokens',
               reasoningTokens='reasoning_output_tokens')


def directory(root, session_id):
    if not isinstance(session_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}', session_id):
        raise ValueError('The session ID is invalid.')
    target = Path(root) / session_id
    if target.resolve() != target:
        raise ValueError('The session telemetry directory must be directly under its registered location.')
    return target


def query(root, session_id, *, turn_id=None, limit=5):
    if type(limit) is not int or not 1 <= limit <= 20 or (turn_id is not None and not isinstance(turn_id, str)):
        raise ValueError('The telemetry query arguments are invalid.')
    records = []
    paths = sorted(directory(root, session_id).glob('*.json'), key=lambda p: p.name, reverse=True)
    for path in paths:
        if path.is_symlink() or not re.fullmatch(r'\d+-[a-f0-9]{32}\.json', path.name):
            continue
        record = json.loads(path.read_text(encoding='utf-8'))
        if record['session_id'] != session_id:
            continue
        if turn_id is None:
            if record['status'] == 'running':
                continue
        elif turn_id not in (record['turn_id'], record['request_id']):
            continue
        if turn_id is None:
            # Return an overview of recent turns by default; expand evidence only for a specified turn_id or request_id.
            record['observed_tool_calls'] = len(record.pop('calls'))
            record['provider_observations'] = len(record.pop('provider_records'))
        records.append(record)
        if len(records) >= limit:
            break
    return {'turns': records}


def counts(raw):
    if not isinstance(raw, dict):
        return {}
    result = {ALIASES.get(key, key): value for key, value in raw.items()
              if ALIASES.get(key, key) in COUNTERS and type(value) is int and value >= 0}
    for field, detail, target in (('input_tokens_details', 'cached_tokens', 'cached_input_tokens'),
                                  ('prompt_tokens_details', 'cached_tokens', 'cached_input_tokens'),
                                  ('output_tokens_details', 'reasoning_tokens', 'reasoning_output_tokens'),
                                  ('completion_tokens_details', 'reasoning_tokens', 'reasoning_output_tokens')):
        value = raw.get(field)
        if isinstance(value, dict) and type(value.get(detail)) is int and value[detail] >= 0:
            result.setdefault(target, value[detail])
    return result


def skill_path(root, item):
    # Structured notifications must explicitly identify a single-file read; a command string alone does not prove a read.
    actions = item.get('commandActions')
    if not (isinstance(actions, list) and len(actions) == 1 and isinstance(actions[0], dict)
            and actions[0].get('type') == 'read' and item.get('id')):
        return None
    cwd, path = item.get('cwd'), actions[0].get('path')
    if not isinstance(cwd, str) or not Path(cwd).is_absolute() or not isinstance(path, str):
        return None
    target = (Path(cwd) / path).resolve()
    if target.is_relative_to(root) and target.suffix.lower() == '.md':
        relative = target.relative_to(root)
        if len(relative.parts) > 1 and (root / relative.parts[0] / 'SKILL.md').is_file():
            return relative.as_posix()
    return None


class TurnMeter:
    def __init__(self, root, session_id, request_id, harness, model, thread, native_home):
        started = time.time_ns()
        self.filename = f'{started}-{request_id}.json'
        self.path = directory(root, session_id) / self.filename
        self.native_home = native_home
        self.calls = {}
        self.provider_records = []
        self.provider_seen = set()
        self.missing_step_usage = False
        self.scientific_runs = {}
        self.bindings_lock = Lock()
        self.thread = thread
        self.record = dict(schema_version=1, session_id=session_id, request_id=request_id,
                           thread_id=thread, turn_id=None, harness=harness, model=model,
                           started=started/1e9, finished=None, status='running', tokens=None,
                           provider_records=self.provider_records, calls=[], skill_reads=[], bindings=[],
                           call_coverage='observed_product_dispatch_and_native_items' if harness == 'codex'
                                         else 'observed_product_dispatch',
                           skill_coverage='verified_reads_only')
        self.start_offset = 0
        if harness == 'codex':
            path = self.rollout()
            if path:
                self.start_offset = path.stat().st_size
        write_record(self.path, self.record)

    def call_workflow(self, workflow, name, arguments, context):
        if name not in ('diagnostic_catalog', 'diagnostic_read', 'diagnostic_compute',
                        'diagnostic_script', 'diagnostic_analyses'):
            return workflow.call(name, arguments, context)
        from .expert_diagnostics import bound_task_archive
        from .task_archive import TaskArchive
        selected = []
        result = workflow.call(name, arguments, dict(context, _selected_scientific_records=selected))
        if not selected or (name in ('diagnostic_script', 'diagnostic_compute')
                            and result.get('status') in ('failed', 'error', 'blocked')):
            return result
        if name == 'diagnostic_compute':
            # Recomputations may list optional comparison Runs; ownership includes only array inputs actually read successfully.
            used = {spec.get('run_id', arguments['run_id']) for spec in result['request']['inputs'].values()}
            selected = [record for record in selected if record['id'] in used]
        elif name in ('diagnostic_read', 'diagnostic_catalog'):
            selected = [record for record in selected if record['id'] == arguments['run_id']]
        for record in selected:
            try:
                bound = bound_task_archive(record)
                if not bound:
                    continue
                task = TaskArchive(bound['root']).directory(bound['logical_task_id'])
            except (OSError, KeyError, ValueError) as error:
                # Keep scientific tool results even when metering cannot bind them, and leave an auditable gap.
                with self.bindings_lock:
                    self.record.setdefault('binding_errors', []).append(
                        dict(run_id=record.get('id'), error=type(error).__name__))
                continue
            with self.bindings_lock:
                self.scientific_runs.setdefault(task, set()).add((record['id'], record.get('attempt')))
        return result

    def rollout(self):
        if not isinstance(self.thread, str) or not re.fullmatch(r'[A-Fa-f0-9-]{36}', self.thread):
            return None
        root = Path(self.native_home) / 'sessions'
        paths = [p for p in root.glob('*/*/*/rollout-*-' + self.thread + '.jsonl')
                 if p.is_file() and p.resolve().is_relative_to(root.resolve())]
        return paths[0] if len(paths) == 1 else None

    def rollout_usage(self, turn):
        # Read only content newly written in this turn; meter with cumulative provider snapshots from the same thread and turn.
        path = self.rollout()
        if not path or not turn:
            return
        with path.open('rb') as source:
            first = source.readline()
            try:
                meta = json.loads(first)
            except (ValueError, UnicodeError):
                return
            if meta.get('type') != 'session_meta' or meta.get('payload', {}).get('id') != self.thread:
                return
            source.seek(self.start_offset if self.start_offset <= path.stat().st_size else 0)
            for line in source:
                try:
                    event = json.loads(line)
                except (ValueError, UnicodeError):
                    continue
                data = event.get('payload')
                if (event.get('type') != 'token_usage_record' or not isinstance(data, dict)
                        or (data.get('thread_id'), data.get('turn_id')) != (self.thread, turn)):
                    continue
                measure = counts(data.get('turn_token_usage'))
                if measure:
                    self.record['tokens'] = measure
                    self.record['token_source'] = 'codex.turn_token_usage'
                    self.record['usage_sha256'] = hashlib.sha256(line).hexdigest()

    def provider(self, source, scope, raw):
        measure = counts(raw)
        if not measure:
            return
        self.provider_records.append(dict(source=source, scope=scope, counts=measure))
        if scope == 'turn':
            self.record.update(tokens=measure, token_source=source)

    def cli_event(self, harness, event):
        if not isinstance(event, dict):
            return
        kind = event.get('type')
        if harness == 'claude' and kind == 'assistant':
            raw = (event.get('message') or {}).get('usage')
            identifier = ('claude', 'response', (event.get('message') or {}).get('id') or event.get('uuid'))
            source, scope = 'claude.assistant', 'response'
        elif harness == 'claude' and kind == 'result':
            raw, identifier = event.get('usage'), ('claude', 'turn', event.get('uuid'))
            source, scope = 'claude.result', 'turn'
        elif harness == 'codex' and kind == 'turn.completed':
            raw, identifier = event.get('usage'), ('codex', 'turn', None)
            source, scope = 'codex.turn.completed', 'turn'
        elif harness == 'opencode' and kind == 'step_finish':
            part = event.get('part') or {}
            tokens, cache = part.get('tokens') or {}, (part.get('tokens') or {}).get('cache') or {}
            raw = dict(input_tokens=tokens.get('input'), output_tokens=tokens.get('output'),
                       reasoning_output_tokens=tokens.get('reasoning'), cached_input_tokens=cache.get('read'),
                       cache_write_input_tokens=cache.get('write'))
            identifier = ('opencode', part.get('messageID'), part.get('id'))
            source, scope = 'opencode.step_finish', 'step'
        elif harness == 'deepseek' and kind == 'status' and event.get('phase') == 'step_end':
            raw = event.get('usage')
            identifier = ('deepseek', event.get('turn'), event.get('step'))
            source, scope = 'deepseek.step_end', 'step'
            if not counts(raw):
                self.missing_step_usage = True
        else:
            return
        # Native replay and cumulative terminal snapshots are never added twice.
        if identifier in self.provider_seen:
            return
        self.provider_seen.add(identifier)
        self.provider(source, scope, raw)

    def tool_call(self, identifier, name, started, result=None, error=None):
        result = result if isinstance(result, dict) else {}
        status = 'failed' if error else 'completed'
        call = dict(tool=name, source='product', status=status, duration_seconds=max(0., time.monotonic()-started))
        if name in ('project_read_file', 'project_skill') and status == 'completed' and result.get('text'):
            path = result.get('path')
            if isinstance(path, str) and (name == 'project_skill' or path.startswith('.agents/skills/')):
                call['skill_read'] = path.removeprefix('.agents/skills/')
        if name == 'diagnostic_script':
            call.update(script_status=result.get('status') or status, retry_count=None)
            if isinstance(result.get('analysis_id'), str):
                call['analysis_id'] = result['analysis_id']
            for key in ('duration_seconds', 'retry_count'):
                if type(result.get(key)) in (int, float) and result[key] >= 0:
                    call[key] = result[key]
        self.calls[identifier] = call

    def native_item(self, project, event, done):
        kind = event.get('type')
        if kind not in ('commandExecution', 'mcpToolCall', 'webSearch', 'fileChange', 'imageView') or not event.get('id'):
            return
        call = self.calls.setdefault(event['id'], dict(tool=event.get('tool') or kind, source='codex.'+kind,
                                                     status='running', started=time.monotonic()))
        if done:
            started = call.pop('started', None)
            ms = event.get('durationMs')
            elapsed = ms/1000 if type(ms) in (int, float) and ms >= 0 else None
            if elapsed is None and started is not None and call['status'] == 'running' and call.get('saw_start'):
                elapsed = max(0., time.monotonic()-started)
            call.update(status=event.get('status') or 'unknown', duration_seconds=elapsed)
            if kind == 'commandExecution':
                call.update(exit_code=event.get('exitCode'), retry_count=None)
                if isinstance(event.get('command'), str):
                    call['command_sha256'] = hashlib.sha256(event['command'].encode()).hexdigest()
                if (event.get('status') == 'completed' and event.get('exitCode') == 0
                        and isinstance(event.get('aggregatedOutput'), str) and event['aggregatedOutput'].strip()):
                    if path := skill_path(Path(project) / '.agents/skills', event):
                        call['skill_read'] = path
        else:
            call['saw_start'] = True

    def finish(self, status, turn, bindings):
        if self.record['harness'] == 'codex':
            self.rollout_usage(turn)
        if self.record['tokens'] is None and not self.missing_step_usage:
            samples = [r['counts'] for r in self.provider_records if r['scope'] in ('step', 'response')]
            if samples:
                self.record['tokens'] = {key: sum(sample[key] for sample in samples) for key in COUNTERS
                                         if all(key in sample for sample in samples)} or None
                self.record['token_source'] = 'native.unique_steps_or_responses'
        self.record.update(status=status, finished=time.time(), turn_id=turn)
        self.record['calls'] = [{k: v for k, v in call.items() if k not in ('started', 'saw_start')}
                                for call in self.calls.values()]
        self.record['skill_reads'] = [call['skill_read'] for call in self.calls.values() if 'skill_read' in call]
        self.record['token_coverage'] = 'provider_reported' if self.record['tokens'] is not None else 'unknown'
        with self.bindings_lock:
            combined = {task: set(runs) for task, runs in self.scientific_runs.items()}
        for task, runs in bindings:
            combined.setdefault(task, set()).update((r['run_id'], r.get('attempt')) for r in runs)
        bindings = [(task, [dict(run_id=rid, attempt=attempt) for rid, attempt in
                            sorted(runs, key=lambda item: (item[0], str(item[1])))])
                    for task, runs in sorted(combined.items())]
        self.record['bindings'] = [dict(logical_task_id=path.name, runs=runs) for path, runs in bindings]
        write_record(self.path, self.record)
        for task, _ in bindings:
            dest = task / 'diagnostics/telemetry'
            if dest.resolve() != dest:
                raise ValueError('The task telemetry directory cannot redirect to another location.')
            write_record(dest / self.filename, self.record)
