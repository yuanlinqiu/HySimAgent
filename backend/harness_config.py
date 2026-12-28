"""Private model profiles shared by independent chats, the workbench and diagnostics."""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys
import tomllib

from .codex_bridge import model_options
from .model_catalog import model_names, model_profile_id
from . import harness_adapters
from .harness_adapters import SUPPORTED, validate_profile


def loads(text):
    def pairs(items):
        value = {}
        for key, item in items:
            if key in value:
                raise ValueError('Duplicate JSON key: ' + key)
            value[key] = item
        return value

    def invalid(value):
        raise ValueError('Non-finite JSON number')

    def number(value):
        result = float(value)
        return result if math.isfinite(result) else invalid(value)

    return json.loads(text, object_pairs_hook=pairs, parse_constant=invalid, parse_float=number)


def read(path):
    return loads(Path(path).read_text(encoding='utf-8-sig'))


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     allow_nan=False).encode()).hexdigest()


def absolute(value, name):
    if not isinstance(value, str) or not value or not Path(value).is_absolute():
        raise ValueError(name + ' must be an absolute path')
    return Path(value).resolve()


def shared_config_path(project, shared_config=None):
    return Path(shared_config).resolve() if shared_config is not None else Path(project).resolve() / 'config/harness/shared.local.toml'


def protocol_suffix(protocol, harness):
    if protocol == 'anthropic':
        return '/v1/messages' if harness == 'claude' else '/messages'
    return '/responses' if protocol == 'responses' else '/chat/completions'


def web_variants(name, connection, executables, *, current):
    """Build CLI/model choices from verified HTTP routes without exposing the key."""
    legacy = 'models' not in connection
    primary = connection['harness']
    if legacy:
        models = [connection['model']]
        protocol = connection['protocol']
        routes = {protocol: connection['base_url'].rstrip('/') + protocol_suffix(protocol, primary)}
    else:
        models, routes = connection['models'], connection['routes']
    choices = {}
    for harness, spec in SUPPORTED.items():
        if harness not in executables and harness != primary:
            continue
        for protocol, url in routes.items():
            suffix = protocol_suffix(protocol, harness)
            if protocol not in spec['protocols'] or not url.endswith(suffix):
                continue
            for i, model in enumerate(models):
                anchor = harness == primary and i == 0
                identifier = name if anchor else name + '-' + harness + '-' + fingerprint(model)[:16]
                if legacy and anchor:
                    profile = public_profile(connection)
                    # Preserve valid legacy paths (including symlinks) in the profile fingerprint.
                    saved = profile.get('executable') or ''
                    if current and harness in executables and not (Path(saved).is_file() and os.access(saved, os.X_OK)):
                        profile['executable'] = executables[harness]
                else:
                    profile = dict(harness=harness, model=model, protocol=protocol,
                                   base_url=url[:-len(suffix)], executable=executables.get(harness, ''))
                choices[identifier] = dict(profile, web_connection=name)
            break
    return choices


class Settings:
    def __init__(self, project, path=None, shared_config=None):
        self.project = Path(project).resolve()
        self.path = Path(path or self.project / 'config/harness/launcher.local.json').resolve()
        self.shared_config = shared_config_path(self.project, shared_config)
        self.shared_override = self.shared_config if shared_config is not None else None
        scope = fingerprint([str(self.project), str(self.path), str(self.shared_config)])[:24]
        config_home = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config')
        self.web_path = config_home.resolve() / 'hysimagent' / 'workbenches' / scope / 'connections.json'

    def web_storage_outside_checkout(self):
        return not self.web_path.resolve().is_relative_to(self.project)

    def web_store(self):
        if not self.web_path.exists():
            return {'profiles': {}, 'default_profile': None}
        if not self.web_storage_outside_checkout():
            raise ValueError('The workbench credential directory must be outside the checkout')
        value = read(self.web_path)
        if not isinstance(value, dict) or not isinstance(value.get('profiles'), dict):
            raise ValueError('Invalid workbench connection storage')
        if value.get('default_profile') is not None and value['default_profile'] not in value['profiles']:
            raise ValueError('Invalid default workbench connection')
        return value

    def _profile_path(self, name):
        relative = Path(name)
        if str(relative) == 'shared.local.toml' and self.shared_override is not None:
            return self.shared_override
        return (self.path.parent / relative).resolve()

    def _shared_config(self, raw):
        if not raw.get('config_file'):
            return {}
        path = self._profile_path(raw['config_file'])
        try:
            return tomllib.loads(path.read_text(encoding='utf-8-sig'))
        except (ValueError, OSError):
            raise ValueError('Cannot read profile TOML configuration') from None

    def private_paths(self):
        """Paths that must stay outside model-facing file reads."""
        paths = [self.path, self.shared_config, self.project / 'config/harness', self.web_path.parent]
        for raw in self.load()['profiles'].values():
            if raw.get('config_file'):
                paths.append(self._profile_path(raw['config_file']))
        return list(dict.fromkeys(path.resolve() for path in paths))

    def _expand_models(self, profiles):
        expanded = {}
        for name, raw in profiles.items():
            expanded[name] = raw
            if 'model' in raw:
                continue
            try:
                shared = self._shared_config(raw)
            except ValueError:
                # Keep the entry visible as unavailable when its file is absent.
                continue
            if not isinstance(shared.get('model'), list):
                continue
            models = model_names(shared['model'])
            expanded[name] = dict(raw, model=models[0])
            for model in models[1:]:
                identifier = model_profile_id(name, model)
                if identifier in profiles or identifier in expanded:
                    raise ValueError('Shared model list produces a duplicate profile ID: ' + identifier)
                variant = dict(raw, model=model)
                # Shared Codex tuning belongs to the first/default model.
                # Additional models use their own defaults unless explicitly set.
                if raw.get('harness') == 'codex' and 'options' not in raw:
                    variant['options'] = {}
                expanded[identifier] = variant
        return expanded

    def load(self):
        return self._load(self.web_store())

    def executables(self, file_profiles, web):
        candidates = {name: [] for name in SUPPORTED}
        current = web['profiles'].get(web['default_profile'], {})
        if current.get('executable'):
            candidates[current['harness']].append(current['executable'])
        for harness, path in current.get('executables', {}).items():
            candidates[harness].append(path)
        for row in file_profiles.values():
            harness = row.get('harness')
            if harness not in candidates:
                continue
            try:
                path = row.get('executable') or self._shared_config(row).get(harness + '_executable')
            except (ValueError, OSError):
                continue
            if path:
                candidates[harness].append(path)
        paths = {}
        for name, spec in SUPPORTED.items():
            for path in [*candidates[name], shutil.which(spec['executable'])]:
                if not isinstance(path, str) or not Path(path).is_absolute():
                    continue
                try:
                    paths[name] = harness_adapters.discover(dict(harness=name, executable=path))
                    break
                except (ValueError, OSError):
                    continue
        return paths

    def _load(self, web, bound_profile=None):
        if self.path.is_file():
            value = read(self.path)
        elif web['profiles']:
            state_home = Path(os.environ.get('XDG_STATE_HOME') or Path.home() / '.local' / 'state')
            value = dict(output_root=str(state_home.resolve() / 'hysimagent' / self.web_path.parent.name),
                         python=sys.executable, profiles={})
        else:
            raise ValueError('Harness launcher configuration is required: ' + str(self.path))
        allowed = {'schema_version', 'output_root', 'python', 'default_profile', 'profiles',
                   'poll_seconds', 'harness_timeout_seconds', 'max_log_mb'}
        if not isinstance(value, dict) or set(value) - allowed:
            raise ValueError('Unknown launcher configuration fields')
        if type(value.get('schema_version', 1)) is not int or value.get('schema_version', 1) != 1:
            raise ValueError('Unsupported launcher schema_version')
        root = absolute(value.get('output_root'), 'output_root')
        python = absolute(value.get('python', str(self.project / '.venv/route-prep/bin/python')), 'python')
        profiles = value.get('profiles')
        if not isinstance(profiles, dict) or (not profiles and self.path.is_file()):
            raise ValueError('profiles must be a nonempty object')
        for name, profile in profiles.items():
            if (not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', name) or not isinstance(profile, dict)
                    or 'web_connection' in profile):
                raise ValueError('Invalid profile name or configuration')
        profiles = self._expand_models(profiles)
        default = value.get('default_profile', next(iter(profiles), None))
        if profiles and (not isinstance(default, str) or default not in profiles):
            raise ValueError('default_profile must name a configured profile')
        executables = self.executables(profiles, web) if web['profiles'] else {}
        for name, connection in web['profiles'].items():
            current = name == web['default_profile']
            bound_variant = isinstance(bound_profile, str) and bound_profile.startswith(name + '-')
            if not current and name != bound_profile and not bound_variant:
                continue
            paths = dict(executables)
            if not current:
                paths.update(connection.get('executables', {}))
            # A previously bound variant must remain resolvable when its CLI is uninstalled.
            if bound_variant:
                selected_cli = bound_profile[len(name)+1:].split('-', 1)[0]
                if selected_cli in SUPPORTED:
                    paths.setdefault(selected_cli, '')
            group = web_variants(name, connection, paths, current=current)
            if group.keys() & profiles.keys():
                raise ValueError('Workbench connection name conflicts with a configured profile')
            profiles.update(group)
        default = web['default_profile'] or default
        if web['default_profile'] and profiles[default]['harness'] not in executables:
            default = next((k for k,v in profiles.items() if v.get('web_connection') == web['default_profile']
                            and v.get('harness') in executables), default)
        if not isinstance(default, str) or default not in profiles:
            raise ValueError('default_profile must name a configured profile')
        result = dict(output_root=str(root), python=str(python), profiles=profiles, default_profile=default)
        for key, default_value, upper in (('poll_seconds', 10, 300), ('harness_timeout_seconds', 600, 86400),
                                          ('max_log_mb', 8, 64)):
            number = value.get(key, default_value)
            if type(number) is not int or not 1 <= number <= upper:
                raise ValueError(key + ' is outside its supported integer range')
            result[key] = number
        return result

    def profiles(self):
        """List model choices and local executable availability without a provider call."""
        web = self.web_store()
        config = self._load(web)
        items = []
        for name, raw in config['profiles'].items():
            if web['default_profile'] and raw.get('web_connection') != web['default_profile']:
                continue
            item = dict(id=name, harness=raw.get('harness'), model=raw.get('model', ''), available=False)
            try:
                _, profile = self._resolve(name, config, web)
                item.update(model=profile['model'], protocol=profile['protocol'])
                item.update(available=True, executable=harness_adapters.discover(profile))
            except (ValueError, OSError):
                item['error'] = 'Profile configuration, credentials or harness executable unavailable'
            items.append(item)
        return dict(default_profile=config['default_profile'], profiles=items,
                    output_root=config['output_root'], python=config['python'])

    def profile(self, name=None):
        web = self.web_store()
        settings = self._load(web, bound_profile=name)
        name = name or settings['default_profile']
        return self._resolve(name, settings, web)

    def _resolve(self, name, settings, web):
        if not isinstance(name, str) or name not in settings['profiles']:
            raise ValueError('Unknown harness profile')
        raw = settings['profiles'][name]
        if raw.get('web_connection') in web['profiles']:
            profile = dict(raw, timeout_seconds=settings['harness_timeout_seconds'], options={})
            profile['api_key'] = web['profiles'][profile.pop('web_connection')]['api_key']
            return name, validate_profile(profile)
        allowed = {'harness', 'config_file', 'model', 'base_url', 'api_key_env', 'api_resource_id', 'protocol', 'executable', 'options'}
        if set(raw) - allowed:
            raise ValueError('Unknown harness profile fields')
        harness = raw.get('harness')
        if harness not in ('codex', 'claude', 'opencode', 'deepseek'):
            raise ValueError('Unsupported harness')
        config = self._shared_config(raw)
        env_key = raw.get('api_key_env', config.get('api_key_env'))
        if env_key is not None and (not isinstance(env_key, str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', env_key)):
            raise ValueError('api_key_env must name an environment variable')
        secret = os.environ.get(env_key, '') if env_key else config.get('api_key', '')
        options = raw.get('options', model_options(config) if harness == 'codex' else {})
        if not isinstance(options, dict):
            raise ValueError('options must be an object')
        model = raw['model'] if 'model' in raw else model_names(config.get('model'))[0]
        endpoint = raw.get('base_url', config.get('base_url', ''))
        # Claude Code's SDK adds /v1/messages to the inherited provider root.
        # An explicit per-profile URL remains authoritative.
        if harness == 'claude' and 'base_url' not in raw and isinstance(endpoint, str):
            endpoint = endpoint.rstrip('/').removesuffix('/v1')
        profile = dict(harness=harness, model=model,
                       base_url=endpoint, api_key=secret,
                       protocol=raw.get('protocol', {'codex': 'responses', 'claude': 'anthropic',
                           'opencode': 'chat_completions', 'deepseek': 'chat_completions'}[harness]),
                       executable=raw.get('executable', config.get(harness + '_executable', '')),
                       options=options, timeout_seconds=settings['harness_timeout_seconds'])
        resource = raw.get('api_resource_id', config.get('api_resource_id'))
        if resource is not None:
            if not isinstance(resource, str) or not resource.strip() or len(resource)>256:
                raise ValueError('api_resource_id must be a nonempty resource identifier')
            profile['api_resource_id'] = resource
        validate_profile(profile)
        return name, profile


def public_profile(profile):
    return {key: value for key, value in profile.items() if key != 'api_key'}
