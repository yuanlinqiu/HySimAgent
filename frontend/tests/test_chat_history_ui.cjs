const assert = require('node:assert/strict');
const test = require('node:test');
const {groupMessages, createRenderer} = require('../public/chat-history.js');

const user = (id = 'u') => ({id, role: 'user', text: '开始试运行', status: 'completed'});
const reply = (id, text, phase, status = 'completed') => ({id, role: 'assistant', text, phase, status});
const table = '| 项目 | 内容 |\n| --- | --- |\n| 状态 | 完成 |';

function fixture() {
  class Element {
    constructor(tag) { this.tagName = tag.toUpperCase(); this.children = []; this.dataset = {}; this.open = false; this.attributes = {}; }
    get firstChild() { return this.children[0] || null; }
    append(...nodes) { for (const node of nodes) this.insertBefore(node, null); }
    insertBefore(node, before) {
      node.remove(); const index = before ? this.children.indexOf(before) : this.children.length;
      this.children.splice(index, 0, node); node.parentNode = this;
    }
    remove() { if (this.parentNode) { const siblings = this.parentNode.children; siblings.splice(siblings.indexOf(this), 1); this.parentNode = null; } }
    replaceChildren(...nodes) { for (const child of [...this.children]) child.remove(); this.append(...nodes); }
    setAttribute(key, value) { this.attributes[key] = value; }
  }
  const root = new Element('div');
  root.ownerDocument = {createElement: tag => new Element(tag)};
  const renderer = createRenderer({root, renderText(node, text) { node.textContent = text; }});
  const find = (tag, from = root) => from.children.flatMap(child => [child, ...find(tag, child)]).filter(node => node.tagName === tag.toUpperCase());
  return {root, renderer, find};
}

test('answer separators do not split fenced examples or ordinary English explanations', () => {
  for (const body of ["This is the result.\n\nNeed more context? Read the report.",
    "Example:\n```text\nFinal answer:\nLet's produce final.\n```\nKeep this explanation.",
    "Example:\n~~~~text\n```\nFinal answer:\n~~~~\nKeep this explanation."]) {
    const group = groupMessages([user(), reply('f', body, 'final_answer')])[0];
    assert.equal(group.process.length, 0);
    assert.equal(group.answers[0].text, body);
  }
});

test('running turns expand, then the completed final collapses once without hiding the table', () => {
  const f = fixture();
  const messages = [user(), reply('p', '准备输入', 'commentary')];
  f.renderer.render(messages, {running: true});
  const details = f.find('details')[0];
  assert.equal(details.open, true);
  details.open = false;
  f.renderer.render([...messages, reply('p2', '运行中', 'commentary')], {running: true});
  assert.equal(f.find('details')[0], details);
  assert.equal(details.open, false, 'new progress must respect manual collapse');
  details.open = true;
  messages.push(reply('final', table, 'final_answer', 'streaming'));
  f.renderer.render(messages, {running: true});
  assert.equal(details.open, true, 'wait for the final item to finish');
  messages.at(-1).status = 'completed';
  f.renderer.render(messages, {running: true});
  assert.equal(details.open, false);
  const final = f.find('article').find(node => node.dataset.messageId === 'final');
  assert.equal(final.textContent, table);
  assert.equal(final.parentNode.className, 'chat-answers');
  details.open = true;
  f.renderer.render(messages);
  assert.equal(details.open, true, 'snapshot/reconnect must retain manually expanded history');
});

test('failed or interrupted turns do not promote a progress update to a final answer', () => {
  for (const outcome of ['failed', 'interrupted']) {
    const message = {...reply('p', '进度记录', 'commentary'), turn_status: outcome};
    const group = groupMessages([user(), message])[0];
    assert.equal(group.answers.length, 0);
    assert.equal(group.process.length, 1);
    assert.equal(group.finalComplete, false);
  }
});

test('explicit partial answers stay visible, commentary tables remain process, and turns stay separate', () => {
  const groups = groupMessages([user('u1'), reply('p', table, 'commentary'), reply('a', '部分结果', 'partial_answer'),
    reply('f', '最终结论', 'final_answer'), user('u2'), reply('p2', '新一轮处理', 'commentary', 'streaming')], {running: true});
  assert.deepEqual(groups[0].process.map(m => m.id), ['p']);
  assert.deepEqual(groups[0].answers.map(m => m.id), ['a', 'f']);
  assert.equal(groups[0].active, false);
  assert.equal(groups[1].active, true);
  assert.equal(groups[1].answers.length, 0);
});

test('empty tagged messages leave no group and a new record resets disclosure state', () => {
  const f = fixture();
  f.renderer.render([user(), reply('blank', '', 'commentary')]);
  assert.equal(f.find('details').length, 0);
  f.renderer.render([user(), reply('p', '过程', 'commentary'), reply('f', table, 'final_answer')]);
  f.find('details')[0].open = true;
  f.renderer.reset();
  assert.equal(f.root.children.length, 0);
  f.renderer.render([user(), reply('p', '过程', 'commentary'), reply('f', table, 'final_answer')]);
  assert.equal(f.find('details')[0].open, false);
});

test('a provider tool error is shown in the process and leaves saved messages intact', () => {
  const error = {...reply('f', '<tool_call></tool_call>', 'commentary', 'failed'), output_error: 'invalid_tool_text'};
  const values = [user(), reply('p', '已读取文件', 'commentary'), error];
  const saved = JSON.stringify(values), group = groupMessages(values)[0];
  assert.equal(group.answers.length, 0);
  assert.equal(group.finalComplete, false);
  assert.equal(group.invalid, true);
  assert.equal(JSON.stringify(values), saved);
  const view = fixture(); view.renderer.render(values);
  assert.equal(view.find('span').find(n => n.className === 'chat-process-status').textContent, '回复异常');
});
