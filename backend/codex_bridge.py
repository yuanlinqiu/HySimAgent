"""Private local API configuration -> WSL Codex app-server over JSON-RPC stdio."""
from __future__ import annotations

from collections import deque
from concurrent.futures import Future
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading
import time
import tomllib
from urllib.parse import urlsplit
import uuid


class BridgeError(ValueError):
    pass


def reply_language_guidance(context):
    fallback = 'English' if context.get('ui_language') == 'en' else 'Simplified Chinese'
    return ("Use the user's explicitly requested response language, otherwise the language of their "
            "current question, for both progress messages and the final answer. If the current message "
            f"has no clear language (for example, only a station ID), use {fallback}.")


def answer_text(text, *, streaming=False):
    """Hide provider reasoning wrappers, including markers split across SSE chunks.

    Reasoning events are not exposed by this bridge. Some compatible providers also
    put think/thinking wrappers in ordinary output_text. Keep actual answer text and
    quoted code, but never render those wrappers or their explicitly marked contents.
    """
    parts, offset, depth, fence, inline = [], 0, 0, None, 0
    for match in re.finditer(r'`+|~{3,}|</?(?:think|thinking)\s*>', text, re.IGNORECASE):
        token = match.group()
        preceding = text[offset:match.start()]
        if '\n' in preceding and not fence:
            inline = 0
        if not depth:
            parts.append(preceding)
        if token[0] in '`~':
            if not depth:
                parts.append(token)
                line_start = text.rfind('\n', 0, match.start()) + 1
                prefix = text[line_start:match.start()]
                at_margin = len(prefix) <= 3 and not prefix.strip(' ')
                line_end = text.find('\n', match.end())
                suffix = text[match.end():line_end if line_end >= 0 else len(text)]
                if fence:
                    if at_margin and token[0] == fence[0] and len(token) >= fence[1] and not suffix.strip():
                        fence = None
                elif len(token) >= 3 and at_margin and not inline:
                    fence = (token[0], len(token))
                elif token[0] == '`':
                    inline = 0 if inline == len(token) else len(token)
        elif fence or inline:
            parts.append(token)
        elif token.startswith('</'):
            depth = max(0, depth - 1)
        else:
            depth += 1
        offset = match.end()
    tail = text[offset:]
    if '\n' in tail and not fence:
        inline = 0
    if streaming and not depth and not fence and not inline:
        # A provider may insert whitespace before '>'; hold that partial marker too.
        tail = re.sub(r'</?(?:think|thinking)\s+$', '', tail, flags=re.IGNORECASE)
        tags = ('<think>', '</think>', '<thinking>', '</thinking>')
        for size in range(min(len(tail), max(map(len, tags)) - 1), 0, -1):
            if any(tag.startswith(tail[-size:].lower()) for tag in tags):
                tail = tail[:-size]
                break
    if not depth:
        parts.append(tail)
    visible = ''.join(parts)
    if visible != text:
        visible = visible.lstrip('\r\n')
    return visible if visible.strip() else ''


def invalid_tool_reply(text):
    """Some providers return a literal tool-call envelope as the entire answer."""
    return bool(re.fullmatch(r'(?:[A-Za-z_]{1,24})?<tool_call(?:\s[^>]*)?>[\s\S]*</tool_call>',
                             text.strip(), re.IGNORECASE))


TOOL_TEXT_ERROR = 'The model returned tool-call text without executing the tool.'


def model_options(config):
    """Validate and select supported Codex options; never forward credentials."""
    choices = {
        'model_reasoning_effort': ('none', 'minimal', 'low', 'medium', 'high', 'xhigh', 'max', 'ultra'),
        'model_reasoning_summary': ('auto', 'concise', 'detailed', 'none'),
        'model_verbosity': ('low', 'medium', 'high'),
    }
    result = {}
    for key, allowed in choices.items():
        if key in config:
            if not isinstance(config[key], str) or config[key] not in allowed:
                raise BridgeError(f'{key} must be one of: ' + ', '.join(allowed))
            result[key] = config[key]
    for key in ('model_context_window', 'model_auto_compact_token_limit'):
        if key in config:
            if type(config[key]) is not int or config[key] <= 0:
                raise BridgeError(f'{key} must be a positive integer (token count).')
            result[key] = config[key]
    key = 'model_supports_reasoning_summaries'
    if key in config:
        if type(config[key]) is not bool:
            raise BridgeError(f'{key} must be true or false.')
        result[key] = config[key]
    window = result.get('model_context_window')
    compact = result.get('model_auto_compact_token_limit')
    if window is not None and compact is not None and compact >= window:
        raise BridgeError('Set model_auto_compact_token_limit below model_context_window to leave room for the response.')
    return result


def write_private(path, value):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = path.with_name(f'.{path.name}.{uuid.uuid4().hex}.pending')
    try:
        with temporary.open('x', encoding='utf-8') as handle:
            temporary.chmod(0o600)
            json.dump(value, handle, ensure_ascii=False)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def discover_codex(configured=''):
    if not configured:
        raise BridgeError('Set codex_executable to the standalone Codex CLI in the current profile.')
    path = Path(configured).expanduser()
    if path.is_absolute() and path.is_file() and os.access(path, os.X_OK):
        return str(path.resolve())
    raise BridgeError('Check codex_executable. The registered Codex CLI cannot be executed.')


class AppServer:
    """One reader dispatches replies, notifications and server requests independently."""
    def __init__(self, command, cwd, env, callback, redact, *, start_new_session=True):
        self.callback, self.redact = callback, redact
        self.pending, self.sequence = {}, 0
        self.lock = threading.Lock()
        self.stderr = deque(maxlen=8)
        self.process = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', bufsize=1,
            start_new_session=start_new_session)
        self.reader = threading.Thread(target=self._read, daemon=True, name='codex-rpc')
        self.reader.start()
        threading.Thread(target=self._drain_errors, daemon=True, name='codex-stderr').start()

    def _drain_errors(self):
        for line in self.process.stderr:
            self.stderr.append(self.redact(line.rstrip())[:2000])

    def _write(self, value):
        if self.process.poll() is not None:
            raise BridgeError('The Codex process exited. Reconnect to continue.')
        self.process.stdin.write(json.dumps(value, ensure_ascii=False) + '\n')
        self.process.stdin.flush()

    def notify(self, method, params):
        with self.lock:
            self._write(dict(method=method, params=params))

    def respond(self, request_id, result=None, error=None):
        with self.lock:
            self._write(dict(id=request_id, **({'error': error} if error else {'result': result})))

    def call(self, method, params, timeout=30):
        future = Future()
        with self.lock:
            self.sequence += 1
            key = self.sequence
            self.pending[key] = future
            try:
                self._write(dict(id=key, method=method, params=params))
            except Exception:
                self.pending.pop(key, None)
                raise
        try:
            return future.result(timeout=timeout)
        except TimeoutError as error:
            raise BridgeError('Codex timed out. Reconnect to continue.') from error
        finally:
            with self.lock:
                self.pending.pop(key, None)

    def _read(self):
        try:
            for line in self.process.stdout:
                try:
                    message = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if 'method' in message:
                    self.callback(message)
                else:
                    with self.lock:
                        future = self.pending.get(message.get('id'))
                        if future and not future.done():
                            if 'error' in message:
                                future.set_exception(BridgeError(self.redact(message['error'].get('message', 'The Codex request failed.'))))
                            else:
                                future.set_result(message.get('result', {}))
        except (OSError, ValueError):
            pass
        finally:
            with self.lock:
                for future in self.pending.values():
                    if not future.done():
                        future.set_exception(BridgeError('Codex disconnected.'))
            self.callback({'method': 'bridge/disconnected', 'params': {}})

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)
        for stream in (self.process.stdin, self.process.stdout, self.process.stderr):
            stream.close()


class CodexBridge:
    harness = 'codex'
    profile_name = None

    def __init__(self, project, config_path, runtime, prompt_path=None, workflow=None, *, job_id=None,
                 native_home=None, private_paths=()):
        self.project, self.config_path, self.runtime = Path(project).resolve(), Path(config_path).resolve(), Path(runtime).resolve()
        self.prompt_path = Path(prompt_path or Path(__file__).with_name('assistant.system.md')).resolve()
        self.native_home = Path(native_home).resolve() if native_home is not None else self.runtime / 'home'
        self.private_paths = [Path(path).resolve() for path in private_paths]
        self.condition = threading.Condition(threading.RLock())
        self.operation = threading.Lock()
        self.events = deque(maxlen=2048)
        self.cursor = 0
        self.rpc = None
        self.secret = ''
        self.identity = None
        self.thread_id = None
        self.native_thread_pending = False
        self.strict_native_thread = False
        self.native_turn_receipts = {}
        self.active_turn = None
        self.status = 'disconnected'
        self.error = ''
        self.model = ''
        self.messages = []
        self._assistant_buffers = {}
        self._turn_message_start = 0
        self._archive_request = None
        self._meter = None
        self._archive_started = None
        self._archive_usage = None
        self.closed = False
        self.workflow = workflow
        self.turn_context = {}
        self.toolset_version = 0
        self.toolset_digest = None
        self.tool_history_seed = ''
        self.job_id = job_id
        self.state_path = (self.runtime / 'records' / job_id / 'conversation.json'
                           if job_id else self.runtime / 'conversation.json')
        if self.state_path.is_file():
            saved = json.loads(self.state_path.read_text(encoding='utf-8'))
            self.identity = saved.get('identity')
            self.thread_id = saved.get('thread_id')
            self.native_thread_pending = saved.get('native_thread_pending', False)
            self.strict_native_thread = saved.get('strict_native_thread', False)
            self.native_turn_receipts = saved.get('native_turn_receipts', {})
            self.messages = saved.get('messages', []) if job_id else saved.get('messages', [])[-200:]
            self.toolset_version = saved.get('toolset_version', 0)
            self.toolset_digest = saved.get('toolset_digest')
            self.tool_history_seed = saved.get('tool_history_seed', '')
            for message in self.messages:
                if message.get('role') == 'assistant':
                    message['text'] = answer_text(message.get('text', ''))
                if message.get('status') == 'streaming':
                    message['status'] = 'interrupted'
                    message['turn_status'] = 'interrupted'

    def redact(self, value):
        text = str(value)
        return text.replace(self.secret, '[REDACTED]') if self.secret else text

    def _config(self):
        if not self.config_path.is_file():
            raise BridgeError(f'Complete the shared model configuration {self.config_path}.')
        try:
            config = tomllib.loads(self.config_path.read_text(encoding='utf-8-sig'))
        except (ValueError, OSError) as error:
            raise BridgeError(f'Shared model configuration {self.config_path.name} has an invalid format.') from error
        if isinstance(config.get('model'), list):
            from .model_catalog import model_names
            try:
                config['model'] = model_names(config['model'])[0]
            except ValueError as error:
                raise BridgeError(f'{self.config_path.name} has an invalid model list.') from error
        required = ('base_url', 'api_key', 'model')
        missing = [key for key in required if not isinstance(config.get(key), str) or not config[key].strip()]
        if missing:
            raise BridgeError(f'Complete {self.config_path.name}: ' + ', '.join(missing))
        parsed = urlsplit(config['base_url'].strip())
        if (parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment or parsed.path.rstrip('/').endswith(('/responses', '/chat/completions'))):
            raise BridgeError('Set base_url to the API base address, such as https://provider/v1.')
        config['base_url'] = config['base_url'].strip().rstrip('/')
        config['model'] = config['model'].strip()
        config['api_key'] = config['api_key'].strip()
        if '\n' in config['api_key'] or '\r' in config['api_key']:
            raise BridgeError('Remove the line break from api_key.')
        model_options(config)
        return config

    def snapshot(self):
        with self.condition:
            try:
                config = self._config()
                configured, config_error = True, ''
            except BridgeError as error:
                configured, config_error = False, str(error)
                config = {}
            return dict(cursor=self.cursor, status=self.status, configured=configured,
                connected=self.rpc is not None and self.rpc.process.poll() is None and self.status in ('ready', 'running'),
                model=self.model or config.get('model', ''), thread_id=self.thread_id,
                job_id=self.job_id, error=self.error or config_error,
                messages=[dict(message) for message in self.messages])

    def _emit(self, kind, **payload):
        self.cursor += 1
        self.events.append(dict(id=self.cursor, type=kind, **payload))
        self.condition.notify_all()

    def _state(self):
        self._emit('state', status=self.status, model=self.model, thread_id=self.thread_id, error=self.error)

    def _saved_state(self):
        value = dict(identity=self.identity, thread_id=self.thread_id,
            native_thread_pending=self.native_thread_pending,
            job_id=self.job_id, toolset_version=self.toolset_version,
            toolset_digest=self.toolset_digest, tool_history_seed=self.tool_history_seed,
            messages=self.messages if self.job_id else self.messages[-200:], turn_context=self.turn_context)
        if self.strict_native_thread:
            value.update(strict_native_thread=True, native_turn_receipts=self.native_turn_receipts)
        return value

    def _save(self):
        write_private(self.state_path, self._saved_state())

    def instructions(self):
        try:
            prompt = self.prompt_path.read_text(encoding='utf-8-sig').strip()
        except (OSError, UnicodeError) as error:
            raise BridgeError('The assistant system instructions could not be read.') from error
        if not prompt:
            raise BridgeError('The assistant system instructions are empty.')
        identity = dict(harness=self.harness, model=self.model, profile=self.profile_name)
        text = (prompt + '\n\nExecution identity for this turn (provided by the backend)\n<workbench_identity>\n'
                + json.dumps(identity, ensure_ascii=False) + '\n</workbench_identity>\n'
                + f'\nCurrent project directory: {self.project}\n'
                f'Project Python interpreter used by the current backend: {sys.executable}\n')
        if any(t['name']=='workbench_context' for t in self._tool_definitions()):
            text += '\nUse workbench_context to read paginated rules and Run context for this turn; history is background only.'
        return text

    def _runtime_config(self, config, executable):
        home = self.native_home
        home.mkdir(parents=True, exist_ok=True, mode=0o700)
        # Strictly separate the provider and session store from the user's Codex login/config.
        quote = lambda value: json.dumps(str(value), ensure_ascii=False)
        options = ''.join(f'{key} = {json.dumps(value)}\n' for key, value in model_options(config).items())
        candidates = dict.fromkeys(path for path in [self.project / 'config/harness', self.config_path,
                                                    self.project / 'frontend/.cache', self.project / 'backend/.cache',
                                                    self.runtime, self.native_home, *self.private_paths]
                                   if path.exists())
        # Nested deny mounts cannot be created underneath an already read-only
        # parent in the native Linux sandbox. The parent covers its descendants.
        denied = [path for path in candidates if not any(parent in candidates for parent in path.parents)]
        denials = '\n'.join(f'{quote(path)} = "deny"' for path in denied)
        text = f'''model = {quote(config['model'])}
{options}model_provider = "vic_custom"
approval_policy = "never"
default_permissions = "vic_readonly"
web_search = "disabled"
allow_login_shell = false
project_root_markers = []

[model_providers.vic_custom]
name = "VIC custom API"
base_url = {quote(config['base_url'])}
env_key = "VIC_CODEX_API_KEY"
wire_api = "responses"
requires_openai_auth = false
supports_websockets = false
request_max_retries = 0
stream_max_retries = 0
stream_idle_timeout_ms = 120000

[permissions.vic_readonly.filesystem]
":minimal" = "read"
{quote(executable)} = "read"
{quote(self.project)} = "read"
{denials}

[permissions.vic_readonly.network]
enabled = false

[shell_environment_policy]
inherit = "none"
set = {{ PATH = "/usr/bin:/bin", LANG = "C.UTF-8" }}

[analytics]
enabled = false
'''
        path = home / 'config.toml'
        path.write_text(text, encoding='utf-8')
        path.chmod(0o600)
        return home

    def connect(self, new=False, *, strict_resume=False, expected_thread_id=None):
        if (self.strict_native_thread or expected_thread_id is not None) and not strict_resume:
            raise BridgeError('A native-trial session requires explicit verification of its thread binding.')
        if strict_resume and (new or not self.job_id or (expected_thread_id is not None
                and (not isinstance(expected_thread_id, str) or not expected_thread_id.strip()))):
            raise BridgeError('A native trial requires an independent record and a valid original-thread binding.')
        if new and self.job_id:
            raise BridgeError('This record already has a conversation. Create a new session for a separate conversation.')
        with self.operation:
            with self.condition:
                if self.status == 'running':
                    raise BridgeError('Stop the current response first.')
                self.status, self.error = 'connecting', ''
                self._state()
            old = self.rpc
            self.rpc = None
            if old:
                old.close()
            try:
                config = self._config()
                self.secret, self.model = config['api_key'], config['model']
                executable = discover_codex(config.get('codex_executable', ''))
                identity = hashlib.sha256(json.dumps([config['base_url'], config['model']]).encode()).hexdigest()
                # Native app-server registers dynamic tools at thread/start only.
                # Legacy version 1 means the default basin tools; keep those threads.
                from .tool_contracts import TOOLS
                digest = lambda tools: hashlib.sha256(json.dumps(
                    tools, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()
                current_tools = self._tool_definitions()
                previous_digest = self.toolset_digest or digest(TOOLS if self.toolset_version == 1 else [])
                current_digest = digest(current_tools)
                tools_changed = previous_digest != current_digest
                reset = new or (not self.job_id and self.identity and self.identity != identity)
                if strict_resume:
                    if expected_thread_id is None:
                        if (self.state_path.exists() or self.thread_id or self.messages or
                                next((self.native_home / 'sessions').rglob('rollout-*.jsonl'), None)):
                            raise BridgeError('Creating the first native-trial thread requires a new session and a new native-record directory.')
                    else:
                        saved = json.loads(self.state_path.read_text(encoding='utf-8'))
                        if (not self.strict_native_thread or saved.get('job_id') != self.job_id or
                                self.thread_id != expected_thread_id or saved.get('thread_id') != expected_thread_id or
                                self.identity != identity or self.toolset_digest != current_digest or self.tool_history_seed or
                                (hasattr(self, 'signature') and saved.get('selection_digest') != self.signature)):
                            raise BridgeError('The native-trial thread, model configuration or tool contract differs from the frozen record.')
                    self.strict_native_thread = True
                elif reset or tools_changed:
                    if self.thread_id:
                        write_private(self.runtime / 'history' / f'{uuid.uuid4().hex}.json',
                                      dict(thread_id=self.thread_id, messages=self.messages))
                    self.thread_id = None
                    if reset:
                        self.messages, self.tool_history_seed = [], ''
                    else:
                        history, size = [], 0
                        for item in reversed(self.messages):
                            if item.get('role') not in ('user', 'assistant') or not item.get('text'):
                                continue
                            size += len(item['text'])
                            if size > 64000:
                                break
                            history.append({'role': item['role'], 'text': item['text']})
                        self.tool_history_seed = json.dumps(list(reversed(history)), ensure_ascii=False)
                self.toolset_version = 1 if self.workflow is not None else 0
                self.toolset_digest = current_digest
                self.identity = identity
                home = self._runtime_config(config, executable)
                allowed = ('PATH', 'HOME', 'USER', 'LANG', 'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'NO_PROXY',
                           'http_proxy', 'https_proxy', 'all_proxy', 'no_proxy', 'SSL_CERT_FILE', 'SSL_CERT_DIR')
                env = {key: os.environ[key] for key in allowed if key in os.environ}
                env.update(CODEX_HOME=str(home), VIC_CODEX_API_KEY=self.secret, RUST_LOG='error')
                self.rpc = AppServer([executable, 'app-server', '--listen', 'stdio://'],
                                     str(home), env, self._event, self.redact)
                self.rpc.call('initialize', dict(clientInfo=dict(name='vic_basin_workbench', title='VIC5–RVIC', version='0.1.0'),
                    capabilities=dict(experimentalApi=True)))
                self.rpc.notify('initialized', {})
                params = dict(model=self.model, modelProvider='vic_custom', cwd=str(self.project),
                    approvalPolicy='never', permissions='vic_readonly',
                    developerInstructions=self.instructions())
                # Apply updated options to resumed threads as well as newly started ones.
                params['config'] = model_options(config)
                started_thread = False
                if self.thread_id:
                    try:
                        response = self.rpc.call('thread/resume', dict(params, threadId=self.thread_id))
                    except BridgeError as error:
                        if strict_resume or 'no rollout found for thread id' not in str(error):
                            raise
                        if self.messages and not self.native_thread_pending:
                            raise BridgeError('The local session record is unavailable. Your messages have been retained. Create a new session.') from error
                        # app-server persists an empty thread only after its first turn.
                        # There is no conversation to recover until then; create a fresh thread.
                        response = self.rpc.call('thread/start', self._start_params(params))
                        started_thread = True
                else:
                    if strict_resume:
                        # Record thread-creation intent first; reconcile if the process is lost before the RPC acknowledgement.
                        self._save()
                    response = self.rpc.call('thread/start', self._start_params(params))
                    started_thread = True
                with self.condition:
                    received_id = response['thread']['id']
                    if strict_resume and (not isinstance(received_id, str) or not received_id or
                            (expected_thread_id is not None and received_id != expected_thread_id)):
                        raise BridgeError("The thread returned by Codex does not match this trial's binding.")
                    self.thread_id = received_id
                    if started_thread:
                        self.native_thread_pending = True
                    self.status, self.error = 'ready', ''
                    self._save()
                    self._emit('snapshot', snapshot=self.snapshot())
                return self.snapshot()
            except Exception as error:
                rpc, self.rpc = self.rpc, None
                if rpc:
                    rpc.close()
                with self.condition:
                    self.status, self.error = 'disconnected', self.redact(error)
                    self._state()
                raise BridgeError(self.error) from error

    def _start_params(self, params):
        if self.workflow:
            return dict(params, dynamicTools=self._tool_definitions())
        return params

    def _tool_definitions(self):
        from .tool_contracts import TOOLS
        return getattr(self.workflow, 'tools', TOOLS) if self.workflow is not None else []

    def _request_message(self, text):
        message = dict(id=uuid.uuid4().hex, role='user', text=text, status='completed')
        if self.turn_context.get('_native_terminal_delivery'):
            message.update(role='system', origin='automatic_delivery')
        if self.strict_native_thread:
            message['native_turn_key'] = self.turn_context['_native_turn_key']
        return message

    def _begin_archive_turn(self, message):
        from .turn_telemetry import TurnMeter
        session = self.job_id or self.thread_id or 'standalone'
        root = getattr(self.workflow, 'telemetry_root', self.runtime / 'session-telemetry')
        try:
            self._meter = TurnMeter(root, session, message['id'], self.harness, self.model, self.thread_id, self.native_home)
        except (OSError, ValueError) as error:
            self._meter = None
            self._emit('activity', text='Runtime telemetry for the current turn cannot be written yet: ' + self.redact(error))
        if callable(getattr(self.workflow, 'archive_turn', None)):
            self._archive_request = dict(message, text=self.redact(message['text']))
            self._archive_started = time.time()
            self._archive_usage = None

    def _record_native_turn(self, turn_id):
        # turn/started may precede the turn/start RPC response; both must identify the same native turn.
        key = self.turn_context['_native_turn_key']
        receipt = dict(thread_id=self.thread_id, turn_id=turn_id)
        existing = self.native_turn_receipts.get(key)
        if (not isinstance(turn_id, str) or not turn_id or (existing is not None and existing != receipt)
                or any(other != key and binding == receipt for other, binding in self.native_turn_receipts.items())):
            raise BridgeError('The native trial received an inconsistent turn identifier.')
        if existing is None:
            self.native_turn_receipts[key] = receipt
            self._save()

    def _archive_tool_context(self, context):
        # Send this request only to the in-process tool dispatcher, never to the model or conversation context.
        if self._archive_request is not None:
            context['_task_archive_request'] = dict(self._archive_request)
        return context

    def _finish_archive_turn(self, state, turn_id=None, events=None):
        meter, self._meter = self._meter, None
        if meter is not None:
            try:
                targets = getattr(self.workflow, 'telemetry_bindings', None)
                bindings = targets(meter.record['request_id'], self.turn_context) if callable(targets) else []
                meter.finish(state, turn_id, bindings)
            except (OSError, ValueError, KeyError) as error:
                self.error += ' runtime telemetry archival failed: ' + self.redact(error)
        trigger, self._archive_request = self._archive_request, None
        if trigger is None:
            return
        fields = ('id', 'role', 'text', 'status', 'turn_id', 'turn_status', 'phase', 'output_error')
        replies = [{key: message[key] for key in fields if key in message}
                   for message in self.messages[self._turn_message_start:] if message['role'] == 'assistant']
        data = dict(status=state, turn_id=turn_id, harness=getattr(self, 'harness', 'codex'),
                    model=self.model, started=self._archive_started, finished=time.time(), error=self.error)
        if self._archive_usage is not None:
            data['codex_last_usage'] = self._archive_usage
        try:
            self.workflow.archive_turn(trigger, replies, data, events)
        except (OSError, ValueError, KeyError) as error:
            message = 'Task conversation archival failed; the original session was retained: ' + self.redact(error)
            self.error = f'{self.error}; {message}' if self.error else message

    def send(self, text, context=None):
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= 16000:
            raise BridgeError('Enter a message between 1 and 16,000 characters.')
        with self.operation:
            with self.condition:
                if self.status != 'ready' or not self.rpc:
                    raise BridgeError('Connect to Codex or wait for the current response to finish.')
                if self.strict_native_thread:
                    key = (context or {}).get('_native_turn_key')
                    if (not isinstance(key, str) or not key or key in self.native_turn_receipts or
                            any(message.get('native_turn_key') == key for message in self.messages)):
                        raise BridgeError('A native trial requires a unique turn key that has not been submitted.')
                self.status, self.error, self.active_turn = 'running', '', None
                self.turn_context = json.loads(json.dumps(context or {}))
                self.turn_context['_workbench_rules'] = self.instructions()
                self.turn_context['_chat_upgrade_history'] = self.tool_history_seed
                self._assistant_buffers.clear()
                self._turn_message_start = len(self.messages)
                message = self._request_message(text.strip())
                self.messages.append(message)
                self._begin_archive_turn(message)
                # Once a turn is attempted, a missing native rollout is ambiguous;
                # do not silently recreate it and risk losing or replaying work.
                self.native_thread_pending = False
                self._emit('message', message=message)
                self._state()
                self._save()
            try:
                params = dict(threadId=self.thread_id, input=[dict(type='text', text=text.strip())],
                              approvalPolicy='never', permissions='vic_readonly')
                # Resuming a native thread retains its original developer instructions.
                # Supply the current trusted workbench contract without replacing its history.
                if any(t['name']=='workbench_context' for t in self._tool_definitions()):
                    hint=dict(harness=self.harness,model=self.model,profile=self.profile_name,
                              job_id=self.turn_context.get('job_id'),
                              comid=self.turn_context.get('basin',{}).get('comid',self.turn_context.get('selected_comid')),
                              run_id=self.turn_context.get('run_context',{}).get('matched_run_id'),
                              read='Read workbench_context(section=rules) first; read run when current values are needed. History is background only.')
                    params['additionalContext']={'workbench':dict(kind='application',value=json.dumps(hint,ensure_ascii=False))}
                else:
                    params['additionalContext']={'workbench_instructions':dict(kind='application',value=self.instructions())}
                    visible={k:v for k,v in self.turn_context.items() if not k.startswith('_')}
                    if visible:
                        params['additionalContext']['basin']=dict(kind='application',value=json.dumps(visible,ensure_ascii=False))
                params['additionalContext']['reply_language'] = dict(
                    kind='application', value=reply_language_guidance(self.turn_context))
                result = self.rpc.call('turn/start', params)
                with self.condition:
                    if self.strict_native_thread:
                        self._record_native_turn(result['turn']['id'])
                    if self.status == 'running':
                        self.active_turn = result['turn']['id']
                if self.turn_context.get('_native_turn_key'):
                    return {'accepted': True, 'codex_thread_id': self.thread_id, 'codex_turn_id': result['turn']['id']}
                return {'accepted': True}
            except Exception as error:
                with self.condition:
                    self.status, self.error = 'ready', self.redact(error)
                    self._finish_archive_turn('failed')
                    self._state()
                    self._save()
                raise BridgeError(self.error) from error

    def interrupt(self):
        with self.operation:
            with self.condition:
                rpc, turn = self.rpc, self.active_turn
            if rpc and turn:
                try:
                    rpc.call('turn/interrupt', dict(threadId=self.thread_id, turnId=turn))
                except BridgeError as error:
                    # Completion can race with the user's stop click.
                    if 'no active turn to interrupt' not in str(error):
                        raise
        return {'interrupted': bool(rpc and turn)}

    def _assistant_message(self, item_id, params, item=None):
        message = next((value for value in self.messages if value['id'] == item_id), None)
        if message is None:
            message = dict(id=item_id, role='assistant', text='', status='streaming')
            self.messages.append(message)
        phase = (item or {}).get('phase')
        if phase in ('commentary', 'partial_answer', 'final_answer'):
            message['phase'] = phase
        turn_id = params.get('turnId') or self.active_turn
        if turn_id:
            message['turn_id'] = turn_id
        return message

    def _event(self, event):
        method, params = event['method'], event.get('params', {})
        if 'id' in event:
            # No RPC passthrough or approval endpoint is exposed to the browser.
            if method == 'item/tool/call' and self.workflow:
                rpc = self.rpc
                with self.condition:
                    context = self._archive_tool_context(json.loads(json.dumps(self.turn_context)))
                    valid = self.status == 'running' and params.get('threadId') == self.thread_id
                    valid = valid and (self.active_turn is None or params.get('turnId') == self.active_turn)
                    if self.strict_native_thread:
                        valid = valid and bool(self.active_turn) and params.get('turnId') == self.active_turn
                    if context.get('_native_turn_key') and valid:
                        context.update(_native_thread_id=params['threadId'], _native_turn_id=params['turnId'])
                    meter = self._meter if valid else None
                def answer():
                    started = time.monotonic()
                    value = None
                    try:
                        if not valid:
                            raise BridgeError('The tool request belongs to a different conversation turn.')
                        arguments = params.get('arguments', {})
                        if meter is None:
                            value = self.workflow.call(params['tool'], arguments, context)
                        else:
                            value = meter.call_workflow(self.workflow, params['tool'], arguments, context)
                        result = dict(success=True, contentItems=[dict(type='inputText', text=json.dumps(value, ensure_ascii=False))])
                    except Exception as error:
                        result = dict(success=False, contentItems=[dict(type='inputText', text=self.redact(error))])
                    if meter is not None:
                        with self.condition:
                            meter.tool_call('rpc:' + str(event['id']), params['tool'], started, value, not result['success'])
                    try:
                        rpc.respond(event['id'], result)
                    except (BridgeError, OSError, ValueError):
                        pass
                threading.Thread(target=answer, daemon=True, name='basin-workflow-tool').start()
                return
            elif method in ('item/commandExecution/requestApproval', 'item/fileChange/requestApproval'):
                result = {'decision': 'decline'}
            elif method == 'item/permissions/requestApproval':
                result = {'permissions': {}, 'scope': 'turn'}
            elif method == 'item/tool/requestUserInput':
                result = {'answers': {}}
            else:
                if self.rpc:
                    self.rpc.respond(event['id'], error={'code': -32601, 'message': 'Unsupported client request'})
                return
            if self.rpc:
                self.rpc.respond(event['id'], result)
            return
        with self.condition:
            if method == 'bridge/disconnected':
                if self.rpc and self.rpc.process.poll() is not None:
                    was_running = self.status == 'running'
                    self.status, self.error = 'disconnected', 'Codex disconnected. Reconnect to continue.'
                    for message in self.messages:
                        if message.get('status') == 'streaming':
                            message['status'] = 'interrupted'
                    if was_running:
                        for message in self.messages[self._turn_message_start:]:
                            if message.get('role') == 'assistant':
                                message['turn_status'] = 'interrupted'
                                self._emit('message', message=dict(message))
                    if was_running:
                        self._finish_archive_turn('interrupted', self.active_turn)
                    self._save()
                    self._state()
                return
            if params.get('threadId') != self.thread_id:
                return
            if self.strict_native_thread:
                if self.status != 'running':
                    return
                if method == 'turn/started':
                    self._record_native_turn(params['turn']['id'])
                elif method == 'turn/completed' or params.get('turnId'):
                    event_turn = params['turn']['id'] if method == 'turn/completed' else params['turnId']
                    if not self.active_turn or event_turn != self.active_turn:
                        return
            if (method in ('item/started', 'item/completed') and self._meter is not None
                    and self.active_turn and params.get('turnId') == self.active_turn):
                self._meter.native_item(self.project, params['item'], method == 'item/completed')
            if method == 'turn/started':
                self.active_turn = params['turn']['id']
                self._turn_message_start = len(self.messages)
            elif method == 'thread/tokenUsage/updated':
                usage = params.get('tokenUsage')
                last = usage.get('last') if isinstance(usage, dict) else None
                if (self._meter is not None and self.active_turn and params.get('turnId') == self.active_turn
                        and isinstance(usage, dict)):
                    self._meter.provider('codex.tokenUsage.last', 'response', last)
                    self._meter.provider('codex.tokenUsage.total', 'thread', usage.get('total'))
                if (self._archive_request is not None and self.active_turn
                        and params.get('turnId') == self.active_turn and isinstance(last, dict)):
                    self._archive_usage = {key: value for key, value in last.items()
                                           if type(value) is int and value >= 0}
            elif method == 'item/started' and params['item']['type'] == 'agentMessage':
                item = params['item']
                message = self._assistant_message(item['id'], params, item)
                self._emit('message', message=dict(message))
            elif method == 'item/agentMessage/delta':
                known = any(item['id'] == params['itemId'] for item in self.messages)
                message = self._assistant_message(params['itemId'], params)
                if not known:
                    self._emit('message', message=dict(message))
                raw = self._assistant_buffers.get(message['id'], '') + self.redact(params['delta'])
                self._assistant_buffers[message['id']] = raw
                visible = answer_text(raw, streaming=True)
                previous = message['text']
                message['text'] = visible
                if visible != previous:
                    if visible.startswith(previous):
                        self._emit('delta', message_id=message['id'], text=visible[len(previous):])
                    else:
                        self._emit('message', message=dict(message))
            elif method == 'item/completed' and params['item']['type'] == 'agentMessage':
                item = params['item']
                message = self._assistant_message(item['id'], params, item)
                self._assistant_buffers.pop(item['id'], None)
                message.update(text=answer_text(self.redact(item['text'])), status='completed')
                self._emit('message', message=dict(message))
            elif method in ('item/started', 'item/completed') and params['item']['type'] == 'commandExecution':
                observe = getattr(self.workflow, 'observe_codex_command', None)
                if (method == 'item/completed' and callable(observe) and params.get('turnId')
                        and params['turnId'] == self.active_turn):
                    observe(self.thread_id, params['turnId'], params['item'])
                self._emit('activity', text='Reading project files or calculating...' if method == 'item/started' else '')
            elif method in ('item/started', 'item/completed') and params['item']['type'] == 'dynamicToolCall':
                self._emit('activity', text='Calling the basin workflow...' if method == 'item/started' else '')
            elif method == 'turn/completed':
                turn = params['turn']
                replies = [m for m in self.messages[self._turn_message_start:]
                           if m.get('role') == 'assistant' and m.get('text', '').strip()]
                if turn['status'] == 'completed' and replies and invalid_tool_reply(replies[-1]['text']):
                    turn = dict(turn, status='failed', error={'message': TOOL_TEXT_ERROR})
                    replies[-1].update(status='failed', phase='commentary', output_error='invalid_tool_text')
                self.active_turn, self.status = None, 'ready'
                for message in self.messages[self._turn_message_start:]:
                    if message.get('role') != 'assistant':
                        continue
                    message['turn_status'] = turn['status']
                    if message.get('status') == 'streaming':
                        message['status'] = turn['status']
                    self._emit('message', message=dict(message))
                error = turn.get('error') or {}
                self.error = self.redact(error.get('message', ''))
                self._assistant_buffers.clear()
                if turn['status'] == 'completed' and not self.error and not any(
                        message.get('role') == 'assistant' and message.get('text', '').strip()
                        for message in self.messages[self._turn_message_start:]):
                    self.error = 'The model returned no displayable response. Try again.'
                if turn['status'] == 'interrupted':
                    self._emit('activity', text='Stopped')
                elif turn['status'] == 'failed' and not self.error:
                    self.error = 'The API request failed. Check the URL, API key, model and Responses API support.'
                else:
                    self._emit('activity', text='')
                self._finish_archive_turn(turn['status'], turn.get('id'))
                if not self.job_id:
                    self.messages = self.messages[-200:]
                self._save()
                self._state()

    def wait_events(self, after, timeout=15):
        with self.condition:
            if after > self.cursor or (self.events and after < self.events[0]['id'] - 1):
                return [dict(id=self.cursor, type='snapshot', snapshot=self.snapshot())]
            if after >= self.cursor and not self.closed:
                self.condition.wait(timeout)
            return [event for event in self.events if event['id'] > after]

    def close(self):
        self.closed = True
        rpc, self.rpc = self.rpc, None
        if rpc:
            rpc.close()
        with self.condition:
            self.condition.notify_all()
