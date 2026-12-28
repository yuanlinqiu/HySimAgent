"""Noninteractive chat harnesses exposing only the workbench's bounded MCP tools."""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

from .harness_adapters import _ENVIRONMENT, discover, validate_profile


TOOLS = ('basin_simulation_plan', 'basin_simulation_start', 'basin_simulation_status', 'project_read_file')
# These IDs are the model-facing tool rows in the official dsh-base composition.
# Keep the executor and tool registry; remove unrestricted filesystem, process,
# delegation, web, and workflow tools before adding the workbench MCP connection.
DSH_DISABLED = (
    'tool-plugin-manager', 'tool-working-directory', 'tool-bash', 'tool-pwsh',
    'tool-jobs', 'tool-fs', 'tool-fs-search', 'tool-skill', 'tool-subagent-list-agents',
    'tool-subagent-control', 'tool-subagent', 'tool-subagent-fork', 'tool-workflow',
    'tool-todo', 'tool-goal', 'tool-web', 'mcp-resources', 'agent-instructions',
    'skill-filesystem', 'plugin-manager', 'session-title-llm', 'plan-mode',
)


def _write(path, text):
    # No credentials are stored here. O_EXCL also prevents reusing a turn's
    # configuration when its native process might still be running.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as stream:
        stream.write(text)


def _json(path, value):
    _write(path, json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def prepare_chat(profile, project, attempt_dir, prompt, broker, python, *, native_workspace=None, resume_session_id=None):
    """Prepare one turn; no provider key or broker token is written to a file."""
    validate_profile(profile)
    harness = profile['harness']
    if harness not in ('codex', 'claude', 'opencode', 'deepseek'):
        raise ValueError('This chat adapter requires claude, opencode or deepseek')
    executable = discover(profile)
    project, attempt = Path(project).resolve(), Path(attempt_dir).resolve()
    python = Path(python).absolute()
    workspace = Path(native_workspace).resolve() if native_workspace is not None else attempt
    if native_workspace is not None:
        workspace.mkdir(parents=True, exist_ok=True, mode=0o700)
    if resume_session_id is not None and (not isinstance(resume_session_id, str) or not resume_session_id.strip()):
        raise ValueError('Native resume requires an exact session ID')
    socket_path = str(broker.socket_path)
    if not project.is_dir() or not attempt.is_dir() or not python.is_file():
        raise ValueError('Project, chat attempt and Python interpreter must exist')
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError('Chat prompt is empty')
    if not isinstance(broker.token, str) or not broker.token:
        raise ValueError('A private chat tool token is required')
    from .codex_expert import EXPERT_TOOLS
    tool_names = tuple(tool['name'] for tool in broker.tools)
    expert_mode = 'expert_read' in tool_names and set(tool_names) <= EXPERT_TOOLS
    key = profile['api_key']
    env = {name: value for name, value in os.environ.items() if name in _ENVIRONMENT}
    env.update(VIC_HARNESS_API_KEY=key, VIC_CHAT_TOOL_TOKEN=broker.token,
               PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1')
    cache_root = Path(profile.get('cache_root') or attempt / 'cache')
    if not cache_root.is_absolute():
        raise ValueError('Chat cache_root must be an absolute path')
    env['XDG_CACHE_HOME'] = str(cache_root / harness)
    # Each harness starts the same stdio proxy. It does not receive model keys;
    # authorization to call the live parent is bound to this one turn's token.
    proxy = ['/usr/bin/env', '-u', 'VIC_HARNESS_API_KEY', '-u', 'ANTHROPIC_API_KEY',
             str(python), '-B', str(Path(__file__).with_name('chat_mcp.py')), '--socket', socket_path]
    model, endpoint = profile['model'].strip(), profile['base_url'].rstrip('/')
    if harness == 'codex':
        # An isolated expert turn: no shell, delegation, browser or inherited hooks.
        home = attempt / 'codex-home'
        home.mkdir()
        config = ['model = ' + json.dumps(model), 'model_provider = "vic_expert"',
                  'approval_policy = "never"', 'web_search = "disabled"', 'allow_login_shell = false',
                  'project_root_markers = []', 'project_doc_max_bytes = 0', 'sandbox_mode = "read-only"', '[features]', 'shell_tool = false', 'unified_exec = false',
                  'shell_snapshot = false', 'apps = false', 'multi_agent = false', 'multi_agent_v2 = false', 'hooks = false',
                  'goals = false', 'plugins = false', 'skill_search = false', 'code_mode = false', 'code_mode_host = false',
                  'image_generation = false', 'view_image = false', 'browser_use = false', 'computer_use = false',
                  '[model_providers.vic_expert]', 'name = "VIC expert API"', 'base_url = ' + json.dumps(endpoint),
                  'env_key = "VIC_HARNESS_API_KEY"', 'wire_api = "responses"', 'requires_openai_auth = false',
                  'supports_websockets = false', 'request_max_retries = 0', 'stream_max_retries = 0',
                  '[analytics]', 'enabled = false']
        for option, value in profile.get('options', {}).items():
            config.insert(0, option + ' = ' + json.dumps(value))
        _write(home / 'config.toml', '\n'.join(config) + '\n')
        env['CODEX_HOME'] = str(home)
        if not expert_mode:
            raise ValueError('Codex chat adapter only accepts the expert reader')
        argv = [str(python), '-B', str(Path(__file__).with_name('codex_expert.py')),
                '--codex', executable, '--socket', socket_path]
    elif harness == 'claude':
        mcp = {'mcpServers': {'vic': {'command': proxy[0], 'args': proxy[1:]}}}
        config = attempt / 'claude-mcp.json'
        _json(config, mcp)
        env.update(CLAUDE_CONFIG_DIR=str(workspace / 'claude-home'),
                   ANTHROPIC_BASE_URL=endpoint, ANTHROPIC_API_KEY=key,
                   CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC='1')
        argv = [executable, '--bare', '-p', '--output-format', 'stream-json', '--verbose',
                '--model', model, '--tools', '', '--strict-mcp-config', '--mcp-config', str(config),
                '--permission-mode', 'dontAsk', '--allowedTools', *('mcp__vic__' + tool for tool in tool_names)]
    elif harness == 'opencode':
        npm = {'responses': '@ai-sdk/openai', 'anthropic': '@ai-sdk/anthropic',
               'chat_completions': '@ai-sdk/openai-compatible'}[profile['protocol']]
        permission = {'*': 'deny', **{'vic_' + name: 'allow' for name in tool_names}}
        config = {
            'model': 'vic_chat/' + model, 'autoupdate': False,
            'provider': {'vic_chat': {'npm': npm, 'name': 'VIC chat API',
                'options': {'baseURL': endpoint, 'apiKey': '{env:VIC_HARNESS_API_KEY}'},
                'models': {model: {}}}},
            'mcp': {'vic': {'type': 'local', 'command': proxy, 'enabled': True,
                           'environment': {'VIC_CHAT_TOOL_TOKEN': '{env:VIC_CHAT_TOOL_TOKEN}'}}},
            'permission': permission,
        }
        if expert_mode or native_workspace is not None:
            config['small_model'] = 'vic_chat/' + model
        _json(attempt / 'opencode.json', config)
        env.update(OPENCODE_CONFIG_CONTENT=json.dumps(config, ensure_ascii=False),
                   OPENCODE_DISABLE_AUTOUPDATE='true', OPENCODE_DISABLE_PROJECT_CONFIG='true',
                   OPENCODE_DISABLE_EXTERNAL_SKILLS='true', OPENCODE_DISABLE_CLAUDE_CODE='true',
                   XDG_CONFIG_HOME=str(workspace / 'opencode-config'),
                   XDG_DATA_HOME=str(workspace / 'opencode-data'),
                   XDG_STATE_HOME=str(workspace / 'opencode-state'))
        argv = [executable, 'run', '--format', 'json', '--model', 'vic_chat/' + model]
        if expert_mode:
            argv += ['--title', 'VIC expert diagnosis']
    else:
        protocol = {'responses': 'openai-responses', 'anthropic': 'anthropic-messages',
                    'chat_completions': 'openai-completions'}[profile['protocol']]
        patch = [
            {'id': 'llm-pi-ai', 'config': {'providers': {'vic-chat': {
                'apiKeyEnv': 'VIC_HARNESS_API_KEY', 'api': protocol,
                'baseURL': endpoint, 'models': [{'id': model}]}}}},
            {'id': 'agent-default-model', 'config': {'provider': 'vic-chat', 'model': model}},
            {'id': 'sandbox-policy', 'config': {'mode': 'read-only', 'workspaceRoot': str(workspace)}},
            {'id': 'approval', 'config': {'policy': 'never'}},
            {'id': 'permission', 'config': {'defaultPreset': 'workbench', 'presets': {
                'workbench': {'sandbox': 'read-only', 'approval': 'never'}}}},
            *({'id': name, 'disabled': True} for name in DSH_DISABLED),
        ]
        # Cordis patch insertion differs from overriding an inherited row. YAML's
        # !!js expression reads the token at launch after MCP's ambient-env scrub.
        text = '\n'.join('- ' + json.dumps(row, ensure_ascii=False) for row in patch)
        text += ('\n- insert:\n    - id: vic-chat-mcp\n'
                 '      name: "@deepseek-ai/dsh-mcp-client"\n'
                 '      config:\n        serverName: vic\n        transport: stdio\n'
                 f'        command: {json.dumps(proxy[0])}\n'
                 f'        args: {json.dumps(proxy[1:], ensure_ascii=False)}\n'
                 '        env:\n          VIC_CHAT_TOOL_TOKEN: !!js process.env.VIC_CHAT_TOOL_TOKEN\n'
                 '        startupTimeoutMs: 15000\n        failOnStartupError: true\n')
        config = attempt / 'deepseek-chat.patch.yml'
        _write(config, text)
        env.update(DSH_HOME=str(workspace / 'deepseek-home'), DSH_TELEMETRY_DISABLED='1')
        argv = [executable, '--profile', 'headless', '--patch', str(config), '--json', '-']
    if resume_session_id is not None:
        if harness == 'claude': argv += ['--resume', resume_session_id]
        elif harness == 'opencode':
            verify_opencode_session(workspace, resume_session_id)
            argv += ['--session', resume_session_id]
        elif harness == 'deepseek': argv[-1:-1] = ['--session-id', resume_session_id]
        else: raise ValueError('Codex uses its app-server native resume interface')
    return dict(argv=argv, env=env, cwd=str(workspace), stdin=prompt, secrets=[key, broker.token],
                effective_models=({field:config.get(field) for field in ('model','small_model')}
                                  if harness == 'opencode' else {}))


class Events:
    """Normalize native committed text; model reasoning never enters the UI."""
    def __init__(self, harness):
        if harness not in ('codex', 'claude', 'opencode', 'deepseek'):
            raise ValueError('Unsupported native chat event format')
        self.harness = harness
        self.completed = False
        self.error = ''
        self._texts = {}
        self._terminal = False
        self._counter = 0
        self._last_text_id = None
        self._dsh_text_id = None
        self._dsh_reason = None
        self._session_id = None

    def _text(self, identifier, text):
        if not isinstance(text, str) or not text:
            return []
        self._texts[str(identifier)] = text
        self._last_text_id = str(identifier)
        if self.harness == 'opencode' and self._terminal and not self.error:
            self.completed = True
        return [dict(kind='text', id=str(identifier), text=text)]

    def _fail(self, message):
        self.error = str(message or 'Harness returned an error')
        self.completed = False
        return [dict(kind='error', message=self.error)]

    def feed(self, event):
        if not isinstance(event, dict):
            return []
        result = []
        session_id = event.get('sessionID') if self.harness == 'opencode' else None
        if session_id and session_id != self._session_id:
            self._session_id = session_id
            result.append(dict(kind='session', id=session_id))
        return result + self._feed(event)

    def _feed(self, event):
        kind = event.get('type')
        if self.harness == 'codex':
            if kind == 'thread.started':
                return [dict(kind='session', id=event.get('thread_id', ''))]
            if kind == 'item.completed':
                item = event.get('item') or {}
                if item.get('type') == 'agent_message':
                    return self._text(item.get('id', 'final'), item.get('text', ''))
            if kind == 'turn.completed':
                self.completed = bool(self._texts) and not self.error
            if kind in ('error', 'turn.failed'):
                return self._fail(event.get('message') or event.get('error'))
            return []
        if self.harness == 'claude':
            if kind == 'system' and event.get('subtype') == 'init':
                return [dict(kind='session', id=event.get('session_id', ''))]
            if kind == 'assistant':
                if event.get('error'):
                    return self._fail(event['error'])
                message = event.get('message') or {}
                content = message.get('content') or []
                text = ''.join(part.get('text', '') for part in content
                               if isinstance(part, dict) and part.get('type') == 'text')
                identifier = message.get('id') or event.get('uuid') or 'assistant'
                result = self._text(identifier, text)
                if any(isinstance(part, dict) and part.get('type') == 'tool_use' for part in content):
                    result.append(dict(kind='activity', text='Calling the basin workflow...'))
                return result
            if kind == 'result':
                self._terminal = True
                if event.get('is_error') or event.get('subtype') != 'success':
                    return self._fail(event.get('result') or '; '.join(event.get('errors') or []) or event.get('subtype'))
                text = event.get('result', '')
                result = [] if text in self._texts.values() else self._text(self._last_text_id or 'final', text)
                self.completed = bool(self._texts) and not self.error
                return result
            return []
        if self.harness == 'opencode':
            part = event.get('part') or {}
            if kind == 'text':
                return self._text(part.get('id') or part.get('messageID') or 'assistant', part.get('text', ''))
            if kind == 'tool_use':
                return [dict(kind='activity', text='Calling the basin workflow...')]
            if kind == 'error':
                error = event.get('error') or {}
                return self._fail(error.get('message') or (error.get('data') or {}).get('message')
                                  if isinstance(error, dict) else error)
            if kind == 'step_finish':
                self._terminal = part.get('reason') in ('stop', 'end_turn', 'completed')
                self.completed = self._terminal and bool(self._texts) and not self.error
            return []
        if kind == 'session':
            return [dict(kind='session', id=event.get('sessionId', ''))]
        if kind == 'text':
            if self._dsh_text_id is None:
                self._counter += 1
                self._dsh_text_id = 'assistant-' + str(self._counter)
            text = self._texts.get(self._dsh_text_id, '') + event.get('text', '')
            return self._text(self._dsh_text_id, text)
        if kind == 'status' and event.get('phase') == 'step_end':
            self._dsh_text_id = None
            return []
        if kind == 'status' and event.get('phase') == 'turn_end':
            self._dsh_reason = event.get('reason') or {}
            return []
        if kind in ('tool_call', 'tool_result'):
            return [dict(kind='activity', text='Calling the basin workflow...' if kind == 'tool_call' else '')]
        if kind == 'error':
            return self._fail(event.get('message') or event.get('code'))
        if kind == 'final':
            self._terminal = True
            # Released 0.2.1 places the terminal reason on turn_end; newer
            # harnesses may carry it on final as well.
            reason = event.get('reason') or self._dsh_reason or {}
            if reason.get('kind') != 'completed':
                return self._fail(reason.get('message') or reason.get('kind') or 'Missing terminal reason')
            text = event.get('text', '')
            result = [] if text in self._texts.values() else self._text(self._last_text_id or 'final', text)
            self.completed = bool(self._texts) and not self.error
            return result
        return []


class NativeIdentity:
    """Track identities emitted by the native CLI, preserving their exact values."""
    def __init__(self, harness, expected_session=None):
        self.harness, self.expected_session = harness, expected_session
        self.session_id = self.turn_id = None
        self.message_ids = []
        self.turn_id_source = None

    def feed(self, event):
        kind = event.get('type')
        session = (event.get('sessionID') if self.harness == 'opencode' else
                   event.get('session_id') if self.harness == 'claude' else event.get('sessionId'))
        if session is not None:
            if not isinstance(session, str) or not session or self.expected_session not in (None, session):
                raise ValueError('Native CLI session identity differs from the frozen resume identity')
            if self.session_id not in (None, session):
                raise ValueError('Native CLI changed session identity within one invocation')
            self.session_id = session
        if self.harness == 'claude' and kind == 'result':
            self.turn_id, self.turn_id_source = event.get('uuid'), 'claude.result.uuid'
        elif self.harness == 'opencode':
            message = (event.get('part') or {}).get('messageID')
            if message and message not in self.message_ids:
                self.message_ids.append(message)
            if kind == 'step_finish' and (event.get('part') or {}).get('reason') in ('stop', 'end_turn', 'completed'):
                self.turn_id, self.turn_id_source = message, 'opencode.assistant.messageID'
        elif self.harness == 'deepseek' and kind == 'status' and event.get('turn') is not None:
            if self.turn_id is not None and self.turn_id != event['turn']:
                raise ValueError('Native CLI changed turn identity within one invocation')
            self.turn_id, self.turn_id_source = event['turn'], 'deepseek.turn'
        if self.turn_id is not None and (type(self.turn_id) not in (str, int) or self.turn_id == ''):
            raise ValueError('Native CLI emitted an invalid turn identity')

    def receipt(self):
        if not self.session_id or self.turn_id is None:
            raise ValueError('Native CLI did not emit a verifiable session and turn identity')
        return dict(thread_id=self.session_id, session_id=self.session_id, turn_id=self.turn_id,
                    turn_id_source=self.turn_id_source, message_ids=self.message_ids)


def verify_opencode_session(workspace, session_id):
    """OpenCode --session creates unknown IDs, so verify its durable store first."""
    database = Path(workspace) / 'opencode-data/opencode/opencode.db'
    if not database.is_file():
        raise ValueError('OpenCode native session database is missing; refusing a new-session fallback')
    with sqlite3.connect(database.as_uri() + '?mode=ro', uri=True) as connection:
        row = connection.execute('SELECT id FROM session_v2 WHERE id=?', (session_id,)).fetchone()
    if not row:
        raise ValueError('OpenCode resume session does not exist in the fixed workspace')
    return database


def opencode_native_receipt(workspace, identity, prompt):
    """Verify 2.2.6 native message membership by its durable sequence boundaries."""
    receipt = identity.receipt()
    database = verify_opencode_session(workspace, receipt['session_id'])
    identifiers = receipt['message_ids']
    if not identifiers:
        raise ValueError('OpenCode emitted no native assistant message identities')
    with sqlite3.connect(database.as_uri() + '?mode=ro', uri=True) as connection:
        rows = connection.execute('SELECT id,type,seq,data FROM session_message WHERE session_id=? ORDER BY seq',
                                  (receipt['session_id'],)).fetchall()
    by_id = {row[0]: row for row in rows}
    users = [row for row in rows if row[1] == 'user']
    parents = set()
    for identifier in identifiers:
        row = by_id.get(identifier)
        if row is None or row[1] != 'assistant':
            raise ValueError('OpenCode assistant message is absent from the native session store')
        data = json.loads(row[3])
        if not (data.get('time') or {}).get('completed'):
            raise ValueError('OpenCode assistant message has no durable completion')
        preceding = [user for user in users if user[2] < row[2]]
        if not preceding:
            raise ValueError('OpenCode assistant message has no native user turn boundary')
        parents.add(preceding[-1][0])
    if len(parents) != 1:
        raise ValueError('OpenCode invocation mixes assistant messages from different user turns')
    user_id = parents.pop()
    user = by_id[user_id]
    if not users or users[-1][0] != user_id or json.loads(user[3]).get('text','').strip() != prompt.strip():
        raise ValueError('OpenCode native user message differs from this invocation prompt')
    receipt.update(turn_id=user_id,turn_id_source='opencode.user.messageID',user_message_id=user_id,
                   database_path=str(database),database_schema='session_message/v2',parent_verified=True)
    return receipt


OPENCODE_USAGE_FIELDS = ('cost','tokens_input','tokens_output','tokens_reasoning','tokens_cache_read','tokens_cache_write')


def opencode_usage_snapshot(workspace, session_id=None):
    """Read native cumulative counters; a new empty workspace proves a zero baseline."""
    database = Path(workspace) / 'opencode-data/opencode/opencode.db'
    if not database.is_file():
        if session_id is not None:
            raise ValueError('OpenCode native usage store is missing on resume')
        return dict.fromkeys(OPENCODE_USAGE_FIELDS,0) | dict(session_id=None,new_workspace=True,session_count=0)
    with sqlite3.connect(database.as_uri() + '?mode=ro',uri=True) as connection:
        connection.row_factory = sqlite3.Row
        count = connection.execute('SELECT count(*) FROM session_v2').fetchone()[0]
        if session_id is None:
            if count:
                raise ValueError('OpenCode workspace already contains an unbound native session')
            return dict.fromkeys(OPENCODE_USAGE_FIELDS,0) | dict(session_id=None,new_workspace=True,session_count=0)
        row = connection.execute('SELECT id,'+','.join(OPENCODE_USAGE_FIELDS)+
                ',time_updated,time_busy,time_idle,idle_outcome,model FROM session_v2 WHERE id=?',(session_id,)).fetchone()
    if row is None:
        raise ValueError('OpenCode usage session is absent from the native store')
    result = dict(row)
    result['session_id'] = result.pop('id')
    result.update(new_workspace=False,session_count=count)
    if isinstance(result.get('model'),str):
        result['model'] = json.loads(result['model'])
    if any(type(result.get(key)) is not int or result[key] < 0 for key in OPENCODE_USAGE_FIELDS[1:]):
        raise ValueError('OpenCode native token counters are invalid')
    return result


def opencode_usage_proof(before,after,model):
    """A native idle boundary and monotonic counters support this turn's delta."""
    return bool(before and after and before.get('session_count') in (0,1) and after.get('session_count') == 1
                and before.get('session_id') in (None,after.get('session_id'))
                and all(after.get(key,-1) >= before.get(key,0) for key in OPENCODE_USAGE_FIELDS)
                and after.get('idle_outcome') == 'succeeded'
                and type(after.get('time_idle')) is int
                and after['time_idle'] >= (after.get('time_updated') or 0)
                and after['time_idle'] >= (after.get('time_busy') or 0)
                and after.get('model') == {'id':model,'providerID':'vic_chat'})
