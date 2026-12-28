'use strict';

(() => {
  const t = (message, values) => {
    if (typeof message !== 'string') return message;
    return globalThis.window?.vicI18n?.t(message, values)
      ?? (values ? message.replace(/\{(\w+)\}/g, (_, name) => values[name] ?? `{${name}}`) : message);
  };
  const locale = () => globalThis.document?.documentElement?.lang || 'zh-CN';
  const labels = {planned: '待运行', queued: '等待启动', preparing: '准备输入', validating: '检查配置',
    running: '运行中', complete: '已完成', completed: '已完成', failed: '失败', interrupted: '已中断',
    cancelled: '已终止', canceled: '已终止', cancelling: '正在终止', stopping: '正在终止',
    cleared: '结果已清除', clearing: '正在清除', cleanup_failed: '清除失败', pending: '待运行', skipped: '已跳过'};
  const stages = {input_preparation: '输入准备', task_validation: '配置检查',
    routing: '流域网格与汇流参数构建', grdc: 'GRDC 站点核验', station_routing: '站点出口汇流参数准备',
    parameters: 'VIC 陆面参数构建', meteorology: '日尺度气象数据准备', forcing: 'VIC 气象驱动准备', metsim: 'VIC 气象驱动准备',
    calibration: 'VIC 参数率定', simulation: '模型计算', point_simulation: '点流域模拟', vic: 'VIC 产流模拟',
    rvic_parameters: 'RVIC 汇流参数准备', convolution: 'RVIC 汇流计算', rvic: 'RVIC 汇流计算',
    analysis: '结果分析', evaluation: '评价报告', observations: '流量观测检查', observation_check: '流量观测检查'};
  const active = (status) => ['queued', 'preparing', 'validating', 'running', 'cancelling', 'stopping'].includes(status);
  const label = (status) => t(labels[status] || status || '待确认');
  const stageLabel = (key) => stages[key] ? t(stages[key]) : label(key);
  const duration = (seconds) => {
    if (!Number.isFinite(Number(seconds)) || seconds == null) return '—';
    const s = Math.max(0, Math.floor(Number(seconds)));
    if (s >= 3600) return t('{hours} 小时 {minutes} 分', {hours: Math.floor(s / 3600), minutes: Math.floor(s % 3600 / 60)});
    if (s >= 60) return t('{minutes} 分 {seconds} 秒', {minutes: Math.floor(s / 60), seconds: s % 60});
    return t('{seconds} 秒', {seconds: s});
  };
  const seriesRows = (series) => (Array.isArray(series) ? series : []).filter((row) =>
    typeof row?.date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(row.date) && Number.isFinite(Date.parse(row.date)))
    .map((row) => ({date: row.date,
      discharge_m3_s: typeof row.discharge_m3_s === 'number' && Number.isFinite(row.discharge_m3_s) ? row.discharge_m3_s : null,
      observed_m3_s: typeof row.observed_m3_s === 'number' && Number.isFinite(row.observed_m3_s) ? row.observed_m3_s : null,
      precipitation_mm_day: Number.isFinite(row.precipitation_mm_day) && row.precipitation_mm_day >= 0 ? row.precipitation_mm_day : null}))
    .sort((a, b) => a.date.localeCompare(b.date));
  const chartSegments = (rows, field = 'discharge_m3_s') => {
    const segments = []; let segment = [], previous = null;
    for (const row of rows) {
      const time = Date.parse(row.date);
      if (row[field] == null || (previous != null && time - previous > 86400000)) {
        if (segment.length) segments.push(segment); segment = [];
      }
      if (row[field] != null) segment.push(row);
      previous = time;
    }
    if (segment.length) segments.push(segment);
    return segments;
  };
  function chartWindows(rows, purpose, evaluation) {
    const hydrograph = {label: 'Precipitation and discharge', rows};
    if (purpose !== 'calibration') return [hydrograph];
    const windows = (evaluation?.periods || [])
      .filter(({name, start, end}) => ['calibration', 'validation'].includes(name) && start && end)
      .map(({name, start, end}) => ({label: name === 'calibration' ? 'Calibration period' : 'Validation period',
        rows: rows.filter(row => row.date >= start && row.date <= end)}))
      .filter(window => window.rows.length);
    return windows.length ? windows : [hydrograph];
  }
  const pageRows = (rows, page, size = 30) => rows.slice(Math.max(0, page) * size, (Math.max(0, page) + 1) * size);
  function calibrationRounds(progress) {
    const counted = progress?.search_evaluations_counted;
    const limit = progress?.search_evaluation_limit;
    if (!Number.isSafeInteger(counted) || !Number.isSafeInteger(limit) || counted < 0 || limit <= 0 || counted > limit) return '';
    return t('已计入预算 {counted} / {limit} 次搜索评估', {counted, limit});
  }
  function calibrationDetails(progress) {
    if (progress?.status === 'unavailable') return [t('试次明细暂不可用')];
    if (progress?.status === 'updating') return [t('正在同步试次记录')];
    if (progress?.status !== 'available') return [];
    const counts = ({completed, failed, interrupted, running}) =>
      t('完成 {completed} · 失败 {failed} · 中断 {interrupted} · 进行中 {running}', {completed, failed, interrupted, running});
    const rows = [counts({completed: progress.completed_evaluations, failed: progress.failed_evaluations,
      interrupted: progress.interrupted_evaluations, running: progress.running_evaluations})];
    const current = progress.current_trials ?? [];
    if (current.length) rows.push(t('当前试次 {trial}', {trial: current.join(', ')}));
    rows.push(t('缓存命中 {hits}', {hits: progress.cache_hits}));
    rows.push(t('最优复算（{counts}）', {counts: counts(progress.best_reruns)}));
    if (progress.current_best_rerun) rows.push(t('当前复算 {trial}', {trial: progress.current_best_rerun}));
    const stamp = Date.parse(progress.updated_at);
    if (Number.isFinite(stamp)) rows.push(t('进度更新 {time}', {time: new Date(stamp).toLocaleString(locale())}));
    return rows;
  }
  const stageRows = (run) => {
    const ordered = (entries, order) => entries.sort(([a], [b]) => (order.indexOf(a) < 0 ? 99 : order.indexOf(a)) - (order.indexOf(b) < 0 ? 99 : order.indexOf(b)));
    const nested = ordered(Object.entries(run.simulation_stages || {}), ['forcing', 'vic', 'parameters', 'convolution', 'analysis']);
    const entries = ordered(Object.entries(run.stages || {}).filter(([key]) => !nested.length || !['forcing', 'simulation', 'point_simulation'].includes(key)),
      ['observation_check', 'observations', 'input_preparation', 'task_validation', 'routing', 'grdc', 'station_routing', 'parameters', 'meteorology', 'forcing', 'calibration', 'simulation', 'point_simulation', 'analysis', 'evaluation']);
    const resultStage = ([key]) => ['analysis', 'evaluation'].includes(key);
    const row = ([key, value]) => ({...value, key, label: stageLabel(key)});
    const rows = entries.filter((entry) => !resultStage(entry)).map(row);
    for (const [key, value] of nested) rows.push({...value, key: `simulation:${key}`, label: stageLabel(key === 'parameters' ? 'rvic_parameters' : key)});
    rows.push(...entries.filter(resultStage).map(row));
    if (!rows.length) rows.push({key: run.stage || 'planned', label: stageLabel(run.stage || 'planned'), status: run.status});
    const calibration = rows.find((entry) => entry.key === 'calibration');
    if (calibration) {
      calibration.rounds = calibrationRounds(run.calibration_progress);
      calibration.details = calibrationDetails(run.calibration_progress);
    }
    return rows;
  };
  const stopping = (run, pendingId = null) => !!run && active(run.status) && (run.cancel_requested || pendingId === run.id || ['cancelling', 'stopping'].includes(run.status));
  const cancelControl = (run, pendingId = null, busy = false) => ({visible: !!run?.can_cancel || stopping(run, pendingId), disabled: busy || stopping(run, pendingId), text: t(stopping(run, pendingId) ? '正在终止…' : run?.contract?.purpose === 'calibration' ? '终止率定' : '终止模拟')});
  function requestGate() {
    let sequence = 0;
    return {begin() { const id = ++sequence; return () => id === sequence; }, invalidate() { sequence++; }};
  }
  if (typeof module !== 'undefined' && module.exports) { module.exports = {duration, seriesRows, chartSegments, chartWindows, pageRows, active, stageRows, requestGate, stopping, cancelControl}; return; }

  const ui = {job: null, generation: 0, runs: [], selected: null, timer: null, abort: null,
    busy: false, loading: false, readiness: null, readinessRequest: 0, previewRequest: 0,
    resultsKey: '', resultsLocale: '', results: null, rows: [], page: 0, resultRequest: 0, tab: 'progress', confirm: null, actionError: '', pendingCancel: null};
  const dialog = $('run-dialog');
  const runsGate = requestGate();
  const el = (tag, text, className) => { const node = document.createElement(tag); if (text != null) node.textContent = text; if (className) node.className = className; return node; };
  const current = () => ui.runs.find((run) => run.id === ui.selected);
  const canRetry = run => run.can_retry && extractionModes(state.result?.report).extraction !== 'd8';
  const displayStatus = (run) => stopping(run, ui.pendingCancel) ? 'cancelling' : run.status;
  const url = (run, suffix = '') => `/api/simulations/${encodeURIComponent(run)}${suffix}?job_id=${encodeURIComponent(ui.job)}`;
  const announce = (source, error = false, values) => {
    uiText($('run-fetch-error'), source, values);
    $('run-fetch-error').hidden = !source;
    if (error && !dialog.open) toast(source, true, null, values);
  };
  const setText = (id, text) => { $(id).textContent = text || ''; $(id).hidden = !text; };
  function renderPeriod(host, start, end) {
    host.replaceChildren(); host.classList.add('run-date-range');
    if (!start || !end) return;
    const arrow = el('span', '–', 'period-arrow'); arrow.setAttribute('aria-hidden', 'true');
    host.setAttribute('aria-label', t('{start} 至 {end}', {start, end}));
    host.append(el('span', start), arrow, el('span', end));
  }
  function render() {
    const run = current(), latest = ui.runs[0];
    $('open-runs').disabled = !ui.job;
    const latestStatus = latest ? displayStatus(latest) : 'planned';
    const statusText = latest ? label(latestStatus) : t('未运行');
    const complete = ['complete', 'completed'].includes(latestStatus), failed = ['failed', 'cleanup_failed'].includes(latestStatus);
    const stopped = ['cancelled', 'canceled', 'interrupted', 'cancelling', 'stopping'].includes(latestStatus);
    const icon = complete ? 'check' : failed ? 'close' : stopped ? 'stop' : active(latestStatus) ? 'activity' : 'history';
    $('run-state-glyph').setAttribute('href', `#i-${icon}`);
    $('run-state-icon').dataset.tone = complete ? 'success' : failed ? 'error' : active(latestStatus) ? 'active' : 'idle';
    const runLabel = t('运行详情：{status}', {status: statusText});
    $('open-runs').title = runLabel;
    $('open-runs').setAttribute('aria-label', runLabel);
    const selection = $('run-select');
    selection.replaceChildren();
    for (const entry of ui.runs) {
      const date = entry.started || entry.created;
      const title = date ? new Date(date * 1000).toLocaleString(locale(), {month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit'}) : t('运行记录');
      const purpose = {engineering: '试运行', calibration: '率定', evaluation: '评价'}[entry.contract?.purpose];
      const option = el('option', `${title} · ${purpose ? t(purpose) + ' · ' : ''}${label(displayStatus(entry))}`);
      option.value = entry.id; option.selected = entry.id === ui.selected; selection.append(option);
    }
    selection.disabled = !ui.runs.length || ui.busy;
    $('run-empty').hidden = !!run; $('run-detail').hidden = !run;
    if (!run) return;
    $('run-status').textContent = label(displayStatus(run)); $('run-status').dataset.status = displayStatus(run);
    $('run-elapsed').textContent = t('耗时 {duration}', {duration: duration(run.elapsed_seconds)});
    const list = $('run-stages'); list.replaceChildren();
    for (const value of stageRows(run)) {
      const item = el('li'); item.dataset.status = value.status;
      item.append(el('span', value.label));
      if (value.rounds) item.append(el('span', value.rounds, 'stage-time'));
      item.append(el('strong', label(value.status)));
      if (value.elapsed_seconds != null) item.append(el('span', duration(value.elapsed_seconds), 'stage-time'));
      if (value.details?.length) {
        item.classList.add('calibration-stage');
        const details = el('div', '', 'calibration-details');
        for (const line of value.details) details.append(el('span', line));
        item.append(details);
      }
      list.append(item);
    }
    setText('run-error', run.error && t(run.error));
    setText('run-recovery', !active(run.status) && !['complete', 'completed', 'planned'].includes(run.status) && run.recovery_reason ? t(run.recovery_reason) : '');
    const cancel = cancelControl(run, ui.pendingCancel, ui.busy);
    $('run-cancel').hidden = !cancel.visible; $('run-cancel').disabled = cancel.disabled; $('run-cancel').textContent = cancel.text;
    for (const [id, allowed] of [['run-resume', run.can_resume], ['run-retry', canRetry(run)]]) {
      $(id).hidden = !allowed; $(id).disabled = ui.busy || stopping(run, ui.pendingCancel);
    }
    if (ui.tab === 'results' && dialog.open) loadResults();
  }
  async function refresh() {
    clearTimeout(ui.timer);
    if (!ui.job || ui.loading) return;
    const generation = ui.generation, job = ui.job, isCurrent = runsGate.begin();
    const controller = new AbortController(); ui.abort = controller; ui.loading = true;
    try {
      const value = await api(`/api/jobs/${encodeURIComponent(job)}/runs`, {signal: controller.signal});
      if (generation !== ui.generation || !isCurrent()) return;
      const old = current();
      ui.runs = (value.runs || []).slice().sort((a, b) => (b.started || b.created || 0) - (a.started || a.created || 0));
      if (ui.runs.some((run) => run.id === ui.pendingCancel && !active(run.status))) ui.pendingCancel = null;
      if (!ui.runs.some((r) => r.id === ui.selected)) ui.selected = ui.runs[0]?.id || null;
      if (old && current()?.id === old.id && active(old.status) && !active(current().status)) {
        const run = current();
        toast(run.contract?.purpose === 'calibration' ? '率定{status}' : '模拟{status}', false, null, {get status() { return label(run.status); }});
      }
      announce(ui.actionError); render();
    } catch (error) {
      if (generation === ui.generation && isCurrent() && error.name !== 'AbortError') announce('运行状态暂不可用：{message}', false, {get message() { return t(error.message); }});
    } finally {
      if (generation === ui.generation && isCurrent()) {
        ui.loading = false;
        ui.timer = setTimeout(refresh, dialog.open || ui.runs.some((r) => active(r.status)) ? 2500 : 7000);
      }
    }
  }
  function chooseTab(tab) {
    ui.tab = tab;
    for (const name of ['progress', 'results']) {
      $(`run-${name}`).hidden = name !== tab;
      $(`run-${name}-tab`).setAttribute('aria-selected', String(name === tab));
      $(`run-${name}-tab`).tabIndex = name === tab ? 0 : -1;
    }
    if (tab === 'results') loadResults();
  }
  async function action(kind, target = null) {
    if (ui.busy) return;
    const generation = ui.generation, run = target || current();
    if (!run || !ui.job || (kind === 'retry' && !canRetry(run))
      || (kind === 'cancel' && stopping(run, ui.pendingCancel))) return;
    const job = ui.job; ui.busy = true; ui.actionError = '';
    if (kind === 'cancel') ui.pendingCancel = run.id;
    else if (ui.pendingCancel === run.id) ui.pendingCancel = null;
    render(); announce('');
    try {
      const value = await api(url(run.id, `/${kind}`), {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({job_id: job, ...(kind === 'retry' ? {start: true} : {})})});
      if (generation !== ui.generation) return;
      ui.abort?.abort(); runsGate.invalidate(); ui.loading = false;
      if (value.id) { ui.selected = value.id; ui.runs = [value, ...ui.runs.filter((entry) => entry.id !== value.id)]; }
      ui.resultsKey = '';
      toast(kind === 'cancel' ? (run.contract?.purpose === 'calibration' ? '已请求终止率定' : '已请求终止模拟') : kind === 'retry' ? '已提交新的运行尝试' : '已提交继续运行');
    } catch (error) { if (generation === ui.generation) { if (kind === 'cancel') ui.pendingCancel = null; ui.actionError = error.message; announce(error.message, true); } }
    finally { if (generation === ui.generation) { ui.busy = false; render(); refresh(); } }
  }
  function artifactURL(file) { return url(ui.selected, `/files/${encodeURIComponent(file.id)}`); }
  function renderEvaluation(evaluation) {
    const host = $('run-evaluation'); host.replaceChildren(); host.hidden = !evaluation?.periods?.length;
    if (host.hidden) return;
    host.append(el('h3', t('流量评价')));
    const wrap = el('div', null, 'run-table-wrap'), table = el('table', null, 'run-table run-metrics');
    const head = el('thead'), headings = el('tr');
    for (const title of ['时段', '有效日 / 总日数', '覆盖率', ...(evaluation.columns || []).map((column) => column.label)]) {
      const th = el('th', t(title)); th.scope = 'col'; headings.append(th);
    }
    head.append(headings); table.append(head);
    const body = el('tbody');
    for (const period of evaluation.periods) {
      const row = el('tr'), title = el('th'); title.scope = 'row';
      title.append(el('strong', t(period.label)), el('span', `${period.start || '—'} – ${period.end || '—'}`, 'run-metric-period'));
      row.append(title, el('td', `${period.pairs} / ${period.total_days}`), el('td', period.coverage));
      for (const metric of period.metrics) {
        const cell = el('td'); cell.append(el('span', t(metric.value)));
        if (metric.reason) cell.append(el('small', t(metric.reason), 'run-metric-reason'));
        row.append(cell);
      }
      body.append(row);
    }
    table.append(body); wrap.append(table); host.append(wrap, el('p', t(evaluation.bias_note), 'run-evaluation-note'));
    if (evaluation.time_note) host.append(el('p', t(evaluation.time_note), 'run-evaluation-note'));
  }
  function axisMaximum(maximum, ticks) {
    if (maximum <= 0) return 1;
    const step = maximum / ticks, scale = 10 ** Math.floor(Math.log10(step));
    return ticks * scale * [1, 2, 2.5, 5, 10].find(value => value >= step / scale);
  }
  function drawChart(rows, run, result) {
    const host = $('run-chart'); host.replaceChildren(); host.lang = 'en';
    const tickFormat = new Intl.NumberFormat('en-US', {maximumFractionDigits: 2});
    const valueFormat = new Intl.NumberFormat('en-US', {maximumFractionDigits: 4});
    const fields = [{key: 'discharge_m3_s', label: 'Simulated', style: 'simulated', unit: 'm³/s'}];
    if (result?.has_observations) fields.unshift({key: 'observed_m3_s', label: 'Observed', style: 'observed', unit: 'm³/s'});
    const rainLabel = {
      station_upstream: 'Precipitation (upstream catchment mean)',
      model_domain: 'Precipitation (model domain mean)',
    }[result?.precipitation?.area_basis] || 'Precipitation';
    const rain = {key: 'precipitation_mm_day', label: rainLabel, style: 'precipitation', unit: 'mm/day'};
    const width = Math.max(280, host.clientWidth || 780), left = 60, right = 16;
    for (const window of chartWindows(rows, run?.contract?.purpose, result?.evaluation)) {
      if (!window.rows.some(row => fields.some(field => row[field.key] != null))) continue;
      const panel = el('section', null, 'run-chart-panel');
      const title = el('h3', window.label);
      const startDate = window.rows[0].date, endDate = window.rows.at(-1).date;
      const period = el('span', startDate + ' – ' + endDate, 'run-chart-period');
      period.setAttribute('aria-label', startDate + ' to ' + endDate);
      const heading = el('div', null, 'run-chart-heading'); heading.append(title, period); panel.append(heading);
      const showRain = window.rows.some(row => row[rain.key] != null);
      const plot = el('div', null, 'run-hydrograph');
      const legend = el('div', null, 'run-chart-legend');
      const keys = showRain ? [rain, ...fields] : fields;
      for (const field of keys) legend.append(el('span', field.label, 'chart-legend-' + field.style));
      plot.append(legend);
      const svgNode = (tag, attrs, content) => {
        const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
        for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, String(value));
        if (content != null) node.textContent = content;
        return node;
      };
      const rainTop = 24, rainHeight = 68;
      const flowTop = showRain ? rainTop + rainHeight + 33 : 24;
      const flowHeight = 180, bottom = flowTop + flowHeight, height = bottom + 31;
      const times = window.rows.map(row => Date.parse(row.date));
      const minTime = times[0], span = times.at(-1) - minTime;
      const plotWidth = width - left - right;
      const barWidth = Math.max(.55, Math.min(16, .78 * plotWidth / (span / 86400000 + 1)));
      const x = (time) => left + (span ? barWidth / 2 + (time - minTime) / span * (plotWidth - barWidth) : plotWidth / 2);
      let flowMax = 0, rainMax = 0;
      for (const row of window.rows) {
        for (const field of fields) flowMax = Math.max(flowMax, row[field.key] ?? 0);
        rainMax = Math.max(rainMax, row[rain.key] ?? 0);
      }
      flowMax = axisMaximum(flowMax, 4); rainMax = axisMaximum(rainMax, 2);
      const flowY = value => bottom - flowHeight * value / flowMax;
      const rainY = value => rainTop + rainHeight * value / rainMax;
      const svg = svgNode('svg', {viewBox: '0 0 ' + width + ' ' + height, role: 'img',
        'aria-label': window.label});
      const grid = (value, y) => {
        svg.append(svgNode('line', {x1: left, x2: width - right, y1: y, y2: y, class: 'chart-grid'}),
          svgNode('text', {x: left - 8, y: y + 4, 'text-anchor': 'end'}, tickFormat.format(value)));
      };
      if (showRain) {
        for (let i = 0; i <= 2; i++) grid(rainMax * i / 2, rainY(rainMax * i / 2));
        svg.append(svgNode('text', {x: left, y: rainTop - 9}, 'Precipitation (mm/day)'));
        let bars = '';
        for (let i = 0; i < window.rows.length; i++) {
          const value = window.rows[i][rain.key];
          if (value > 0) bars += 'M' + x(times[i]).toFixed(2) + ' ' + rainTop + 'V' + rainY(value).toFixed(2);
        }
        if (bars) svg.append(svgNode('path', {d: bars, 'stroke-width': barWidth, class: 'chart-precipitation'}));
      }
      for (let i = 0; i <= 4; i++) grid(flowMax * i / 4, flowY(flowMax * i / 4));
      svg.append(svgNode('text', {x: left, y: flowTop - 9}, 'Discharge (m³/s)'));
      const count = Math.min(window.rows.length, width < 480 ? 3 : 6), ticks = new Set();
      for (let i = 0; i < count; i++) ticks.add(Math.round(i * (window.rows.length - 1) / (count - 1 || 1)));
      for (const index of ticks) {
        const at = x(times[index]);
        const anchor = span && index === 0 ? 'start' : span && index === window.rows.length - 1 ? 'end' : 'middle';
        svg.append(svgNode('line', {x1: at, x2: at, y1: bottom, y2: bottom + 4, class: 'chart-grid'}),
          svgNode('text', {x: at, y: bottom + 19, 'text-anchor': anchor}, window.rows[index].date));
      }
      for (const field of fields) {
        const marks = chartSegments(window.rows, field.key).map(segment => {
          const points = segment.map(row => x(Date.parse(row.date)).toFixed(2) + ' ' + flowY(row[field.key]).toFixed(2));
          return 'M' + points.join('L') + (points.length === 1 ? 'h.01' : '');
        }).join('');
        if (marks) svg.append(svgNode('path', {d: marks, class: 'chart-line chart-' + field.style}));
      }
      const cursor = svgNode('line', {y1: showRain ? rainTop : flowTop, y2: bottom, class: 'chart-cursor', visibility: 'hidden'});
      const point = el('p', null, 'run-chart-point'); svg.append(cursor);
      svg.addEventListener('pointermove', (event) => {
        const bounds = svg.getBoundingClientRect(), xpos = (event.clientX - bounds.left) / bounds.width * width;
        const time = minTime + Math.max(0, Math.min(1, (xpos - left - barWidth / 2) / (plotWidth - barWidth))) * span;
        let lo = 0, hi = times.length - 1;
        while (lo < hi) { const mid = Math.floor((lo + hi) / 2); if (times[mid] < time) lo = mid + 1; else hi = mid; }
        const index = lo > 0 && time - times[lo - 1] < times[lo] - time ? lo - 1 : lo, row = window.rows[index];
        const at = x(times[index]);
        cursor.setAttribute('x1', at); cursor.setAttribute('x2', at); cursor.setAttribute('visibility', 'visible');
        point.textContent = [row.date, ...keys.map(field => {
          const value = row[field.key] == null ? 'Missing' : valueFormat.format(row[field.key]) + ' ' + field.unit;
          return field.label + ': ' + value;
        })].join(' · ');
      });
      svg.addEventListener('pointerleave', () => { cursor.setAttribute('visibility', 'hidden'); point.textContent = ''; });
      plot.append(svg, point);
      panel.append(plot);
      if (!showRain) panel.append(el('p', 'Daily precipitation is unavailable for this result.', 'run-evaluation-note'));
      host.append(panel);
    }
    if (!host.childElementCount) host.append(el('p', 'No discharge data to plot.'));
  }
  function renderTable() {
    const pages = Math.max(1, Math.ceil(ui.rows.length / 30)); ui.page = Math.min(ui.page, pages - 1);
    $('run-table-body').replaceChildren();
    $('run-observed-heading').hidden = !ui.results?.has_observations;
    const showRain = ui.rows.some(row => row.precipitation_mm_day != null);
    $('run-precipitation-heading').hidden = !showRain;
    for (const row of pageRows(ui.rows, ui.page)) {
      const tr = el('tr'); tr.append(el('td', row.date));
      if (showRain) tr.append(el('td', row.precipitation_mm_day == null ? '—' : number(row.precipitation_mm_day, 4)));
      tr.append(el('td', row.discharge_m3_s == null ? '—' : number(row.discharge_m3_s, 5)));
      if (ui.results?.has_observations) tr.append(el('td', row.observed_m3_s == null ? '—' : number(row.observed_m3_s, 5)));
      $('run-table-body').append(tr);
    }
    const days = t(ui.results?.truncated ? '预览 {days} 日' : '共 {days} 日', {days: number(ui.rows.length)});
    $('run-page').textContent = `${ui.page + 1} / ${pages}　${days}`;
    $('run-prev').disabled = !ui.page; $('run-next').disabled = ui.page + 1 >= pages;
    $('run-table-details').hidden = !ui.rows.length;
  }
  function renderResults(run, result) {
    const files = result.files || [], summary = $('run-result-summary');
    summary.replaceChildren();
    for (const item of result.summary || []) {
      const group = el('div'), value = el('dd', t(item.value));
      if (['Simulation period', '模拟时段'].includes(item.label) && item.value.includes('–')) renderPeriod(value, ...item.value.split('–'));
      group.append(el('dt', t(item.label)), value); summary.append(group);
    }
    const hasFlowChart = !result.truncated && ui.rows.some((row) => row.discharge_m3_s != null);
    const imageFiles = files.filter((file) => file.kind === 'image' && !(hasFlowChart && /^hydrograph_\d+\.png$/i.test(file.name)));
    $('run-files').replaceChildren(); $('run-image-list').replaceChildren();
    for (const file of files) {
      const link = el('a', file.name, 'button secondary'); link.href = artifactURL(file); link.download = file.name; $('run-files').append(link);
      if (imageFiles.includes(file)) { const figure = el('figure'), img = document.createElement('img'); img.src = artifactURL(file); img.alt = file.name; img.loading = 'lazy'; figure.append(img, el('figcaption', file.name)); $('run-image-list').append(figure); }
    }
    $('run-images').hidden = !imageFiles.length;
    const available = !!(ui.rows.length || files.length || result.summary?.length);
    $('run-results-content').hidden = !available;
    renderEvaluation(result.evaluation); drawChart(ui.rows, run, result); renderTable();
    if (result.truncated) uiText($('run-results-state'), '预览前 {shown} 日，共 {total} 日，CSV 包含完整结果。', {shown: number(ui.rows.length), total: number(result.total_rows)});
    else uiText($('run-results-state'), result.message || (!available ? (active(run.status) ? '结果生成后将在这里显示' : '暂无可查看的结果') : ''));
    ui.resultsLocale = locale();
  }
  async function loadResults() {
    const run = current(); if (!run || !dialog.open || ui.tab !== 'results') return;
    const key = `${ui.job}:${run.id}:${run.status}:${run.finished || ''}`;
    if (key === ui.resultsKey) {
      if (ui.results && ui.resultsLocale !== locale()) renderResults(run, ui.results);
      return;
    }
    ui.resultsKey = key;
    ui.results = null;
    const request = ++ui.resultRequest, generation = ui.generation;
    $('run-results-content').hidden = true; uiText($('run-results-state'), '加载结果…');
    try {
      const result = await api(url(run.id, '/results'));
      if (generation !== ui.generation || request !== ui.resultRequest || current()?.id !== run.id) return;
      ui.results = result; ui.rows = seriesRows(result.series); ui.page = 0;
      renderResults(run, result);
    } catch (error) {
      if (generation === ui.generation && request === ui.resultRequest) { uiText($('run-results-state'), '结果暂不可用：{message}', {get message() { return t(error.message); }}); ui.resultsKey = ''; }
    }
  }
  const readinessBlock = el('section', null, 'run-readiness');
  readinessBlock.append(el('h3'), el('ul')); $('config-error').before(readinessBlock);
  let displayedReadiness = {items: []};
  function drawReadiness(value) {
    displayedReadiness = value;
    readinessBlock.setAttribute('aria-label', t('运行可用性'));
    readinessBlock.querySelector('h3').textContent = t('运行可用性');
    const list = readinessBlock.querySelector('ul'); list.replaceChildren();
    for (const item of value.items || []) {
      const row = el('li'); row.dataset.status = item.status;
      const status = el('span', null, 'readiness-status');
      if (item.status === 'ready') {
        status.innerHTML = '<svg class="icon" aria-hidden="true"><use href="#i-check"></use></svg>';
        status.title = t('可用');
        status.append(el('span', status.title, 'sr-only'));
      } else status.textContent = t(item.status === 'blocked' ? '不可用' : '待确认');
      row.append(el('span', t(item.label), 'readiness-label'), status);
      if (item.detail) row.append(el('span', t(item.detail), 'readiness-detail'));
      list.append(row);
    }
  }
  async function readiness(preview = false) {
    if (!ui.job) return;
    const generation = ui.generation, job = ui.job, revision = state.configurationRevision;
    const request = preview ? ++ui.previewRequest : ++ui.readinessRequest;
    const period = preview ? {start: $('start-date').value, end: $('end-date').value} : state.draft?.period;
    const query = preview && period?.start && period?.end ? `?start=${encodeURIComponent(period.start)}&end=${encodeURIComponent(period.end)}&purpose=${encodeURIComponent($('purpose').value)}` : '';
    if (preview) drawReadiness({items: [{label: '本地输入', status: 'unknown', detail: '读取数据登记…'}]});
    try {
      const value = await api(`/api/jobs/${encodeURIComponent(job)}/readiness${query}`);
      if (generation !== ui.generation || request !== (preview ? ui.previewRequest : ui.readinessRequest) || (!preview && revision !== state.configurationRevision)) return;
      if (preview || !$('config-dialog').open) drawReadiness(value);
      if (!preview) {
        ui.readiness = {...value, jobId: job, period, configurationRevision: revision};
        window.dispatchEvent(new CustomEvent('readinesschange', {detail: ui.readiness}));
      }
    } catch (error) {
      if (generation !== ui.generation || request !== (preview ? ui.previewRequest : ui.readinessRequest)) return;
      const value = {status: 'unknown', items: [{label: '本地输入', status: 'unknown', detail: error.message}]};
      if (preview) drawReadiness(value); else {
        ui.readiness = {...value, jobId: job, configurationRevision: revision};
        window.dispatchEvent(new CustomEvent('readinesschange', {detail: ui.readiness}));
      }
    }
  }
  function recordChanged() {
    const job = state.result ? state.job : null; if (job === ui.job) return;
    ui.abort?.abort(); runsGate.invalidate(); clearTimeout(ui.timer); ui.generation++; ui.resultRequest++;
    ui.job = job; ui.runs = []; ui.selected = null; ui.loading = ui.busy = false; ui.readiness = null; ui.resultsKey = ''; ui.confirm = null; ui.actionError = ''; ui.pendingCancel = null;
    if ($('run-stop-dialog').open) $('run-stop-dialog').close();
    if (dialog.open) dialog.close();
    $('run-basin').textContent = job ? state.result.report.station?.name || `COMID ${state.selected.comid}` : '';
    drawReadiness({items: []});
    announce(''); render(); if (job) { refresh(); readiness(); }
  }
  function renderStopDialog() {
    const calibration = ui.confirm?.contract?.purpose === 'calibration';
    $('run-stop-title').textContent = t(calibration ? '终止这次率定？' : '终止这次模拟？');
    $('run-stop-confirm').textContent = t(calibration ? '终止率定' : '终止模拟');
  }
  $('open-runs').addEventListener('click', () => { if (!ui.job) return; dialog.showModal(); render(); refresh(); });
  $('close-runs').addEventListener('click', () => dialog.close());
  $('refresh-runs').addEventListener('click', () => { ui.resultsKey = ''; ui.actionError = ''; refresh(); readiness(); });
  $('run-select').addEventListener('change', () => { ui.selected = $('run-select').value; ui.resultsKey = ''; render(); });
  $('run-cancel').addEventListener('click', () => { ui.confirm = current(); renderStopDialog(); $('run-stop-dialog').showModal(); });
  $('run-stop-dismiss').addEventListener('click', () => $('run-stop-dialog').close());
  $('run-stop-confirm').addEventListener('click', () => { const target = ui.confirm; $('run-stop-dialog').close(); ui.confirm = null; action('cancel', target); });
  $('run-resume').addEventListener('click', () => action('resume'));
  $('run-retry').addEventListener('click', () => action('retry'));
  $('run-retry').title = t('保留原结果，按原运行配置重新运行');
  for (const name of ['progress', 'results']) {
    $(`run-${name}-tab`).addEventListener('click', () => chooseTab(name));
    $(`run-${name}-tab`).addEventListener('keydown', (event) => {
      if (['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) { event.preventDefault(); const next = event.key === 'Home' ? 'progress' : event.key === 'End' ? 'results' : name === 'progress' ? 'results' : 'progress'; chooseTab(next); $(`run-${next}-tab`).focus(); }
    });
  }
  $('run-prev').addEventListener('click', () => { ui.page = Math.max(0, ui.page - 1); renderTable(); });
  $('run-next').addEventListener('click', () => { ui.page++; renderTable(); });
  new MutationObserver(() => { if ($('config-dialog').open) readiness(true); }).observe($('config-dialog'), {attributes: true, attributeFilter: ['open']});
  for (const id of ['start-date', 'end-date', 'purpose']) $(id).addEventListener('change', () => readiness(true));
  window.addEventListener('recordchange', recordChanged);
  window.addEventListener('configurationchange', () => { readiness(); refresh(); });
  document.addEventListener('vic:languagechange', () => {
    $('run-retry').title = t('保留原结果，按原运行配置重新运行');
    drawReadiness(displayedReadiness);
    render();
    if ($('run-stop-dialog').open) renderStopDialog();
  });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh(); });
  window.addEventListener('pagehide', () => { clearTimeout(ui.timer); ui.abort?.abort(); });
  window.addEventListener('resize', () => { if (dialog.open && ui.tab === 'results' && ui.rows.length) drawChart(ui.rows, current(), ui.results); });
  window.WorkbenchRuns = {refresh, readiness: () => ui.readiness};
  drawReadiness(displayedReadiness);
  recordChanged();
})();
