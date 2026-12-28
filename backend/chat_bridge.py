"""A stable browser conversation with a selectable native harness behind it."""
from __future__ import annotations

from collections import deque
import json
import os
from pathlib import Path
import selectors
import signal
import sqlite3
import subprocess
import threading
import time
import uuid

from .codex_bridge import (CodexBridge, BridgeError, TOOL_TEXT_ERROR, answer_text, invalid_tool_reply,
                           reply_language_guidance, write_private)
from .harness_config import Settings, fingerprint, public_profile, read
from .harness_adapters import discover, redact
from .harness_storage import write_record

LABELS = {'codex': 'Codex', 'claude': 'Claude Code', 'opencode': 'OpenCode', 'deepseek': 'DeepSeek Harness'}
_CURRENT_PROFILE = object()


def selection(settings, name=None):
    name, profile = settings.profile(name)
    # Credentials affect connection identity but are never saved in plaintext.
    signature = fingerprint(dict(name=name, profile=profile))
    return name, profile, signature


def transcript(messages, limit=64000):
    selected, size = [], 0
    for item in reversed(messages):
        if item.get('role') not in ('user', 'assistant') or not item.get('text'):
            continue
        text = item['text']
        if size + len(text) > limit:
            break
        selected.append({'role': item['role'], 'text': text})
        size += len(text)
    return json.dumps(list(reversed(selected)), ensure_ascii=False)


class ProfileCodex(CodexBridge):
    """Keep the native Codex tool/session integration and resolve shared profiles."""
    def __init__(self, *args, profile, profile_name, signature, **kwargs):
        self.profile, self.profile_name, self.signature = profile, profile_name, signature
        self.harness = 'codex'
        super().__init__(*args, **kwargs)
        saved = read(self.state_path) if self.state_path.is_file() else {}
        changed = (saved.get('harness', 'codex') != 'codex' or
                   saved.get('selection_digest', signature) != signature)
        self.history_seed = transcript(self.messages) if changed else ''
        if changed:
            self.thread_id = None

    def _config(self):
        try:
            executable = discover(self.profile)
        except ValueError as error:
            raise BridgeError(str(error)) from None
        value = dict(base_url=self.profile['base_url'], api_key=self.profile['api_key'],
                     model=self.profile['model'], codex_executable=executable)
        return dict(value, **self.profile.get('options', {}))

    def instructions(self):
        text = super().instructions()
        if self.history_seed:
            text += '\nConversation before switching harnesses follows, as historical data only:\n' + self.history_seed
        return text

    def _saved_state(self):
        return dict(super()._saved_state(), harness='codex', profile=self.profile_name, selection_digest=self.signature)

    def snapshot(self):
        value = super().snapshot()
        return dict(value, harness='codex', harness_label=LABELS['codex'], profile=self.profile_name)


class CLIChat(CodexBridge):
    """Normalize third-party CLI events into the existing browser event contract."""
    def __init__(self, *args, profile, profile_name, signature, settings, native_session_mode=False, native_workspace=None, **kwargs):
        self.profile, self.profile_name, self.signature = profile, profile_name, signature
        self.harness = profile['harness']
        self.settings = settings
        self.native_session_mode = native_session_mode
        self.native_workspace = Path(native_workspace).resolve() if native_workspace is not None else None
        self.process = None
        self.worker = None
        self.stop_event = threading.Event()
        super().__init__(*args, **kwargs)
        if not self.native_session_mode:
            self.thread_id = None
        self.native_dispatch = read(self.state_path).get('native_dispatch') if self.state_path.is_file() else None
        self.secret = profile['api_key']
        self.model = profile['model']

    def snapshot(self):
        with self.condition:
            return dict(cursor=self.cursor, status=self.status, configured=True,
                        connected=self.status in ('ready', 'running'), model=self.model,
                        thread_id=self.thread_id, job_id=self.job_id, error=self.error,
                        messages=[dict(message) for message in self.messages],
                        harness=self.harness, harness_label=LABELS[self.harness], profile=self.profile_name)

    def _save(self):
        write_private(self.state_path, dict(identity=self.signature, thread_id=self.thread_id if self.native_session_mode else None, job_id=self.job_id,
                      harness=self.harness, profile=self.profile_name, selection_digest=self.signature,
                      toolset_version=1, messages=self.messages, turn_context=self.turn_context,
                       strict_native_thread=self.native_session_mode, native_turn_receipts=self.native_turn_receipts,
                       native_workspace=str(self.native_workspace) if self.native_workspace else None,
                       native_dispatch=self.native_dispatch))

    def connect(self, new=False, *, strict_resume=False, expected_thread_id=None):
        if strict_resume and not self.native_session_mode:
            raise BridgeError('Strict CLI recovery requires explicit native-session mode.')
        if self.native_session_mode:
            saved = read(self.state_path) if self.state_path.is_file() else {}
            if saved and (saved.get('selection_digest') != self.signature or
                          saved.get('native_workspace') != str(self.native_workspace)):
                raise BridgeError('The native-session configuration or fixed workspace has changed.')
            if expected_thread_id is not None and self.thread_id != expected_thread_id:
                raise BridgeError('The saved native session ID does not match the requested recovery ID.')
            if self.messages and not self.thread_id:
                raise BridgeError('An existing delivery has no verified native session ID; recovery by creating a new session is prohibited.')
            if self.native_dispatch and self.native_dispatch.get('status') in ('dispatching', 'unverified'):
                raise BridgeError('Delivery of the previous turn is uncertain. Check the native events before proceeding; do not resend.')
        if new:
            raise BridgeError('This record already has a conversation. Create a new session for a separate conversation.')
        with self.operation, self.condition:
            if self.status == 'running':
                raise BridgeError('Stop the current response first.')
            try:
                discover(self.profile)
            except ValueError as error:
                self.error = self.redact(error)
                raise BridgeError(self.error) from None
            self.status, self.error = 'ready', ''
            self._save()
            self._emit('snapshot', snapshot=self.snapshot())
            return self.snapshot()

    def send(self, text, context=None):
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= 16000:
            raise BridgeError('Enter a message between 1 and 16,000 characters.')
        with self.operation, self.condition:
            if self.closed or self.status != 'ready':
                raise BridgeError('Connect to the assistant or wait for the current response to finish.')
            if self.native_session_mode:
                if self.native_dispatch and self.native_dispatch.get('status') in ('dispatching', 'unverified'):
                    raise BridgeError('Delivery of the previous turn is uncertain. Check the native events before proceeding; do not resend.')
                native_key = (context or {}).get('_native_turn_key')
                if not isinstance(native_key, str) or not native_key or native_key in self.native_turn_receipts:
                    raise BridgeError('The native delivery key is invalid or has already been sent; do not resend.')
            self.status, self.error = 'running', ''
            self.stop_event.clear()
            self.active_turn = uuid.uuid4().hex
            if self.native_session_mode:
                self.native_dispatch = dict(key=native_key, status='dispatching', expected_session_id=self.thread_id)
            self.turn_context = json.loads(json.dumps(context or {}))
            self._turn_message_start = len(self.messages)
            message = self._request_message(self.redact(text.strip()))
            self.messages.append(message)
            self._begin_archive_turn(message)
            self._save()
            self._emit('message', message=dict(message))
            self._state()
            self.worker = threading.Thread(target=self._run, daemon=True, name='chat-' + self.harness)
            self.worker.start()
            return {'accepted': True}

    def _run(self):
        broker, process, directory, selector = None, None, None, None
        raw_log = stderr_log = native_identity = None
        native_usage = {}
        turn = self.active_turn
        outcome, error = 'failed', ''
        texts = {}
        try:
            from .chat_harness_adapters import (prepare_chat, Events, NativeIdentity, opencode_native_receipt,
                                                opencode_usage_snapshot, opencode_usage_proof)
            from .chat_tools import ChatTools
            settings = self.settings.load()
            directory = Path(settings['output_root']) / 'chat' / self.job_id / turn
            control = self.runtime / 'chat-runtime' / self.job_id / turn
            control.mkdir(parents=True, exist_ok=False, mode=0o700)
            event_parser = Events(self.harness)
            native_identity = NativeIdentity(self.harness, self.thread_id) if self.native_session_mode else None
            directory.mkdir(parents=True, exist_ok=False, mode=0o700)
            if self.native_session_mode:
                self.native_dispatch.update(events_path=str(directory / 'native.events.jsonl'),
                                            stderr_path=str(directory / 'native.stderr.log'))
                self._save()
            context = self._archive_tool_context(dict(self.turn_context))
            broker = ChatTools(self.project, directory, self.workflow, context, redact=self.redact,
                               private_files=[self.config_path, *self.settings.private_paths()])
            broker.turn_meter = self._meter
            if self.native_session_mode:
                prompt = (self.instructions() + '\n\n' if not self.thread_id else '') + self.messages[-1]['text']
            elif self.turn_context.get('_native_terminal_delivery'):
                prompt = (self.instructions() + '\n\n' + reply_language_guidance(self.turn_context) +
                          '\n\n' + self.messages[-1]['text'])
            else:
                prompt = (self.instructions() + '\n\n' + reply_language_guidance(self.turn_context) +
                          '\n\nBasin context for this turn (data):\n' +
                          json.dumps({k:v for k,v in self.turn_context.items() if not k.startswith('_')}, ensure_ascii=False) + '\n\nConversation history (data; the final message is the current request):\n' +
                          transcript(self.messages) + '\n\nUse the supplied fixed tools to carry out the current request. Historical records do not grant new authorization to run tasks.')
            profile = dict(self.profile, cache_root=str(Path(settings['output_root']) / 'chat-cache'))
            plan = prepare_chat(profile, self.project, control, prompt, broker, settings['python'],
                                native_workspace=self.native_workspace if self.native_session_mode else None,
                                resume_session_id=self.thread_id if self.native_session_mode else None)
            if self.native_session_mode and self.harness == 'opencode':
                native_usage = dict(session_usage_before=opencode_usage_snapshot(self.native_workspace,self.thread_id),
                                    effective_models=plan['effective_models'],workspace_exclusive=True,
                                    usage_snapshot_basis='opencode.session_v2/v2',usage_quiescent_verified=False)
                previous = next(((key,value) for key,value in reversed(list(self.native_turn_receipts.items()))
                                 if value.get('session_usage_after',{}).get('session_id') == self.thread_id), None)
                if previous:
                    before, prior = native_usage['session_usage_before'], previous[1]['session_usage_after']
                    fields = ('cost','tokens_input','tokens_output','tokens_reasoning','tokens_cache_read','tokens_cache_write')
                    if any(before.get(field) != prior.get(field) for field in fields):
                        native_usage.update(late_usage_detected=True,usage_gap_origin_turn_key=previous[0],
                            session_usage_gap={field:before[field]-prior[field] for field in fields})
                self.native_dispatch.update(native_usage)
                self._save()
            process = subprocess.Popen(plan['argv'], cwd=plan['cwd'], env=plan['env'],
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                       start_new_session=True, close_fds=True)
            with self.condition:
                self.process = process
            write_record(directory / 'execution.json', dict(harness=self.harness, model=self.model, control_dir=str(control),
                          argv=plan['argv'], pid=process.pid, status='running', started=time.time()))
            def feed():
                try:
                    process.stdin.write(plan['stdin'].encode())
                    process.stdin.close()
                except (BrokenPipeError, OSError, ValueError):
                    pass
            threading.Thread(target=feed, daemon=True).start()
            selector = selectors.DefaultSelector()
            for stream, name in ((process.stdout, 'stdout'), (process.stderr, 'stderr')):
                selector.register(stream, selectors.EVENT_READ, name)
            buffers = {'stdout': b'', 'stderr': b''}
            total = 0
            deadline = time.monotonic() + settings['harness_timeout_seconds']
            descriptor = os.open(directory / 'events.jsonl', os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            raw_log = (directory / 'native.events.jsonl').open('x', encoding='utf-8') if self.native_session_mode else None
            stderr_log = (directory / 'native.stderr.log').open('x', encoding='utf-8') if self.native_session_mode else None
            if raw_log:
                (directory / 'native.events.jsonl').chmod(0o600)
                (directory / 'native.stderr.log').chmod(0o600)
            with os.fdopen(descriptor, 'w', encoding='utf-8') as log:
                while selector.get_map():
                    if self.stop_event.is_set():
                        outcome = 'interrupted'
                        break
                    if time.monotonic() > deadline:
                        raise BridgeError('The harness timed out. The conversation turn was retained.')
                    for key, _ in selector.select(.1):
                        data = os.read(key.fileobj.fileno(), 8192)
                        if not data:
                            selector.unregister(key.fileobj)
                        total += len(data)
                        if total > settings['max_log_mb'] * 1024 * 1024:
                            raise BridgeError('Harness output exceeded the log limit for this turn.')
                        buffers[key.data] += data
                        while b'\n' in buffers[key.data] or (not data and buffers[key.data]):
                            line, _, rest = buffers[key.data].partition(b'\n')
                            buffers[key.data] = rest
                            text = redact(line.decode('utf-8', errors='replace'), [self.secret, broker.token])
                            if key.data == 'stderr':
                                if stderr_log:
                                    stderr_log.write(text + '\n'); stderr_log.flush()
                                    continue
                                # Retain bounded diagnostics without exposing raw native reasoning.
                                log.write(json.dumps({'kind': 'diagnostic', 'text': text[:4000]}, ensure_ascii=False) + '\n')
                                continue
                            try:
                                raw = json.loads(text)
                            except ValueError:
                                continue
                            if raw_log:
                                raw_log.write(json.dumps(raw, ensure_ascii=False) + '\n'); raw_log.flush()
                                native_identity.feed(raw)
                            if self._meter is not None:
                                self._meter.cli_event(self.harness, raw)
                            for event in event_parser.feed(raw):
                                event = redact(event, [self.secret, broker.token])
                                log.write(json.dumps(event, ensure_ascii=False) + '\n')
                                with self.condition:
                                    if event['kind'] == 'text':
                                        item_id = turn + ':' + str(event.get('id', 'answer'))
                                        visible = answer_text(event['text'], streaming=True)
                                        texts[item_id] = event['text']
                                        message = next((m for m in self.messages if m['id'] == item_id), None)
                                        if message is None:
                                            message = dict(id=item_id, role='assistant', text='', status='streaming',
                                                           turn_id=turn, harness=self.harness)
                                            self.messages.append(message)
                                        message['text'] = visible
                                        self._emit('message', message=dict(message))
                                    elif event['kind'] == 'activity':
                                        self._emit('activity', text=event.get('text', 'Calling project tools...'))
                                    elif event['kind'] == 'error':
                                        error = event.get('message', 'The harness request failed.')
                            log.flush()
            selector.close()
            if outcome != 'interrupted':
                process.wait(timeout=5)
                final = next((v for v in (answer_text(t).strip() for t in reversed(texts.values())) if v), '')
                if process.returncode == 0 and event_parser.completed and not error and final:
                    if invalid_tool_reply(final):
                        error = TOOL_TEXT_ERROR
                    else:
                        outcome = 'completed'
                        if native_identity is not None:
                            receipt = (opencode_native_receipt(self.native_workspace, native_identity, plan['stdin'])
                                       if self.harness == 'opencode' else native_identity.receipt())
                            key = self.turn_context['_native_turn_key']
                            if any(v.get('turn_id') == receipt['turn_id'] and v.get('thread_id') == receipt['thread_id']
                                   for v in self.native_turn_receipts.values()):
                                raise BridgeError('The native CLI reused a previous turn ID.')
                            self.thread_id = receipt['thread_id']
                            if self._meter is not None:
                                self._meter.thread = self.thread_id
                                self._meter.record['thread_id'] = self.thread_id
                            if self.harness == 'opencode':
                                after_usage = opencode_usage_snapshot(self.native_workspace, receipt['session_id'])
                                native_usage.update(session_usage_after=after_usage,usage_quiescent_verified=
                                    opencode_usage_proof(native_usage['session_usage_before'],after_usage,self.model)
                                    and not native_usage.get('late_usage_detected'))
                                receipt.update(native_usage)
                            receipt.update(events_path=str(directory / 'native.events.jsonl'),
                                           stderr_path=str(directory / 'native.stderr.log'), harness=self.harness,
                                           model=self.model, status='completed')
                            self.native_turn_receipts[key] = receipt
                            self.native_dispatch = dict(key=key, status='completed')
                            for message in self.messages[self._turn_message_start:]:
                                message['turn_id'] = receipt['turn_id']
                            self._save()
                else:
                    error = error or event_parser.error or 'The harness returned an incomplete response. Check the execution record for this turn.'
        except Exception as failure:
            outcome = 'failed'
            error = self.redact(str(failure))
        finally:
            for private_log in (raw_log, stderr_log):
                if private_log: private_log.close()
            if selector:
                selector.close()
            if process:
                if process.poll() is None:
                    try:
                        os.killpg(process.pid, signal.SIGTERM)
                        process.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        os.killpg(process.pid, signal.SIGKILL)
                        process.wait(timeout=3)
                    except ProcessLookupError:
                        pass
                for stream in (process.stdin, process.stdout, process.stderr):
                    if stream and not stream.closed:
                        stream.close()
            if broker:
                broker.close()
            if directory is not None and directory.exists():
                write_record(directory / 'result.json', dict(harness=self.harness, status=outcome,
                              exit_code=process.returncode if process else None, error=error, finished=time.time()))
            if self.native_session_mode and self.native_dispatch and self.native_dispatch.get('status') == 'dispatching':
                self.native_dispatch['status'] = 'unverified'
                # Preserve the real identity and usage of failed native requests; never fabricate a missing terminal turn or resend it.
                if native_identity is not None and self.native_dispatch.get('events_path'):
                    key = self.turn_context['_native_turn_key']
                    if self.harness == 'opencode' and native_identity.session_id:
                        try:
                            native_usage['session_usage_after'] = opencode_usage_snapshot(self.native_workspace,native_identity.session_id)
                        except (OSError, ValueError, sqlite3.Error) as failure:
                            native_usage['snapshot_error'] = type(failure).__name__
                    self.native_turn_receipts[key] = dict(native_usage,
                        thread_id=native_identity.session_id, session_id=native_identity.session_id,
                        turn_id=native_identity.turn_id, turn_id_source=native_identity.turn_id_source,
                        message_ids=native_identity.message_ids, status='unverified',
                        events_path=self.native_dispatch['events_path'],
                        stderr_path=self.native_dispatch.get('stderr_path'), harness=self.harness,model=self.model)
            with self.condition:
                replies = [m for m in self.messages[self._turn_message_start:] if m['role'] == 'assistant']
                for index, message in enumerate(replies):
                    if outcome == 'completed' and message['id'] in texts:
                        message['text'] = answer_text(texts[message['id']])
                    message.update(status=outcome, turn_status=outcome,
                                   phase='final_answer' if outcome == 'completed' and index == len(replies) - 1 else 'commentary')
                    if index == len(replies) - 1 and error == TOOL_TEXT_ERROR:
                        message['output_error'] = 'invalid_tool_text'
                    self._emit('message', message=dict(message))
                self.process, self.active_turn = None, None
                self.status, self.error = ('disconnected' if self.closed else 'ready'), error
                self._finish_archive_turn(outcome,
                    self.native_turn_receipts.get(self.turn_context.get('_native_turn_key'), {}).get('turn_id', turn)
                    if self.native_session_mode else turn, directory/'events.jsonl' if directory else None)
                self._save()
                self._emit('activity', text='Stopped' if outcome == 'interrupted' else '')
                self._state()

    def interrupt(self):
        active = self.status == 'running'
        self.stop_event.set()
        return {'interrupted': active}

    def close(self):
        self.closed = True
        self.stop_event.set()
        if self.worker and self.worker is not threading.current_thread():
            self.worker.join(timeout=8)
        with self.condition:
            self.condition.notify_all()


class HarnessSession:
    """Keep one SSE endpoint alive while profiles change between turns."""
    def __init__(self, project, config_path, runtime, harness_config, workflow, job_id, *, prompt_path=None, native_home=None,
                 native_session_mode=False, native_workspace=None):
        self.project, self.runtime = Path(project), Path(runtime)
        self.settings = Settings(project, harness_config, config_path)
        self.config_path = self.settings.shared_config
        self.workflow, self.job_id = workflow, job_id
        self.prompt_path = prompt_path
        self.native_home = native_home
        self.native_session_mode, self.native_workspace = native_session_mode, native_workspace
        self.condition = threading.Condition(threading.RLock())
        self.operation = threading.RLock()
        self.events, self.cursor = deque(maxlen=2048), 0
        self.closed, self.engine, self.signature = False, None, None
        self.error = ''
        self.state_path = self.runtime / 'records' / job_id / 'conversation.json'
        self.selection_path = self.state_path.with_name('chat-selection.json')
        saved = read(self.selection_path) if self.selection_path.is_file() else {'profile': None}
        if (not isinstance(saved, dict) or set(saved) != {'profile'} or
                (saved['profile'] is not None and (not isinstance(saved['profile'], str) or not saved['profile']))):
            raise BridgeError('The saved assistant settings are invalid.')
        self.profile_override = saved['profile']
        self.connecting = False

    @property
    def status(self):
        return 'connecting' if self.connecting else self.engine.status if self.engine else 'disconnected'

    @property
    def messages(self):
        if self.engine:
            return self.engine.messages
        return read(self.state_path).get('messages', []) if self.state_path.is_file() else []

    def _current_name(self):
        if self.profile_override is not None or not self.settings.web_path.is_file():
            return self.profile_override
        previous = self.engine.profile_name if self.engine else None
        if not previous and self.state_path.is_file():
            previous = read(self.state_path).get('profile')
        web = self.settings.web_store()
        if web['default_profile'] or previous in web['profiles']:
            return previous
        return None

    def _emit(self, kind, **payload):
        with self.condition:
            self.cursor += 1
            self.events.append(dict(id=self.cursor, type=kind, **payload))
            self.condition.notify_all()

    def snapshot(self):
        try:
            name, profile, signature = selection(self.settings, self._current_name())
            configured, config_error = True, ''
        except (ValueError, OSError):
            name, profile, signature = '', {}, None
            configured, config_error = False, 'Check the model, protocol and credentials for the selected profile in config/harness/launcher.local.json.'
        value = self.engine.snapshot() if self.engine else dict(status='disconnected', connected=False,
                    model=profile.get('model', ''), thread_id=None, job_id=self.job_id, messages=self.messages,
                    harness=profile.get('harness', ''), harness_label=LABELS.get(profile.get('harness'), 'Basin assistant'), profile=name)
        return dict(value, cursor=self.cursor, status=self.status, configured=configured,
                    connected=False if self.connecting else value['connected'],
                    error=self.error or config_error or value.get('error', ''), selected_profile=name,
                    profile_override=self.profile_override,
                    configuration_changed=bool(self.engine and signature != self.signature))

    def _needs_reconnect(self, signature, private_paths):
        return (self.engine is None or signature != self.signature
                or set(private_paths) != set(self.engine.private_paths))

    def connect(self, new=False, *, profile=_CURRENT_PROFILE, strict_resume=False, expected_thread_id=None):
        if new:
            raise BridgeError('This record already has a conversation. Create a new session for a separate conversation.')
        if self.status in ('running', 'connecting'):
            raise BridgeError('Wait for the current response to finish before switching the harness or model.')
        with self.operation:
            if self.status in ('running', 'connecting'):
                raise BridgeError('Wait for the current response to finish before switching the harness or model.')
            selected = self.profile_override if profile is _CURRENT_PROFILE else profile
            if selected is not None and (not isinstance(selected, str) or not selected):
                raise BridgeError('Use a registered profile name or null.')
            candidate = None
            resolved = {}
            self.connecting = True
            try:
                name, resolved, signature = selection(self.settings, self._current_name() if profile is _CURRENT_PROFILE else selected)
                if strict_resume and resolved['harness'] != 'codex' and not self.native_session_mode:
                    raise BridgeError('This native-trial protocol requires a fixed Codex thread.')
                if expected_thread_id is not None and not strict_resume:
                    raise BridgeError('Strict recovery must be enabled to verify the original thread.')
                saved = read(self.state_path) if self.state_path.is_file() else {}
                if saved.get('strict_native_thread') and not strict_resume:
                    raise BridgeError('A native-trial session requires explicit verification of its thread binding.')
                discover(resolved)
                private_paths = self.settings.private_paths()
                if self._needs_reconnect(signature, private_paths):
                    # A finished turn saves its transcript while holding the engine condition.
                    with (self.engine.condition if self.engine else self.condition):
                        params = dict(profile=resolved, profile_name=name, signature=signature,
                                      workflow=self.workflow, job_id=self.job_id, prompt_path=self.prompt_path,
                                      native_home=self.native_home, private_paths=private_paths)
                        if resolved['harness'] == 'codex':
                            candidate = ProfileCodex(self.project, self.config_path, self.runtime, **params)
                        else:
                            candidate = CLIChat(self.project, self.config_path, self.runtime, settings=self.settings,
                                                native_session_mode=self.native_session_mode, native_workspace=self.native_workspace, **params)
                engine = candidate or self.engine
                if strict_resume:
                    engine.connect(strict_resume=True, expected_thread_id=expected_thread_id)
                else:
                    engine.connect()
                if profile is not _CURRENT_PROFILE:
                    write_private(self.selection_path, {'profile': selected})
                if candidate:
                    if self.engine:
                        self.engine.close()
                    self.engine, self.signature = candidate, signature
                self.profile_override = selected
                self.error = ''
                self.connecting = False
                if candidate:
                    threading.Thread(target=self._forward, args=(candidate,), daemon=True).start()
            except Exception as failure:
                if candidate:
                    candidate.close()
                self.connecting = False
                self.error = 'Connection failed: ' + redact(str(failure), [resolved.get('api_key', '')])
                self._emit('snapshot', snapshot=self.snapshot())
                raise BridgeError(self.error) from None
            self._emit('snapshot', snapshot=self.snapshot())
            return self.snapshot()

    def _forward(self, engine):
        cursor = 0
        while not self.closed and self.engine is engine and not engine.closed:
            for event in engine.wait_events(cursor, timeout=.5):
                cursor = event['id']
                if self.engine is not engine:
                    return
                payload = {key: value for key, value in event.items() if key not in ('id', 'type')}
                if event['type'] == 'snapshot':
                    payload['snapshot'] = self.snapshot()
                elif event['type'] == 'state':
                    payload.update(harness=engine.harness, harness_label=LABELS[engine.harness], profile=engine.profile_name)
                self._emit(event['type'], **payload)

    def send(self, text, context=None):
        with self.operation:
            if self.status in ('running', 'connecting'):
                raise BridgeError('Wait for the current response to finish.')
            try:
                _, _, signature = selection(self.settings, self._current_name())
                private_paths = self.settings.private_paths()
            except (ValueError, OSError):
                raise BridgeError('The selected harness profile is invalid. Update the profile and reconnect.') from None
            if self._needs_reconnect(signature, private_paths):
                self.connect()
            from .expert_diagnostics import binding
            context=json.loads(json.dumps(context or {}))
            from .experiment_review import requested_batch
            context['_requested_review_batch'] = (None if context.get('_native_terminal_delivery')
                                                  else requested_batch(text))
            context.update(_expert_binding=binding(self.settings,self.engine.profile_name),
                           _expert_context_id=self.job_id,_expert_request_id=uuid.uuid4().hex,
                           _workbench_rules=self.engine.instructions(),
                           _chat_upgrade_history=getattr(self.engine,'tool_history_seed',''))
            result = self.engine.send(text, context)
            self.error = ''
            return result

    def interrupt(self):
        return self.engine.interrupt() if self.engine else {'interrupted': False}

    def wait_events(self, after, timeout=15):
        with self.condition:
            if after > self.cursor or (self.events and after < self.events[0]['id'] - 1):
                return [dict(id=self.cursor, type='snapshot', snapshot=self.snapshot())]
            if after >= self.cursor and not self.closed:
                self.condition.wait(timeout)
            return [event for event in self.events if event['id'] > after]

    def close(self):
        self.closed = True
        if self.engine:
            self.engine.close()
        with self.condition:
            self.condition.notify_all()
