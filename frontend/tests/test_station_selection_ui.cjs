const assert = require('node:assert/strict');
const test = require('node:test');
const fs = require('node:fs');
const vm = require('node:vm');

function fixture(snapRadiusM = 5000) {
  const elements = new Map();
  const element = () => {
    let value = '';
    return {get value() { return value; }, set value(next) { value = String(next); }, children: [], events: {},
      replaceChildren(...children) { this.children = children; },
      querySelector(selector) { this.parts ||= {}; return this.parts[selector] ||= element(); },
      addEventListener(type, listener) { this.events[type] = listener; }};
  };
  const $ = id => { if (!elements.has(id)) elements.set(id, element()); return elements.get(id); };
  const state = {busy: false, candidates: [], selected: {comid: 1}};
  const response = {requested: [100, 25], candidates: [
    {comid: 1, distance_m: 12, uparea_km2: 20},
    {comid: 2, distance_m: 28, uparea_km2: 150.5},
  ]};
  const layer = {clearLayers() { return this; }, addData() { return this; }, bringToFront() {}, getBounds() { return []; }};
  const sandbox = {state, $, locationSequence: 0, URLSearchParams, api: async (url) => { response.url = url; return response; },
    uiText(node, message, values = {}) {
      node.textContent = message.replace(/\{(\w+)\}/g, (slot, key) => values[key] ?? slot);
    },
    number: (value, digits = 0) => Number(value).toLocaleString('zh-CN', {maximumFractionDigits: digits}),
    document: {createElement: element, body: {classList: {add() {}, remove() {}}}},
    clearSelection() { state.selected = null; context.clearResult(); }, selectReach(candidate) { state.selected = candidate; },
    setCoordinates() {}, showRequestedPoint() {}, mapStatus() {}, toast() {},
    safeStorage: {set() {}}, stationReference: {restore() {}, render() {}}, renderSelectionPoints() {},
    boundaryLayer: layer, networkLayer: layer, selectedLayer: layer, pointText: () => '100°, 25°',
    renderExtractionButton() {}, window: {dispatchEvent() {}}, CustomEvent: function() {},
    loadConfiguration() {}, map: {fitBounds() {}},
  };
  const source = fs.readFileSync(require.resolve('../public/app.js'), 'utf8');
  const defaults = source.match(/function applySpatialDefaults\([^]*?\n\}/)[0];
  const locate = source.match(/async function locate\([^]*?\n\}/)?.[0];
  const applyResult = source.match(/function applyResult\([^]*?\n\}/)?.[0];
  const modes = source.match(/function extractionModes\([^]*?\n\}/)?.[0];
  const renderMode = source.match(/function renderExtractionMode\([^]*?\n\}/)?.[0];
  const clear = source.match(/function clearResult\([^]*?\n\}/)?.[0];
  const choose = source.match(/\$\('candidates'\)\.addEventListener\('change', \(\) => \{[^]*?\n\}\);/)?.[0];
  assert.ok(locate && applyResult && choose, 'exercise the actual locate, history restoration, and candidate-change code');
  const context = vm.createContext(sandbox);
  vm.runInContext(`${modes}\n${renderMode}\n${clear}\n${locate}\n${applyResult}\n${choose}`, context);
  vm.runInContext(defaults, context);
  context.applySpatialDefaults({point_defaults: {snap_radius_m: snapRadiusM}, reach_search_radius_m: 5000});
  return {state, $, response, locate: context.locate, applyResult: context.applyResult};
}

test('initial and newly selected locations default to 5000 metres and records retain their saved radius', async () => {
  const f = fixture();
  assert.equal(f.$('snap-radius').value, '5000');
  assert.equal(fixture(750).$('snap-radius').value, '750');
  assert.match(f.$('reach-search-hint').textContent, /5 km/);
  const station = {id: 'saved-point', name: '已保存站点', requested: [100, 25], outlet: {longitude: 100, latitude: 25},
    settings: {snap_radius_m: 300, minimum_channel_area_km2: 1}, snap_distance_m: 25};
  f.applyResult({id: 'saved-job', result: {report: {station, comid: 1, extraction_mode: 'd8', outlet_mode: 'point',
    polygon_area_km2: 20, native_cell_count: 100}, boundary: {}, network: {}, reach: {}}});
  assert.equal(f.$('snap-radius').value, '300');
  f.$('snap-radius').value = '450';
  f.$('candidates').value = '2';
  f.state.candidates = f.response.candidates;
  f.$('candidates').events.change();
  assert.equal(f.$('snap-radius').value, '450', 'manual river choice must preserve an edited radius');
  await f.locate(101, 26);
  assert.equal(f.$('snap-radius').value, '5000');
  assert.equal(f.$('extraction-mode').textContent, 'MERIT 完整上游');
});

test('candidate area is informative; server order and the user-selected river remain unchanged', async () => {
  const f = fixture();
  await f.locate(100, 25);
  assert.deepEqual(f.$('candidates').children.map(option => option.value), ['1', '2']);
  assert.equal(f.$('candidates').children[0].textContent, '1 · 12 m · 20 km²');
  assert.equal(f.$('candidates').children[1].textContent, '2 · 28 m · 150.5 km²');
  assert.equal(f.state.selected.comid, 1);
  f.$('candidates').value = '2'; f.$('candidates').events.change();
  assert.equal(f.state.selected.comid, 2);
  assert.deepEqual(Array.from(f.state.candidates, candidate => candidate.comid), [1, 2]);
});

test('GRDC uses the server recommendation and keeps an explicit user choice', async () => {
  const f = fixture();
  f.response.recommended_comid = 2;
  await f.locate(100, 25, null, '10001', 150);
  assert.match(f.response.url, /grdc_station_id=10001/);
  assert.equal(f.state.selected.comid, 2);
  await f.locate(100, 25, 1, '10001', 150);
  assert.equal(f.state.selected.comid, 1);
});

test('custom area uses the shared preview without resetting the form', async () => {
  const f = fixture();
  f.response.recommended_comid = 2;
  f.$('station-name').value = 'Custom Station';
  f.$('snap-radius').value = '400';
  await f.locate(100, 25, null, null, null, {name: 'Custom Station', reference_area_km2: 150});
  assert.match(f.response.url, /name=Custom\+Station&reference_area_km2=150/);
  assert.equal(f.state.selected.comid, 2);
  assert.equal(f.$('station-name').value, 'Custom Station');
  assert.equal(f.$('snap-radius').value, '400');
});

test('complete MERIT model domain and station drainage area remain distinct when restoring records', () => {
  const f = fixture();
  const station = {name: '选定点', outlet: {longitude: 100, latitude: 25},
    settings: {snap_radius_m: 1000, minimum_channel_area_km2: 1}, snap_distance_m: 25};
  const result = report => ({id: 'job', result: {report, boundary: {}, network: {}, reach: {}}});
  f.applyResult(result({station, comid: 1, extraction_mode: 'merit', outlet_mode: 'point', scope: 'merit_unit_upstream', polygon_area_km2: 150,
    station_area_km2: 90, merged_unit_catchments: 3, native_cell_count: 1000}));
  assert.equal(f.$('basin-area-label').textContent, '建模流域面积');
  assert.equal(f.$('basin-area').textContent, '150');
  assert.equal(f.$('station-area-summary').hidden, false);
  assert.equal(f.$('station-area').textContent, '90');
  assert.equal(f.$('unit-label').textContent, '汇水单元');
  assert.equal(f.$('unit-count').textContent, '3');
  assert.equal(f.$('outlet-mode').value, 'point');
  assert.equal(f.$('extraction-mode').textContent, 'MERIT 完整上游');
  f.applyResult(result({station, comid: 1, extraction_mode: 'd8', outlet_mode: 'point', scope: 'custom_station_d8', polygon_area_km2: 90, native_cell_count: 1000}));
  assert.equal(f.$('basin-area-label').textContent, '上游流域');
  assert.equal(f.$('station-area-summary').hidden, true);
  assert.equal(f.$('unit-label').textContent, '汇水像元');
  assert.equal(f.$('unit-count').textContent, '1,000');
  assert.equal(f.$('extraction-mode').textContent, 'D8 站点汇水区（历史）');
  assert.equal(f.$('configure').hidden, true);
  assert.equal(f.$('edit-draft').hidden, true);
  assert.equal(f.$('export-saved-draft').hidden, false);
  f.applyResult(result({station, comid: 1, polygon_area_km2: 90, native_cell_count: 1000}));
  assert.equal(f.$('extraction-mode').textContent, 'D8 站点汇水区（历史）');
  f.applyResult(result({comid: 1, extraction_mode: 'merit', outlet_mode: 'reach', polygon_area_km2: 150, merged_unit_catchments: 3}));
  assert.equal(f.$('outlet-mode').value, 'reach');
  assert.equal(f.$('configure').hidden, false);
  assert.equal(f.$('edit-draft').hidden, false);
  assert.equal(f.$('export-saved-draft').hidden, true);
  assert.equal(f.$('station-area-summary').hidden, true);
  assert.equal(f.$('unit-count').textContent, '3');
  assert.equal(f.$('extraction-mode').textContent, 'MERIT 完整上游');
});
