"""Explicit native mode: actual process resume, durable identities, and no replay."""
import json
from pathlib import Path
import time
import unittest

from backend.chat_bridge import HarnessSession
from backend.chat_harness_adapters import NativeIdentity
from backend.codex_bridge import BridgeError
from . import test_chat_bridge as bridge_fixture
JOB_ID = bridge_fixture.JOB_ID

NATIVE_FAKE = r"""
import json, os, pathlib, sqlite3, sys
harness = HARNESS
scenario = json.loads(pathlib.Path(SCENARIO).read_text())
prompt = sys.stdin.read()
launches = pathlib.Path('cli-starts.txt')
launches.write_text(str(int(launches.read_text())+1) if launches.exists() else '1')
state_path = pathlib.Path('native-fixture.json')
state = json.loads(state_path.read_text()) if state_path.exists() else {'session':'native/exact:session','turn':0,'prompts':[]}
flag = {'claude':'--resume','deepseek':'--session-id','opencode':'--session'}[harness]
if state_path.exists():
    if flag not in sys.argv or sys.argv[sys.argv.index(flag)+1] != state['session']:
        raise RuntimeError('Native resume identity was not supplied')
elif flag in sys.argv:
    raise RuntimeError('Cannot resume an unknown native session')
state['turn'] += 1
state['prompts'].append(prompt)
state_path.write_text(json.dumps(state))
def emit(value): print(json.dumps(value), flush=True)
if harness == 'claude':
    emit({'type':'system','subtype':'init','session_id':state['session']})
    emit({'type':'assistant','session_id':state['session'],'message':{'id':'response/'+str(state['turn']),'content':[{'type':'thinking','thinking':'private-thinking'},{'type':'text','text':'reply'}]}})
    emit({'type':'result','session_id':state['session'],'uuid':'turn/'+str(state['turn']),'subtype':'success','is_error':False,'result':'reply'})
elif harness == 'opencode':
    database = pathlib.Path(os.environ['XDG_DATA_HOME'])/'opencode/opencode.db'
    database.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(database) as db:
        db.execute('CREATE TABLE IF NOT EXISTS session_v2(id TEXT PRIMARY KEY,cost REAL DEFAULT 0,tokens_input INTEGER DEFAULT 0,tokens_output INTEGER DEFAULT 0,tokens_reasoning INTEGER DEFAULT 0,tokens_cache_read INTEGER DEFAULT 0,tokens_cache_write INTEGER DEFAULT 0,time_updated INTEGER,time_busy INTEGER,time_idle INTEGER,idle_outcome TEXT,model TEXT)')
        db.execute('INSERT OR IGNORE INTO session_v2(id) VALUES(?)',(state['session'],))
        db.execute('UPDATE session_v2 SET tokens_input=tokens_input+?,tokens_output=tokens_output+?,time_updated=2,time_busy=1,time_idle=3,idle_outcome=?,model=? WHERE id=?',(7 if state['turn']==1 else 5,3 if state['turn']==1 else 2,'succeeded',json.dumps({'id':'fixture-model','providerID':'vic_chat'}),state['session']))
        db.execute('CREATE TABLE IF NOT EXISTS session_message(id TEXT PRIMARY KEY,session_id TEXT,type TEXT,seq INTEGER,data TEXT)')
        uid,aid = 'user/'+str(state['turn']),'assistant/'+str(state['turn'])
        db.execute('INSERT INTO session_message VALUES(?,?,?,?,?)',(uid,state['session'],'user',state['turn']*10,json.dumps({'time':{'created':1},'text':prompt,'files':[]})))
        db.execute('INSERT INTO session_message VALUES(?,?,?,?,?)',(aid,state['session'],'assistant',state['turn']*10+1,json.dumps({'time':{'created':1,'completed':2},'tokens':{'input':5,'output':2,'cache':{'read':0,'write':0}}})))
    emit({'type':'step_start','sessionID':state['session'],'part':{'id':'start/'+str(state['turn']),'messageID':aid}})
    emit({'type':'reasoning','sessionID':state['session'],'part':{'text':'private-thinking','messageID':aid}})
    emit({'type':'text','sessionID':state['session'],'part':{'id':'text/'+str(state['turn']),'messageID':aid,'text':'reply'}})
    emit({'type':'step_finish','sessionID':state['session'],'part':{'id':'end/'+str(state['turn']),'messageID':aid,'reason':'stop','tokens':{'input':5,'output':2}}})
else:
    emit({'type':'session','sessionId':state['session']})
    emit({'type':'status','phase':'turn_start','turn':state['turn']})
    emit({'type':'thinking','text':'private-thinking'})
    emit({'type':'text','text':'reply'})
    emit({'type':'status','phase':'step_end','turn':state['turn'],'step':0,'usage':{'inputTokens':5,'outputTokens':2}})
    if scenario.get('fail_after_step'):
        emit({'type':'error','message':'fixture provider failure'})
        sys.exit(1)
    emit({'type':'status','phase':'turn_end','turn':state['turn'],'reason':{'kind':'completed'}})
    emit({'type':'final','sessionId':state['session'],'reason':{'kind':'completed'},'text':'reply'})
"""

class NativeChatContinuityTests(unittest.TestCase):
    setUp = bridge_fixture.ChatBridgeTests.setUp
    tearDown = bridge_fixture.ChatBridgeTests.tearDown
    save_config = bridge_fixture.ChatBridgeTests.save_config
    complete = bridge_fixture.ChatBridgeTests.complete

    def native_session(self, harness):
        self.session.close()
        executable = self.root / harness
        executable.write_text('#!' + __import__('sys').executable + '\n' + NATIVE_FAKE.replace('HARNESS',repr(harness)).replace('SCENARIO',repr(str(self.scenarios[harness]))))
        self.workspace = self.root / 'native-workspace'
        self.session = HarnessSession(self.project,self.secret_config,self.runtime,self.config,
                                     workflow=self.workflow,job_id=JOB_ID,native_session_mode=True,
                                     native_workspace=self.workspace)
        return self.session.connect(profile=harness,strict_resume=True)

    def send_native(self, phase):
        self.session.send(phase,{'phase':phase,'_native_turn_key':'key-'+phase,'_native_terminal_delivery':phase=='P5'})
        result=self.complete()
        self.assertEqual(result['error'],'',result)
        return result

    def test_claude_and_deepseek_restore_real_session_across_processes(self):
        for harness in ('claude','deepseek','opencode'):
            with self.subTest(harness=harness):
                if self.workspace_exists():
                    self.tearDown(); self.setUp()
                self.native_session(harness)
                first=self.send_native('P1')
                thread=first['thread_id']
                self.session.close()
                self.session=HarnessSession(self.project,self.secret_config,self.runtime,self.config,
                                           workflow=self.workflow,job_id=JOB_ID,native_session_mode=True,
                                           native_workspace=self.workspace)
                self.session.connect(profile=harness,strict_resume=True,expected_thread_id=thread)
                self.send_native('P1_followup_001')
                last=self.send_native('P5')
                self.assertEqual(last['thread_id'],thread)
                saved=json.loads(self.session.state_path.read_text())
                receipts=list(saved['native_turn_receipts'].values())
                self.assertEqual(len(receipts),3)
                self.assertEqual(len({r['turn_id'] for r in receipts}),3)
                self.assertEqual({r['thread_id'] for r in receipts},{thread})
                if harness == 'opencode':
                    self.assertTrue(all(r['usage_quiescent_verified'] for r in receipts))
                    self.assertEqual(receipts[0]['session_usage_before']['tokens_input'],0)
                    self.assertEqual(receipts[0]['session_usage_after']['tokens_input'],7)
                    self.assertEqual(receipts[1]['session_usage_before']['tokens_input'],7)
                    self.assertEqual(receipts[1]['session_usage_after']['tokens_input'],12)
                    self.assertEqual(receipts[0]['effective_models'],{'model':'vic_chat/fixture-model','small_model':'vic_chat/fixture-model'})
                prompts=json.loads((self.workspace/'native-fixture.json').read_text())['prompts']
                self.assertEqual(prompts[1:],[ 'P1_followup_001','P5'])
                self.assertNotIn('private-thinking',json.dumps(last))
                for receipt in receipts:
                    self.assertIn('private-thinking',Path(receipt['events_path']).read_text())

    def launch_count(self):
        path=self.workspace/'cli-starts.txt'
        return int(path.read_text()) if path.exists() else 0

    def test_missing_native_key_never_starts_cli_or_mutates_state(self):
        self.native_session('claude')
        before=self.session.state_path.read_bytes()
        with self.assertRaisesRegex(BridgeError,'native delivery key'):
            self.session.send('P1',{'phase':'P1'})
        self.assertEqual(self.launch_count(),0)
        self.assertEqual(self.session.status,'ready')
        self.assertIsNone(self.session.engine.active_turn)
        self.assertEqual(self.session.messages,[])
        self.assertEqual(self.session.state_path.read_bytes(),before)
        self.send_native('P1')
        self.assertEqual(self.launch_count(),1)

    def test_repeated_native_key_never_starts_cli_or_changes_completed_state(self):
        self.native_session('claude')
        self.send_native('P1')
        before=self.session.state_path.read_bytes()
        messages=json.dumps(self.session.messages,ensure_ascii=False)
        with self.assertRaisesRegex(BridgeError,'native delivery key'):
            self.session.send('duplicate',{'phase':'P1','_native_turn_key':'key-P1'})
        self.assertEqual(self.launch_count(),1)
        self.assertEqual(self.session.status,'ready')
        self.assertIsNone(self.session.engine.active_turn)
        self.assertEqual(json.dumps(self.session.messages,ensure_ascii=False),messages)
        self.assertEqual(self.session.state_path.read_bytes(),before)
        self.send_native('P5')
        self.assertEqual(self.launch_count(),2)

    def test_same_live_object_rejects_after_unknown_delivery_without_launching_cli(self):
        self.native_session('deepseek')
        self.scenarios['deepseek'].write_text(json.dumps({'fail_after_step':True}))
        self.session.send('P1',{'phase':'P1','_native_turn_key':'key-P1'})
        self.assertTrue(self.complete()['error'])
        self.assertEqual(self.launch_count(),1)
        for dispatch_status in ('unverified','dispatching'):
            with self.subTest(dispatch_status=dispatch_status):
                self.session.engine.native_dispatch['status']=dispatch_status
                before=self.session.state_path.read_bytes()
                messages=json.dumps(self.session.messages,ensure_ascii=False)
                with self.assertRaisesRegex(BridgeError,'Delivery of the previous turn is uncertain'):
                    self.session.send('P5',{'phase':'P5','_native_turn_key':'new-key'})
                self.assertEqual(self.launch_count(),1)
                self.assertEqual(self.session.status,'ready')
                self.assertIsNone(self.session.engine.active_turn)
                self.assertEqual(json.dumps(self.session.messages,ensure_ascii=False),messages)
                self.assertEqual(self.session.state_path.read_bytes(),before)

    def workspace_exists(self):
        return hasattr(self,'workspace') and self.workspace.exists()

    def test_wrong_resume_id_is_rejected_before_another_process(self):
        self.native_session('claude')
        first=self.send_native('P1')
        with self.assertRaisesRegex(BridgeError,'does not match'):
            self.session.connect(strict_resume=True,expected_thread_id='wrong-id')
        self.assertEqual(json.loads((self.workspace/'native-fixture.json').read_text())['turn'],1)

    def test_unknown_delivery_cannot_be_replayed_after_reload(self):
        self.native_session('claude')
        self.send_native('P1')
        self.session.close()
        saved=json.loads(self.session.state_path.read_text())
        saved['native_dispatch']={'key':'pending','status':'dispatching'}
        self.session.state_path.write_text(json.dumps(saved))
        self.session=HarnessSession(self.project,self.secret_config,self.runtime,self.config,
                                   workflow=self.workflow,job_id=JOB_ID,native_session_mode=True,
                                   native_workspace=self.workspace)
        with self.assertRaisesRegex(BridgeError,'Delivery of the previous turn is uncertain'):
            self.session.connect(strict_resume=True,expected_thread_id=saved['thread_id'])
        self.assertEqual(json.loads((self.workspace/'native-fixture.json').read_text())['turn'],1)

    def test_opencode_unknown_durable_session_is_rejected_before_cli(self):
        self.native_session('opencode')
        first=self.send_native('P1')
        import sqlite3
        database=self.workspace/'opencode-data/opencode/opencode.db'
        with sqlite3.connect(database) as db:
            db.execute('DELETE FROM session_v2')
        self.session.send('P5',{'phase':'P5','_native_turn_key':'key-P5'})
        result=self.complete()
        self.assertIn('does not exist',result['error'])
        self.assertEqual(json.loads((self.workspace/'native-fixture.json').read_text())['turn'],1)

    def test_failed_native_step_preserves_identity_and_usage_but_never_replays(self):
        self.native_session('deepseek')
        self.scenarios['deepseek'].write_text(json.dumps({'fail_after_step':True}))
        self.session.send('P1',{'phase':'P1','_native_turn_key':'key-P1'})
        result=self.complete()
        self.assertTrue(result['error'])
        saved=json.loads(self.session.state_path.read_text())
        receipt=saved['native_turn_receipts']['key-P1']
        self.assertEqual(receipt['session_id'],'native/exact:session')
        self.assertEqual(receipt['turn_id'],1)
        self.assertEqual(receipt['status'],'unverified')
        self.assertIn('"inputTokens": 5',Path(receipt['events_path']).read_text())
        self.session.close()
        self.session=HarnessSession(self.project,self.secret_config,self.runtime,self.config,
                                   workflow=self.workflow,job_id=JOB_ID,native_session_mode=True,
                                   native_workspace=self.workspace)
        with self.assertRaises(BridgeError):
            self.session.connect(strict_resume=True)

    def test_opencode_late_auxiliary_usage_is_flagged_and_preserved(self):
        self.native_session('opencode')
        self.send_native('P1')
        import sqlite3
        with sqlite3.connect(self.workspace/'opencode-data/opencode/opencode.db') as db:
            db.execute('UPDATE session_v2 SET tokens_input=tokens_input+2,tokens_output=tokens_output+1')
        self.send_native('P5')
        saved=json.loads(self.session.state_path.read_text())
        receipt=saved['native_turn_receipts']['key-P5']
        self.assertTrue(receipt['late_usage_detected'])
        self.assertFalse(receipt['usage_quiescent_verified'])
        self.assertEqual(receipt['session_usage_gap']['tokens_input'],2)
        self.assertEqual(receipt['usage_gap_origin_turn_key'],'key-P1')

    def test_native_ids_are_preserved_and_wrong_event_session_fails(self):
        identity=NativeIdentity('deepseek','session/native:1')
        identity.feed({'type':'session','sessionId':'session/native:1'})
        identity.feed({'type':'status','phase':'turn_end','turn':0})
        self.assertEqual(identity.receipt()['turn_id'],0)
        with self.assertRaisesRegex(ValueError,'differs'):
            identity.feed({'type':'session','sessionId':'another'})

if __name__=='__main__': unittest.main()
