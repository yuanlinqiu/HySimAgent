#!/usr/bin/env python3
"""Minimal stdio MCP proxy for one authenticated local workbench turn."""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import socket
import sys


if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    __package__ = "backend"


MAX_MESSAGE = 1024 * 1024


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


def broker_call(path, token, name, arguments):
    data = json.dumps(dict(token=token, name=name, arguments=arguments),
                      ensure_ascii=False, allow_nan=False).encode() + b'\n'
    if len(data) > MAX_MESSAGE:
        raise ValueError('Tool request exceeds the message limit')
    # One request, no retries: repeating a timed-out start could create work.
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
        connection.settimeout(150)
        connection.connect(path)
        connection.sendall(data)
        with connection.makefile('rb') as stream:
            line = stream.readline(MAX_MESSAGE + 1)
    if not line or len(line) > MAX_MESSAGE or not line.endswith(b'\n'):
        raise ValueError('Invalid tool response')
    response = _loads(line)
    if not isinstance(response, dict) or type(response.get('ok')) is not bool:
        raise ValueError('Invalid tool response')
    if not response['ok']:
        raise ValueError(response.get('error', 'Tool call failed'))
    return response['result']


def respond(message, path, token):
    if not isinstance(message, dict) or message.get('jsonrpc') != '2.0':
        return dict(jsonrpc='2.0', id=None, error=dict(code=-32600, message='Invalid JSON-RPC request'))
    has_id = 'id' in message
    if has_id and (type(message['id']) not in (str, int) or isinstance(message['id'], bool)):
        return dict(jsonrpc='2.0', id=None, error=dict(code=-32600, message='Invalid request ID'))
    name = message.get('method')
    params = message.get('params', {})
    if not isinstance(name, str) or not isinstance(params, dict):
        return dict(jsonrpc='2.0', id=message.get('id'), error=dict(code=-32600, message='Invalid request'))
    if not has_id:
        return None
    result = None
    error = None
    try:
        if name == 'initialize':
            version = params.get('protocolVersion', '2024-11-05')
            if not isinstance(version, str):
                raise ValueError('Invalid protocolVersion')
            result = dict(protocolVersion=version, capabilities={'tools': {'listChanged': False}},
                          serverInfo={'name': 'vic-workbench', 'version': '1.0.0'})
        elif name == 'ping':
            result = {}
        elif name == 'tools/list':
            if set(params) - {'cursor', '_meta'}:
                raise ValueError('Invalid tools/list arguments')
            result = {'tools': broker_call(path, token, '__tools__', {})}
        elif name == 'tools/call':
            if set(params) - {'name', 'arguments', '_meta'} or not isinstance(params.get('name'), str):
                raise ValueError('Invalid tools/call arguments')
            try:
                value = broker_call(path, token, params['name'], params.get('arguments', {}))
                result = dict(content=[dict(type='text', text=json.dumps(value, ensure_ascii=False,
                                                                         allow_nan=False))], isError=False)
            except (OSError, ValueError, KeyError) as exc:
                result = dict(content=[dict(type='text', text=str(exc))], isError=True)
        else:
            error = dict(code=-32601, message='Method not found')
    except (OSError, ValueError, KeyError) as exc:
        error = dict(code=-32602, message=str(exc))
    return dict(jsonrpc='2.0', id=message['id'], **({'error': error} if error else {'result': result}))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--socket', required=True)
    args = parser.parse_args(argv)
    token = os.environ.pop('VIC_CHAT_TOOL_TOKEN', '')
    # The proxy has no inference role. Never retain a provider key in its runtime.
    for name in tuple(os.environ):
        if any(word in name.upper() for word in ('API_KEY', 'APIKEY', 'AUTH_TOKEN', 'ACCESS_TOKEN')):
            os.environ.pop(name, None)
    if not token or not Path(args.socket).is_absolute():
        print('Missing private tool connection', file=sys.stderr)
        return 2
    while True:
        line = sys.stdin.buffer.readline(MAX_MESSAGE + 1)
        if not line:
            return 0
        if len(line) > MAX_MESSAGE or not line.endswith(b'\n'):
            result = dict(jsonrpc='2.0', id=None, error=dict(code=-32600, message='Message exceeds the limit'))
            print(json.dumps(result), flush=True)
            return 2
        try:
            result = respond(_loads(line), args.socket, token)
        except (ValueError, UnicodeError):
            result = dict(jsonrpc='2.0', id=None, error=dict(code=-32700, message='Invalid JSON'))
        if result is not None:
            # A broker error must not echo the connection capability.
            text = json.dumps(result, ensure_ascii=False, allow_nan=False)
            print(text.replace(token, '[REDACTED]'), flush=True)


if __name__ == '__main__':
    raise SystemExit(main())
