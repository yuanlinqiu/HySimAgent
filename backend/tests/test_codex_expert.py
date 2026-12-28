"""Codex experts use flat dynamic tools; all native tests call a local fake API."""
import http.server
import json
import os
from pathlib import Path
import sys
import signal
import subprocess
import time
from unittest.mock import patch
import tempfile
import threading
import unittest
import uuid
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts/orchestration'))
from backend.chat_harness_adapters import prepare_chat, Events
from backend.expert_diagnostics import ExpertTools, usage_records
from backend.harness_launcher import run_harness
from backend.codex_bridge import BridgeError, CodexBridge


class FlatOnlyHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.requests.append(body)
        names = [row.get('name') for row in body.get('tools', []) if row.get('type') == 'function']
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.end_headers()
        def send(kind, **data):
            self.wfile.write(('data: '+json.dumps(dict(type=kind, **data))+'\n\n').encode())
            self.wfile.flush()
        number = len(self.server.requests)
        response = dict(id='resp_'+str(number), object='response', status='in_progress', output=[])
        try:
            send('response.created', response=response)
            if number == 1 and 'expert_read' in names:
                item = dict(type='function_call', id='fc_probe', call_id='call_probe', name='expert_read',
                            arguments=json.dumps({'kind':'evidence', 'path':'probe.txt', 'max_chars':32}), status='completed')
            else:
                outputs = [row for row in body.get('input', []) if row.get('type') == 'function_call_output']
                text = '7' if outputs and '7' in json.dumps(outputs) else 'expert_read is not available'
                item = dict(type='message', id='msg_'+str(number), role='assistant', status='completed',
                            content=[dict(type='output_text', text=text, annotations=[])])
            send('response.output_item.added', output_index=0, item=item)
            send('response.output_item.done', output_index=0, item=item)
            response.update(status='completed', output=[item], usage=dict(input_tokens=40, output_tokens=12,
                total_tokens=52, input_tokens_details={'cached_tokens':0}, output_tokens_details={'reasoning_tokens':0}))
            send('response.completed', response=response)
        except (BrokenPipeError, ConnectionResetError):
            pass


class CodexExpertNativeTests(unittest.TestCase):
    @unittest.skipUnless(os.environ.get('VIC_TEST_CODEX'), 'Requires validated local Codex; no paid API')
    def test_strict_resume_keeps_p1_tool_result_in_p5_provider_input(self):
        with tempfile.TemporaryDirectory(prefix='vic-p5-continuity-') as tmp:
            root = Path(tmp)
            provider = http.server.ThreadingHTTPServer(('127.0.0.1', 0), FlatOnlyHandler)
            provider.requests = []
            threading.Thread(target=provider.serve_forever, daemon=True).start()
            self.addCleanup(provider.server_close)
            self.addCleanup(provider.shutdown)
            marker = uuid.uuid4().hex
            calls = []
            class Workflow:
                tools = [dict(name='expert_read', description='Read fixture data', deferLoading=False,
                              inputSchema=dict(type='object', properties={
                                  'kind': {'type':'string'}, 'path': {'type':'string'}, 'max_chars': {'type':'integer'}}))]
                def call(self, name, arguments, context):
                    calls.append((name, context['_native_thread_id'], context['_native_turn_id']))
                    return {'value':marker}
            config = root/'fixture.toml'
            config.write_text(f'base_url="http://127.0.0.1:{provider.server_port}/v1"\napi_key="fixture-key"\n'
                              'model="DeepSeek-V4.1-Flash-1017"\ncodex_executable='+json.dumps(os.environ['VIC_TEST_CODEX']))
            prompt = root/'prompt.md'
            prompt.write_text('Use the registered tools as needed.')
            workflow = Workflow()
            args = (root, config, root/'runtime', prompt, workflow)
            with patch.dict(os.environ, NO_PROXY='127.0.0.1,localhost', no_proxy='127.0.0.1,localhost'):
                thread = None
                turns = []
                for phase, message in [('P1','Read the fixture.'), ('P5','Deliver the result.')]:
                    # Two instances and two app-server processes reuse the same native rollout.
                    bridge = CodexBridge(*args, job_id='station')
                    try:
                        snapshot = bridge.connect(strict_resume=True, expected_thread_id=thread)
                        if thread:
                            self.assertEqual(snapshot['thread_id'], thread)
                        thread = snapshot['thread_id']
                        receipt = bridge.send(message, {'_native_turn_key':phase})
                        turns.append(receipt['codex_turn_id'])
                        with bridge.condition:
                            self.assertTrue(bridge.condition.wait_for(lambda:bridge.status != 'running', timeout=25))
                        self.assertFalse(bridge.error, bridge.error)
                        state = json.loads(bridge.state_path.read_text())
                        self.assertEqual(state['native_turn_receipts'][phase], dict(thread_id=thread, turn_id=turns[-1]))
                    finally:
                        bridge.close()
            self.assertNotEqual(*turns)
            self.assertEqual(calls, [('expert_read', thread, turns[0])])
            self.assertEqual(len(provider.requests), 3)
            p5_input = provider.requests[-1]['input']
            self.assertIn('Deliver the result.', json.dumps(p5_input))
            self.assertTrue(any(row.get('type') == 'function_call_output' and marker in json.dumps(row) for row in p5_input))
            self.assertNotIn(marker, json.dumps([row for row in p5_input if row.get('type') != 'function_call_output']))

    @unittest.skipUnless(os.environ.get('VIC_TEST_CODEX'), 'Requires validated local Codex; no paid API')
    def test_native_flat_expert_read_roundtrip(self):
        with tempfile.TemporaryDirectory(prefix='vic-flat-expert-') as tmp:
            root = Path(tmp)
            control = root/'control'
            control.mkdir()
            (root/'evidence.json').write_text(json.dumps({'files':{'probe.txt':{'text':'7\n'}}}))
            (root/'knowledge_manifest.json').write_text('{}')
            provider = http.server.ThreadingHTTPServer(('127.0.0.1',0), FlatOnlyHandler)
            provider.requests = []
            threading.Thread(target=provider.serve_forever, daemon=True).start()
            broker = ExpertTools(root)
            try:
                profile = dict(harness='codex', model='DeepSeek-V4.1-Flash-1017', protocol='responses',
                    api_key='fixture-only-secret', base_url=f'http://127.0.0.1:{provider.server_port}/v1',
                    executable=os.environ['VIC_TEST_CODEX'])
                project = Path(__file__).resolve().parents[2]
                plan = prepare_chat(profile, project, control,
                    'Call expert_read once with kind="evidence", path="probe.txt", max_chars=32. Reply only with the integer read.',
                    broker, sys.executable)
                plan['env']['HOME'] = str(root)
                plan['env']['NO_PROXY'] = '127.0.0.1,localhost'
                execution = run_harness(plan, root, root/'stop.json', 25, 1)
                events = [json.loads(line) for line in (root/'stdout.jsonl').read_text().splitlines()]
                parser, texts, usages = Events('codex'), [], []
                for event in events:
                    usages.extend(usage_records(event))
                    texts += [part['text'] for part in parser.feed(event) if part['kind']=='text']
                reads_path = root/'reads.jsonl'
                reads = [json.loads(line) for line in reads_path.read_text().splitlines()] if reads_path.exists() else []
                self.assertEqual([(row['kind'],row['path']) for row in reads], [('evidence','probe.txt')],
                                 {'execution':execution,'texts':texts,'stderr':(root/'stderr.log').read_text()})
                self.assertEqual(execution['exit_code'], 0)
                self.assertTrue(parser.completed, parser.error)
                self.assertEqual(texts[-1], '7')
                self.assertTrue(usages)
                calls = [event for event in events if event.get('type') == 'codex.tool_call']
                self.assertEqual(len(calls), 1)
                self.assertTrue(calls[0]['success'])
                self.assertEqual(calls[0]['tool'], 'expert_read')
                self.assertEqual(len(provider.requests),2)
                tools = provider.requests[0]['tools']
                self.assertTrue(any(row.get('type')=='function' and row.get('name')=='expert_read' for row in tools),tools)
                self.assertFalse(any(row.get('type')=='namespace' and any(t.get('name')=='expert_read' for t in row.get('tools',[])) for row in tools))
                self.assertFalse({'exec_command','shell_command','apply_patch','spawn_agent'} & {row.get('name') for row in tools})
                self.assertNotIn('fixture-only-secret',(root/'stdout.jsonl').read_text()+(root/'stderr.log').read_text())
            finally:
                broker.close()
                provider.shutdown()
                provider.server_close()


class CodexExpertBoundaryTests(unittest.TestCase):
    def test_strict_native_resume_refuses_replacement_and_contract_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prompt = root/'prompt'
            prompt.write_text('fixture')
            config = dict(base_url='http://127.0.0.1:1', model='fixture', api_key='fixture-key')
            rpc = MagicMock()
            rpc.call.side_effect = lambda method, params: {'thread':{'id':'original'}} if method.startswith('thread/') else {}
            bridge = CodexBridge(root, root/'config', root/'runtime', prompt, job_id='record')
            def connect(**kwargs):
                return bridge.connect(strict_resume=True, **kwargs)
            with patch('backend.codex_bridge.discover_codex', return_value='/bin/true'), \
                    patch('backend.codex_bridge.AppServer', return_value=rpc), patch.object(bridge, '_config', return_value=config):
                self.assertEqual(connect()['thread_id'], 'original')
                with patch.object(rpc, 'call', side_effect=BridgeError('lost gateway response')) as send_rpc:
                    with self.assertRaisesRegex(BridgeError, 'lost gateway'):
                        bridge.send('fixture turn', {'_native_turn_key':'p5-dispatch'})
                    with self.assertRaisesRegex(BridgeError, 'unique turn key that has not been submitted'):
                        bridge.send('fixture turn', {'_native_turn_key':'p5-dispatch'})
                    self.assertEqual(send_rpc.call_count, 1)
                    saved = json.loads(bridge.state_path.read_text())
                    self.assertEqual(saved['messages'][-1]['native_turn_key'], 'p5-dispatch')
                    self.assertEqual(saved['native_turn_receipts'], {})
                for options in [{}, {'new':True}, {'expected_thread_id':'other'}]:
                    with self.assertRaises(BridgeError):
                        connect(**options)
                with self.assertRaises(BridgeError):
                    bridge.connect()
                with patch.object(bridge, '_tool_definitions', return_value=[{'name':'changed'}]), self.assertRaises(BridgeError):
                    connect(expected_thread_id='original')
                with patch.dict(config, model='other'), self.assertRaises(BridgeError):
                    connect(expected_thread_id='original')
                for response in [BridgeError('no rollout found for thread id'), {'thread':{'id':'wrong'}}]:
                    rpc.call.side_effect = [{}, response]
                    with self.assertRaises(BridgeError):
                        connect(expected_thread_id='original')
                self.assertEqual([c.args[0] for c in rpc.call.call_args_list].count('thread/start'), 1)
                self.assertEqual(json.loads(bridge.state_path.read_text())['thread_id'], 'original')
            with tempfile.TemporaryDirectory() as old:
                home = Path(old)
                (home/'sessions').mkdir()
                (home/'sessions/rollout-prior.jsonl').touch()
                orphan = CodexBridge(root, root/'config', root/'new_runtime', prompt, job_id='other', native_home=home)
                with patch('backend.codex_bridge.discover_codex', return_value='/bin/true'), \
                        patch.object(orphan, '_config', return_value=config), self.assertRaisesRegex(BridgeError, 'new session and a new native-record directory'):
                    orphan.connect(strict_resume=True)

    def test_wrong_thread_turn_tool_or_arguments_cannot_reach_broker(self):
        from backend.codex_expert import tool_result
        valid = dict(threadId='thread', turnId='turn', tool='expert_read', arguments={'kind':'evidence','path':'probe.txt'})
        with patch('backend.codex_expert.broker_call', return_value={'text':'7'}) as call:
            for key, value in [('threadId','other'), ('turnId','other'), ('tool','run_model'), ('arguments',[])]:
                with self.subTest(key=key):
                    with self.assertRaises(ValueError):
                        tool_result(dict(valid, **{key:value}), 'thread', 'turn', '/tmp/bound.socket', 'test-token')
            call.assert_not_called()
            self.assertTrue(tool_result(valid, 'thread', 'turn', '/tmp/bound.socket', 'test-token')['success'])
            call.assert_called_once_with('/tmp/bound.socket', 'test-token', 'expert_read', valid['arguments'])

    def test_sigterm_closes_native_child_in_same_process_group(self):
        with tempfile.TemporaryDirectory(prefix='vic-expert-cancel-') as tmp:
            root = Path(tmp)
            (root/'control').mkdir()
            (root/'evidence.json').write_text('{"files":{}}')
            (root/'knowledge_manifest.json').write_text('{}')
            child_file = root/'child.json'
            fake = root/'fake-codex'
            fake.write_text('#!'+sys.executable+'\n'+
                'import json,os,sys\nfrom pathlib import Path\n'+
                'for line in sys.stdin:\n'+
                ' request=json.loads(line)\n'+
                ' if "id" not in request: continue\n'+
                ' method=request.get("method")\n'+
                ' result={"thread":{"id":"thread"}} if method=="thread/start" else {"turn":{"id":"turn"}} if method=="turn/start" else {}\n'+
                ' if method=="turn/start": Path(os.environ["VIC_TEST_CHILD_FILE"]).write_text(json.dumps({"pid":os.getpid(),"pgid":os.getpgrp()}))\n'+
                ' print(json.dumps({"id":request["id"],"result":result}),flush=True)\n')
            fake.chmod(0o700)
            broker = ExpertTools(root)
            process = None
            try:
                profile = dict(harness='codex', model='fixture-model', protocol='responses',
                    api_key='fixture-only-secret', base_url='http://127.0.0.1:1/v1', executable=str(fake))
                plan = prepare_chat(profile, Path(__file__).resolve().parents[2], root/'control',
                    'Read the frozen evidence.', broker, sys.executable)
                plan['env']['VIC_TEST_CHILD_FILE'] = str(child_file)
                process = subprocess.Popen(plan['argv'], cwd=plan['cwd'], env=plan['env'], stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
                process.stdin.write(plan['stdin'])
                process.stdin.close()
                process.stdin = None
                deadline = time.monotonic()+5
                while not child_file.exists() and time.monotonic()<deadline and process.poll() is None:
                    time.sleep(.02)
                self.assertTrue(child_file.exists())
                child = json.loads(child_file.read_text())
                self.assertEqual(child['pgid'], process.pid)
                process.terminate()  # Signal only the helper; it must clean up its own child.
                stdout, stderr = process.communicate(timeout=7)
                self.assertEqual(process.returncode,1,stderr)
                events = [json.loads(line) for line in stdout.splitlines()]
                self.assertTrue(any(event.get('type')=='turn.failed' for event in events))
                self.assertFalse(any(event.get('type')=='turn.completed' for event in events))
                with self.assertRaises(ProcessLookupError):
                    os.kill(child['pid'],0)
            finally:
                if process and process.poll() is None:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait(timeout=3)
                broker.close()


if __name__ == '__main__':
    unittest.main()
