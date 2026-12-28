const assert = require('node:assert/strict');
const test = require('node:test');
const fs = require('node:fs');
const vm = require('node:vm');

function fixture() {
  const elements = new Map(), requests = [], events = [], lookups = [];
  const element = () => ({value: '', disabled: false, hidden: false, dataset: {}, events: {},
    reportValidity() { return true; }, replaceChildren() {},
    addEventListener(type, listener) { this.events[type] = listener; },
    setAttribute(name, value) { this[name] = value; },
    querySelector(selector) { this.parts ||= {}; return this.parts[selector] ||= element(); }});
  const $ = id => { if (!elements.has(id)) elements.set(id, element()); return elements.get(id); };
  const state = {busy: false, selected: {comid: 123, requested: [35.1, 9.2], snapped: [35.2, 9.3], grdc_station_id: '456'},
    result: null, draft: null, job: null};
  const layer = {clearLayers() { return this; }, addData() { return this; }, bringToFront() {}};
  const source = fs.readFileSync(require.resolve('../public/app.js'), 'utf8');
  const blocks = [
    /function extractionModes\([^]*?\n\}/,
    /function renderExtractionMode\([^]*?\n\}/,
    /function clearResult\([^]*?\n\}/,
    /function renderExtractionButton\([^]*?\n\}/,
    /function busy\([^]*?\n\}/,
    /async function locate\([^]*?\n\}/,
    /async function refreshStationCandidate\([^]*?\n\}/,
    /function selectReach\([^]*?\n\}/,
    /for \(const id of \['station-name', 'snap-radius', 'channel-area', 'reference-area'\]\) \{[^]*?\n\}/,
    /\$\('candidates'\)\.addEventListener\('change', \(\) => \{[^]*?\n\}\);/,
    /\$\('outlet-mode'\)\.addEventListener\('change', \(\) => \{[^]*?\n\}\);/,
    /\$\('delineate'\)\.addEventListener\('click', async \(\) => \{[^]*?\n\}\);/,
  ].map(pattern => {
    const match = source.match(pattern)?.[0];
    assert.ok(match, `exercise the production handler: ${pattern}`);
    return match;
  });
  const context = vm.createContext({state, $, requests, locationSequence: 0, URLSearchParams,
    uiText(node, message) { node.textContent = message; },
    api: async (path, options) => {
      if (path.startsWith('/api/locate?')) return new Promise((resolve, reject) => lookups.push({path, resolve, reject}));
      if (options) { requests.push({path, body: JSON.parse(options.body)}); return {job_id: 'new-job'}; }
      return {id: 'new-job', status: 'queued'};
    },
    stationReference: {mode() {}, render() {}, payload(grdc) { return grdc ? {} : {reference_area_km2: Number($('reference-area').value)}; }},
    document: {createElement: element, body: {classList: {add() {}, remove() {}}}}, window: {dispatchEvent(event) { events.push(event.type); }},
    CustomEvent: function(type) { this.type = type; }, boundaryLayer: layer, networkLayer: layer,
    selectedLayer: layer, renderSelectionPoints() {}, setCoordinates() {}, showRequestedPoint() {}, mapStatus() {}, toast() {}, number: String,
    setTimeout() {}, applyResult() {}, addHistory() {}, trackExtraction() {},
  });
  vm.runInContext(blocks.join('\n'), context);
  $('outlet-mode').value = 'point';
  $('station-name').value = 'GRDC 456'; $('snap-radius').value = '1000'; $('channel-area').value = '1';
  return {state, $, requests, lookups, events, busy: context.busy};
}

const locateResponse = comid => ({requested: [35.1, 9.2], recommended_comid: comid,
  candidates: [{comid, uparea_km2: 150, distance_m: 20, reach: {}}]});

test('one immediate extraction click waits for the latest edited station preview and submits it once', async () => {
  const f = fixture();
  delete f.state.selected.grdc_station_id;
  f.state.result = {previous: true};
  f.busy(false);
  assert.equal(f.$('delineate').disabled, true);
  f.$('station-name').value = 'Station A';
  f.$('station-name').events.input();
  assert.equal(f.$('delineate').disabled, false, 'editing a completed extraction must make the button reachable before blur');
  f.$('station-name').events.change();
  f.$('reference-area').value = '150';
  f.$('reference-area').events.change();
  assert.equal(f.lookups.length, 2);
  assert.match(f.lookups[1].path, /name=Station\+A&reference_area_km2=150/);
  assert.equal(f.$('delineate').disabled, false, 'the blur-triggered lookup must not swallow the following click');
  const firstClick = f.$('delineate').events.click();
  await f.$('delineate').events.click();
  assert.equal(f.requests.length, 0);
  f.lookups[1].resolve(locateResponse(456));
  await firstClick;
  f.lookups[0].resolve(locateResponse(789));
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(f.requests.length, 1);
  assert.equal(f.requests[0].body.comid, 456);
  assert.equal(f.requests[0].body.point.name, 'Station A');
  assert.equal(f.requests[0].body.point.reference_area_km2, 150);
  assert.equal(f.state.selected.comid, 456);
});

test('a failed station preview cannot submit the old reach, and one new click can retry', async () => {
  const f = fixture();
  delete f.state.selected.grdc_station_id;
  f.$('station-name').events.change();
  const first = f.$('delineate').events.click();
  f.lookups[0].reject(new Error('offline'));
  await first;
  assert.equal(f.requests.length, 0);
  assert.equal(f.state.busy, false);
  const retry = f.$('delineate').events.click();
  assert.equal(f.lookups.length, 2);
  f.lookups[1].resolve(locateResponse(456));
  await retry;
  assert.equal(f.requests.length, 1);
  assert.equal(f.requests[0].body.comid, 456);
});

test('a manually changed selection invalidates the former pending extraction', async () => {
  const f = fixture();
  delete f.state.selected.grdc_station_id;
  f.$('station-name').events.change();
  const former = f.$('delineate').events.click();
  f.state.candidates = locateResponse(789).candidates;
  f.$('candidates').value = '789';
  f.$('candidates').events.change();
  f.lookups[0].resolve(locateResponse(456));
  await former;
  assert.equal(f.state.selected.comid, 789);
  assert.equal(f.requests.length, 0);
});

test('point and reach requests use MERIT and point requests retain the original coordinates', async () => {
  for (const outlet of ['point', 'reach']) {
    const f = fixture();
    f.$('extraction-mode').value = 'd8'; // 模拟旧页面残留的选择值。
    f.$('outlet-mode').value = outlet;
    await f.$('delineate').events.click();
    assert.equal(f.requests.length, 1);
    const {path, body} = f.requests[0];
    assert.equal(path, '/api/delineate');
    assert.equal(body.extraction_mode, 'merit');
    assert.equal(body.outlet_mode, outlet);
    assert.equal(body.comid, 123);
    if (outlet === 'point') {
      assert.deepEqual(body.point, {longitude:35.1, latitude:9.2, name:'GRDC 456',
        snap_radius_m:1000, minimum_channel_area_km2:1, grdc_station_id:'456'});
    } else {
      assert.equal(Object.hasOwn(body, 'point'), false, 'reach requests cannot inherit the map-selected GRDC identity');
    }
    assert.equal(f.$('outlet-mode').disabled, true);
  }
});

test('the model domain is a read-only label; changing the outlet clears the previous result', () => {
  const html = fs.readFileSync(require.resolve('../public/index.html'), 'utf8');
  assert.match(html, /<span id="extraction-mode">MERIT 完整上游<\/span>/);
  assert.doesNotMatch(html, /<option [^>]*value="d8"/);
  const f = fixture(), selected = f.state.selected;
  Object.assign(f.state, {result:{old:true}, job:'old-job', draft:{old:true}, configReady:true, configurationRevision:7});
  f.$('outlet-mode').value = 'reach'; f.$('outlet-mode').events.change();
  assert.equal(f.state.selected, selected);
  assert.equal(f.state.result, null);
  assert.equal(f.state.job, null);
  assert.equal(f.state.draft, null);
  assert.equal(f.state.configReady, false);
  assert.equal(f.state.configurationRevision, 0);
  assert.equal(f.$('extraction-mode').textContent, 'MERIT 完整上游');
  assert.equal(f.$('delineate').disabled, false);
  assert.equal(f.$('station-settings').hidden, true);
  assert.ok(f.events.includes('recordchange'));
  f.$('outlet-mode').value = 'point'; f.$('outlet-mode').events.change();
  assert.equal(f.$('station-settings').hidden, false);
  assert.equal(f.$('extraction-mode').textContent, 'MERIT 完整上游');
});

test('busy extraction locks the outlet and prevents the change handler from discarding the result', () => {
  const f = fixture(), saved = {old:true};
  f.state.result = saved;
  f.busy(true);
  assert.equal(f.$('outlet-mode').disabled, true);
  f.$('outlet-mode').events.change();
  assert.equal(f.state.result, saved);
  f.busy(false);
  assert.equal(f.$('outlet-mode').disabled, false);
});
