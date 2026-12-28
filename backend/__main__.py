"""Command-line access to shared Harness/LLM sessions."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .codex_bridge import BridgeError
from .harness_config import Settings, read
from .service import Assistant, PROJECT, SessionError


def emit(value):
    print(json.dumps(value, ensure_ascii=False, allow_nan=False), flush=True)


def reply(assistant, message, *, json_events=False):
    cursor = assistant.session.cursor
    before = len(assistant.session.messages)
    assistant.send(message)
    try:
        while True:
            for event in assistant.wait_events(cursor, timeout=.2):
                cursor = event['id']
                if json_events:
                    emit(event)
            state = assistant.snapshot()
            if state['status'] not in ('running', 'connecting'):
                break
    except KeyboardInterrupt:
        assistant.interrupt()
        if json_events:
            emit(dict(type='interrupted', session_id=assistant.id))
        else:
            print('\nStopped the current response; submitted numerical tasks continue independently.', file=sys.stderr)
        return 130
    # The runtime's forwarding thread may still be delivering the final event.
    # A terminal snapshot always carries the authoritative complete reply.
    if json_events:
        emit(dict(type='result', **state))
    else:
        for item in state['messages'][before:]:
            if item.get('role') == 'assistant' and item.get('text'):
                print(item['text'], flush=True)
        if state.get('error'):
            print(state['error'], file=sys.stderr)
    return 2 if state.get('error') or state['status'] != 'ready' else 0


def chat(args):
    if args.message is None and not args.session and not sys.stdin.isatty():
        raise SessionError('Use --message for noninteractive calls; add --json for streaming events.')
    with Assistant(args.project, config=args.config, shared_config=args.shared_config,
                   runtime=args.runtime, session_id=args.session) as assistant:
        if assistant.task_bound:
            if args.message is not None or args.profile is not None or args.use_default:
                raise SessionError('Legacy task-bound sessions support viewing message history only.')
            emit(assistant.snapshot())
            return 0
        if args.message is None and not sys.stdin.isatty():
            raise SessionError('Use --message for noninteractive calls; add --json for streaming events.')
        if args.json:
            emit(dict(type='session', session_id=assistant.id))
        else:
            print('Session ID: ' + assistant.id, file=sys.stderr)
        if args.profile is not None or args.use_default:
            assistant.connect(profile=args.profile)
        else:
            assistant.connect()
        if args.message is not None:
            return reply(assistant, args.message, json_events=args.json)
        print('Enter a message; /profile <name> switches profiles, /default selects the default, /status shows status, and /quit exits.', file=sys.stderr)
        while True:
            try:
                message = input('> ').strip()
            except (EOFError, KeyboardInterrupt):
                print('', file=sys.stderr)
                return 0
            if not message:
                continue
            if message in ('/quit', '/exit'):
                return 0
            try:
                if message.startswith('/profile '):
                    emit(assistant.connect(profile=message.split(maxsplit=1)[1]))
                elif message == '/default':
                    emit(assistant.connect(profile=None))
                elif message == '/status':
                    emit(assistant.snapshot())
                else:
                    reply(assistant, message, json_events=args.json)
            except (BridgeError, SessionError) as error:
                print(str(error), file=sys.stderr)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=PROJECT)
    parser.add_argument('--config', type=Path, help='Shared launcher configuration')
    parser.add_argument('--shared-config', type=Path, help='Shared private model configuration')
    parser.add_argument('--runtime', type=Path, help='Independent session storage; defaults to backend/.cache/assistant')
    commands = parser.add_subparsers(dest='action', required=True)
    commands.add_parser('profiles', help='List registered Harness/model profiles without an API call')
    commands.add_parser('sessions', help='List independent sessions without connecting to a model')
    conversations = commands.add_parser('chat', help='Interactive or single-message assistant')
    conversations.add_argument('--session', help='Resume an independent session ID')
    choice = conversations.add_mutually_exclusive_group()
    choice.add_argument('--profile', help='Select a registered Harness/model profile')
    choice.add_argument('--use-default', action='store_true', help='Clear the saved profile override')
    conversations.add_argument('--message', help='Send one message, then close the connection')
    conversations.add_argument('--json', action='store_true', help='Write JSONL events and a terminal result')
    args = parser.parse_args(argv)
    try:
        if args.action == 'chat':
            return chat(args)
        if args.action == 'sessions':
            runtime = Path(args.runtime or args.project / 'backend/.cache/assistant')
            rows = []
            for path in sorted((runtime / 'records').glob('*/session.json')):
                saved = read(path)
                if (saved.get('type') == 'vic-assistant-session'
                        and saved.get('id') == path.parent.name
                        and saved.get('project') == str(args.project.resolve())):
                    rows.append(dict(session_id=saved['id'], task_bound=saved.get('task') is not None))
            emit(rows)
            return 0
        emit(Settings(args.project, args.config, args.shared_config).profiles())
        return 0
    except (SessionError, BridgeError) as error:
        emit(dict(status='blocked', error=str(error)))
        return 2
    except (OSError, ValueError, KeyError, TypeError):
        # Native and configuration exceptions can contain provider values.
        emit(dict(status='blocked', error='The backend request failed. Check the bound configuration and the exact session or task record.'))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
