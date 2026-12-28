'use strict';

(() => {
  const t = (source, values = {}) => globalThis.window?.vicI18n?.t(source, values) ??
    source.replace(/\{(\w+)\}/g, (_, key) => values[key] ?? `{${key}}`);
  const invalidArea = '参考上游面积须为大于 0 的有限数值。';
  const positive = (value) => typeof value === 'number' && Number.isFinite(value) && value > 0;
  const format = (number) => number > 0 && (number < .01 || number >= 1e9)
    ? number.toExponential(2) : number.toLocaleString(globalThis.window?.vicI18n?.locale || 'zh-CN', {maximumFractionDigits: 2});
  function referencePayload(raw, grdc = false) {
    if (grdc || !String(raw).trim()) return {};
    const value = Number(raw);
    if (!positive(value)) throw new Error(invalidArea);
    return {reference_area_km2: value};
  }
  function comparisonView(value) {
    const overflow = value?.relative_difference_overflow === true && value.relative_difference === null;
    if (!value || !positive(value.reference_area_km2) || !positive(value.delineated_area_km2)
        || (!overflow && (typeof value.relative_difference !== 'number' || !Number.isFinite(value.relative_difference)
          || value.relative_difference < 0)) || !['warning', 'consistent'].includes(value.status)
        || (overflow && value.status !== 'warning')) return null;
    const threshold = positive(value.warning_threshold) ? value.warning_threshold : .1;
    const percentage = value.relative_difference * 100, tooLarge = overflow || !Number.isFinite(percentage);
    const areaLabel = t(value.source === 'grdc' ? '登记面积' : '参考面积');
    return {
      status: value.status,
      label: areaLabel,
      reference: `${format(value.reference_area_km2)} km²`,
      difference: tooLarge ? t('过大') : `${format(percentage)}%`,
      warning: value.status === 'warning' ? (tooLarge ? t('相对偏差过大，请核对站点位置和{area}。', {area: areaLabel})
        : t('站点汇水面积与{area}相差超过 {threshold}%，请核对站点位置和{area}。', {area: areaLabel, threshold: format(threshold * 100)})) : '',
    };
  }
  function createController({input, field, hint, registeredField, registeredValue, summary, referenceLabel, reference, difference, warning}) {
    let grdcMode = false, currentArea = null, currentReport = null;
    function renderModeLabels() {
      registeredValue.textContent = grdcMode ? (positive(currentArea) ? `${format(currentArea)} km²` : t('未登记')) : '';
      hint.textContent = t(!grdcMode ? '填写参考面积后，仅在面积偏差不超过 10% 的河道中吸附。'
        : positive(currentArea) ? '仅在与登记面积相差不超过 10% 的河道中吸附，并核验所选河段。'
        : '本站缺少登记面积。按最小成河面积和距离筛选候选，再核验所选河段。');
    }
    function mode(grdc = false, busy = false, registeredArea = null) {
      grdcMode = grdc; currentArea = registeredArea;
      field.hidden = grdc;
      registeredField.hidden = !grdc;
      renderModeLabels();
      input.disabled = grdc || busy;
      if (grdc) { input.value = ''; input.setCustomValidity(''); }
    }
    function reset() {
      input.value = ''; input.setCustomValidity('');
      grdcMode = false; currentArea = null; registeredField.hidden = true;
      renderModeLabels(); render(null);
    }
    function restore(station, report = null) {
      input.value = !station?.grdc_station_id && positive(station?.reference_area_km2) ? String(station.reference_area_km2) : '';
      input.setCustomValidity('');
      mode(!!station?.grdc_station_id, false, report?.grdc_registered_area_km2 ?? null);
    }
    function payload(grdc = false) {
      input.setCustomValidity('');
      try {
        if (!grdc && input.validity?.badInput) throw new Error(invalidArea);
        return referencePayload(input.value, grdc);
      } catch (error) { input.setCustomValidity(t(error.message)); input.reportValidity(); throw error; }
    }
    function render(report) {
      currentReport = report;
      const comparison = report?.reference_area_comparison;
      const permitted = !report?.station?.grdc_station_id || (positive(report.grdc_registered_area_km2) && comparison?.source === 'grdc');
      const value = permitted ? comparisonView(comparison) : null;
      summary.hidden = !value;
      summary.dataset.status = value?.status || '';
      referenceLabel.textContent = value?.label || t('参考面积');
      reference.textContent = value?.reference || '';
      difference.textContent = value?.difference || '';
      warning.textContent = value?.warning || '';
      warning.hidden = !value?.warning;
    }
    input.addEventListener('input', () => input.setCustomValidity(''));
    globalThis.document?.addEventListener?.('vic:languagechange', () => {
      renderModeLabels(); render(currentReport);
      if (input.validity?.customError) input.setCustomValidity(t(invalidArea));
    });
    return {mode, reset, restore, payload, render};
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = {referencePayload, comparisonView, createController};
  if (typeof window !== 'undefined') window.WorkbenchStationReference = {createController};
})();
