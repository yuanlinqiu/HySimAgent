"""Per-turn local tool broker: record-bound workflow calls and bounded source reads."""
from __future__ import annotations

from copy import deepcopy
import json
import math
import os
from pathlib import Path
import secrets
import shutil
import socketserver
import tempfile
import time
import uuid
import threading

from .tool_contracts import TOOLS


MAX_MESSAGE = 1024 * 1024
MAX_FILE = 256 * 1024
TEXT_SUFFIXES = {'.py', '.md', '.json', '.ini', '.toml', '.sh', '.yaml', '.yml', '.txt', '.csv'}
READ_TOOL = dict(name='project_read_file',
    description='Read a bounded text excerpt from project source, documentation or portable examples. '
                'Use a project-relative path; local settings, credentials and runtime products are unavailable.',
    inputSchema=dict(type='object', properties={
        'path': {'type': 'string'},
        'max_chars': {'type': 'integer', 'minimum': 1, 'maximum': 20000},
        'offset': {'type': 'integer', 'minimum': 0, 'maximum': MAX_FILE}},
        required=['path'], additionalProperties=False))
MCP_TOOLS = [{key: deepcopy(value) for key, value in tool.items() if key != 'type'} for tool in TOOLS] + [READ_TOOL]


def allowed_source_parts(parts):
    if not parts or any(part.startswith('.') for part in parts):
        return False
    lower = [part.lower() for part in parts]
    if any('.local.' in part or part.endswith('.local') for part in lower):
        return False
    if any(any(word in part for word in ('credential', 'secret', 'password', 'token', 'auth.json'))
           for part in lower):
        return False
    return not any(part in ('outputs', 'output', 'data', 'logs', 'result', 'results', 'cache',
                            'vendor', 'node_modules', 'build', 'dist', 'sessions', 'archive', 'archives', 'local')
                   for part in lower)


def read_text_excerpt(target, relative, max_chars, offset):
    # The caller validates the path. O_NOFOLLOW blocks links at the final element.
    descriptor = os.open(target, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        import stat
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_FILE:
            raise ValueError('Only small regular text files can be read')
        with os.fdopen(descriptor, 'rb') as stream:
            descriptor = None
            data = stream.read(MAX_FILE + 1)
        if len(data) > MAX_FILE or b'\x00' in data:
            raise ValueError('Only small text files can be read')
        text = data.decode('utf-8-sig')
    finally:
        if descriptor is not None:
            os.close(descriptor)
    return dict(path=str(relative), offset=offset, text=text[offset:offset + max_chars],
                truncated=len(text) > offset + max_chars, total_chars=len(text))


def _loads(text):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('Duplicate JSON key')
            result[key] = value
        return result

    def invalid(value):
        raise ValueError('Non-finite JSON number')

    def number(value):
        result = float(value)
        return result if math.isfinite(result) else invalid(value)

    return json.loads(text, object_pairs_hook=pairs, parse_float=number, parse_constant=invalid)


def _safe_json(value, redact):
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, dict):
        return {redact(str(key)): _safe_json(item, redact) for key, item in value.items()}
    if isinstance(value, list):
        return [_safe_json(item, redact) for item in value]
    return value


def _arguments(definition, arguments):
    schema = definition['inputSchema']
    if not isinstance(arguments, dict) or set(arguments) - set(schema['properties']):
        raise ValueError('Unknown tool arguments')
    if set(schema['required']) - set(arguments):
        raise ValueError('Missing tool arguments')
    for key, value in arguments.items():
        spec = schema['properties'][key]
        if spec['type'] == 'object' and not isinstance(value, dict):
            raise ValueError('Tool argument must be an object')
        if spec['type'] == 'array' and (not isinstance(value, list) or not all(isinstance(x, str) and x for x in value)):
            raise ValueError('Tool argument must be a string array')
        if spec['type'] == 'boolean' and type(value) is not bool:
            raise ValueError('Tool argument must be a boolean')
        if spec['type'] == 'string' and (not isinstance(value, str) or not value):
            raise ValueError('Tool argument must be a nonempty string')
        if spec['type'] == 'integer' and (type(value) is not int or
                value < spec.get('minimum', value) or value > spec.get('maximum', value)):
            raise ValueError('Tool integer argument is outside the accepted range')


class _Server(socketserver.ThreadingUnixStreamServer):
    daemon_threads = True
    block_on_close = False


class _Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(150)
        try:
            line = self.rfile.readline(MAX_MESSAGE + 1)
            if not line or len(line) > MAX_MESSAGE or not line.endswith(b'\n'):
                raise ValueError('Invalid broker request size')
            result = self.server.broker.dispatch(_loads(line))
            response = dict(ok=True, result=result)
        except Exception as error:
            response = dict(ok=False, error=self.server.broker.redact(str(error)))
        try:
            data = json.dumps(response, ensure_ascii=False, allow_nan=False).encode() + b'\n'
            if len(data) > MAX_MESSAGE:
                data = b'{"ok":false,"error":"Tool result exceeds the response limit"}\n'
            self.wfile.write(data)
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError, ValueError):
            pass


class ChatTools:
    """Keep workflow ownership and immutable turn context in the workbench process."""

    def __init__(self, project, runtime, workflow, context, redact=lambda value: value, *, private_files=()):
        self.project = Path(project).resolve()
        self.runtime = Path(runtime).resolve()
        self.private_files = {Path(path).resolve() for path in private_files}
        self.workflow, self.context = workflow, deepcopy(context)
        self.turn_meter = None
        self.redact = redact
        self.token = secrets.token_hex(32)
        self.closed = False
        self.operation = threading.Lock()
        definitions = getattr(workflow, 'tools', TOOLS) if workflow is not None else []
        self.tools = [{key: deepcopy(value) for key, value in tool.items() if key != 'type'}
                      for tool in definitions]
        if not context.get('_native_terminal_delivery'):
            self.tools.append(deepcopy(READ_TOOL))
        self.definitions = {tool['name']: tool for tool in self.tools}
        # Unix-domain paths have a short fixed limit. Only the ephemeral socket
        # lives here; persisted conversation data stays in the registered runtime.
        self.directory = Path(tempfile.mkdtemp(prefix=f'vic-chat-{os.getuid()}-', dir='/tmp'))
        self.directory.chmod(0o700)
        self.socket_path = str(self.directory / 'tools.sock')
        try:
            self.server = _Server(self.socket_path, _Handler)
            os.chmod(self.socket_path, 0o600)
            self.server.broker = self
            self.thread = threading.Thread(target=self.server.serve_forever,
                                           kwargs={'poll_interval': .05}, daemon=True,
                                           name='vic-chat-tools')
            self.thread.start()
        except BaseException:
            shutil.rmtree(self.directory, ignore_errors=True)
            raise

    def dispatch(self, request):
        if not isinstance(request, dict) or set(request) != {'token', 'name', 'arguments'}:
            raise ValueError('Invalid broker request')
        token = request['token']
        if not isinstance(token, str) or not secrets.compare_digest(token.encode(), self.token.encode()):
            raise ValueError('Tool connection is not authorized for this turn')
        if self.closed:
            raise ValueError('This conversation turn has ended')
        name, arguments = request['name'], request['arguments']
        if name == '__tools__' and arguments == {}:
            return deepcopy(self.tools)
        if not isinstance(name, str) or name not in self.definitions:
            raise ValueError('Tool is not available')
        if self.turn_meter is None:
            return self._execute(name, arguments)
        started = time.monotonic()
        value = None
        succeeded = False
        try:
            value = self._execute(name, arguments)
            succeeded = True
            return value
        finally:
            self.turn_meter.tool_call(uuid.uuid4().hex, name, started, value, not succeeded)

    def _execute(self, name, arguments):
        observe = getattr(self.workflow, 'observe_skill_access', None)
        path = arguments.get('path') if isinstance(arguments, dict) else None
        skill_file = (name == 'project_read_file' and isinstance(path, str)
                      and Path(path).parts[:2] == ('.agents', 'skills'))
        with self.operation:
            if self.closed:
                raise ValueError('This conversation turn has ended')
            try:
                _arguments(self.definitions[name], arguments)
            except ValueError as error:
                if callable(observe) and (name == 'project_skill' or skill_file):
                    observe(name, arguments, self.context, error=type(error).__name__)
                raise
            if name == 'project_read_file':
                try:
                    value = self.read_source(**arguments)
                except (OSError, ValueError, RuntimeError) as error:
                    if callable(observe) and skill_file:
                        observe(name, arguments, self.context, error=type(error).__name__)
                    raise
                if callable(observe) and skill_file:
                    observe(name, arguments, self.context, result=value)
            else:
                arguments, context = deepcopy(arguments), deepcopy(self.context)
                if self.turn_meter is None:
                    value = self.workflow.call(name, arguments, context)
                else:
                    value = self.turn_meter.call_workflow(self.workflow, name, arguments, context)
        return _safe_json(value, self.redact)

    @staticmethod
    def _allowed(relative):
        parts = relative.parts
        expert = parts[:3] == ('.agents', 'skills', 'hydrological-knowledge')
        if expert:
            parts = parts[3:]
            if (relative.suffix != '.md' or not parts or
                    (parts not in (('SKILL.md',), ('deployment-context.md',)) and parts[0] != 'references')):
                return False
        if not allowed_source_parts(parts) or relative.suffix.lower() not in TEXT_SUFFIXES:
            return False
        name = parts[-1].lower()
        if parts[0] == 'config' and not ('.example.' in name or '.schema.' in name
                or name in ('readme.md', 'capabilities.json', 'catalog.json')):
            return False
        # Only repository-facing trees or top-level documentation are readable.
        return expert or len(parts) == 1 or parts[0] in ('backend', 'frontend', 'scripts', 'src', 'preprocessing',
                                              'docs', 'config', 'tests')

    def source_paths(self, prefix=''):
        # List filenames only within existing read boundaries; prune private directories without reading file contents.
        paths = []
        for directory, children, files in os.walk(self.project, followlinks=False):
            base = Path(directory)
            children[:] = [name for name in children
                           if not (base/name).is_symlink()
                           and self._allowed((base/name/'README.md').relative_to(self.project))
                           and not (base/name == self.runtime or self.runtime in (base/name).parents)]
            for name in files:
                target = base/name
                relative = target.relative_to(self.project)
                if (str(relative).startswith(prefix) and self._allowed(relative)
                        and target.resolve() not in self.private_files
                        and not target.is_symlink() and target.is_file()
                        and target.stat().st_size <= MAX_FILE
                        and target != self.runtime and self.runtime not in target.parents):
                    paths.append(relative.as_posix())
        return sorted(paths)

    def read_source(self, path, max_chars=20000, offset=0):
        relative = Path(path)
        if relative.is_absolute() or not self._allowed(relative):
            raise ValueError('Only portable project source and documentation can be read')
        target = (self.project / relative).resolve()
        try:
            resolved = target.relative_to(self.project)
        except ValueError:
            raise ValueError('Project reads cannot follow paths outside the project') from None
        if (not self._allowed(resolved) or target in self.private_files
                or (relative.parts[0] == '.agents' and resolved != relative)
                or target == self.runtime or self.runtime in target.parents):
            raise ValueError('Private or runtime files are not readable')
        return read_text_excerpt(target, relative, max_chars, offset)

    def close(self):
        if not self.closed:
            self.closed = True
            self.server.shutdown()
            self.server.server_close()
            self.thread.join(timeout=2)
            shutil.rmtree(self.directory, ignore_errors=True)
