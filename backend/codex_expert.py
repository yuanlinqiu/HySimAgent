"""One read-only Codex expert turn with flat dynamic tools and exec-compatible events."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import queue
import signal
import sys

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    __package__ = 'backend'


from .chat_mcp import broker_call
from .codex_bridge import AppServer, BridgeError, answer_text


EXPERT_TOOLS = {'expert_read','diagnostic_catalog','diagnostic_read','diagnostic_compute','diagnostic_reference'}


def tool_result(params, thread_id, turn_id, socket_path, token):
    """Tool capability belongs only to the current thread and turn; the existing broker also validates arguments and paths."""
    if (params.get('threadId') != thread_id or params.get('turnId') != turn_id
            or params.get('tool') not in EXPERT_TOOLS or not isinstance(params.get('arguments'), dict)):
        raise ValueError('Expert tool request does not belong to the bound turn')
    value = broker_call(socket_path, token, params['tool'], params['arguments'])
    return dict(success=True, contentItems=[dict(type='inputText', text=json.dumps(value, ensure_ascii=False))])


def run(executable, socket_path, prompt):
    token = os.environ.pop('VIC_CHAT_TOOL_TOKEN', '')
    secret = os.environ.get('VIC_HARNESS_API_KEY', '')
    def redact(value):
        text = str(value)
        for credential in (token, secret):
            if credential:
                text = text.replace(credential, '[REDACTED]')
        return text
    def emit(value):
        print(redact(json.dumps(value, ensure_ascii=False)), flush=True)
    def interrupted(signum, frame):
        raise InterruptedError('Expert diagnosis interrupted')
    previous = {kind: signal.signal(kind, interrupted) for kind in (signal.SIGTERM, signal.SIGINT)}
    rpc = None
    try:
        if not token or not Path(socket_path).is_absolute() or not prompt.strip():
            raise ValueError('Missing private expert connection or prompt')
        tools = broker_call(socket_path, token, '__tools__', {})
        if (not isinstance(tools,list) or not tools or not all(t.get('name') in EXPERT_TOOLS for t in tools)
                or 'expert_read' not in {t['name'] for t in tools}):
            raise ValueError('Only declared hydrological analysis tools may be registered')
        dynamic_tools = [{key: item[key] for key in ('name','description','inputSchema')} for item in tools]
        events = queue.Queue()
        # Do not create another process group: parent cancellation and timeouts must cover both the helper and native Codex.
        rpc = AppServer([executable, 'app-server', '--listen', 'stdio://'], str(Path.cwd()),
                        dict(os.environ), events.put, redact, start_new_session=False)
        rpc.call('initialize', dict(clientInfo=dict(name='vic_expert', version='0.1.0'),
                                   capabilities=dict(experimentalApi=True)))
        rpc.notify('initialized', {})
        response = rpc.call('thread/start', dict(cwd=str(Path.cwd()), approvalPolicy='never',
            sandbox='read-only', ephemeral=True, dynamicTools=dynamic_tools))
        thread_id = response['thread']['id']
        emit(dict(type='thread.started', thread_id=thread_id))
        response = rpc.call('turn/start', dict(threadId=thread_id, approvalPolicy='never',
            input=[dict(type='text', text=prompt)]))
        turn_id = response['turn']['id']
        while True:
            try:
                event = events.get(timeout=.2)
            except queue.Empty:
                if rpc.process.poll() is not None:
                    raise BridgeError('Codex expert disconnected before completion')
                continue
            method, params = event.get('method'), event.get('params') or {}
            if 'id' in event:
                if method != 'item/tool/call':
                    rpc.respond(event['id'], error=dict(code=-32601, message='Only the expert reader is available'))
                    continue
                try:
                    result = tool_result(params, thread_id, turn_id, socket_path, token)
                except (OSError, ValueError, KeyError) as error:
                    result = dict(success=False, contentItems=[dict(type='inputText', text=redact(error))])
                emit(dict(type='codex.tool_call', id=event['id'], call_id=params.get('callId'),
                    thread_id=params.get('threadId'), turn_id=params.get('turnId'), tool=params.get('tool'),
                    arguments=params.get('arguments'), success=result['success'],
                    error=result['contentItems'][0]['text'] if not result['success'] else None))
                rpc.respond(event['id'], result)
                continue
            if method == 'bridge/disconnected':
                raise BridgeError('Codex expert disconnected before completion')
            if params.get('threadId') != thread_id:
                continue
            if method == 'thread/tokenUsage/updated':
                if params.get('turnId') in (None, turn_id):
                    emit(dict(type='codex.token_usage', **params))
                continue
            if params.get('turnId') not in (None, turn_id):
                continue
            if method == 'item/completed' and params.get('item', {}).get('type') == 'agentMessage':
                item = params['item']
                emit(dict(type='item.completed', item=dict(id=item['id'], type='agent_message',
                                                          text=answer_text(redact(item.get('text', ''))))))
            elif method == 'turn/completed' and params.get('turn', {}).get('id') == turn_id:
                turn = params['turn']
                if turn.get('status') != 'completed' or turn.get('error'):
                    raise BridgeError((turn.get('error') or {}).get('message') or 'Expert turn '+str(turn.get('status')))
                emit(dict(type='turn.completed'))
                return 0
    except (OSError, ValueError, KeyError, InterruptedError) as error:
        emit(dict(type='turn.failed', error=redact(error)))
        return 1
    finally:
        if rpc:
            rpc.close()
            for line in rpc.stderr:
                print(redact(line), file=sys.stderr)
        for kind, handler in previous.items():
            signal.signal(kind, handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--codex', required=True)
    parser.add_argument('--socket', required=True)
    args = parser.parse_args()
    return run(args.codex, args.socket, sys.stdin.read())


if __name__ == '__main__':
    raise SystemExit(main())
