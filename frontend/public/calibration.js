'use strict';

(() => {
  const t = (source, values = {}) => globalThis.window?.vicI18n?.t(source, values) ??
    source.replace(/\{(\w+)\}/g, (_, key) => values[key] ?? `{${key}}`);
  const signature = (job, draft) => JSON.stringify([job, draft?.purpose, draft?.period, draft?.calibration]);
  function observationSummary(value) {
    if (!value.start || !value.end) return [t(value.detail || '尚无可用的日流量序列')];
    const lines = [t('日流量 {start}–{end}', value)];
    if (Number.isFinite(value.valid) && Number.isFinite(value.total)) {
      const locale = globalThis.window?.vicI18n?.locale || 'zh-CN';
      const counts = {valid: value.valid.toLocaleString(locale), total: value.total.toLocaleString(locale)};
      lines.push(Number.isFinite(value.fraction)
        ? t('有效 {valid} / {total} 日 · 覆盖率 {percent}%', {...counts, percent: (value.fraction * 100).toFixed(1)})
        : t('有效 {valid} / {total} 日', counts));
    }
    if (value.status !== 'ready' && value.detail) lines.push(t(value.detail));
    return lines;
  }
  function popupViewportGate() {
    let popup = null, pending = false;
    return {
      open(owner) { popup = owner; },
      hold() { if (popup === null) return false; pending = true; return true; },
      close(owner) { if (popup !== owner) return false; popup = null; const refresh = pending; pending = false; return refresh; },
    };
  }
  function checkGate() {
    let sequence = 0, checked = null;
    return {
      invalidate() { sequence++; checked = null; },
      begin(key) { const id = ++sequence; checked = null; return {accept(currentKey, ready) { if (id !== sequence || currentKey !== key) return false; checked = ready ? key : null; return true; }}; },
      ready(key) { return checked === key; },
    };
  }
  if (typeof module !== 'undefined' && module.exports) { module.exports = {signature, checkGate, createController, observationSummary, popupViewportGate}; return; }

  function createController({state, api, getDraft, $}) {
    const gate = checkGate();
    let checking = false, filesRequest = 0, fileJob = null, parent = null, boundGrdc = '';
    let parameterOverrides, maxTotalCores, savedObservations, displayedCheck = null;
    const resourceFields = ['candidate-workers', 'model-threads'];
    const fields = ['observation-source', 'observation-path', 'grdc-station-id',
      'calibration-start', 'calibration-end', 'validation-start', 'validation-end', 'validation-enabled',
      'calibration-algorithm', 'max-evaluations', 'minimum-valid-fraction', ...resourceFields,
      'start-date', 'end-date', 'purpose'];
    const fractionField = $('minimum-valid-fraction');
    const enabled = () => $('purpose').value === 'calibration';
    const node = (tag, text) => { const element = document.createElement(tag); element.textContent = text; return element; };
    const bindText = window.vicI18n?.text ?? ((element, message) => { element.textContent = t(message); });
    function earliestScoringDate() {
      const start = new Date(`${$('start-date').value}T00:00:00Z`);
      if (!Number.isFinite(start.getTime())) return '';
      start.setUTCFullYear(start.getUTCFullYear() + 1);
      return start.toISOString().slice(0, 10);
    }
    function collect() {
      const custom = !boundGrdc && $('observation-source').value === 'custom';
      const path = custom ? $('observation-path').value.trim() : '';
      const modelThreads = $('model-threads').value;
      return {observation_source: custom ? 'custom' : 'grdc',
        observation_path: path,
        ...(path && path === savedObservations?.observation_path && savedObservations.day_timezone
          ? {day_timezone: savedObservations.day_timezone} : {}),
        grdc_station_id: custom ? '' : boundGrdc || $('grdc-station-id').value.trim(),
        calibration_start: $('calibration-start').value, calibration_end: $('calibration-end').value,
        validation_start: $('validation-enabled').checked ? $('validation-start').value : '',
        validation_end: $('validation-enabled').checked ? $('validation-end').value : '',
        minimum_valid_fraction: Number(fractionField.value),
        algorithm: $('calibration-algorithm').value,
        max_evaluations: Number($('max-evaluations').value),
        candidate_workers: Number($('candidate-workers').value),
        ...(modelThreads !== '' ? {model_threads: Number(modelThreads)} : {}),
        ...(maxTotalCores !== undefined ? {max_total_cores: maxTotalCores} : {}),
        ...(parameterOverrides ? {parameter_overrides: parameterOverrides} : {})};
    }
    function validateFraction() {
      const bounds = state.calibrationSettings.minimum_valid_fraction;
      const number = Number(fractionField.value);
      const outOfRange = fractionField.value !== '' && !(bounds.exclusiveMinimum < number && number <= bounds.maximum);
      fractionField.setCustomValidity(outOfRange ? `${t('最低有效观测比例')} ∈ (${bounds.exclusiveMinimum}, ${bounds.maximum}]` : '');
    }
    function updateFields() {
      const on = enabled(), custom = $('observation-source').value === 'custom';
      $('observation-source').disabled = !!boundGrdc;
      $('grdc-station-id').readOnly = !!boundGrdc;
      $('grdc-bound-hint').hidden = !boundGrdc;
      $('grdc-bound-hint').textContent = boundGrdc ? t('已绑定 GRDC {station}，自动读取该站点的日流量序列。', {station: boundGrdc}) : '';
      for (const id of ['calibration-observations', 'calibration-periods']) { $(id).hidden = !on; $(id).disabled = !on; }
      $('calibration-warmup-hint').hidden = !on;
      const earliest = earliestScoringDate();
      $('calibration-warmup-hint').textContent = t(earliest && earliest > $('end-date').value
        ? '当前模拟时段不足以容纳一年预热及评分期，请先调整模拟日期，再填写率定期。'
        : '模拟包含预热期：开始日期须比最早评分日期至少提前一个日历年。');
      $('simulation-start-label').textContent = t(on ? '模拟开始（含预热）' : '开始日期');
      $('simulation-end-label').textContent = t(on ? '模拟结束' : '结束日期');
      $('custom-observation-fields').hidden = !custom; $('observation-path').disabled = !on || !custom;
      $('grdc-observation-fields').hidden = custom; $('grdc-station-id').disabled = !on || custom;
      $('validation-fields').hidden = !$('validation-enabled').checked;
      for (const id of ['validation-start', 'validation-end']) $(id).disabled = !on || !$('validation-enabled').checked;
      const algorithm = state.calibrationSettings.algorithms[$('calibration-algorithm').value];
      // Custom parameters change the initial population; the server checks it for algorithms requiring a complete first generation.
      const minimum = algorithm.minimum_evaluations ?? algorithm.initial_population_size;
      const needsCustomPopulation = parameterOverrides && minimum === algorithm.initial_population_size;
      $('max-evaluations').min = needsCustomPopulation ? '' : String(minimum);
    }
    function renderCheckButton(status) {
      const button = $('check-observations');
      button.dataset.state = status;
      button.disabled = status === 'running' || status === 'complete';
      button.setAttribute('aria-busy', String(status === 'running'));
      bindText($('observation-status'), {idle: '检查流量数据', running: '正在检查…', complete: '率定期观测检查通过', failed: '检查失败，重试'}[status]);
      $('observation-check-icon').querySelector('use').setAttribute('href', status === 'complete' ? '#i-check' : status === 'failed' ? '#i-close' : '#i-activity');
    }
    function invalidate() {
      displayedCheck = null;
      gate.invalidate(); checking = false; renderCheckButton('idle');
      $('observation-check-items').replaceChildren();
      for (const id of ['calibration-start', 'calibration-end', 'validation-start', 'validation-end']) $(id).setCustomValidity('');
      for (const id of resourceFields) $(id).setCustomValidity('');
    }
    function load(draft, station) {
      const value = draft?.calibration || {};
      savedObservations = value.observation_source === 'custom' ? value : null;
      parameterOverrides = value.parameter_overrides;
      maxTotalCores = value.max_total_cores;
      boundGrdc = station?.grdc_station_id ? String(station.grdc_station_id) : '';
      $('purpose').value = draft?.purpose === 'calibration' ? 'calibration' : 'engineering';
      $('observation-source').value = boundGrdc ? 'grdc' : value.observation_source || (station ? 'custom' : 'grdc');
      $('observation-path').value = value.observation_path || '';
      $('grdc-station-id').value = boundGrdc || value.grdc_station_id || '';
      const suggestedStart = earliestScoringDate(), periodFits = suggestedStart && suggestedStart <= $('end-date').value;
      $('calibration-start').value = value.calibration_start || (periodFits ? suggestedStart : '');
      $('calibration-end').value = value.calibration_end || (periodFits ? $('end-date').value : '');
      $('validation-enabled').checked = !!(value.validation_start || value.validation_end);
      $('validation-start').value = value.validation_start || '';
      $('validation-end').value = value.validation_end || '';
      const settings = state.calibrationSettings;
      fractionField.value = value.minimum_valid_fraction ?? settings.minimum_valid_fraction.default;
      validateFraction();
      const algorithm = $('calibration-algorithm');
      algorithm.replaceChildren(...Object.entries(settings.algorithms).map(([id, item]) => {
        const option = node('option', item.label); option.value = id; return option;
      }));
      algorithm.value = value.algorithm ?? settings.algorithm;
      $('max-evaluations').max = String(settings.max_evaluations_limit);
      $('max-evaluations').value = value.max_evaluations ?? settings.max_evaluations;
      const resources = settings.candidate_parallelism;
      for (const id of resourceFields) $(id).min = String(resources.minimum);
      $('candidate-workers').value = value.candidate_workers ?? resources.default_workers;
      $('model-threads').value = value.model_threads ?? resources.model_threads ?? '';
      invalidate(); updateFields();
    }
    function validate() {
      if (!enabled()) return;
      validateFraction();
      const value = collect();
      for (const id of ['calibration-start', 'calibration-end', 'validation-start', 'validation-end']) $(id).setCustomValidity('');
      const validInteger = count => Number.isSafeInteger(count) && count >= state.calibrationSettings.candidate_parallelism.minimum;
      $('candidate-workers').setCustomValidity(validInteger(value.candidate_workers) ? '' : t('候选并发数须为正整数。'));
      const validThreads = value.model_threads === undefined || validInteger(value.model_threads);
      $('model-threads').setCustomValidity(validThreads ? '' : t('单候选 VIC 线程数须为正整数。'));
      if (value.calibration_end < value.calibration_start) $('calibration-end').setCustomValidity(t('率定结束日期不能早于开始日期'));
      if (value.validation_start && value.validation_end < value.validation_start) $('validation-end').setCustomValidity(t('验证结束日期不能早于开始日期'));
      if (value.validation_start && value.validation_start <= value.calibration_end && value.validation_end >= value.calibration_start) $('validation-start').setCustomValidity(t('验证期须与率定期分开'));
      for (const prefix of ['calibration', 'validation']) {
        if (value[`${prefix}_end`] > $('end-date').value) $(`${prefix}-end`).setCustomValidity(t('评分日期不能超出模拟结束日期'));
      }
      const earliest = [value.calibration_start, value.validation_start].filter(Boolean).sort()[0];
      if (earliest) {
        const warmup = new Date(`${earliest}T00:00:00Z`);
        const month = warmup.getUTCMonth(); warmup.setUTCFullYear(warmup.getUTCFullYear() - 1);
        if (warmup.getUTCMonth() !== month) warmup.setUTCDate(0);
        if ($('start-date').value > warmup.toISOString().slice(0, 10)) $('calibration-start').setCustomValidity(t('模拟开始日期须比最早评分日期至少提前一个日历年'));
      }
    }
    function drawCheck(value) {
      displayedCheck = value;
      renderCheckButton(value.status === 'ready' ? 'complete' : 'failed');
      const list = $('observation-check-items'); list.replaceChildren();
      for (const item of value.items || []) {
        const coverage = value.coverage?.calibration;
        const detail = item.id === 'observations' && item.status === 'ready' && Number.isFinite(coverage?.fraction)
          ? t('率定期 {valid}/{total} 天有效（{percent}%）；缺测不补零。', {...coverage, percent: (coverage.fraction * 100).toFixed(1)})
          : t(item.detail || (item.status === 'ready' ? '可用' : '待检查'));
        const row = node('li', item.label ? t('{label}：{detail}', {label: t(item.label), detail}) : detail);
        row.dataset.status = item.status; list.append(row);
      }
      for (const [key, label] of [['calibration', '率定期'], ['validation', '验证期']]) {
        const coverage = value.coverage?.[key]; if (!coverage || coverage.status === 'not_configured') continue;
        const counts = {...coverage, period: t(label)};
        const detail = Number.isFinite(coverage.fraction)
          ? t('{period}有效观测 {valid} / {total} 日（{percent}%）', {...counts, percent: (coverage.fraction * 100).toFixed(1)})
          : t('{period}有效观测 {valid} / {total} 日', counts);
        list.append(node('li', detail));
      }
      if (value.status === 'ready') {
        const validation = value.coverage?.validation;
        if (validation && validation.status !== 'not_configured') {
          list.append(node('li', t('验证期仅报告覆盖情况，不作为通过条件。')));
        }
        if (value.calibration?.observation_source === 'grdc') {
          list.append(node('li', t('GRDC 站点空间适宜性仍需在率定前检查。')));
        } else if (value.metadata?.day_boundary_status === 'unverified') {
          const zone = value.metadata.source_day_timezone;
          list.append(node('li', zone && zone !== 'unknown'
            ? t('观测日界（{zone}）可能与模型的 UTC 日界不同。按原日期配对，未平移日均流量。', {zone})
            : t('观测日界尚未核实；当前按原始日期配对，未平移日均流量。')));
        }
      }
    }
    async function check(draft = null) {
      if (checking) return false;
      draft ||= getDraft(); if (!draft || draft.purpose !== 'calibration') return false;
      const job = state.job, key = signature(job, draft), pending = gate.begin(key);
      displayedCheck = null;
      checking = true; renderCheckButton('running'); $('observation-check-items').replaceChildren();
      let accepted = false;
      try {
        const value = await api(`/api/jobs/${encodeURIComponent(job)}/calibration-check`, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({configuration: draft})});
        accepted = pending.accept(signature(state.job, getDraft(false)), value.status === 'ready');
        if (!accepted) return false;
        drawCheck(value); return value.status === 'ready';
      } catch (error) {
        accepted = pending.accept(signature(state.job, getDraft(false)), false);
        if (accepted) drawCheck({status: 'blocked', items: [{status: 'blocked', detail: error.message}]});
        return false;
      } finally {
        if (accepted) checking = false;
      }
    }
    async function ensureChecked(draft) {
      if (draft.purpose !== 'calibration') return true;
      const key = signature(state.job, draft);
      return gate.ready(key) || await check(draft);
    }
    async function browse(path = '') {
      const job = state.job, request = ++filesRequest; fileJob = job;
      bindText($('observation-file-status'), '正在读取目录…'); $('observation-files').replaceChildren();
      $('observation-parent').disabled = true;
      try {
        const value = await api(`/api/jobs/${encodeURIComponent(job)}/observation-files?path=${encodeURIComponent(path)}`);
        if (request !== filesRequest || job !== state.job || !$('observation-file-dialog').open) return;
        $('observation-directory').value = value.path; parent = value.parent; $('observation-parent').disabled = !parent;
        const roots = $('observation-roots'), placeholder = node('option', '');
        bindText(placeholder, '已登记目录'); placeholder.value = ''; roots.replaceChildren(placeholder);
        for (const root of value.roots || []) { const option = node('option', typeof root === 'string' ? root : root.name || root.path); option.value = typeof root === 'string' ? root : root.path; roots.append(option); }
        for (const entry of value.entries || []) {
          const row = document.createElement('li'), button = node('button', entry.name); button.type = 'button';
          button.className = 'observation-file'; button.dataset.kind = entry.is_dir ? 'directory' : 'csv';
          const kind = node('span', ''); bindText(kind, entry.is_dir ? '目录 →' : 'CSV'); button.append(kind);
          button.addEventListener('click', () => {
            if (state.job !== fileJob) return;
            if (entry.is_dir) { browse(entry.path); return; }
            $('observation-path').value = entry.path; invalidate(); $('observation-file-dialog').close(); $('observation-path').focus();
          });
          row.append(button); $('observation-files').append(row);
        }
        bindText($('observation-file-status'), value.truncated ? '仅显示前 500 项，可输入更具体的目录路径。' : value.entries?.length ? '' : '此目录下没有子目录或 CSV 文件');
      } catch (error) { if (request === filesRequest && job === state.job) bindText($('observation-file-status'), error.message); }
    }
    for (const id of fields) $(id).addEventListener('input', () => { invalidate(); updateFields(); });
    fractionField.addEventListener('input', validateFraction);
    $('check-observations').addEventListener('click', () => check());
    $('browse-observations').addEventListener('click', () => { $('observation-file-dialog').showModal(); const path = $('observation-path').value.trim(); browse(path.includes('/') ? path.slice(0, path.lastIndexOf('/')) || '/' : ''); });
    $('close-observation-files').addEventListener('click', () => $('observation-file-dialog').close());
    $('observation-file-dialog').addEventListener('close', () => { filesRequest++; });
    $('open-observation-directory').addEventListener('click', () => browse($('observation-directory').value.trim()));
    $('observation-directory').addEventListener('keydown', (event) => { if (event.key === 'Enter') { event.preventDefault(); browse($('observation-directory').value.trim()); } });
    $('observation-parent').addEventListener('click', () => { if (parent) browse(parent); });
    $('observation-roots').addEventListener('change', () => { if ($('observation-roots').value) browse($('observation-roots').value); });
    document.addEventListener('vic:languagechange', () => {
      if (!state.calibrationSettings?.algorithms[$('calibration-algorithm').value]) return;
      updateFields(); validate();
      if (displayedCheck) drawCheck(displayedCheck);
    });
    window.addEventListener('recordchange', () => { invalidate(); filesRequest++; if ($('observation-file-dialog').open) $('observation-file-dialog').close(); if ($('config-dialog').open) $('config-dialog').close(); });
    return {load, collect, validate, ensureChecked, invalidate};
  }
  window.WorkbenchCalibration = {createController, observationSummary, popupViewportGate};
})();
