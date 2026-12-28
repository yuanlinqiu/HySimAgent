const assert = require('node:assert/strict');
const test = require('node:test');
const vm = require('node:vm');
const fs = require('node:fs');
const {checkGate, signature, observationSummary, popupViewportGate} = require('../public/calibration.js');

const deferred = () => { let resolve; const promise = new Promise(done => { resolve = done; }); return {promise, resolve}; };
function fixture(api) {
  const elements = new Map();
  function element() {
    return {value: '', textContent: '', children: [], dataset: {}, attributes: {}, disabled: false, hidden: false, checked: false, events: {},
      append(...items) { this.children.push(...items); }, replaceChildren(...items) { this.children = items; },
      addEventListener(type, listener) { (this.events[type] ||= []).push(listener); },
      setAttribute(name, value) { this.attributes[name] = value; }, getAttribute(name) { return this.attributes[name]; },
      querySelector(selector) { return (this.queried ||= {})[selector] ||= element(); },
      classList: {toggle() {}, add() {}, remove() {}},
      setCustomValidity(message) { this.validityMessage = message; },
      close() { this.open = false; }, showModal() { this.open = true; }, focus() {},
    };
  }
  const $ = id => { if (!elements.has(id)) elements.set(id, element()); return elements.get(id); };
  const window = element(), document = Object.assign(element(), {createElement: element});
  const sandbox = {module: {exports: {}}, window, document};
  vm.runInNewContext(fs.readFileSync(require.resolve('../public/i18n-en.js'), 'utf8'), sandbox);
  window.vicI18n = {locale: 'zh-CN', t(source, values = {}) {
    return (this.locale === 'en' ? window.vicEnglish[source] || source : source)
      .replace(/\{(\w+)\}/g, (slot, key) => values[key] ?? slot);
  }};
  vm.runInNewContext(fs.readFileSync(require.resolve('../public/calibration.js'), 'utf8'), sandbox);
  const state = {job: 'record-a', calibrationSettings: {algorithm: 'cmaes', max_evaluations: 50, max_evaluations_limit: 100000,
    minimum_valid_fraction: {default: .6, exclusiveMinimum: 0, maximum: 1},
    algorithms: {cmaes: {label: 'CMA-ES', initial_population_size: 9, minimum_evaluations: 1}, sceua: {label: 'SCE-UA', initial_population_size: 39, minimum_evaluations: 39}},
    candidate_parallelism: {default_workers: 1, model_threads: null, minimum: 1}}};
  let controller;
  const getDraft = () => ({purpose: $('purpose').value, period: {start: $('start-date').value, end: $('end-date').value}, calibration: controller.collect()});
  controller = sandbox.module.exports.createController({state, api, getDraft, $});
  $('start-date').value = '1999-01-01'; $('end-date').value = '2002-12-31';
  const fire = (id, type = 'input') => { for (const listener of $(id).events[type] || []) listener({}); };
  const config = {purpose: 'calibration', calibration: {observation_source: 'custom', observation_path: '/data/flow.csv', calibration_start: '2000-01-01', calibration_end: '2001-12-31', max_evaluations: 50, minimum_valid_fraction: .6}};
  controller.load(config, {id: 'station-a'});
  return {controller, state, $, fire, getDraft, config, window, switchLanguage(locale) {
    window.vicI18n.locale = locale;
    for (const listener of document.events['vic:languagechange']) listener();
  }};
}

test('an accepted observation check and its current hints switch language without another API call', async () => {
  let calls = 0;
  const f = fixture(async () => { calls++; return {status: 'ready', items: [{label: '流量数据', status: 'ready'}]}; });
  await f.controller.ensureChecked(f.getDraft());
  const details = () => f.$('observation-check-items').children[0].textContent;
  assert.match(details(), /流量数据/);
  f.switchLanguage('en');
  assert.match(details(), /Discharge data: Ready/);
  assert.equal(f.$('simulation-start-label').textContent, 'Simulation start (including spin-up)');
  assert.equal(f.$('observation-status').textContent, 'Calibration observations passed');
  f.switchLanguage('zh-CN');
  assert.match(details(), /流量数据/);
  await f.controller.ensureChecked(f.getDraft());
  assert.equal(calls, 1);
});

test('editing dates invalidates a successful flow check and forces rechecking before save', async () => {
  let calls = 0;
  const f = fixture(async () => { calls++; return {status: 'ready', items: []}; });
  assert.equal(await f.controller.ensureChecked(f.getDraft()), true);
  assert.equal(await f.controller.ensureChecked(f.getDraft()), true);
  assert.equal(calls, 1);
  f.$('calibration-end').value = '2002-12-31'; f.fire('calibration-end');
  assert.equal(await f.controller.ensureChecked(f.getDraft()), true);
  assert.equal(calls, 2);
});

test('the default and selected algorithms control the budget minimum and flow-check payload', async () => {
  const checked = [];
  const f = fixture(async (_, options) => {
    checked.push(JSON.parse(options.body).configuration.calibration.algorithm);
    return {status: 'ready', items: []};
  });
  assert.equal(f.$('calibration-algorithm').value, 'cmaes');
  assert.deepEqual(f.$('calibration-algorithm').children.map(o => [o.value, o.textContent]), [['cmaes', 'CMA-ES'], ['sceua', 'SCE-UA']]);
  assert.equal(f.$('max-evaluations').min, '1');
  f.$('max-evaluations').value = '3';
  assert.equal(f.controller.collect().max_evaluations, 3);
  assert.equal(await f.controller.ensureChecked(f.getDraft()), true);
  f.$('max-evaluations').value = '40';
  f.$('calibration-algorithm').value = 'sceua'; f.fire('calibration-algorithm');
  assert.equal(f.$('max-evaluations').min, '39');
  assert.equal(f.controller.collect().max_evaluations, 40);
  assert.equal(await f.controller.ensureChecked(f.getDraft()), true);
  assert.deepEqual(checked, ['cmaes', 'sceua']);

  const overrides = {D2: {upper: .9}};
  const saved = {...f.config, calibration: {...f.getDraft().calibration, parameter_overrides: overrides}};
  f.controller.load(saved, {id: 'station-a'});
  assert.equal(f.$('calibration-algorithm').value, 'sceua');
  assert.equal(f.controller.collect().parameter_overrides, overrides);
  assert.equal(f.$('max-evaluations').min, '');
  f.$('calibration-algorithm').value = 'cmaes'; f.fire('calibration-algorithm');
  assert.equal(f.$('max-evaluations').min, '1');
  f.state.calibrationSettings.max_evaluations = 72;
  f.state.calibrationSettings.max_evaluations_limit = 199;
  f.controller.load(null, null);
  assert.equal(f.$('calibration-algorithm').value, 'cmaes');
  assert.equal(f.controller.collect().max_evaluations, 72);
  assert.equal(f.$('max-evaluations').max, '199');
  assert.equal(Object.hasOwn(f.controller.collect(), 'parameter_overrides'), false);
});

test('coverage uses the published bounds and keeps the precision of saved and edited values', () => {
  const html = fs.readFileSync(require.resolve('../public/index.html'), 'utf8');
  const input = html.match(/<input\b[^>]*\bid="minimum-valid-fraction"[^>]*>/)[0];
  assert.match(input, /step="any"/);
  assert.match(input, /\brequired\b/);
  assert.doesNotMatch(input, /\b(?:min|max|value)=/);
  const f = fixture();
  const field = f.$('minimum-valid-fraction');
  f.state.calibrationSettings.minimum_valid_fraction.default = .735;
  f.controller.load(null, null);
  assert.equal(f.controller.collect().minimum_valid_fraction, .735);
  f.config.calibration.minimum_valid_fraction = .625;
  f.controller.load(f.config, null);
  assert.equal(f.controller.collect().minimum_valid_fraction, .625);
  for (const [number, valid] of [[.005, true], [.625, true], [1, true], [0, false], [-.1, false], [1.001, false]]) {
    field.value = String(number); f.fire('minimum-valid-fraction');
    assert.equal(field.validityMessage === '', valid);
    assert.equal(f.controller.collect().minimum_valid_fraction, number);
  }
});

test('candidate and model resource settings apply to both optimizers and round-trip through the draft', async () => {
  const requests = [];
  const f = fixture(async (_, options) => {
    requests.push(JSON.parse(options.body).configuration.calibration);
    return {status: 'ready', items: []};
  });
  assert.equal(f.controller.collect().candidate_workers, 1);
  assert.equal(Object.hasOwn(f.controller.collect(), 'model_threads'), false);

  const saved = {...f.config, calibration: {...f.config.calibration,
    algorithm: 'cmaes', candidate_workers: 4, model_threads: 2, max_total_cores: 8}};
  f.controller.load(saved, {id: 'station-a'});
  assert.equal(f.$('candidate-workers').value, 4);
  assert.equal(f.$('model-threads').value, 2);
  assert.equal(await f.controller.ensureChecked(f.getDraft()), true);
  f.$('calibration-algorithm').value = 'sceua'; f.fire('calibration-algorithm');
  assert.equal(f.$('candidate-workers').disabled, false);
  assert.equal(f.$('model-threads').disabled, false);
  f.$('model-threads').value = ''; f.fire('model-threads');
  assert.equal(await f.controller.ensureChecked(f.getDraft()), true);
  assert.deepEqual(requests.map(value => [value.algorithm, value.candidate_workers, value.model_threads, value.max_total_cores]),
    [['cmaes', 4, 2, 8], ['sceua', 4, undefined, 8]]);
});

test('resource inputs require positive integers and follow the published defaults', () => {
  const f = fixture();
  f.$('candidate-workers').value = '0';
  f.$('model-threads').value = '1.5';
  f.controller.validate();
  assert.match(f.$('candidate-workers').validityMessage, /正整数/);
  assert.match(f.$('model-threads').validityMessage, /正整数/);
  f.$('candidate-workers').value = '2'; f.fire('candidate-workers');
  f.$('model-threads').value = ''; f.fire('model-threads');
  f.controller.validate();
  assert.equal(f.$('candidate-workers').validityMessage, '');
  assert.equal(f.$('model-threads').validityMessage, '');

  f.state.calibrationSettings.candidate_parallelism.default_workers = 3;
  f.state.calibrationSettings.candidate_parallelism.model_threads = 2;
  f.controller.load(f.config, {id: 'station-a'});
  assert.equal(f.controller.collect().candidate_workers, 3);
  assert.equal(f.controller.collect().model_threads, 2);
});

test('a late successful observation check cannot authorize changed fields or another record', async () => {
  const first = deferred(), second = deferred(); let calls = 0;
  const f = fixture(() => (++calls === 1 ? first : second).promise);
  const a = f.controller.ensureChecked(f.getDraft());
  f.$('observation-path').value = '/data/new.csv'; f.fire('observation-path');
  const b = f.controller.ensureChecked(f.getDraft());
  first.resolve({status: 'ready', items: []}); assert.equal(await a, false);
  assert.equal(f.$('observation-status').textContent, '正在检查…');
  assert.equal(f.$('check-observations').dataset.state, 'running');
  assert.equal(f.$('check-observations').disabled, true);
  f.state.job = 'record-b'; for (const listener of f.window.events.recordchange) listener();
  second.resolve({status: 'ready', items: []}); assert.equal(await b, false);
  assert.equal(f.$('observation-status').textContent, '检查流量数据');
  assert.equal(f.$('check-observations').dataset.state, 'idle');
  assert.equal(f.$('check-observations').disabled, false);
});

test('observation source selection clears and disables unused inputs', () => {
  const f = fixture();
  f.controller.load(null, {id: 'custom-station'});
  assert.equal(f.$('calibration-observations').disabled, true);
  f.$('purpose').value = 'calibration'; f.fire('purpose');
  f.$('observation-path').value = '/data/flow.csv'; f.$('grdc-station-id').value = '1234567';
  assert.equal(f.controller.collect().grdc_station_id, '');
  f.$('observation-source').value = 'grdc'; f.fire('observation-source');
  assert.equal(f.controller.collect().observation_path, '');
  assert.equal(f.controller.collect().grdc_station_id, '1234567');
  assert.equal(f.$('observation-path').disabled, true);
  assert.equal(f.$('grdc-station-id').disabled, false);
});

test('an old evaluation draft opens as a test run without an evaluation configuration input', async () => {
  const f = fixture(() => { throw new Error('Loading an old evaluation draft must not start a calibration check'); });
  f.controller.load({purpose: 'evaluation', evaluation: {config: '/data/evaluation.json'}}, null);
  assert.equal(f.$('purpose').value, 'engineering');
  assert.equal(f.$('calibration-observations').disabled, true);
  assert.equal(f.$('simulation-start-label').textContent, '开始日期');
  assert.equal(await f.controller.ensureChecked({purpose: 'engineering'}), true);
  const page = fs.readFileSync(require.resolve('../public/index.html'), 'utf8');
  assert.doesNotMatch(page, /<option value="evaluation">|id="evaluation-config"/);
});

test('the single flow-check button moves from idle to checking to disabled success, then resets on edits', async () => {
  const response = deferred(); let calls = 0;
  const f = fixture(() => { calls++; return response.promise; });
  const button = f.$('check-observations'), label = f.$('observation-status');
  assert.equal(button.dataset.state, 'idle');
  assert.equal(button.disabled, false);
  assert.equal(label.textContent, '检查流量数据');
  const checking = f.controller.ensureChecked(f.getDraft());
  assert.equal(button.dataset.state, 'running');
  assert.equal(button.disabled, true);
  assert.equal(button.getAttribute('aria-busy'), 'true');
  assert.equal(label.textContent, '正在检查…');
  assert.equal(f.$('observation-check-icon').querySelector('use').getAttribute('href'), '#i-activity');
  response.resolve({status: 'ready', items: []});
  assert.equal(await checking, true);
  assert.equal(button.dataset.state, 'complete');
  assert.equal(button.disabled, true);
  assert.equal(button.getAttribute('aria-busy'), 'false');
  assert.equal(label.textContent, '率定期观测检查通过');
  assert.doesNotMatch(f.$('observation-check-items').children.map(item => item.textContent).join('\n'), /验证期|空间适宜性/);
  assert.equal(f.$('observation-check-icon').querySelector('use').getAttribute('href'), '#i-check');
  assert.equal(await f.controller.ensureChecked(f.getDraft()), true);
  assert.equal(calls, 1);
  f.$('observation-path').value = '/data/changed.csv'; f.fire('observation-path');
  assert.equal(button.dataset.state, 'idle');
  assert.equal(button.disabled, false);
  assert.equal(label.textContent, '检查流量数据');
});

test('failed flow checks keep the same button available for retries, including network failures', async () => {
  let calls = 0;
  const f = fixture(async () => {
    calls++;
    if (calls === 1) return {status: 'blocked', items: [{status: 'blocked', detail: '流量文件不存在'}]};
    if (calls === 2) throw new Error('连接暂时中断');
    return {status: 'ready', items: []};
  });
  for (let attempt = 0; attempt < 2; attempt++) {
    assert.equal(await f.controller.ensureChecked(f.getDraft()), false);
    assert.equal(f.$('check-observations').dataset.state, 'failed');
    assert.equal(f.$('check-observations').disabled, false);
    assert.equal(f.$('check-observations').getAttribute('aria-busy'), 'false');
    assert.equal(f.$('observation-status').textContent, '检查失败，重试');
    assert.equal(f.$('observation-check-icon').querySelector('use').getAttribute('href'), '#i-close');
  }
  assert.equal(await f.controller.ensureChecked(f.getDraft()), true);
  assert.equal(f.$('check-observations').dataset.state, 'complete');
  assert.equal(f.$('check-observations').disabled, true);
  assert.equal(calls, 3);
});

test('day-boundary warnings keep calendar dates and do not follow a changed CSV', async () => {
  const f = fixture(async (_, request) => {
    const zone = JSON.parse(request.body).configuration.calibration.day_timezone || 'unknown';
    return {status: 'ready', metadata: {day_boundary_status: 'unverified', source_day_timezone: zone}};
  });
  f.controller.load({...f.config, calibration: {...f.config.calibration, day_timezone: 'America/Sao_Paulo'}}, {id: 'station-a'});
  f.switchLanguage('en');
  assert.equal(await f.controller.ensureChecked(f.getDraft()), true);
  const note = () => f.$('observation-check-items').children[0].textContent;
  assert.match(note(), /America\/Sao_Paulo.*UTC/);
  f.$('observation-path').value = '/data/other.csv'; f.fire('observation-path');
  assert.equal(Object.hasOwn(f.controller.collect(), 'day_timezone'), false);
  assert.equal(await f.controller.ensureChecked(f.getDraft()), true);
  assert.match(note(), /not been verified/);
  f.switchLanguage('zh-CN');
  assert.match(note(), /观测日界尚未核实/);
});

test('the flow-check status label and icon are contained in the check button', () => {
  const html = fs.readFileSync(require.resolve('../public/index.html'), 'utf8');
  const button = html.match(/<button\b(?=[^>]*\bid="check-observations")[^>]*>[\s\S]*?<\/button>/)?.[0];
  assert.ok(button, 'the flow-check button must exist');
  assert.match(button, /<svg\b[^>]*\bid="observation-check-icon"/);
  assert.match(button, /<span\b[^>]*\bid="observation-status"/);
  assert.equal((html.match(/\bid="observation-status"/g) || []).length, 1);
  assert.doesNotMatch(html, /\bid="observation-timezone"/);
});

test('validation dates are optional, independent, and constrained by the simulation period', () => {
  const f = fixture();
  assert.equal(f.$('validation-start').disabled, true);
  f.$('validation-enabled').checked = true; f.fire('validation-enabled');
  f.$('validation-start').value = '2001-01-01'; f.$('validation-end').value = '2003-12-31';
  f.controller.validate();
  assert.match(f.$('validation-start').validityMessage, /分开/);
  assert.match(f.$('validation-end').validityMessage, /超出模拟/);
  f.$('validation-enabled').checked = false; f.fire('validation-enabled');
  assert.equal(f.controller.collect().validation_start, '');
  assert.equal(f.controller.collect().validation_end, '');
});

test('failed and superseded checks never mark a configuration as ready', () => {
  const gate = checkGate(), key = signature('a', {purpose: 'calibration'});
  const old = gate.begin(key), fresh = gate.begin(key);
  assert.equal(old.accept(key, true), false);
  assert.equal(fresh.accept(key, false), true);
  assert.equal(gate.ready(key), false);
});

test('a short engineering period does not produce reversed calibration defaults or enlarge simulation dates', () => {
  const f = fixture();
  f.$('start-date').value = '2000-01-01'; f.$('end-date').value = '2000-12-31';
  f.controller.load({purpose: 'engineering'}, {id: 'custom-station'});
  f.$('purpose').value = 'calibration'; f.fire('purpose');
  assert.equal(f.$('calibration-start').value, '');
  assert.equal(f.$('calibration-end').value, '');
  assert.equal(f.$('start-date').value, '2000-01-01'); assert.equal(f.$('end-date').value, '2000-12-31');
  assert.match(f.$('calibration-warmup-hint').textContent, /请先调整模拟日期/);
  f.$('start-date').value = '2000-02-29'; f.$('end-date').value = '2002-12-31';
  f.controller.load(null, {id: 'custom-station'});
  assert.equal(f.$('calibration-start').value, '2001-03-01');
  f.$('purpose').value = 'calibration'; f.fire('purpose'); f.controller.validate();
  assert.equal(f.$('calibration-start').validityMessage, '');
});

test('a GRDC-bound station keeps its own sequence and observation readiness separate from spatial checks', async () => {
  const f = fixture(async (_, options) => {
    const calibration = JSON.parse(options.body).configuration.calibration;
    return {status: 'ready', calibration, items: [], coverage: {
      calibration: {valid: 2922, total: 2922, fraction: 1},
      validation: calibration.validation_start
        ? {valid: 1460, total: 2191, fraction: 1460 / 2191}
        : {status: 'not_configured', valid: 0, total: 0, fraction: null},
    }};
  });
  const saved = {...f.config, calibration: {...f.config.calibration, grdc_station_id: '999',
    calibration_start: '1981-01-01', calibration_end: '1988-12-31',
    validation_start: '1989-01-01', validation_end: '1994-12-31'}};
  f.$('start-date').value = '1980-01-01'; f.$('end-date').value = '1994-12-31';
  f.controller.load(saved, {id: 'point-a', grdc_station_id: '1234567'});
  assert.equal(f.$('observation-source').value, 'grdc');
  assert.equal(f.$('observation-source').disabled, true);
  assert.equal(f.$('grdc-station-id').value, '1234567');
  assert.equal(f.$('grdc-station-id').readOnly, true);
  assert.equal(f.controller.collect().observation_path, '');
  assert.equal(f.controller.collect().grdc_station_id, '1234567');
  f.$('grdc-station-id').value = '777';
  assert.equal(f.controller.collect().grdc_station_id, '1234567');
  assert.equal(await f.controller.ensureChecked(f.getDraft()), true);
  assert.equal(f.$('observation-status').textContent, '率定期观测检查通过');
  const detail = () => f.$('observation-check-items').children.map(item => item.textContent).join('\n');
  assert.match(detail(), /率定期有效观测 2922 \/ 2922 日（100.0%）/);
  assert.match(detail(), /验证期有效观测 1460 \/ 2191 日（66.6%）/);
  assert.match(detail(), /验证期仅报告覆盖情况，不作为通过条件/);
  assert.match(detail(), /GRDC 站点空间适宜性仍需在率定前检查/);
  f.$('validation-enabled').checked = false; f.fire('validation-enabled');
  assert.equal(await f.controller.ensureChecked(f.getDraft()), true);
  assert.doesNotMatch(detail(), /验证期/);
  assert.match(detail(), /空间适宜性/);
  f.controller.load(f.config, {id: 'custom-station'});
  assert.equal(f.$('observation-source').disabled, false);
  assert.equal(f.$('grdc-station-id').readOnly, false);
  assert.equal(f.controller.collect().observation_source, 'custom');
  assert.equal(await f.controller.ensureChecked(f.getDraft()), true);
  assert.doesNotMatch(detail(), /验证期|空间适宜性/);
});

test('GRDC popup summary distinguishes missing data from measured zero coverage', () => {
  assert.deepEqual(observationSummary({status: 'blocked', detail: '没有登记日流量文件'}), ['没有登记日流量文件']);
  assert.deepEqual(observationSummary({status: 'ready', start: '2000-01-01', end: '2000-12-31', valid: 183, total: 366, fraction: .5}),
    ['日流量 2000-01-01–2000-12-31', '有效 183 / 366 日 · 覆盖率 50.0%']);
  assert.match(observationSummary({status: 'ready', start: '2000-01-01', end: '2000-12-31', valid: 0, total: 366, fraction: 0})[1], /覆盖率 0.0%/);
});

test('GRDC popup auto-pan pauses viewport fetch and late viewport replacement until popup closes', async () => {
  const gate = popupViewportGate(), response = deferred();
  let requests = 0, replacements = 0;
  async function refresh() {
    if (gate.hold()) return;
    requests++; await response.promise;
    if (gate.hold()) return;
    replacements++;
  }
  const inFlight = refresh();
  gate.open('station-a');
  await refresh(); // moveend caused by Leaflet autoPan
  assert.equal(requests, 1);
  response.resolve(); await inFlight;
  assert.equal(replacements, 0);
  assert.equal(gate.close('station-a'), true);
  await refresh();
  assert.equal(replacements, 1);
});

test('a previous station popup cannot unlock refresh while the next station is open', () => {
  const gate = popupViewportGate();
  gate.open('station-a'); assert.equal(gate.hold(), true);
  gate.open('station-b');
  assert.equal(gate.close('station-a'), false);
  assert.equal(gate.hold(), true);
  assert.equal(gate.close('station-b'), true);
  assert.equal(gate.hold(), false);
});
