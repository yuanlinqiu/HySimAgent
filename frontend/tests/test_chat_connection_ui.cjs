const assert = require('node:assert/strict');
const test = require('node:test');
const vm = require('node:vm');
const fs = require('node:fs');

const settle = () => new Promise(resolve => setImmediate(resolve));
const deferred = () => {
  let resolve, reject;
  const promise = new Promise((done, fail) => { resolve = done; reject = fail; });
  return {promise, resolve, reject};
};
const profiles = [
  {id: 'codex-a', harness: 'codex', model: 'model-a', available: true},
  {id: 'codex-b', harness: 'codex', model: 'model-b', available: true},
  {id: 'claude-a', harness: 'claude', model: 'model-c', available: true},
];
function snapshot(jobId = 'record-a', id = 'codex-a', extra = {}) {
  const profile = profiles.find(value => value.id === id);
  return {job_id: jobId, status: 'ready', connected: true, configured: true, model: profile.model,
    harness: profile.harness, harness_label: profile.harness === 'codex' ? 'Codex' : 'Claude Code',
    selected_profile: id, profile: id, profile_override: id, error: '', messages: [], ...extra};
}

function fixture(respond) {
  const elements = new Map(), sources = [], requests = [], renders = [];
  const element = (tag = 'div') => ({tagName: tag.toUpperCase(), value: '', textContent: '', children: [],
    dataset: {}, attributes: {}, style: {}, disabled: false, hidden: false, events: {},
    scrollHeight: 100, scrollTop: 0, clientHeight: 100, firstChild: {nodeValue: ''},
    append(...children) { this.children.push(...children); },
    replaceChildren(...children) { this.children = children; },
    prepend(...children) { this.children.unshift(...children); },
    addEventListener(type, listener) { (this.events[type] ||= []).push(listener); },
    setAttribute(name, value) { this.attributes[name] = value; },
    querySelector(selector) { return (this.queried ||= {})[selector] ||= element(); },
    classList: {toggle() {}, remove() {}, add() {}}, focus() { this.focused = true; },
  });
  const $ = id => { if (!elements.has(id)) elements.set(id, element()); return elements.get(id); };
  const window = element(), document = {...element(), createElement: element,
    createTextNode: text => ({nodeValue: text}), querySelector: () => null};
  window.WorkbenchChatHistory = {createRenderer: () => ({render(messages) { renders.push(messages); }, reset() {}})};
  const state = {job: 'record-a', result: {}, configReady: true, configurationRevision: 1,
    selected: {comid: 123}, draft: null};
  class EventSource {
    constructor(url) { this.url = url; this.closed = false; sources.push(this); }
    close() { this.closed = true; }
    emit(value) { this.onmessage({data: JSON.stringify(value)}); }
  }
  const api = async (path, options) => {
    const request = {path, method: options?.method || 'GET', body: options?.body ? JSON.parse(options.body) : undefined};
    requests.push(request);
    if (path === '/api/harnesses') return {default_profile: 'codex-a', profiles};
    return respond(request);
  };
  $('assistant-panel').hidden = true;
  const sandbox = {window, document, $, state, api, EventSource, loadConfiguration() {}};
  const app = fs.readFileSync(require.resolve('../public/app.js'), 'utf8');
  vm.runInNewContext(app.match(/function extractionModes\([^]*?\n\}/)[0], sandbox);
  for (const file of ['chat-selection.js', 'chat.js']) {
    vm.runInNewContext(fs.readFileSync(require.resolve('../public/' + file), 'utf8'), sandbox, {filename: file});
  }
  const fire = (target, type) => {
    const node = typeof target === 'string' ? $(target) : target;
    for (const listener of node.events[type] || []) listener({});
  };
  const open = async (value = snapshot()) => {
    fire('chat-toggle', 'click'); await settle();
    sources.at(-1).emit({type: 'snapshot', snapshot: value}); await settle();
  };
  return {$, state, window, document, sources, requests, renders, fire, open};
}

test('language changes keep the connection, saved model, and unsent text', async () => {
  const f = fixture(() => assert.fail('changing language must not reconnect'));
  await f.open();
  f.$('chat-input').value = 'Draft message';
  const requestCount = f.requests.length;
  const translations = {'已连接': 'Connected', '向 {harness} 提问…': 'Ask {harness}…'};
  f.window.vicI18n = {
    locale: 'en',
    t(source, values = {}) {
      return (this.locale === 'en' ? translations[source] || source : source)
        .replace(/\{(\w+)\}/g, (_, key) => values[key]);
    },
  };
  f.fire(f.document, 'vic:languagechange');
  assert.equal(f.$('chat-status').textContent, 'Connected');
  assert.equal(f.$('chat-input').placeholder, 'Ask Codex…');
  assert.equal(f.$('chat-input').value, 'Draft message');
  assert.equal(f.$('chat-model').value, 'codex-a');
  assert.equal(f.sources.length, 1);
  assert.equal(f.sources[0].closed, false);
  assert.equal(f.requests.length, requestCount);
  f.window.vicI18n.locale = 'zh-CN';
  f.fire(f.document, 'vic:languagechange');
  assert.equal(f.$('chat-status').textContent, '已连接');
});

test('each chat turn sends the current UI language and keeps the submitted text', async () => {
  const f = fixture(() => ({accepted: true}));
  const {window} = f;
  vm.runInNewContext(fs.readFileSync(require.resolve('../public/i18n-en.js'), 'utf8'), {window});
  window.vicI18n = {locale: 'en', t(source) {
    return this.locale === 'en' ? window.vicEnglish[source] ?? source : source;
  }};
  await f.open();
  f.state.draft = {purpose: 'simulation'};
  for (const [purpose, expected] of [['simulation', 'Start simulation with the current configuration'],
                                     ['calibration', 'Start calibration with the current configuration']]) {
    f.state.draft.purpose = purpose;
    f.fire('chat-run', 'click');
    await settle();
    assert.deepEqual(f.requests.at(-1).body,
      {text: expected, configuration_revision: 1, ui_language: 'en', job_id: 'record-a'});
  }
  window.vicI18n.locale = 'zh-CN';
  f.fire(f.document, 'vic:languagechange');
  f.$('chat-input').value = 'Which basin is this?';
  f.fire('chat-input', 'input');
  f.fire('chat-send', 'click');
  await settle();
  assert.deepEqual(f.requests.at(-1).body,
    {text: 'Which basin is this?', configuration_revision: 1, ui_language: 'zh-CN', job_id: 'record-a'});
});

test('historical D8 records retain chat but cannot launch a configured run', async () => {
  const f = fixture(() => assert.fail('a historical D8 draft cannot start a run'));
  f.state.result = {report: {scope: 'custom_station_d8'}};
  f.state.draft = {purpose: 'calibration'};
  await f.open();
  assert.equal(f.$('chat-run').hidden, true);
  assert.equal(f.$('chat-run').disabled, true);
  assert.equal(f.$('chat-input').disabled, false);
  assert.equal(f.$('chat-input').placeholder, '向 Codex 提问…');
  f.fire('chat-run', 'click'); await settle();
  assert.equal(f.$('chat-input').value, '');

  f.state.result = {report: {scope: 'merit_unit_upstream'}};
  f.fire(f.window, 'configurationchange');
  assert.equal(f.$('chat-run').hidden, false);
  assert.equal(f.$('chat-run').disabled, false);
});

test('the real chat controller posts the selected profile and record, and refresh preserves that selection', async () => {
  const pending = deferred();
  const f = fixture(request => {
    assert.equal(request.path, '/api/chat/connect');
    return pending.promise;
  });
  await f.open();
  f.$('chat-model').value = 'codex-b'; f.fire('chat-model', 'change');
  assert.deepEqual(f.requests.at(-1), {path: '/api/chat/connect', method: 'POST', body: {profile: 'codex-b', job_id: 'record-a'}});
  assert.equal(f.$('chat-input').disabled, true, 'messages cannot race the reconnect');
  assert.equal(f.$('chat-model').disabled, true);
  pending.resolve(snapshot('record-a', 'codex-b')); await settle();
  assert.equal(f.$('chat-model').value, 'codex-b');
  assert.equal(f.$('chat-input').disabled, false);
  f.fire('chat-profiles-refresh', 'click'); await settle();
  assert.equal(f.requests.at(-1).path, '/api/harnesses');
  assert.equal(f.requests.filter(item => item.method === 'POST').length, 1);
  assert.equal(f.$('chat-model').value, 'codex-b');
});

test('a failed reconnect reads server status and restores the actual harness and model', async () => {
  const f = fixture(request => {
    if (request.path === '/api/chat/connect') throw new Error('fixture rejected selected profile');
    assert.equal(request.path, '/api/chat/status?job_id=record-a');
    return snapshot();
  });
  await f.open();
  f.$('chat-harness').value = 'claude'; f.fire('chat-harness', 'change'); await settle();
  assert.deepEqual(f.requests.filter(request => request.method === 'POST').map(request => request.body),
    [{profile: 'claude-a', job_id: 'record-a'}]);
  assert.equal(f.requests.at(-1).path, '/api/chat/status?job_id=record-a');
  assert.equal(f.$('chat-harness').value, 'codex');
  assert.equal(f.$('chat-model').value, 'codex-a');
  assert.equal(f.$('chat-status').textContent, '已连接');
  assert.equal(f.$('chat-error').textContent, 'fixture rejected selected profile');
  assert.equal(f.$('chat-error').hidden, false);
});

test('successful server snapshots preserve each harness model across round trips', async () => {
  const f = fixture(request => snapshot(request.body.job_id, request.body.profile));
  await f.open(snapshot('record-a', 'codex-b'));
  f.$('chat-harness').value = 'claude'; f.fire('chat-harness', 'change'); await settle();
  assert.equal(f.$('chat-model').value, 'claude-a');
  f.$('chat-harness').value = 'codex'; f.fire('chat-harness', 'change'); await settle();
  assert.equal(f.$('chat-model').value, 'codex-b');
  assert.deepEqual(f.requests.filter(request => request.method === 'POST').map(request => request.body.profile),
    ['claude-a', 'codex-b']);
});

test('a failed model selection cannot replace the confirmed choice used for the next harness round trip', async () => {
  const f = fixture(request => {
    if (request.path.startsWith('/api/chat/status')) return snapshot('record-a', 'codex-b', {error: 'failed candidate'});
    if (request.body.profile === 'codex-a') throw new Error('failed candidate');
    return snapshot(request.body.job_id, request.body.profile);
  });
  await f.open(snapshot('record-a', 'codex-b'));
  f.$('chat-model').value = 'codex-a'; f.fire('chat-model', 'change'); await settle();
  f.$('chat-harness').value = 'claude'; f.fire('chat-harness', 'change'); await settle();
  f.$('chat-harness').value = 'codex'; f.fire('chat-harness', 'change'); await settle();
  assert.equal(f.$('chat-model').value, 'codex-b');
  assert.deepEqual(f.requests.filter(request => request.method === 'POST').map(request => request.body.profile),
    ['codex-a', 'claude-a', 'codex-b']);
});

test('a late connect response and old SSE events cannot replace the newly selected record', async () => {
  const pending = deferred();
  const f = fixture(() => pending.promise); await f.open();
  const firstStream = f.sources[0];
  f.$('chat-model').value = 'codex-b'; f.fire('chat-model', 'change');
  f.state.job = 'record-b'; f.fire(f.window, 'recordchange');
  assert.equal(firstStream.closed, true);
  assert.equal(f.sources.at(-1).url, '/api/chat/events?job_id=record-b');
  f.sources.at(-1).emit({type: 'snapshot', snapshot: snapshot('record-b', 'claude-a')});
  pending.resolve(snapshot('record-a', 'codex-b', {messages: [{id: 'stale', role: 'assistant', text: 'old record'}]}));
  firstStream.emit({type: 'state', status: 'running', model: 'stale-model', harness_label: 'Stale harness', error: 'stale-error'});
  await settle();
  assert.equal(f.$('chat-harness').value, 'claude');
  assert.equal(f.$('chat-model').value, 'claude-a');
  assert.equal(f.$('chat-title').textContent, 'Claude Code');
  assert.equal(f.$('chat-status').textContent, '已连接');
  assert.equal(f.$('chat-error').hidden, true);
  assert.equal(f.renders.some(messages => messages.some(message => message.id === 'stale')), false);
});

test('a failed connect from the previous record does not fetch or apply its status', async () => {
  const pending = deferred();
  const f = fixture(() => pending.promise); await f.open();
  f.$('chat-model').value = 'codex-b'; f.fire('chat-model', 'change');
  f.state.job = 'record-b'; f.fire(f.window, 'recordchange');
  f.sources.at(-1).emit({type: 'snapshot', snapshot: snapshot('record-b', 'claude-a')});
  pending.reject(new Error('old record connection failed')); await settle();
  assert.equal(f.requests.some(request => request.path.startsWith('/api/chat/status')), false);
  assert.equal(f.$('chat-model').value, 'claude-a');
  assert.equal(f.$('chat-error').hidden, true);
});

test('a deleted saved override remains visibly unregistered instead of displaying the default', async () => {
  const f = fixture(() => { throw new Error('no connection request expected'); });
  await f.open(snapshot('record-a', 'codex-a', {configured: false, selected_profile: '',
    profile_override: 'removed-profile', error: 'selected profile no longer exists'}));
  assert.equal(f.$('chat-model').value, 'removed-profile');
  const removed = f.$('chat-model').children.find(option => option.value === 'removed-profile');
  assert.ok(removed);
  assert.equal(removed.disabled, true);
  assert.match(removed.textContent, /未登记/);
  assert.equal(f.$('chat-model').disabled, false);
  assert.equal(f.requests.filter(request => request.method === 'POST').length, 0);
});
