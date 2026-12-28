"""Private provider connections for one local workbench deployment."""
from __future__ import annotations

from contextlib import contextmanager
import ipaddress
import json
import os
from pathlib import Path
import secrets
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request

from .codex_bridge import write_private
from .harness_adapters import SUPPORTED, validate_profile
from .harness_config import fingerprint, protocol_suffix
from .model_catalog import model_names


class ConnectionSettingsError(ValueError):
    """A fixed diagnostic suitable for display without provider response bodies."""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _probe(profile):
    protocol = profile['protocol']
    base = profile['base_url'].rstrip('/')
    headers = {'Content-Type': 'application/json'}
    body = {'model': profile['model']}
    messages = [{'role': 'user', 'content': 'Reply OK.'}]
    path = protocol_suffix(protocol, profile['harness'])
    if protocol == 'anthropic':
        headers.update({'x-api-key': profile['api_key'], 'anthropic-version': '2023-06-01'})
        body.update(messages=messages, max_tokens=16)
    else:
        headers['Authorization'] = 'Bearer ' + profile['api_key']
        if protocol == 'responses':
            body.update(input='Reply OK.', max_output_tokens=32)
        else:
            body.update(messages=messages, max_tokens=16)
    request = Request(base + path, data=json.dumps(body).encode(), headers=headers)
    try:
        with build_opener(_NoRedirect()).open(request, timeout=20) as response:
            raw = response.read(131073)
            if len(raw) > 131072:
                raise ConnectionSettingsError('Unexpected response for the selected protocol.', 200)
            data = json.loads(raw)
    except HTTPError as error:
        error.close()
        messages = {
            401: 'Authentication failed (HTTP 401). Check that this API key was issued for the configured endpoint.',
            402: "Payment required (HTTP 402). Check the provider account's billing status or available balance.",
            403: 'Access denied (HTTP 403). The request was refused. Check provider access and network restrictions.',
            429: 'The provider rate limit or quota was reached.',
        }
        if error.code in messages:
            raise ConnectionSettingsError(messages[error.code], error.code) from None
        if 300 <= error.code < 400:
            raise ConnectionSettingsError('Use the final provider endpoint. Redirects are disabled.', error.code) from None
        raise ConnectionSettingsError('The provider rejected the test. Check the endpoint, model and protocol.', error.code) from None
    except (OSError, URLError):
        raise ConnectionSettingsError('The provider could not be reached. Check the endpoint and network.') from None
    except (json.JSONDecodeError, UnicodeError):
        raise ConnectionSettingsError('Unexpected response for the selected protocol.', 200) from None
    valid = isinstance(data, dict)
    if valid and protocol == 'responses':
        valid = (data.get('object') == 'response' and data.get('status') in ('completed', 'incomplete')
                 and isinstance(data.get('output'), list))
    elif valid and protocol == 'anthropic':
        valid = data.get('type') == 'message' and data.get('role') == 'assistant' and isinstance(data.get('content'), list)
    elif valid:
        choices = data.get('choices')
        valid = (isinstance(choices, list) and bool(choices) and isinstance(choices[0], dict)
                 and isinstance(choices[0].get('message'), dict) and choices[0]['message'].get('role') == 'assistant')
    if not valid:
        raise ConnectionSettingsError('Unexpected response for the selected protocol.', 200)


def _test_api(endpoint, key, models, executables, previous):
    url = urlsplit(endpoint)
    messages_base = endpoint.removesuffix('/v1')
    if url.hostname == 'api.deepseek.com' and url.path.rstrip('/') in ('', '/v1'):
        messages_base += '/anthropic'
    probes = [('responses', endpoint, 'codex'), ('chat_completions', endpoint, 'deepseek'),
              ('anthropic', messages_base, 'claude')]
    if url.hostname == 'api.anthropic.com' or url.path.rstrip('/').removesuffix('/v1').endswith('/anthropic'):
        probes = probes[2:]
    elif url.hostname == 'api.openai.com':
        probes = probes[:2]
    routes, first_error = {}, None
    for protocol, base, harness in probes:
        # Every Chat Completions adapter also accepts Responses.
        if protocol == 'chat_completions' and 'responses' in routes:
            continue
        try:
            _probe(dict(harness=harness, model=models[0], protocol=protocol, base_url=base, api_key=key))
            routes[protocol] = base + protocol_suffix(protocol, harness)
        except ConnectionSettingsError as error:
            if error.status not in (200, 400, 403, 404, 405, 415, 422):
                if routes:
                    break
                raise
            if first_error is None or error.status == 403:
                first_error = error
    if not routes:
        raise first_error
    compatible = [name for name, spec in SUPPORTED.items() if any(p in routes for p in spec['protocols'])]
    previous_harness = (previous or {}).get('harness')
    primary = next((name for name in (previous_harness, *compatible)
                    if name in compatible and name in executables), compatible[0])
    return dict(base_url=endpoint, models=models, routes=routes, api_key=key,
                harness=primary, executables=executables)


def _check_storage(settings):
    if not settings.web_storage_outside_checkout():
        raise ConnectionSettingsError('Set XDG_CONFIG_HOME outside the checkout before saving a workbench connection.')


@contextmanager
def _store_lock(settings):
    # The workbench server runs on Linux. Lock across overlapping server processes.
    _check_storage(settings)
    import fcntl
    path = settings.web_path
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.parent.is_symlink() or path.is_symlink() or path.parent.stat().st_uid != os.getuid():
        raise ConnectionSettingsError('The private connection directory is unavailable.')
    path.parent.chmod(0o700)
    descriptor = os.open(path.with_suffix('.lock'), os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, 'r+') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def _endpoint(value, harness):
    if not isinstance(value, str) or not value.isascii() or not value or len(value) > 2048:
        raise ConnectionSettingsError('Enter a valid API base URL.')
    if any(char.isspace() or ord(char) < 32 or char == '\\' for char in value):
        raise ConnectionSettingsError('Enter a valid API base URL.')
    try:
        url = urlsplit(value)
        valid = url.hostname and url.port != 0 and url.scheme in ('http', 'https')
    except ValueError:
        valid = False
    if not valid or url.username is not None or url.password is not None or url.query or url.fragment:
        raise ConnectionSettingsError('Enter a valid API base URL without credentials, query or fragment.')
    if url.scheme == 'http' and url.hostname != 'localhost':
        try:
            loopback = ipaddress.ip_address(url.hostname).is_loopback
        except ValueError:
            loopback = False
        if not loopback:
            raise ConnectionSettingsError('Use HTTPS for remote providers or HTTP on loopback.')
    value = value.rstrip('/')
    return value.removesuffix('/v1') if harness == 'claude' else value


class WorkbenchConnections:
    def __init__(self, settings):
        self.settings = settings
        self._lock = threading.Lock()
        self._pending = {}

    def _executables(self):
        try:
            profiles = self.settings.load()['profiles']
        except (ValueError, OSError):
            profiles = {}
        return self.settings.executables(profiles, self.settings.web_store())

    def view(self):
        web = self.settings.web_store()
        selected = web['profiles'].get(web['default_profile'])
        connection = None
        try:
            catalog = self.settings.profiles()
        except (OSError, ValueError):
            catalog = {'profiles': [], 'default_profile': None}
        if selected:
            models = selected['models'] if 'models' in selected else [selected['model']]
            primary = next((row for row in catalog['profiles'] if row['id'] == catalog['default_profile']), {})
            connection = dict(base_url=selected['base_url'], models=models, has_key=bool(selected['api_key']),
                              model=models[0], harness=primary.get('harness', selected['harness']),
                              protocol=primary.get('protocol', selected.get('protocol')))
        executables = self._executables()
        return dict(connection=connection, default_profile=catalog['default_profile'],
                    profiles=[{key: row[key] for key in ('id', 'model', 'harness', 'available')} for row in catalog['profiles']],
                    clis=[dict(id=name, installed=name in executables, protocols=spec['protocols']) for name, spec in SUPPORTED.items()],
                    can_restore_default=bool(selected and self.settings.path.is_file()))

    def test(self, payload):
        _check_storage(self.settings)
        multiple = isinstance(payload, dict) and 'models' in payload
        fields = {'base_url', 'api_key'} | ({'models'} if multiple else {'harness', 'protocol', 'model'})
        if not isinstance(payload, dict) or set(payload) - fields:
            raise ConnectionSettingsError('Unsupported connection fields.')
        harness, protocol = payload.get('harness'), payload.get('protocol')
        if not multiple and (not isinstance(harness, str) or harness not in SUPPORTED or protocol not in SUPPORTED[harness]['protocols']):
            raise ConnectionSettingsError('Select a CLI compatible with the API protocol.')
        if multiple and not isinstance(payload['models'], list):
            raise ConnectionSettingsError('Enter a list of unique model IDs.')
        try:
            models = model_names(payload['models'] if multiple else payload.get('model'))
        except ValueError:
            raise ConnectionSettingsError('Enter a list of unique model IDs.' if multiple else 'Enter a valid model ID.') from None
        if any(len(model) > 256 or not model.isprintable() for model in models):
            raise ConnectionSettingsError('Enter a valid model ID.')
        endpoint = _endpoint(payload.get('base_url'), harness)
        web = self.settings.web_store()
        previous = web['profiles'].get(web['default_profile'])
        key = payload.get('api_key', '')
        if key == '' and previous and previous['base_url'] == endpoint and (multiple or
                previous.get('protocol') == protocol or protocol in previous.get('routes', {})):
            key = previous['api_key']
        if not isinstance(key, str) or not key or len(key) > 8192 or not key.isascii() or not key.isprintable() or any(c.isspace() for c in key):
            raise ConnectionSettingsError('Enter an API key for this endpoint and protocol.')
        executables = self._executables()
        if multiple:
            profile = _test_api(endpoint, key, models, executables, previous)
        else:
            if harness not in executables:
                raise ConnectionSettingsError('The selected CLI is unavailable on the workbench host.')
            profile = dict(harness=harness, model=models[0], protocol=protocol, base_url=endpoint,
                           api_key=key, executable=executables[harness])
            validate_profile(profile)
            _probe(profile)
        with self._lock:
            now = time.monotonic()
            self._pending = {k:v for k,v in self._pending.items() if v[0] > now}
            if len(self._pending) >= 16:
                self._pending.pop(next(iter(self._pending)))
            token = secrets.token_urlsafe(32)
            self._pending[token] = (now + 300, fingerprint(web), profile)
        return dict(tested=True, test_id=token)

    def save(self, payload):
        if not isinstance(payload, dict) or set(payload) != {'test_id'} or not isinstance(payload.get('test_id'), str):
            raise ConnectionSettingsError('Test the connection before saving.')
        with self._lock:
            pending = self._pending.pop(payload['test_id'], None)
        if not pending or pending[0] <= time.monotonic():
            raise ConnectionSettingsError('The connection test expired. Test the connection again.')
        with _store_lock(self.settings):
            web = self.settings.web_store()
            if fingerprint(web) != pending[1]:
                raise ConnectionSettingsError('Connection settings changed. Refresh and test again.')
            profile = pending[2]
            if 'executable' in profile and self._executables().get(profile['harness']) != profile['executable']:
                raise ConnectionSettingsError('The installed CLI changed. Refresh and test again.')
            # Preserve the configuration bound to earlier conversations and expert jobs.
            existing = next((name for name, row in web['profiles'].items() if row == profile), None)
            name = existing or 'workbench-' + secrets.token_hex(8)
            web['profiles'][name] = profile
            web['default_profile'] = name
            self.settings._load(web)
            write_private(self.settings.web_path, web)
        return self.view()

    def disable(self):
        if not self.settings.path.is_file():
            raise ConnectionSettingsError('A file-managed default is required to restore this setting.')
        with _store_lock(self.settings):
            web = self.settings.web_store()
            web['default_profile'] = None
            self.settings._load(web)
            write_private(self.settings.web_path, web)
        with self._lock:
            self._pending.clear()
        return self.view()
