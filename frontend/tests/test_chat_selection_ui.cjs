const assert = require('node:assert/strict');
const test = require('node:test');
const vm = require('node:vm');
const fs = require('node:fs');

const catalog = () => ({default_profile: 'codex-b', profiles: [
  {id: 'codex-a', harness: 'codex', model: 'model-a', available: true},
  {id: 'codex-b', harness: 'codex', model: 'model-b', available: true},
  {id: 'codex-unavailable', harness: 'codex', model: 'model-c', available: false},
  {id: 'claude-a', harness: 'claude', model: 'model-d', available: true},
  {id: 'claude-b', harness: 'claude', model: 'model-e', available: true},
  {id: 'deepseek-unavailable', harness: 'deepseek', model: 'model-f', available: false},
]});

function fixture(api = async () => catalog()) {
  const elements = new Map(), selected = [], requests = [], errors = [];
  const element = () => ({value: '', textContent: '', children: [], dataset: {}, disabled: false, events: {},
    replaceChildren(...children) { this.children = children; },
    prepend(...children) { this.children.unshift(...children); },
    addEventListener(type, listener) { (this.events[type] ||= []).push(listener); },
  });
  const $ = id => { if (!elements.has(id)) elements.set(id, element()); return elements.get(id); };
  const sandbox = {module: {exports: {}}, document: {createElement: element}};
  vm.runInNewContext(fs.readFileSync(require.resolve('../public/chat-selection.js'), 'utf8'), sandbox);
  const controller = sandbox.module.exports.createController({$, api(path) { requests.push(path); return api(path); },
    onSelect(profile) { selected.push(profile); }, onError(message) { errors.push(message); }});
  const fire = (id, type = 'change') => Promise.all(($(id).events[type] || []).map(listener => listener({})));
  const options = id => $(id).children.map(node => ({value: node.value, text: node.textContent, disabled: node.disabled}));
  const update = value => controller.update({jobId: 'record-a', profile: 'codex-a', override: 'codex-a',
    harness: 'codex', busy: false, online: true, confirmedProfile: '', boundModel: '', ...value});
  return {controller, $, fire, options, update, selected, requests, errors};
}

test('model options are filtered by harness and selection submits the profile ID', async () => {
  const f = fixture(); f.update({}); await f.controller.load();
  assert.deepEqual(f.requests, ['/api/harnesses']);
  assert.deepEqual(f.options('chat-model').map(option => option.value), ['codex-a', 'codex-b', 'codex-unavailable']);
  assert.equal(f.$('chat-harness').value, 'codex');
  assert.equal(f.$('chat-model').value, 'codex-a');
  assert.match(f.options('chat-model')[1].text, /model-b/);
  f.$('chat-model').value = 'codex-b'; await f.fire('chat-model');
  assert.deepEqual(f.selected, ['codex-b']);
  f.update({profile: 'codex-b', override: 'codex-b'});
  assert.equal(f.$('chat-model').value, 'codex-b');
});

test('changing harness preserves the current model when the target offers the same model name', async () => {
  const shared = catalog();
  shared.profiles.find(profile => profile.id === 'claude-b').model = 'model-b';
  const f = fixture(async () => shared);
  f.update({profile: 'codex-b', override: 'codex-b'}); await f.controller.load();
  f.$('chat-harness').value = 'claude'; await f.fire('chat-harness');
  assert.deepEqual(f.selected, ['claude-b']);
});

test('changing harness restores this record last confirmed model when there is no shared model', async () => {
  const f = fixture(); f.update({confirmedProfile: 'codex-a'}); await f.controller.load();
  f.update({profile: 'claude-b', override: 'claude-b', harness: 'claude', confirmedProfile: 'claude-b'});
  f.$('chat-harness').value = 'codex'; await f.fire('chat-harness');
  assert.deepEqual(f.selected, ['codex-a']);
});

test('a matching model takes priority over the target harness previously confirmed profile', async () => {
  const shared = catalog();
  shared.profiles.find(profile => profile.id === 'claude-b').model = 'model-b';
  const f = fixture(async () => shared);
  f.update({profile: 'claude-a', override: 'claude-a', harness: 'claude', confirmedProfile: 'claude-a'});
  await f.controller.load();
  f.update({profile: 'codex-b', override: 'codex-b', confirmedProfile: 'codex-b'});
  f.$('chat-harness').value = 'claude'; await f.fire('chat-harness');
  assert.deepEqual(f.selected, ['claude-b']);
});

test('remembered models belong to one extraction record', async () => {
  const f = fixture(); f.update({confirmedProfile: 'codex-a'}); await f.controller.load();
  f.update({jobId: 'record-b', profile: 'codex-b', override: 'codex-b', confirmedProfile: 'codex-b'});
  f.update({jobId: 'record-b', profile: 'claude-a', override: 'claude-a', harness: 'claude', confirmedProfile: 'claude-a'});
  f.$('chat-harness').value = 'codex'; await f.fire('chat-harness');
  f.update({jobId: 'record-a', profile: 'claude-b', override: 'claude-b', harness: 'claude', confirmedProfile: 'claude-b'});
  f.$('chat-harness').value = 'codex'; await f.fire('chat-harness');
  f.update({jobId: 'record-c', profile: 'claude-b', override: 'claude-b', harness: 'claude', confirmedProfile: 'claude-b'});
  f.$('chat-harness').value = 'codex'; await f.fire('chat-harness');
  assert.deepEqual(f.selected, ['codex-b', 'codex-a', 'codex-b']);
});

test('failed and busy changes cannot overwrite the last confirmed model', async () => {
  const f = fixture(); f.update({confirmedProfile: 'codex-a'}); await f.controller.load();
  f.$('chat-model').value = 'codex-b'; await f.fire('chat-model');
  f.update({profile: 'codex-b', override: 'codex-b', busy: true, confirmedProfile: 'codex-b'});
  f.update({profile: 'codex-b', override: 'codex-b'});
  f.update({profile: 'claude-a', override: 'claude-a', harness: 'claude', confirmedProfile: 'claude-a'});
  f.$('chat-harness').value = 'codex'; await f.fire('chat-harness');
  assert.deepEqual(f.selected, ['codex-b', 'codex-a']);
});

test('unavailable or removed remembered profiles fall back to available defaults', async () => {
  let current = catalog();
  const f = fixture(async () => current); f.update({confirmedProfile: 'codex-a'}); await f.controller.load();
  f.update({profile: 'claude-b', override: 'claude-b', harness: 'claude', confirmedProfile: 'claude-b'});
  current = catalog(); current.profiles.find(profile => profile.id === 'codex-a').available = false;
  await f.controller.load();
  f.$('chat-harness').value = 'codex'; await f.fire('chat-harness');
  current = catalog(); current.profiles = current.profiles.filter(profile => profile.id !== 'codex-a');
  await f.controller.load();
  f.$('chat-harness').value = 'codex'; await f.fire('chat-harness');
  assert.deepEqual(f.selected, ['codex-b', 'codex-b']);
});

test('changing harness prefers its configured default and otherwise the first available profile', async () => {
  const f = fixture(); f.update({profile: 'claude-b', override: 'claude-b', harness: 'claude'});
  await f.controller.load();
  f.$('chat-harness').value = 'codex'; await f.fire('chat-harness');
  assert.deepEqual(f.selected, ['codex-b']);
  f.update({profile: 'codex-b', override: 'codex-b'});
  f.$('chat-harness').value = 'claude'; await f.fire('chat-harness');
  assert.deepEqual(f.selected, ['codex-b', 'claude-a']);
  f.update({profile: 'claude-a', override: 'claude-a', harness: 'claude'});
  assert.deepEqual(f.options('chat-model').map(option => option.value), ['claude-a', 'claude-b']);
});

test('unavailable models and a harness without an available profile cannot be selected', async () => {
  const f = fixture(); f.update({}); await f.controller.load();
  assert.equal(f.options('chat-model').find(option => option.value === 'codex-unavailable').disabled, true);
  assert.equal(f.options('chat-harness').find(option => option.value === 'deepseek').disabled, true);
  f.$('chat-model').value = 'codex-unavailable'; await f.fire('chat-model');
  f.$('chat-harness').value = 'deepseek'; await f.fire('chat-harness');
  assert.deepEqual(f.selected, []);
  f.update({profile: 'codex-unavailable', override: 'codex-unavailable'});
  assert.equal(f.$('chat-model').value, 'codex-unavailable', 'an unavailable saved profile is never silently replaced');
  assert.equal(f.$('chat-model').disabled, false, 'available alternatives remain selectable');
  assert.match(f.options('chat-model').find(item => item.value === 'codex-unavailable').text, /不可用/);
});

test('busy, offline and missing-record states prevent profile changes', async () => {
  const f = fixture(); f.update({}); await f.controller.load();
  for (const state of [{busy: true}, {online: false}, {jobId: null}]) {
    f.update(state);
    for (const id of ['chat-harness', 'chat-model']) assert.equal(f.$(id).disabled, true);
    f.$('chat-model').value = 'codex-b'; await f.fire('chat-model');
    f.$('chat-harness').value = 'claude'; await f.fire('chat-harness');
  }
  assert.deepEqual(f.selected, []);
  f.update({busy: true});
  assert.equal(f.$('chat-profiles-refresh').disabled, true);
  await f.fire('chat-profiles-refresh', 'click');
  assert.equal(f.requests.length, 1, 'a running turn cannot refresh its model list');
  f.update({});
  assert.equal(f.$('chat-model').disabled, false);
});

test('the chat selection toolbar contains only the refresh control', () => {
  const html = fs.readFileSync(require.resolve('../public/index.html'), 'utf8');
  const toolbar = html.match(/<div class="chat-selection">([^]*?)<\/div>/)[1].trim();
  assert.match(toolbar, /^<button\b[^>]*id="chat-profiles-refresh"[^>]*>刷新列表<\/button>$/);
});

test('a failed catalog refresh keeps selection disabled until a successful retry', async () => {
  let calls = 0;
  const f = fixture(async () => { if (++calls === 1) throw new Error('fixture unavailable'); return catalog(); });
  f.update({}); await f.controller.load();
  assert.deepEqual(f.errors, ['fixture unavailable']);
  assert.equal(f.$('chat-model').disabled, true);
  assert.equal(f.$('chat-harness').disabled, true);
  assert.equal(f.$('chat-profiles-refresh').disabled, false);
  await f.fire('chat-profiles-refresh', 'click');
  assert.equal(calls, 2);
  assert.deepEqual(f.errors, ['fixture unavailable']);
  assert.equal(f.$('chat-model').disabled, false);
  assert.equal(f.$('chat-model').value, 'codex-a');
});

test('loading disables selection and concurrent refreshes share the pending catalog request', async () => {
  let resolve;
  const response = new Promise(done => { resolve = done; });
  const f = fixture(() => response); f.update({});
  const loading = f.controller.load();
  assert.equal(f.$('chat-model').disabled, true);
  assert.equal(f.$('chat-harness').disabled, true);
  assert.equal(f.$('chat-profiles-refresh').disabled, true);
  await f.controller.load();
  assert.equal(f.requests.length, 1);
  resolve(catalog()); await loading;
  assert.equal(f.$('chat-model').disabled, false);
});

test('record changes restore each server-selected profile without sending a new selection', async () => {
  const f = fixture(); f.update({}); await f.controller.load();
  f.update({jobId: 'record-b', profile: 'claude-b', override: 'claude-b', harness: 'claude'});
  assert.equal(f.$('chat-harness').value, 'claude');
  assert.equal(f.$('chat-model').value, 'claude-b');
  f.update({jobId: 'record-a'});
  assert.equal(f.$('chat-harness').value, 'codex');
  assert.equal(f.$('chat-model').value, 'codex-a');
  assert.deepEqual(f.selected, []);
});

test('a rejected change restores the server selection even when its profile is unchanged', async () => {
  const f = fixture(); f.update({}); await f.controller.load();
  f.$('chat-harness').value = 'claude'; await f.fire('chat-harness');
  f.update({busy: true});
  f.update({});
  assert.equal(f.$('chat-harness').value, 'codex');
  assert.equal(f.$('chat-model').value, 'codex-a');
  f.$('chat-model').value = 'codex-b'; await f.fire('chat-model');
  f.update({busy: true});
  f.update({});
  assert.equal(f.$('chat-model').value, 'codex-a');
  assert.deepEqual(f.selected, ['claude-a', 'codex-b']);
});

test('a deleted saved profile stays explicit and an empty catalog offers no replacement', async () => {
  let current = catalog();
  const f = fixture(async () => current);
  f.update({profile: 'removed', override: 'removed'}); await f.controller.load();
  const missing = f.options('chat-model').find(option => option.value === 'removed');
  assert.equal(missing.disabled, true);
  assert.match(missing.text, /未登记/);
  assert.equal(f.$('chat-model').value, 'removed');
  current = {default_profile: '', profiles: []}; await f.controller.load();
  assert.equal(f.$('chat-harness').disabled, true);
  assert.equal(f.$('chat-model').disabled, true);
  assert.deepEqual(f.selected, []);
});

test('rotating a connection keeps the original model visible only in its bound conversation', async () => {
  const previous = {id: 'workbench-old', model: 'same-model', harness: 'codex', available: true};
  const next = {...previous, id: 'workbench-new'};
  let current = {default_profile: previous.id, profiles: [previous]};
  const f = fixture(async () => current);
  f.update({profile: previous.id, boundModel: previous.model, override: null});
  await f.controller.load();
  current = {default_profile: next.id, profiles: [next]};
  await f.controller.load();
  assert.deepEqual(f.options('chat-model'), [
    {value: previous.id, text: 'same-model（此对话）', disabled: true},
    {value: next.id, text: 'same-model', disabled: false},
  ]);
  assert.equal(f.$('chat-model').value, previous.id);
  await f.fire('chat-model');
  assert.deepEqual(f.selected, [], 'the retained connection cannot be submitted as a new selection');
  f.$('chat-model').value = next.id; await f.fire('chat-model');
  assert.deepEqual(f.selected, [next.id], 'the new model can be selected explicitly');
  f.update({jobId: 'new-record', profile: next.id, boundModel: next.model, override: null});
  assert.deepEqual(f.options('chat-model').map(item => item.value), [next.id]);
  assert.equal(f.$('chat-model').value, next.id);
});

test('a retained model shows its CLI even if that CLI has no other selectable connection', async () => {
  const f = fixture(async () => ({default_profile: 'new', profiles: [
    {id: 'new', model: 'another-model', harness: 'claude', available: true},
  ]}));
  f.update({profile: 'old', boundModel: 'original-model', harness: 'codex', override: null});
  await f.controller.load();
  assert.deepEqual(f.options('chat-harness')[0], {value: 'codex', text: 'Codex', disabled: true});
  assert.equal(f.$('chat-model').disabled, true);
  assert.equal(f.$('chat-harness').disabled, false);
  f.$('chat-harness').value = 'claude'; await f.fire('chat-harness');
  assert.deepEqual(f.selected, ['new']);
});

test('a bound file profile can differ from the current default even without an explicit override', async () => {
  const f = fixture();
  f.update({profile: 'codex-a', boundModel: 'model-a', override: null});
  await f.controller.load();
  assert.equal(f.$('chat-model').value, 'codex-a');
  assert.deepEqual(f.selected, []);
});

test('a saved connection refreshes the catalog after the current chat turn finishes', async () => {
  let current = catalog();
  const f = fixture(async () => current);
  f.update({profile: 'codex-b', boundModel: 'model-b', override: null});
  await f.controller.load();
  f.update({profile: 'codex-b', boundModel: 'model-b', override: null, busy: true});
  current = {...current, default_profile: 'codex-a', profiles: current.profiles.filter(p => p.id !== 'codex-b')};
  await f.controller.invalidate();
  assert.equal(f.requests.length, 1);
  await f.controller.update({busy: false});
  assert.equal(f.requests.length, 2);
  assert.equal(f.$('chat-model').value, 'codex-b');
  assert.match(f.options('chat-model').find(item => item.value === 'codex-b').text, /此对话/);
});

test('a settings change arriving during a catalog read requests the updated catalog afterwards', async () => {
  let finish;
  const pending = new Promise(resolve => { finish = resolve; });
  const changed = {...catalog(), default_profile: 'new', profiles: [{id: 'new', model: 'new-model', harness: 'codex', available: true}]};
  let reads = 0;
  const f = fixture(() => ++reads === 1 ? pending : changed);
  const initial = f.controller.load();
  await f.controller.invalidate();
  finish(catalog()); await initial;
  assert.equal(reads, 2);
  assert.deepEqual(f.options('chat-model').map(o => o.value), ['new']);
  assert.deepEqual(f.selected, []);
});
