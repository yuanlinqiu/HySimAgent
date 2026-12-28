const assert = require('node:assert/strict');
const test = require('node:test');
const fs = require('node:fs');
const vm = require('node:vm');

const source = fs.readFileSync(require.resolve('../public/app.js'), 'utf8');
const production = name => {
  const found = source.match(new RegExp(`(?:async )?function ${name}\\([^]*?\\n\\}`));
  assert.ok(found, `exercise production ${name}`);
  return found[0];
};
const deferred = () => { let resolve, reject; const promise = new Promise((yes, no) => { resolve = yes; reject = no; }); return {promise, resolve, reject}; };
const tick = async () => { for (let i = 0; i < 8; i++) await Promise.resolve(); };
const format = (source, values = {}) => source.replace(/\{(\w+)\}/g, (slot, key) => values[key] ?? slot);

function fixture(names, extra = {}) {
  const elements = new Map(), timers = new Map(), calls = [], messages = [], storage = new Map();
  let timerId = 0;
  const element = () => ({value: '', hidden: false, children: [], events: {}, dataset: {},
    showModal() { this.open = true; }, close() { this.open = false; },
    classList: {add() {}, remove() {}, toggle() {}},
    replaceChildren(...items) { this.children = []; this.append(...items); },
    append(...items) { items.forEach(item => { item.parent = this; }); this.children.push(...items); },
    prepend(...items) { items.forEach(item => { item.parent = this; }); this.children.unshift(...items); },
    remove() { if (this.parent) this.parent.children = this.parent.children.filter(item => item !== this); }, setAttribute() {},
    addEventListener(name, callback) { this.events[name] = callback; },
    querySelector() { return element(); }});
  const $ = id => { if (!elements.has(id)) elements.set(id, element()); return elements.get(id); };
  const state = {job: 'A', selected: {comid: 1}, result: null, draft: null, history: [], busy: false,
    configurationRevision: 0, configurationRequest: 0, configReady: false};
  const context = vm.createContext({state, $, locationSequence: 0, t: format,
    uiText: (node, source, values) => { node.textContent = format(source, values); },
    uiAttr: (node, name, source, values) => { node.setAttribute(name, format(source, values)); },
    extraction: {job: null, sequence: 0, timer: null, queue: []},
    document: {createElement: element, querySelector: selector => {
      const id = selector.match(/data-job-id="([^"]+)"/)?.[1];
      return id ? $('history-list').children.find(row => row.dataset.jobId === id) || null : null;
    }}, number: String,
    api: async (...args) => { calls.push(args); return extra.respond(...args); },
    safeStorage: {get: key => storage.get(key) || null, set: (key, value) => storage.set(key, value)},
    renderDraft: draft => { state.draft = draft; },
    busy: value => { state.busy = value; },
    mapStatus: (message, mode) => messages.push({message, mode}), toast() {},
    restoreSelection: job => { state.selected = {comid: job.comid}; },
    applyResult: job => { state.job = job.id; state.result = job.result; },
    addHistory: job => { state.history = [...state.history.filter(item => item.id !== job.id), job]; },
    removeHistory: id => { state.history = state.history.filter(item => item.id !== id); },
    pointText: () => '', extractionModes: (report = {}) => ({outlet: report.outlet_mode || 'reach', extraction: report.extraction_mode || 'merit'}),
    showView() {}, openDeletion() {}, loadMap() {}, loadGrdc() {}, map: {setView() {}},
    setTimeout(callback) { const id = ++timerId; timers.set(id, callback); return id; },
    clearTimeout(id) { timers.delete(id); },
    ...extra,
  });
  vm.runInContext(names.map(production).join('\n'), context);
  return {context, state, $, timers, calls, messages, storage,
    async nextTimer() { assert.equal(timers.size, 1, 'exactly one retry/poll is scheduled'); const [id, run] = timers.entries().next().value; timers.delete(id); await run(); await tick(); }};
}

test('the simulation form prefers saved dates, then the registered case period, then the general defaults', async () => {
  const casePeriod = {start: '2010-01-01', end: '2010-03-01'};
  const savedPeriod = {start: '2010-04-04', end: '2010-05-05'};
  for (const [registered, saved, expected] of [
    [casePeriod, savedPeriod, savedPeriod],
    [casePeriod, null, casePeriod],
    [null, null, {start: '2000-01-01', end: '2001-12-31'}],
  ]) {
    const f = fixture(['openConfig'], {loadConfiguration: async () => {}, calibrationUI: {load() {}}});
    Object.assign(f.state, {result: {report: {}}, configReady: true, calibrationSettings: {},
      exampleSimulationPeriod: registered, draft: saved && {period: saved}});
    f.$('end-date').setCustomValidity = () => {};
    await f.context.openConfig();
    assert.equal(f.$('start-date').value, expected.start);
    assert.equal(f.$('end-date').value, expected.end);
    assert.equal(f.$('config-dialog').open, true);
  }
});

test('the simulation form warns only for a registered one-row or one-column parent grid', async () => {
  const grids = {'11': [1, 3], '22': [4, 1], '33': [4, 5], '44': [1, 0]};
  const f = fixture(['applySpatialDefaults', 'connect', 'openConfig'], {
    respond: async () => ({service: 'vic-merit-map', point_defaults: {snap_radius_m: 5000},
      reach_search_radius_m: 5000, initial_view: {lat: 1, lon: 1, zoom: 4}, calibration_settings: {},
      example_single_axis_grids: grids}),
    recoverExtractions: async () => [], loadConfiguration: async () => {}, calibrationUI: {load() {}},
  });
  f.state.configReady = true;
  await f.context.connect();
  f.$('end-date').setCustomValidity = () => {};
  assert.equal(f.$('config-dialog').open, undefined);
  const draft = {basin: {comid: 11}, period: {start: '2005-01-01', end: '2005-02-01'}};
  f.state.draft = draft;
  for (const [report, expected] of [
    [{comid: 11}, /1 行、3 列/],
    [{comid: 99, station: {model_domain: {comid: 22}}}, /4 行、1 列/],
    [{comid: 11, station: {model_domain: {comid: 33}}}, null],
    [{comid: 44}, null], [{comid: 55}, null], [{}, null],
  ]) {
    f.state.selected = {comid: report.comid}; f.state.result = {report};
    await f.context.openConfig();
    const notice = f.$('config-grid-notice');
    assert.equal(notice.hidden, !expected);
    if (expected) {
      assert.match(notice.textContent, expected);
      assert.match(notice.textContent, /雪带和气象驱动/);
      assert.match(notice.textContent, /保留当前流域提取结果/);
    }
    assert.equal(f.$('config-dialog').open, true);
    assert.equal(f.$('start-date').value, draft.period.start);
    assert.equal(f.state.draft, draft);
    f.$('config-dialog').close();
  }
  f.state.exampleSingleAxisGrids = undefined;
  f.state.result = {report: {comid: 11}};
  await f.context.openConfig();
  assert.equal(f.$('config-grid-notice').hidden, true);
});

test('a configuration response started before a save cannot roll back the saved revision or dates', async () => {
  const pending = [];
  const f = fixture(['loadConfiguration', 'saveDraft'], {respond: () => { const value = deferred(); pending.push(value); return value.promise; }});
  const old = {basin: {selection_job_id: 'A'}, period: {start: '2000-01-01', end: '2001-12-31'}};
  const fresh = {...old, period: {start: '2001-01-01', end: '2002-12-31'}};
  const first = f.context.loadConfiguration({id: 'A', comid: 1});
  const second = f.context.loadConfiguration({id: 'A', comid: 1});
  pending[1].resolve({revision: 1, configuration: old}); await second;
  const saving = f.context.saveDraft(fresh); pending[2].resolve({revision: 2, configuration: fresh}); await saving;
  pending[0].resolve({revision: 1, configuration: old}); await first;
  assert.equal(f.state.configurationRevision, 2);
  assert.deepEqual(f.state.draft.period, fresh.period);
});

test('a read started during a pending save also cannot replace its newer committed revision', async () => {
  const pending = [];
  const f = fixture(['loadConfiguration', 'saveDraft'], {respond: () => { const value = deferred(); pending.push(value); return value.promise; }});
  f.state.configurationRevision = 1;
  const draft = {basin: {selection_job_id: 'A'}, period: {start: '2001-01-01', end: '2002-12-31'}};
  const saving = f.context.saveDraft(draft);
  const reading = f.context.loadConfiguration({id: 'A', comid: 1});
  pending[0].resolve({revision: 2, configuration: draft}); await saving;
  pending[1].resolve({revision: 1, configuration: {...draft, period: {start: '2000-01-01', end: '2001-12-31'}}}); await reading;
  assert.equal(f.state.configurationRevision, 2);
  assert.equal(f.state.draft.period.start, '2001-01-01');
});

test('a delayed history response cannot overwrite a newer location or an extraction already started there', async () => {
  for (const extracting of [false, true]) {
    const response = deferred(), f = fixture(['addHistory'], {respond: () => response.promise});
    f.context.addHistory({id: 'OLD', comid: 2, status: 'completed', result: {report: {comid: 2}}});
    const view = f.$('history-list').children[0].children[2].children[0];
    const pending = view.events.click();
    f.context.locationSequence++;
    f.state.busy = extracting; f.state.selected = {comid: 999}; f.state.job = 'NEW';
    response.resolve({id: 'OLD', comid: 2, status: 'completed', result: {report: {}, reach: {}}}); await pending;
    assert.equal(f.state.selected.comid, 999);
    assert.equal(f.state.job, 'NEW');
  }
});

test('reloading takes over the active extraction and retains failed extraction records', async () => {
  const followed = [];
  const f = fixture(['applySpatialDefaults', 'connect', 'recoverExtractions'], {trackExtraction: id => followed.push(id), respond: path => path === '/api/health'
    ? {service: 'vic-merit-map', point_defaults: {snap_radius_m: 5000}, reach_search_radius_m: 5000, initial_view: {lat: 1, lon: 1, zoom: 4}}
    : [{id: 'RUNNING', comid: 1, status: 'running'}, {id: 'FAILED', comid: 2, status: 'failed', error: 'bad source'}]});
  await f.context.connect();
  assert.deepEqual(followed, ['RUNNING']);
  assert.ok(f.state.history.some(job => job.id === 'FAILED'));
  assert.ok(f.state.history.some(job => job.id === 'RUNNING'));
  assert.equal(f.calls.filter(([path]) => path === '/api/delineate').length, 0);
});

test('temporary extraction polling failures retry without resubmitting, then restore the correct completed selection', async () => {
  let step = 0;
  const f = fixture(['trackExtraction'], {respond: () => {
    step++;
    if (step === 1) throw new Error('offline');
    if (step === 2) return {id: 'RUN', comid: 7, status: 'running', progress: {stage: '追踪上游像元'}};
    return {id: 'RUN', comid: 7, status: 'completed', result: {report: {}, reach: {}}};
  }});
  await f.context.trackExtraction('RUN');
  assert.equal(f.state.busy, true);
  await f.nextTimer(); await f.nextTimer();
  assert.equal(f.state.busy, false);
  assert.equal(f.state.job, 'RUN'); assert.equal(f.state.selected.comid, 7);
  assert.equal(f.timers.size, 0);
  assert.equal(f.calls.length, 3);
  assert.ok(f.calls.every(([path, options]) => path === '/api/jobs/RUN' && !options?.method));
});

test('failed and missing extractions stop polling and retain a visible terminal error', async () => {
  for (const missing of [false, true]) {
    const f = fixture(['trackExtraction'], {respond: () => {
      if (missing) throw Object.assign(new Error('任务不存在。'), {status: 404});
      return {id: 'RUN', comid: 7, status: 'failed', error: '原生范围被截断'};
    }});
    f.state.history.push({id: 'RUN', status: 'running'});
    await f.context.trackExtraction('RUN');
    assert.equal(f.state.busy, false);
    assert.equal(f.timers.size, 0);
    assert.equal(f.messages.at(-1).mode, 'error');
    if (!missing) assert.ok(f.state.history.some(job => job.id === 'RUN' && job.status === 'failed'));
    else assert.ok(!f.state.history.some(job => job.id === 'RUN'));
  }
});

test('an unverifiable outlet requests a new MERIT reach and advances the extraction queue', async () => {
  const error = '所选 MERIT 河段无法核验原生出口，请改选河段后重验。';
  const f = fixture(['trackExtraction', 'addHistory'], {respond: path => {
    if (path === '/api/jobs/RUN') {
      return {id: 'RUN', comid: 5, status: 'failed', error, spatial_review_id: 'REVIEW'};
    }
    if (path === '/api/jobs/NEXT') return {id: 'NEXT', comid: 6, status: 'completed', result: {report: {}}};
    throw Error(`unexpected request ${path}`);
  }});
  f.context.extraction.queue.push('NEXT');
  await f.context.trackExtraction('RUN'); await tick();

  assert.ok(f.messages.some(message => message.mode === 'error' && message.message === error));
  const failed = f.$('history-list').children.find(row => row.dataset.jobId === 'RUN');
  assert.match(failed.children[1].textContent, /改选河段后重验/);
  assert.ok(failed.children[2].children.some(item => item.href === '/api/jobs/RUN/spatial-review.png'));
  assert.deepEqual(f.calls, [['/api/jobs/RUN'], ['/api/jobs/NEXT']]);
  assert.equal(f.state.job, 'NEXT');
  assert.equal(f.state.busy, false);
  assert.equal(f.timers.size, 0);
});

test('multiple extractions restored by the backend are followed in sequence without losing their records', async () => {
  const f = fixture(['applySpatialDefaults', 'connect', 'recoverExtractions', 'trackExtraction'], {respond: path => {
    if (path === '/api/health') return {service: 'vic-merit-map', point_defaults: {snap_radius_m: 5000}, reach_search_radius_m: 5000, initial_view: {lat: 1, lon: 1, zoom: 4}};
    if (path === '/api/jobs') return [{id: 'FIRST', comid: 1, status: 'running'}, {id: 'SECOND', comid: 2, status: 'queued'}];
    if (path === '/api/jobs/FIRST') return {id: 'FIRST', comid: 1, status: 'failed', error: 'bad source'};
    if (path === '/api/jobs/SECOND') return {id: 'SECOND', comid: 2, status: 'completed', result: {report: {}}};
    throw Error(`unexpected request ${path}`);
  }});
  await f.context.connect(); await tick();
  assert.equal(f.state.busy, false);
  assert.equal(f.state.job, 'SECOND');
  assert.deepEqual(f.state.history.map(job => [job.id, job.status]), [['FIRST', 'failed'], ['SECOND', 'completed']]);
  assert.deepEqual(f.calls.filter(([path]) => path.startsWith('/api/jobs/')).map(([path]) => path), ['/api/jobs/FIRST', '/api/jobs/SECOND']);
});

test('unfinished and failed history cards render without a result, replace earlier status, and hide unsupported deletion', () => {
  const f = fixture(['addHistory']);
  f.context.addHistory({id: 'RUN', comid: 3, status: 'running'});
  f.context.addHistory({id: 'RUN', comid: 3, status: 'failed', error: '原生范围被截断'});
  assert.equal(f.state.history.length, 1);
  assert.equal(f.$('history-list').children.length, 1);
  const row = f.$('history-list').children[0];
  assert.match(row.children[1].textContent, /提取失败.*原生范围被截断/);
  assert.equal(row.children[2].children[1].hidden, true);
});

test('HTTP status is preserved so missing jobs can be distinguished from temporary failures', async () => {
  const f = fixture(['api'], {fetch: async () => ({ok: false, status: 404, json: async () => ({error: '任务不存在。'})})});
  await assert.rejects(f.context.api('/api/jobs/removed'), error => error.status === 404 && error.message === '任务不存在。');
});

test('network and invalid JSON errors have readable messages and cancelled requests stay cancelled', async () => {
  const offline = fixture(['api'], {fetch: async () => { throw new TypeError('Failed to fetch'); }});
  await assert.rejects(offline.context.api('/api/health'), /无法连接工作台服务/);
  const invalid = fixture(['api'], {fetch: async () => ({
    ok: false, status: 502, json: async () => { throw new SyntaxError('Unexpected token'); },
  })});
  await assert.rejects(invalid.context.api('/api/health'), error =>
    error.status === 502 && error.message.includes('无法读取的响应'));
  const aborted = Object.assign(new Error('Cancelled'), {name: 'AbortError'});
  const cancelled = fixture(['api'], {fetch: async () => { throw aborted; }});
  await assert.rejects(cancelled.context.api('/api/map'), error => error === aborted);
});

test('incomplete health responses explain the missing settings before loading the map', async () => {
  const valid = {service: 'vic-merit-map', point_defaults: {snap_radius_m: 5000}, reach_search_radius_m: 5000};
  for (const [data, expected] of [
    [{...valid, point_defaults: undefined}, /吸附或搜索半径/],
    [{...valid, reach_search_radius_m: null}, /吸附或搜索半径/],
    [valid, /初始视图/],
  ]) {
    const f = fixture(['connect', 'applySpatialDefaults'], {respond: () => data});
    await f.context.connect();
    assert.match(f.messages.at(-1).message, expected);
    assert.equal(f.messages.at(-1).mode, 'error');
    assert.equal(f.calls.length, 1);
    assert.equal(f.state.busy, false);
  }
});

test('GRDC requests wait for health and are skipped only when the optional catalog is unavailable', async () => {
  const markup = fs.readFileSync(require.resolve('../public/index.html'), 'utf8');
  assert.match(markup, /id="grdc-visible" disabled/);
  for (const available of [false, true, undefined]) {
    const health = deferred(), errors = [];
    const f = fixture(['connect', 'applySpatialDefaults', 'loadGrdc'], {
      grdcSequence: 0, grdcAbort: null, grdcErrorShown: false, AbortController,
      grdcPopupGate: {hold: () => false}, recoverExtractions: async () => [],
      map: {setView() {}, getZoom: () => 4, getBounds: () => ({getWest: () => -50, getSouth: () => -28, getEast: () => -49, getNorth: () => -27})},
      toast: message => errors.push(message),
      respond(path) {
        if (path === '/api/health') return health.promise;
        if (path.startsWith('/api/grdc?')) throw new Error('Catalog read failed');
        throw new Error('Unexpected request');
      },
    });
    const toggle = f.$('grdc-visible');
    toggle.disabled = true;
    toggle.checked = true; // A browser may restore checkbox state before health is available.
    const connecting = f.context.connect();
    await f.context.loadGrdc();
    assert.equal(f.calls.length, 1);
    const result = {service: 'vic-merit-map', point_defaults: {snap_radius_m: 5000}, reach_search_radius_m: 5000, initial_view: {lat: -27, lon: -49, zoom: 4}};
    if (available !== undefined) result.grdc_layer_available = available;
    health.resolve(result);
    await connecting;
    await tick();
    const enabled = available !== false;
    assert.equal(toggle.checked, enabled);
    assert.equal(toggle.disabled, !enabled);
    assert.equal(f.$('grdc-layer-note').hidden, enabled);
    assert.equal(f.$('grdc-legend').hidden, !enabled);
    assert.equal(f.calls.filter(([path]) => path.startsWith('/api/grdc?')).length, enabled ? 1 : 0);
    assert.deepEqual(errors, enabled ? ['Catalog read failed'] : []);
  }
});

test('viewing another queued record does not replace an active extraction poll', async () => {
  const response = deferred(), f = fixture(['trackExtraction'], {respond: () => response.promise});
  const pending = f.context.trackExtraction('FIRST');
  f.context.trackExtraction('FIRST');
  f.context.trackExtraction('SECOND');
  assert.equal(f.calls.length, 1);
  assert.equal(f.context.extraction.job, 'FIRST');
  response.resolve({id: 'FIRST', comid: 1, status: 'failed', error: 'bad source'}); await pending;
});

test('a lost submission response performs a read-only lookup and takes over the accepted extraction', async () => {
  const f = fixture(['recoverExtractions', 'trackExtraction'], {respond: (path, options) => {
    if (options?.method === 'POST') throw new Error('connection reset after submission');
    if (path === '/api/jobs/ACCEPTED') return {id: 'ACCEPTED', comid: 1, status: 'running'};
    assert.equal(path, '/api/jobs');
    return [{id: 'ACCEPTED', comid: 1, status: 'running'}];
  }});
  f.$('outlet-mode').value = 'reach';
  const handler = source.match(/\$\('delineate'\)\.addEventListener\('click', async \(\) => \{[^]*?\n\}\);/)[0];
  vm.runInContext(handler, f.context);
  await f.$('delineate').events.click(); await tick();
  assert.equal(f.context.extraction.job, 'ACCEPTED');
  assert.equal(f.state.busy, true);
  assert.equal(f.timers.size, 1);
  assert.equal(f.calls.filter(([, options]) => options?.method === 'POST').length, 1);
  assert.equal(f.calls.filter(([path]) => path === '/api/jobs').length, 1);
});

test('an extraction completed while the page was closed takes precedence over the previously viewed record', async () => {
  const complete = id => ({id, comid: 1, status: 'completed', result: {report: {}, reach: {}}});
  const f = fixture(['applySpatialDefaults', 'connect', 'recoverExtractions'], {respond: path => {
    if (path === '/api/health') return {service: 'vic-merit-map', point_defaults: {snap_radius_m: 5000}, reach_search_radius_m: 5000, initial_view: {lat: 1, lon: 1, zoom: 4}};
    if (path === '/api/jobs') return [complete('OLD'), complete('FINISHED')];
    assert.equal(path, '/api/jobs/FINISHED'); return complete('FINISHED');
  }});
  f.storage.set('vic-map-last-job', 'OLD'); f.storage.set('vic-map-active-job', 'FINISHED');
  await f.context.connect();
  assert.equal(f.state.job, 'FINISHED');
  assert.equal(f.state.busy, false);
});

test('historical D8 shows and exports only the matching browser draft without saving it to the server', async () => {
  const job = {id: 'A', comid: 1};
  const draft = {basin: {selection_job_id: 'A', comid: 1}, purpose: 'calibration',
    period: {start: '2001-01-01', end: '2015-12-31'}};
  let blob, downloaded, saved = {configuration: null, revision: 0};
  const f = fixture(['loadConfiguration', 'renderDraft', 'downloadDraft'], {
    respond: () => saved,
    window: {dispatchEvent() {}}, CustomEvent: function() {}, Blob,
    URL: {createObjectURL(value) { blob = value; return 'blob:read-only-draft'; }},
    document: {body: {append() {}}, createElement() { return {
      click() { downloaded = this.download; }, remove() {},
    }; }},
  });
  const exportButton = source.split('\n').find(line => line.startsWith("$('export-saved-draft').addEventListener"));
  assert.ok(exportButton);
  vm.runInContext(exportButton, f.context);
  f.state.result = {report: {extraction_mode: 'd8'}};
  f.storage.set('vic-map-draft-1', JSON.stringify(draft));
  await f.context.loadConfiguration(job);
  assert.equal(f.state.configReady, true);
  assert.equal(f.state.configurationRevision, 0);
  assert.equal(f.$('draft-card').hidden, false);
  assert.equal(f.$('draft-period').textContent, '率定 · 2001-01-01–2015-12-31');
  f.$('export-saved-draft').events.click();
  assert.equal(downloaded, 'COMID_1.config.json');
  assert.deepEqual(JSON.parse(await blob.text()), draft);

  for (const basin of [{selection_job_id: 'B', comid: 1}, {selection_job_id: 'A', comid: 2}]) {
    f.storage.set('vic-map-draft-1', JSON.stringify({...draft, basin}));
    await f.context.loadConfiguration(job);
    assert.equal(f.state.draft, null);
    assert.equal(f.$('draft-card').hidden, true);
  }
  f.storage.set('vic-map-draft-1', JSON.stringify(draft));
  saved = {configuration: null, revision: 2};
  await f.context.loadConfiguration(job);
  assert.equal(f.state.draft, null);
  assert.equal(f.state.configurationRevision, 2);
  assert.deepEqual(f.calls, Array.from({length: 4}, () => ['/api/jobs/A/configuration']));
});

test('returning to a record during its save restores readiness even when the following read is older', async () => {
  const pending = [];
  const layer = {clearLayers() { return this; }, addData() { return this; }, bringToFront() {}, getBounds() { return []; }};
  const f = fixture(['loadConfiguration', 'saveDraft', 'renderExtractionMode', 'applyResult'], {
    respond: () => { const value = deferred(); pending.push(value); return value.promise; },
    document: {body: {classList: {add() {}}}},
    stationReference: {restore() {}, render() {}},
    renderSelectionPoints() {}, renderExtractionButton() {},
    boundaryLayer: layer, networkLayer: layer, selectedLayer: layer,
    map: {fitBounds() {}}, window: {dispatchEvent() {}}, CustomEvent: function() {},
  });
  f.state.configurationRevision = 1; f.state.configReady = true;
  const draft = {basin: {selection_job_id: 'A'}, period: {start: '2001-01-01', end: '2002-12-31'}};
  const saving = f.context.saveDraft(draft);
  const record = id => ({id, comid: 1, result: {report: {comid: 1, polygon_area_km2: 100, merged_unit_catchments: 1}, boundary: {}, network: {}, reach: {}}});
  f.context.applyResult(record('B'));
  f.context.applyResult(record('A'));
  assert.equal(f.state.configReady, false);
  pending[0].resolve({revision: 2, configuration: draft}); await saving;
  pending[1].resolve({revision: 0, configuration: null});
  pending[2].resolve({revision: 1, configuration: {...draft, period: {start: '2000-01-01', end: '2001-12-31'}}}); await tick();
  assert.equal(f.state.configReady, true);
  assert.equal(f.state.configurationRevision, 2);
  assert.equal(f.state.draft.period.start, '2001-01-01');
});
