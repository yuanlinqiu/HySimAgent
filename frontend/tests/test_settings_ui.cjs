'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const {createSettings} = require('../public/settings.js');

class Element {
  constructor() {
    this.events = {}; this.attributes = {}; this.children = []; this.dataset = {};
    this.value = ''; this.hidden = false;
  }
  addEventListener(name, fn) { (this.events[name] ||= []).push(fn); }
  fire(name, data = {}) {
    for (const fn of this.events[name] || []) fn({preventDefault() {}, currentTarget: this, ...data});
  }
  setAttribute(name, value) { this.attributes[name] = value; }
  removeAttribute(name) { delete this.attributes[name]; }
  append(...items) { this.children.push(...items); }
  replaceChildren() { this.children = []; this.value = ''; }
  reportValidity() { return true; }
  showModal() { this.open = true; }
  close() { this.open = false; this.fire('close'); }
  focus() { this.focused = true; }
  scrollIntoView() {}
}

const empty = {default_profile: null, profiles: [], connection: null, can_restore_default: false,
  clis: [{id: 'codex', installed: true, protocols: ['responses']},
    {id: 'deepseek', installed: false, protocols: ['chat_completions']}]};
const configured = {...empty, default_profile: 'local-managed', can_restore_default: true,
  profiles: [{id: 'local-managed', harness: 'codex', model: 'alpha', available: true}],
  connection: {models: ['alpha','beta'], has_key: true, base_url: 'https://example.org/v1'}};
const tick = () => new Promise(resolve => setImmediate(resolve));

async function fixture(view = empty, extra) {
  const nodes = new Map(), calls = [];
  let changed = 0;
  const byId = id => {
    if (!nodes.has(id)) nodes.set(id, new Element());
    return nodes.get(id);
  };
  const el = name => byId('settings-' + name);
  global.document = new Element();
  document.createElement = () => new Element();
  const request = async (path, opts) => {
    const body = opts && JSON.parse(opts.body);
    calls.push({path, body});
    if (extra && path !== '/api/settings/connection') return extra(path, body);
    if (path.endsWith('/test')) return {tested: true, test_id: 'ticket-1'};
    if (path.endsWith('/save')) return configured;
    return view;
  };
  createSettings({byId, request, translate: v => v, onChanged: () => changed++});
  byId('open-settings').fire('click');
  await tick();
  return {byId, el, calls, changed: () => changed};
}

test('a first-time user can register multiple models on a single API without selecting a CLI or protocol', async () => {
  const {el, calls, changed} = await fixture();
  assert.equal(el('dialog').open, true);
  assert.equal(el('connection-form').hidden, false);
  assert.equal(el('summary').hidden, true);
  assert.equal(el('cli-section').hidden, false);
  el('cancel').fire('click');
  assert.equal(el('summary').hidden, false);
  assert.equal(el('edit').hidden, false);
  el('edit').fire('click');
  assert.equal(el('summary').hidden, true);
  assert.equal(el('save').disabled, true);
  el('url').value = 'https://example.org/v1'; el('model').value = 'alpha\r\n \n beta '; el('key').value = 'test-only';
  el('connection-form').fire('submit'); await tick();
  assert.deepEqual(calls.at(-1).body, {base_url: 'https://example.org/v1', models: ['alpha','beta'], api_key: 'test-only'});
  assert.equal(el('key').value, '');
  assert.equal(el('save').disabled, false);
  el('save').fire('click'); await tick();
  assert.deepEqual(calls.at(-1).body, {test_id: 'ticket-1'});
  assert.equal(el('default').textContent, 'alpha\nbeta');
  assert.equal(el('endpoint').textContent, 'https://example.org/v1');
  assert.equal(el('summary').hidden, false);
  assert.equal(changed(), 1);
});

test('editing after a test invalidates the ticket and changing endpoints requires a fresh key', async () => {
  const {el, calls} = await fixture(configured);
  el('edit').fire('click');
  assert.equal(el('model').value, 'alpha\nbeta');
  assert.equal(el('key').required, false);
  el('connection-form').fire('submit'); await tick();
  assert.equal('api_key' in calls.at(-1).body, false);
  assert.equal(el('save').disabled, false);
  el('key').value = 'test-only'; el('url').value = 'https://second.example/v1';
  el('url').fire('input'); el('connection-form').fire('input');
  assert.equal(el('key').value, '');
  assert.equal(el('key').required, true);
  assert.equal(el('save').disabled, true);
  const count = calls.length; el('save').fire('click'); await tick();
  assert.equal(calls.length, count);
});

test('a missing CLI shows installation help without preventing the API connection test', async () => {
  const {el, calls} = await fixture({...empty,clis: empty.clis.map(row => ({...row,installed:false}))});
  el('provider').value = 'deepseek'; el('provider').fire('change');
  assert.equal(el('url').value, 'https://api.deepseek.com');
  assert.equal(el('test').disabled, false);
  assert.equal(el('cli-help').hidden, false);
  el('model').value = 'deepseek-v4-pro'; el('key').value = 'test-only';
  el('connection-form').fire('submit'); await tick();
  assert.deepEqual(calls.at(-1).body, {base_url:'https://api.deepseek.com', models:['deepseek-v4-pro'], api_key:'test-only'});
  assert.equal(el('save').disabled, false);
});

test('legacy single-model connections can be edited and file defaults remain identifiable', async () => {
  const connection = {model:'legacy-model-id', has_key:true, base_url:'https://example.org/v1'};
  const web = await fixture({...configured,connection});
  assert.equal(web.el('default').textContent, 'legacy-model-id');
  web.el('edit').fire('click');
  assert.equal(web.el('model').value, 'legacy-model-id');
  assert.equal(web.el('key').required, false);
  const file = await fixture({...configured,connection:null});
  assert.equal(file.el('default').textContent, 'alpha');
  assert.equal(file.el('endpoint').textContent, 'Default from configuration file');
});

test('a closed dialog clears typed credentials and ignores a late test response', async () => {
  let finish;
  const {el} = await fixture(empty, () => new Promise(resolve => { finish = resolve; }));
  el('key').value = 'test-only'; el('connection-form').fire('submit');
  el('dialog').close(); assert.equal(el('key').value, '');
  finish({tested: true, test_id: 'stale'}); await tick();
  assert.notEqual(el('status').dataset.tone, 'success');
});

test('a chapter opens without a basin record and follows a linked secondary document', async () => {
  const {el, calls} = await fixture(empty, async path => path.endsWith('/guides')
    ? {topics: [{id: 'first-run', title: 'First run'}]} : {html: '<h1>Chapter</h1>'});
  el('guide-tab').fire('click'); await tick();
  assert.equal(el('guide').hidden, false);
  assert.equal(el('guide-article').innerHTML, '<h1>Chapter</h1>');
  el('guide-article').fire('click', {target: {closest: () => ({dataset: {guideTopic: 'connections'}})}});
  await tick(); assert.equal(calls.at(-1).path, '/api/settings/guides/connections');
});
