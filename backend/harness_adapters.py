"""Shared Harness executable discovery, local profile validation and log redaction."""
import os
from pathlib import Path
import shutil
from urllib.parse import urlsplit

from .codex_bridge import discover_codex, model_options


SUPPORTED = {
    'codex': {'executable': 'codex', 'protocols': ['responses']},
    'claude': {'executable': 'claude', 'protocols': ['anthropic']},
    'opencode': {'executable': 'opencode', 'protocols': ['responses', 'anthropic', 'chat_completions']},
    'deepseek': {'executable': 'dsh', 'protocols': ['responses', 'anthropic', 'chat_completions']},
}
_CODEX_OPTIONS = {
    'model_reasoning_effort', 'model_reasoning_summary', 'model_verbosity',
    'model_context_window', 'model_auto_compact_token_limit', 'model_supports_reasoning_summaries',
}
_ENVIRONMENT = {
    'PATH', 'HOME', 'USER', 'LOGNAME', 'SHELL', 'LANG', 'LC_ALL', 'LC_CTYPE',
    'TERM', 'COLORTERM', 'TMPDIR', 'SYSTEMROOT', 'WINDIR',
    'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'NO_PROXY',
    'http_proxy', 'https_proxy', 'all_proxy', 'no_proxy',
    'SSL_CERT_FILE', 'SSL_CERT_DIR', 'REQUESTS_CA_BUNDLE', 'NODE_EXTRA_CA_CERTS',
}


def validate_profile(profile):
    """Validate a resolved local profile without checking credentials remotely."""
    if not isinstance(profile, dict):
        raise ValueError('Harness profile must be an object')
    harness = profile.get('harness')
    if harness not in SUPPORTED:
        raise ValueError('Unsupported harness; choose codex, claude, opencode or deepseek')
    for key in ('model', 'base_url', 'api_key', 'protocol'):
        value = profile.get(key)
        if not isinstance(value, str) or not value.strip() or any(c in value for c in '\n\r\0'):
            raise ValueError(f'Harness profile requires a nonempty {key}')
    if profile['protocol'] not in SUPPORTED[harness]['protocols']:
        raise ValueError(f'{harness} does not support protocol {profile["protocol"]}')
    try:
        endpoint = urlsplit(profile['base_url'])
        valid_url = endpoint.scheme in ('http', 'https') and endpoint.hostname and endpoint.port != 0
    except ValueError:
        valid_url = False
    if not valid_url or endpoint.username or endpoint.password or endpoint.query or endpoint.fragment:
        raise ValueError('base_url must be an HTTP(S) endpoint without credentials, query or fragment')
    configured = profile.get('executable')
    if configured and (not isinstance(configured, str) or not Path(configured).is_absolute()):
        raise ValueError('executable must be an absolute path')
    options = profile.get('options', {})
    if not isinstance(options, dict) or set(options) - _CODEX_OPTIONS:
        raise ValueError('Unsupported model options')
    if options and harness != 'codex':
        raise ValueError('Codex model options apply only to the codex harness')
    model_options(options)
    timeout = profile.get('timeout_seconds', 600)
    if isinstance(timeout, bool) or not isinstance(timeout, int) or timeout <= 0:
        raise ValueError('timeout_seconds must be a positive integer')
    roots = profile.get('writable_roots', [])
    if not isinstance(roots, list) or any(not isinstance(p, str) or not Path(p).is_absolute() for p in roots):
        raise ValueError('writable_roots must contain absolute directory paths')
    return profile


def discover(profile):
    """Resolve one installed harness. Never install a missing executable."""
    harness = profile.get('harness')
    if harness not in SUPPORTED:
        raise ValueError('Unsupported harness')
    if harness == 'codex':
        return discover_codex(profile.get('executable', ''))
    executable = profile.get('executable') or shutil.which(SUPPORTED[harness]['executable'])
    if not executable or not Path(executable).is_file() or not os.access(executable, os.X_OK):
        raise ValueError(f'{harness} executable is not installed or executable')
    return str(Path(executable).absolute())


def redact(value, secrets):
    """Redact known credentials in nested event records and text."""
    if isinstance(value, str):
        for secret in sorted({s for s in secrets if s}, key=len, reverse=True):
            value = value.replace(secret, '[REDACTED]')
        return value
    if isinstance(value, dict):
        return {redact(k, secrets): redact(v, secrets) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v, secrets) for v in value]
    return value


if __name__ == '__main__':
    raise SystemExit('This module is for internal use by chat or expert diagnostics only.')
