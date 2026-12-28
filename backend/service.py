"""Independent assistant sessions using the same runtime as the web workbench."""
from __future__ import annotations

import fcntl
import os
from pathlib import Path
import re
import uuid

from .chat_bridge import HarnessSession
from .codex_bridge import BridgeError, write_private
from .harness_config import read, shared_config_path
from .turn_telemetry import QUERY, query as read_telemetry


PROJECT = Path(__file__).resolve().parent.parent
_CURRENT_PROFILE = object()


class SessionError(ValueError):
    """An independent session cannot safely be opened or changed."""


class Assistant:
    """Own one independent session; no web service or extraction record is loaded.

    A supplied session_id resumes an existing session. Omit it to create a new
    one. Older sessions with a bound task expose only their recorded messages.
    Close the assistant (or use a with block) to release its process lock.
    """

    def __init__(self, project=PROJECT, *, config=None, shared_config=None,
                 runtime=None, session_id=None):
        self.project = Path(project).resolve()
        self.runtime = Path(runtime or self.project / 'backend/.cache/assistant').resolve()
        self.config = Path(config or self.project / 'config/harness/launcher.local.json').resolve()
        self.shared_config = shared_config_path(self.project, shared_config)
        shared_override = self.shared_config if shared_config is not None else None
        self.session = None
        self._owner = None
        self.task_bound = False
        creating = session_id is None
        if not creating and (not isinstance(session_id, str) or not re.fullmatch(r'[a-f0-9]{32}', session_id)):
            raise SessionError('The session ID must be the 32-character ID of an existing standalone backend session.')
        self.id = uuid.uuid4().hex if creating else session_id
        self.directory = self.runtime / 'records' / self.id
        metadata_path = self.directory / 'session.json'
        if not creating and not metadata_path.is_file():
            raise SessionError('The standalone backend session was not found; this entry point does not read web records.')
        if not creating:
            metadata = read(metadata_path)
            if (not isinstance(metadata, dict) or metadata.get('schema_version') != 1
                    or metadata.get('type') != 'vic-assistant-session' or metadata.get('id') != self.id
                    or metadata.get('project') != str(self.project)):
                raise SessionError('The session metadata is invalid or does not belong to the current project.')
            bound = metadata.get('task')
            if bound is not None:
                if not isinstance(bound, str) or not Path(bound).is_absolute():
                    raise SessionError('The task path bound to this session is invalid.')
                # Legacy conversations are read-only; do not load old tasks, executors or model configurations, or create lock files.
                self.task_bound = True
                return
        self.directory.mkdir(parents=True, exist_ok=not creating, mode=0o700)
        try:
            descriptor = os.open(self.directory / '.owner.lock', os.O_RDWR | os.O_CREAT, 0o600)
            self._owner = os.fdopen(descriptor, 'r+')
            try:
                fcntl.flock(self._owner, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise SessionError('Another backend process has opened this session. Close the original connection first.') from None
            if creating:
                metadata = dict(schema_version=1, type='vic-assistant-session', id=self.id,
                                project=str(self.project), task=None)
                write_private(metadata_path, metadata)
            self.session = HarnessSession(self.project, shared_override, self.runtime, self.config,
                                          workflow=self, job_id=self.id,
                                          native_home=self.runtime / 'native' / self.id)
        except BaseException:
            self.close()
            raise

    tools = [QUERY]

    def call(self, name, arguments, context):
        if name != 'session_telemetry' or context.get('session_id') != self.id:
            raise SessionError('This tool does not belong to the current session.')
        return read_telemetry(self.runtime / 'session-telemetry', self.id, **arguments)

    def require_chat(self):
        if self.task_bound:
            raise SessionError('Sessions bound to legacy tasks only support viewing historical messages.')

    def connect(self, *, profile=_CURRENT_PROFILE):
        self.require_chat()
        if profile is _CURRENT_PROFILE:
            self.session.connect()
        else:
            self.session.connect(profile=profile)
        return self.snapshot()

    def snapshot(self):
        if self.task_bound:
            path = self.directory / 'conversation.json'
            messages = read(path).get('messages', []) if path.is_file() else []
            return dict(session_id=self.id, task_bound=True, status='archived', connected=False,
                        messages=messages)
        state = dict(self.session.snapshot())
        state.pop('job_id', None)
        return dict(state, session_id=self.id, task_bound=False)

    def send(self, text):
        self.require_chat()
        if self.session.status in ('running', 'connecting'):
            raise BridgeError('Wait for the current response to finish.')
        state = self.session.snapshot()
        if not state['connected'] or state.get('configuration_changed'):
            self.connect()
        context = dict(session_id=self.id, job_id=self.id, interface='backend', task_bound=False)
        return self.session.send(text, context)

    def wait_events(self, after=0, timeout=15):
        self.require_chat()
        return self.session.wait_events(after, timeout=timeout)

    def interrupt(self):
        """Stop the current reply. Already submitted model tasks keep running."""
        self.require_chat()
        return self.session.interrupt()

    def close(self):
        try:
            if self.session is not None:
                self.session.close()
                self.session = None
        finally:
            if self._owner is not None:
                self._owner.close()
                self._owner = None

    def __enter__(self):
        return self

    def __exit__(self, *error):
        self.close()
