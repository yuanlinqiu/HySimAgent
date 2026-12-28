"""Provider snapshots and native step replays must not inflate per-turn usage."""
from pathlib import Path
import tempfile
import unittest
from backend.turn_telemetry import TurnMeter


class NativeTurnMeterTests(unittest.TestCase):
    def meter(self,harness):
        temporary=tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root=Path(temporary.name)
        return TurnMeter(root/'telemetry','task-session','a'*32,harness,'fixture-model','native-session',root/'native')

    def test_dsh_counts_unique_failed_and_completed_steps_without_terminal_usage(self):
        meter=self.meter('deepseek')
        first=dict(type='status',phase='step_end',turn=0,step=0,
                   usage=dict(inputTokens=5,outputTokens=2,cacheReadTokens=3))
        second=dict(type='status',phase='step_end',turn=0,step=1,
                    usage=dict(inputTokens=7,outputTokens=3,cacheReadTokens=4))
        for event in [first,first,second,dict(type='status',phase='turn_end',turn=0),
                      dict(type='final',sessionId='native-session')]:
            meter.cli_event('deepseek',event)
        meter.finish('failed',0,[])
        self.assertEqual(meter.record['tokens'],dict(input_tokens=12,output_tokens=5,cached_input_tokens=7))
        self.assertEqual(len(meter.record['provider_records']),2)
        self.assertEqual(meter.record['turn_id'],0)

    def test_dsh_missing_step_usage_keeps_total_unknown(self):
        meter=self.meter('deepseek')
        meter.cli_event('deepseek',dict(type='status',phase='step_end',turn=1,step=0,
                                       usage=dict(inputTokens=5,outputTokens=2)))
        meter.cli_event('deepseek',dict(type='status',phase='step_end',turn=1,step=1))
        meter.finish('failed',1,[])
        self.assertIsNone(meter.record['tokens'])
        self.assertEqual(meter.record['token_coverage'],'unknown')
        self.assertEqual(len(meter.record['provider_records']),1)

    def test_claude_result_snapshot_is_authoritative_and_not_added_to_responses(self):
        meter=self.meter('claude')
        response=dict(type='assistant',uuid='event-1',message=dict(id='response-1',usage=dict(input_tokens=6,output_tokens=2)))
        total=dict(type='result',uuid='native-turn/exact',usage=dict(input_tokens=10,output_tokens=4))
        for event in [response,response,total,total]:
            meter.cli_event('claude',event)
        meter.finish('completed','native-turn/exact',[])
        self.assertEqual(meter.record['tokens'],dict(input_tokens=10,output_tokens=4))
        self.assertEqual(len(meter.record['provider_records']),2)

    def test_opencode_replayed_step_id_is_not_charged_again(self):
        meter=self.meter('opencode')
        event=dict(type='step_finish',sessionID='native-session',part=dict(
            id='native-part',messageID='native-assistant',tokens=dict(input=9,output=3,cache=dict(read=1,write=0))))
        meter.cli_event('opencode',event);meter.cli_event('opencode',event)
        meter.finish('completed','native-user',[])
        self.assertEqual(meter.record['tokens']['input_tokens'],9)
        self.assertEqual(len(meter.record['provider_records']),1)


if __name__ == '__main__': unittest.main()
