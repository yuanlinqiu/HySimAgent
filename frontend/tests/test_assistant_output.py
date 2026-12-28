"""Provider reasoning markers must never become answer bubbles or SSE output."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from backend.codex_bridge import CodexBridge, answer_text


class AssistantOutputTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='vic-answer-')
        root = Path(self.temp.name)
        self.bridge = CodexBridge(root, root / 'missing.toml', root / 'runtime')
        self.bridge.thread_id = 'thread-answer'

    def tearDown(self):
        self.bridge.close()
        self.temp.cleanup()

    def event(self, method, **params):
        self.bridge._event(dict(method=method, params=dict(threadId='thread-answer', **params)))

    def test_split_orphan_closing_tag_is_hidden_and_answer_survives(self):
        for chunk in ['</thi', 'nk>', '\n最终结果。']:
            self.event('item/agentMessage/delta', itemId='answer', delta=chunk)
        self.event('item/completed', item=dict(type='agentMessage', id='answer', text='</think>\n最终结果。'))
        self.assertEqual(self.bridge.snapshot()['messages'][-1]['text'], '最终结果。')
        rendered = ''
        for event in self.bridge.events:
            if event['type'] == 'message':
                rendered = event['message']['text']
            elif event['type'] == 'delta':
                rendered += event['text']
            self.assertNotIn('</thi', rendered)

    def test_reasoning_body_never_enters_events_even_one_character_at_a_time(self):
        for index, raw in enumerate(('<thinking>内部思考内容</thinking>最终结果。', '<THINK >内部思考内容</THINK >最终结果。')):
            for chunk in raw:
                self.event('item/agentMessage/delta', itemId=f'answer-{index}', delta=chunk)
            self.event('item/completed', item=dict(type='agentMessage', id=f'answer-{index}', text=raw))
            self.assertEqual(self.bridge.snapshot()['messages'][-1]['text'], '最终结果。')
        for event in self.bridge.events:
            self.assertNotIn('内部', str(event))
            self.assertNotIn('<think', str(event).lower())

    def test_marker_only_turn_reports_missing_reply_instead_of_faking_a_result(self):
        self.event('turn/started', turn=dict(id='turn'))
        self.event('item/completed', item=dict(type='agentMessage', id='empty', text='</thinking>'))
        self.event('turn/completed', turn=dict(id='turn', status='completed'))
        state = self.bridge.snapshot()
        self.assertEqual(state['messages'][-1]['text'], '')
        self.assertIn('returned no displayable response', state['error'])

    def test_normal_reply_after_marker_only_item_is_preserved(self):
        self.event('turn/started', turn=dict(id='turn'))
        self.event('item/completed', item=dict(type='agentMessage', id='empty', text='</think>'))
        self.event('item/completed', item=dict(type='agentMessage', id='answer', text='流量数据不可用。'))
        self.event('turn/completed', turn=dict(id='turn', status='completed'))
        self.assertEqual(self.bridge.messages[-1]['text'], '流量数据不可用。')
        self.assertEqual(self.bridge.error, '')

    def test_history_is_filtered_without_editing_the_persisted_source(self):
        import json
        saved = dict(messages=[dict(id='a', role='assistant', text='</think>结果', status='completed'),
                               dict(id='u', role='user', text='为何显示 </think>？', status='completed')])
        self.bridge.state_path.parent.mkdir(parents=True)
        self.bridge.state_path.write_text(json.dumps(saved))
        restored = CodexBridge(self.bridge.project, self.bridge.config_path, self.bridge.runtime)
        self.assertEqual(restored.messages[0]['text'], '结果')
        self.assertEqual(restored.messages[1]['text'], saved['messages'][1]['text'])
        self.assertEqual(json.loads(self.bridge.state_path.read_text()), saved)
        restored.close()

    def test_quoted_tags_and_ordinary_markdown_survive(self):
        for text in ('正常正文\n\n|项目|结果|', '说明 `</think>` 标签。', '```xml\n<think>示例</think>\n```'):
            self.assertEqual(answer_text(text), text)
        self.assertEqual(answer_text('<think>未完成的思考'), '')
        self.assertEqual(answer_text('正常结论\n</THINKING>'), '正常结论\n')

    def test_message_phase_is_available_during_streaming_and_survives_completion_and_reload(self):
        self.event('turn/started', turn=dict(id='turn'))
        self.event('item/started', turnId='turn', item=dict(type='agentMessage', id='progress', phase='commentary', text=''))
        self.event('item/agentMessage/delta', turnId='turn', itemId='progress', delta='正在准备输入。')
        self.assertEqual(self.bridge.messages[-1]['phase'], 'commentary')
        self.event('item/completed', turnId='turn', item=dict(type='agentMessage', id='progress', text='正在准备输入。'))
        self.event('item/started', turnId='turn', item=dict(type='agentMessage', id='final', phase='final_answer', text=''))
        self.event('item/agentMessage/delta', turnId='turn', itemId='final', delta='| 项目 | 内容 |')
        self.event('item/completed', turnId='turn', item=dict(type='agentMessage', id='final', phase='final_answer', text='| 项目 | 内容 |'))
        self.event('turn/completed', turn=dict(id='turn', status='completed'))
        self.assertEqual([m['phase'] for m in self.bridge.messages], ['commentary', 'final_answer'])
        self.assertTrue(all(m['turn_status'] == 'completed' for m in self.bridge.messages))
        restored = CodexBridge(self.bridge.project, self.bridge.config_path, self.bridge.runtime)
        self.assertEqual(restored.messages, self.bridge.messages)
        restored.close()

    def test_failed_turn_keeps_its_completed_progress_distinct_from_an_answer(self):
        self.event('turn/started', turn=dict(id='turn'))
        self.event('item/completed', item=dict(type='agentMessage', id='progress', text='已启动任务。'))
        self.event('turn/completed', turn=dict(id='turn', status='failed', error={'message':'断开'}))
        self.assertEqual(self.bridge.messages[-1]['turn_status'], 'failed')

    def test_reasoning_items_are_not_exposed_as_process_messages(self):
        self.event('item/completed', item=dict(type='reasoning', id='private', text='private reasoning'))
        self.assertEqual(self.bridge.messages, [])

    def test_idle_disconnect_preserves_completed_turn_but_active_disconnect_marks_progress(self):
        self.event('turn/started', turn=dict(id='finished'))
        self.event('item/completed', item=dict(type='agentMessage', id='answer', text='已完成。'))
        self.event('turn/completed', turn=dict(id='finished', status='completed'))
        self.bridge.rpc = Mock()
        self.bridge.rpc.process.poll.return_value = 1
        self.event('bridge/disconnected')
        self.assertEqual(self.bridge.messages[-1]['turn_status'], 'completed')
        self.bridge.status = 'running'
        self.event('turn/started', turn=dict(id='active'))
        self.event('item/completed', item=dict(type='agentMessage', id='progress', text='正在检查。'))
        self.event('bridge/disconnected')
        self.assertEqual(self.bridge.messages[-1]['turn_status'], 'interrupted')
        self.assertEqual(self.bridge.messages[0]['turn_status'], 'completed')

    def test_tilde_and_long_fences_preserve_literal_reasoning_tags(self):
        for text in (
                '~~~xml\n<thinking>literal XML</thinking>\n~~~\nFinal answer',
                '~~~~xml\n~~~\n<thinking>literal XML</thinking>\n~~~~\nFinal answer',
                '````xml\n```\n<thinking>literal XML</thinking>\n````\nFinal answer',
                '~~~xml\n```\n<thinking>literal XML</thinking>\n~~~\nFinal answer'):
            with self.subTest(text=text):
                self.assertEqual(answer_text(text), text)
                for end in range(len(text) + 1):
                    self.assertEqual(answer_text(text[:end], streaming=True), text[:end])


    def test_malformed_tool_final_is_failed_even_after_valid_progress(self):
        for final in ('kitten<tool_call>\n<tool_call>\n</tool_call>\n</tool_call>',
                      '\n<tool_call>\n<tool_call>\n</tool_call>\n</tool_call>'):
            with self.subTest(final=final):
                self.event('turn/started', turn=dict(id='turn'))
                self.event('item/completed', item=dict(type='agentMessage',id='progress-'+str(len(self.bridge.messages)),text='已读取参数文件。'))
                self.event('item/completed', item=dict(type='agentMessage',id='bad-'+str(len(self.bridge.messages)),phase='final_answer',text=final))
                self.event('turn/completed', turn=dict(id='turn',status='completed'))
                self.assertIn('returned tool-call text without executing the tool',self.bridge.error)
                self.assertEqual(self.bridge.messages[-1]['turn_status'],'failed')
                self.assertEqual(self.bridge.messages[-1]['text'],final)

    def test_explained_or_quoted_tool_tags_are_not_an_error(self):
        for final in ('标签 `<tool_call>` 没有执行。', '```xml\n<tool_call></tool_call>\n```',
                      '示例：<tool_call></tool_call>，这里是说明文本。'):
            self.event('turn/started',turn=dict(id='turn'))
            self.event('item/completed',item=dict(type='agentMessage',id='answer-'+str(len(self.bridge.messages)),text=final))
            self.event('turn/completed',turn=dict(id='turn',status='completed'))
            self.assertEqual(self.bridge.error,'')


if __name__ == '__main__':
    unittest.main()
