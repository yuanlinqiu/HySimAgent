const assert = require('node:assert/strict');
const test = require('node:test');
const fs = require('node:fs');
const vm = require('node:vm');
const {duration, seriesRows, chartSegments, chartWindows, pageRows, active, stageRows, requestGate, cancelControl} = require('../public/runs.js');

test('missing flow values and missing dates break the line instead of inventing zero flows', () => {
  const rows = seriesRows([
    {date: '2000-01-07', discharge_m3_s: 5},
    {date: '2000-01-01', discharge_m3_s: 0},
    {date: '2000-01-02', discharge_m3_s: null},
    {date: '2000-01-03', discharge_m3_s: 2},
    {date: '2000-01-04', discharge_m3_s: Infinity},
    {date: '2000-01-05', discharge_m3_s: 3},
  ]);
  assert.deepEqual(chartSegments(rows).map(s => s.map(r => r.date)),
    [['2000-01-01'], ['2000-01-03'], ['2000-01-05'], ['2000-01-07']]);
  assert.equal(rows[0].discharge_m3_s, 0);
  assert.equal(rows[3].discharge_m3_s, null);
});

test('cached result cards follow the current language on reopen, tab changes and live switches', async () => {
  function element(tag) {
    return Object.assign(new EventTarget(), {tag, children: [], dataset: {}, textContent: '',
      append(...items) { this.children.push(...items); }, replaceChildren(...items) { this.children = items; },
      querySelector(name) { return this.children.find(child => child.tag === name); },
      setAttribute() {}, before() {}, showModal() { this.open = true; }, close() { this.open = false; },
    });
  }
  const elements = new Map();
  const $ = id => {
    if (!elements.has(id)) elements.set(id, element());
    return elements.get(id);
  };
  const window = new EventTarget();
  const document = Object.assign(new EventTarget(), {documentElement: {lang: 'en'}, createElement: element});
  const state = {job: 'case', result: {report: {station: {name: 'Test station'}}}};
  let resultRequests = 0;
  const api = async url => {
    if (url.endsWith('/runs')) return {runs: [{id: 'run-a', status: 'completed'}]};
    if (url.includes('/results?')) {
      resultRequests++;
      return {summary: [{label: 'Mean discharge', value: '25 m³/s'}]};
    }
    if (url.endsWith('/readiness')) return {items: []};
    throw new Error('Unexpected request: ' + url);
  };
  const context = vm.createContext({$, window, document, state, api, number: String, AbortController, CustomEvent: Event,
    uiText(node, source) { node.textContent = source; }, MutationObserver: class { observe() {} },
    clearTimeout() {}, setTimeout() {},
  });
  const load = file => vm.runInContext(fs.readFileSync(require.resolve('../public/' + file), 'utf8'), context);
  load('i18n-service-en.js');
  window.vicI18n = {t: source => window.vicServiceMessage(source, document.documentElement.lang)};
  load('runs.js');
  await new Promise(resolve => setImmediate(resolve));
  const click = id => $(id).dispatchEvent(new Event('click'));
  const switchTo = lang => { document.documentElement.lang = lang; document.dispatchEvent(new Event('vic:languagechange')); };
  const card = () => $('run-result-summary').children[0].children.map(node => node.textContent);
  click('open-runs');
  click('run-results-tab');
  await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual(card(), ['Mean discharge', '25 m³/s']);
  click('close-runs');
  switchTo('zh-CN');
  click('open-runs');
  assert.deepEqual(card(), ['平均流量', '25 m³/s']);
  switchTo('en');
  assert.deepEqual(card(), ['Mean discharge', '25 m³/s']);
  click('run-progress-tab');
  switchTo('zh-CN');
  click('run-results-tab');
  assert.deepEqual(card(), ['平均流量', '25 m³/s']);
  click('close-runs');
  switchTo('en');
  click('open-runs');
  assert.deepEqual(card(), ['Mean discharge', '25 m³/s']);
  assert.equal(resultRequests, 1);
  assert.equal($('run-chart').lang, 'en');
});

test('table pagination preserves every original row', () => {
  const rows = Array.from({length: 65}, (_, i) => ({i}));
  assert.deepEqual([0, 1, 2].flatMap(page => pageRows(rows, page)), rows);
  assert.equal(pageRows(rows, 2).length, 5);
});

test('observations preserve zeros and break at their own missing days without interrupting simulation', () => {
  const rows = seriesRows([
    {date: '2000-01-01', discharge_m3_s: 1, observed_m3_s: 0},
    {date: '2000-01-02', discharge_m3_s: 2, observed_m3_s: null},
    {date: '2000-01-03', discharge_m3_s: 3, observed_m3_s: 2},
    {date: '2000-01-04', discharge_m3_s: 4, observed_m3_s: Infinity},
    {date: '2000-01-05', discharge_m3_s: 5, observed_m3_s: 4},
  ]);
  assert.equal(rows[0].observed_m3_s, 0);
  assert.deepEqual(chartSegments(rows).map(segment => segment.length), [5]);
  assert.deepEqual(chartSegments(rows, 'observed_m3_s').map(segment => segment.map(row => row.date)),
    [['2000-01-01'], ['2000-01-03'], ['2000-01-05']]);
  assert.equal(seriesRows([{date: '2000-01-01', discharge_m3_s: 0}])[0].observed_m3_s, null);
});

test('precipitation bars preserve dry days and treat invalid inputs as unavailable', () => {
  const dates = ['2002-12-31', '2003-01-01', '2003-01-02', '2003-01-03'];
  const rainfall = [0, 1.25, -1, Infinity];
  const rows = seriesRows(dates.map((date, i) => ({date, precipitation_mm_day: rainfall[i], discharge_m3_s: 2})));
  assert.deepEqual(rows.map(row => row.precipitation_mm_day), [0, 1.25, null, null]);
});

test('calibration charts retain both complete periods and the last day of long validation records', () => {
  const rows = Array.from({length: 5478}, (_, i) => ({
    date: new Date(Date.UTC(2001, 0, 1 + i)).toISOString().slice(0, 10), discharge_m3_s: 4,
  }));
  const evaluation = {periods: [
    {name: 'calibration', label: '率定期', start: '2002-01-01', end: '2010-12-31'},
    {name: 'validation', label: '验证期', start: '2011-01-01', end: '2015-12-31'},
  ]};
  const panels = chartWindows(rows, 'calibration', evaluation);
  assert.deepEqual(panels.map(panel => panel.label), ['Calibration period', 'Validation period']);
  assert.deepEqual(panels.map(panel => panel.rows.length), [3287, 1826]);
  assert.equal(panels[0].rows[0].date, '2002-01-01');
  assert.equal(panels[1].rows.at(-1).date, '2015-12-31');
  assert.deepEqual(chartWindows(rows, 'engineering', evaluation)[0], {label: 'Precipitation and discharge', rows});
});

test('elapsed time distinguishes missing values from zero and terminal states from running', () => {
  assert.equal(duration(null), '—'); assert.equal(duration(0), '0 秒');
  assert.equal(duration(61.9), '1 分 1 秒'); assert.equal(duration(3600), '1 小时 0 分');
  assert.equal(active('running'), true); assert.equal(active('completed'), false);
  assert.equal(active('cancelled'), false); assert.equal(active('cancelling'), true);
});

test('nested model progress identifies VIC and RVIC parameters without duplicate MetSim rows', () => {
  const rows = stageRows({stages: {parameters: {status: 'complete'}, forcing: {status: 'complete'}, simulation: {status: 'running'}},
    simulation_stages: {forcing: {status: 'complete'}, vic: {status: 'complete'}, parameters: {status: 'running'}, convolution: {status: 'pending'}, analysis: {status: 'pending'}}});
  assert.deepEqual(rows.map(row => row.label), ['VIC 陆面参数构建', 'VIC 气象驱动准备', 'VIC 产流模拟', 'RVIC 汇流参数准备', 'RVIC 汇流计算', '结果分析']);
  assert.equal(rows[3].status, 'running');
});

test('evaluation export is Chinese and follows model analysis even when status keys are unordered', () => {
  const rows = stageRows({stages: {evaluation: {status: 'complete'}, simulation: {status: 'complete'}, parameters: {status: 'complete'}, routing: {status: 'complete'}},
    simulation_stages: {analysis: {status: 'complete'}, convolution: {status: 'complete'}, vic: {status: 'complete'}, parameters: {status: 'complete'}, forcing: {status: 'complete'}}});
  assert.deepEqual(rows.map(row => row.label), ['流域网格与汇流参数构建', 'VIC 陆面参数构建', 'VIC 气象驱动准备', 'VIC 产流模拟', 'RVIC 汇流参数准备', 'RVIC 汇流计算', '结果分析', '评价报告']);
});

test('calibration shows the budget count beside the calibration stage', () => {
  const run = {stages: {routing: {status: 'complete', elapsed_seconds: 28}, grdc: {status: 'complete'},
      station_routing: {status: 'complete'}, parameters: {status: 'complete'}, meteorology: {status: 'complete'},
      forcing: {status: 'complete'}, calibration: {status: 'running', elapsed_seconds: 43200}},
    calibration_progress: {search_evaluations_counted: 4, search_evaluation_limit: 50}};
  const rows = stageRows(run);
  assert.deepEqual(rows.map(row => row.label), ['流域网格与汇流参数构建', 'GRDC 站点核验', '站点出口汇流参数准备',
    'VIC 陆面参数构建', '日尺度气象数据准备', 'VIC 气象驱动准备', 'VIC 参数率定']);
  assert.equal(rows[0].rounds, undefined);
  assert.equal(rows[0].elapsed_seconds, 28);
  assert.equal(rows.at(-1).elapsed_seconds, 43200);
  assert.equal(rows.at(-1).rounds, '已计入预算 4 / 50 次搜索评估');
  run.stages.calibration.status = 'complete';
  assert.equal(stageRows(run).at(-1).rounds, '已计入预算 4 / 50 次搜索评估');
  delete run.calibration_progress;
  assert.equal(stageRows(run).at(-1).rounds, '');
});

test('calibration separates search, cache, best reruns and the last ledger update', () => {
  const run = {stages: {calibration: {status: 'running'}}, calibration_progress: {
    status: 'available', search_evaluations_counted: 4, search_evaluation_limit: 50,
    completed_evaluations: 1, failed_evaluations: 1, interrupted_evaluations: 1, running_evaluations: 1,
    current_trials: ['000004'], cache_hits: 2, best_reruns: {completed: 1, failed: 0, interrupted: 0, running: 0},
    updated_at: '2026-11-17T08:15:00Z', checked_at: '2099-01-01T00:00:00Z'}};
  const row = stageRows(run)[0];
  assert.equal(row.rounds, '已计入预算 4 / 50 次搜索评估');
  const text = row.details.join(' ');
  for (const expected of ['完成 1', '失败 1', '中断 1', '进行中 1', '当前试次 000004', '缓存命中 2',
    '最优复算', '进度更新', '2026']) assert.ok(text.includes(expected), expected);
  assert.ok(!text.includes('2099'));
  run.calibration_progress = {status: 'unavailable', search_evaluations_counted: 4, search_evaluation_limit: 50};
  assert.equal(stageRows(run)[0].rounds, '已计入预算 4 / 50 次搜索评估');
  assert.deepEqual(stageRows(run)[0].details, ['试次明细暂不可用']);
  run.calibration_progress = {status: 'updating'};
  assert.deepEqual(stageRows(run)[0].details, ['正在同步试次记录']);
});

test('calibration shows all active parallel candidates and counts reserved evaluations', () => {
  const run = {stages: {calibration: {status: 'running'}}, calibration_progress: {
    status: 'available', search_evaluations_counted: 3, search_evaluation_limit: 50,
    completed_evaluations: 1, failed_evaluations: 0, interrupted_evaluations: 0, running_evaluations: 2,
    current_trials: ['000002', '000003'], cache_hits: 0,
    best_reruns: {completed: 0, failed: 0, interrupted: 0, running: 0}}};
  const row = stageRows(run)[0];
  assert.equal(row.rounds, '已计入预算 3 / 50 次搜索评估');
  assert.ok(row.details.some(text => text.includes('进行中 2')));
  assert.ok(row.details.includes('当前试次 000002, 000003'));
});

test('cancel is disabled from submission through server acknowledgement until a terminal state', () => {
  const run = {id: 'run-a', status: 'running', can_cancel: true};
  assert.deepEqual(cancelControl(run), {visible: true, disabled: false, text: '终止模拟'});
  assert.deepEqual(cancelControl(run, 'run-a', true), {visible: true, disabled: true, text: '正在终止…'});
  assert.deepEqual(cancelControl({...run, cancel_requested: true}), {visible: true, disabled: true, text: '正在终止…'});
  assert.deepEqual(cancelControl({...run, can_cancel: false, cancel_requested: true}), {visible: true, disabled: true, text: '正在终止…'});
  assert.equal(cancelControl({...run, status: 'cancelled', can_cancel: false, cancel_requested: true}, 'run-a').visible, false);
  assert.equal(cancelControl({...run, id: 'run-b'}, 'run-a').disabled, false);
});

test('out-of-order refreshes and a late response from a previous record cannot replace the current record', async () => {
  const gate = requestGate(); let displayed = null;
  const deferred = () => { let resolve; const promise = new Promise(done => { resolve = done; }); return {promise, resolve}; };
  async function load(response) { const accepts = gate.begin(); const value = await response.promise; if (accepts()) displayed = value; }
  const old = deferred(), fresh = deferred();
  const oldLoad = load(old), freshLoad = load(fresh);
  fresh.resolve({job: 'A', status: 'completed'}); await freshLoad;
  old.resolve({job: 'A', status: 'running'}); await oldLoad;
  assert.deepEqual(displayed, {job: 'A', status: 'completed'});
  const beforeSwitch = deferred(), pending = load(beforeSwitch);
  gate.invalidate(); displayed = {job: 'B', status: 'planned'};
  beforeSwitch.resolve({job: 'A', status: 'failed'}); await pending;
  assert.deepEqual(displayed, {job: 'B', status: 'planned'});
});
