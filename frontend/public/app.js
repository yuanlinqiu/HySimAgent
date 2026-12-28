'use strict';

const $ = (id) => document.getElementById(id);
const {t, text: uiText, attribute: uiAttr} = window.vicI18n;
const number = (value, digits = 0) => Number(value).toLocaleString(window.vicI18n.locale, { maximumFractionDigits: digits });
const state = { selected: null, result: null, job: null, busy: false, candidates: [], history: [], draft: null,
  configurationRevision: 0, configurationRequest: 0, configReady: false, initial: { lat: 28, lon: 103.5, zoom: 7 } };
const stationReference = window.WorkbenchStationReference.createController({input: $('reference-area'),
  field: $('reference-area-field'), hint: $('snap-area-hint'), summary: $('reference-area-comparison'), reference: $('reference-area-value'),
  registeredField: $('grdc-area-field'), registeredValue: $('grdc-area-value'), referenceLabel: $('reference-area-label'),
  difference: $('reference-area-difference'), warning: $('reference-area-warning')});
const safeStorage = {
  get(key) { try { return localStorage.getItem(key); } catch { return null; } },
  set(key, value) { try { localStorage.setItem(key, value); } catch { /* Private browsing may disable storage. */ } },
};
let theme = safeStorage.get('vic-map-theme') || 'light';
function setTheme(value) {
  theme = value;
  document.documentElement.dataset.theme = value;
  uiAttr($('theme-toggle'), 'aria-label', value === 'dark' ? '切换浅色主题' : '切换深色主题');
  safeStorage.set('vic-map-theme', value);
}
setTheme(theme);
$('theme-toggle').addEventListener('click', () => setTheme(theme === 'light' ? 'dark' : 'light'));

// A native validation bubble normally follows the browser's language. Retain
// its translated message while the user is looking at it, then clear only our
// own message so it cannot mask domain-specific checks or a corrected value.
const nativeValidationMessages = new WeakMap();
function clearNativeValidation(field) {
  const message = nativeValidationMessages.get(field);
  if (message && field.validationMessage === message) field.setCustomValidity('');
  nativeValidationMessages.delete(field);
}
for (const event of ['input', 'change', 'focusout']) {
  document.addEventListener(event, ({target}) => clearNativeValidation(target), true);
}
document.addEventListener('invalid', ({target: field}) => {
  clearNativeValidation(field);
  const {validity} = field;
  if (!validity || validity.customError) return;
  let message;
  if (validity.badInput) message = t(field.type === 'date' ? '请输入有效日期。' : '请输入有效数值。');
  else if (validity.valueMissing) message = t(field.tagName === 'SELECT' ? '请选择一项。' : '请填写此项。');
  else if (validity.rangeUnderflow) message = t('输入值须大于或等于 {min}。', {min: field.min});
  else if (validity.rangeOverflow) message = t('输入值须小于或等于 {max}。', {max: field.max});
  else if (validity.stepMismatch) message = t('请按步长 {step} 输入有效数值。', {step: field.step});
  else if (validity.tooLong) message = t('最多可输入 {count} 个字符。', {count: field.maxLength});
  if (message) {
    field.setCustomValidity(message);
    nativeValidationMessages.set(field, message);
    setTimeout(() => {
      if (field !== document.activeElement) clearNativeValidation(field);
    }, 0);
  }
}, true);
document.addEventListener('vic:languagechange', () => clearNativeValidation(document.activeElement));

let toastTimer;
function toast(message, error = false, undo = null, values) {
  clearTimeout(toastTimer);
  $('toast').replaceChildren();
  const label = document.createElement('span');
  uiText(label, message, values);
  $('toast').append(label);
  if (undo) {
    const button = document.createElement('button'); uiText(button, '撤销');
    button.addEventListener('click', undo, { once: true }); $('toast').append(button);
  }
  $('toast').classList.toggle('error', error);
  $('toast').hidden = false;
  toastTimer = setTimeout(() => { $('toast').hidden = true; }, undo ? 12000 : error ? 6000 : 3200);
}
function mapStatus(message, mode = 'loading', values) {
  const status = $('map-state'), label = $('map-state-label');
  status.hidden = !message;
  status.classList.toggle('error', mode === 'error');
  // Keep the same indicator alive across polling updates so its rotation continues.
  $('map-state-spinner').hidden = !message || mode !== 'loading';
  uiText(label, message, values);
}
async function api(path, options = {}) {
  let response;
  try {
    response = await fetch(path, options);
  } catch (cause) {
    if (cause.name === 'AbortError') throw cause;
    throw new Error('无法连接工作台服务，请检查服务状态和网络连接。', {cause});
  }
  let data;
  try {
    data = await response.json();
  } catch (cause) {
    if (cause.name === 'AbortError') throw cause;
    const error = new Error('工作台服务返回了无法读取的响应，请检查服务状态。', {cause});
    error.status = response.status;
    throw error;
  }
  if (!response.ok) {
    const error = new Error(typeof data?.error === 'string' && data.error.trim() ? data.error : '请求失败');
    error.retry = data?.retry;
    error.status = response.status;
    throw error;
  }
  return data;
}

const map = L.map('map', { zoomControl: true, minZoom: 3, maxZoom: 15, preferCanvas: true,
  worldCopyJump: false, maxBounds: [[-84, -180], [84, 180]], maxBoundsViscosity: .8,
}).setView([state.initial.lat, state.initial.lon], state.initial.zoom);
for (const [selector, message] of [['.leaflet-control-zoom-in', '放大地图'], ['.leaflet-control-zoom-out', '缩小地图']]) {
  const button = map.zoomControl.getContainer().querySelector(selector);
  uiAttr(button, 'title', message);
  uiAttr(button, 'aria-label', message);
}
map.on('popupopen', ({popup}) => {
  const close = popup.getElement().querySelector('.leaflet-popup-close-button');
  if (close) uiAttr(close, 'aria-label', '关闭地图弹窗');
});
function localizeMapCredit() {
  const link = map.attributionControl.getContainer().querySelector('a');
  link.title = t('交互式地图 JavaScript 库');
  map.attributionControl.setPrefix(link.outerHTML);
}
localizeMapCredit();
document.addEventListener('vic:languagechange', localizeMapCredit);
map.attributionControl.addAttribution('<a href="https://www.reachhydro.org/home/params/merit-basins" target="_blank" rel="noopener">MERIT-Basins</a>');
const baseLayers = {
  topo: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}', {
    maxZoom: 15, attribution: 'Tiles © <a href="https://www.esri.com/" target="_blank" rel="noopener">Esri</a> · Esri, HERE, Garmin, USGS, NGA',
  }),
  street: L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 15, attribution: '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>',
  }),
};
baseLayers.topo.addTo(map);
let baseName = 'topo';
let tileErrorShown = false;
Object.values(baseLayers).forEach((layer) => layer.on('tileerror', () => {
  if (!tileErrorShown) {
    toast('底图加载失败，可在图层中切换底图。', true);
    tileErrorShown = true;
  }
}));
const riverLayer = L.geoJSON(null, {
  style: (f) => ({ color: '#7774ee', weight: f.properties.uparea_km2 > 20000 ? 1.9 : 1.1, opacity: .85 }),
  onEachFeature(feature, layer) {
    const text = document.createElement('span');
    text.textContent = `COMID ${feature.properties.COMID} · ${number(feature.properties.uparea_km2, 1)} km²`;
    layer.bindTooltip(text, { className: 'reach-tooltip', sticky: true });
    layer.on('click', (event) => {
      L.DomEvent.stopPropagation(event);
      if (state.busy) { toast('请等待当前提取完成'); return; }
      locate(event.latlng.lng, event.latlng.lat, feature.properties.COMID);
    });
  },
}).addTo(map);
const unitLayer = L.geoJSON(null, { interactive: false, style: { color: '#7a95aa', weight: .8, opacity: .7, fillOpacity: .035 } }).addTo(map);
const boundaryLayer = L.geoJSON(null, { interactive: false, style: { color: '#0089cb', weight: 2.1, fillColor: '#38bdf8', fillOpacity: .13 } }).addTo(map);
const networkLayer = L.geoJSON(null, { interactive: false, style: { color: '#007bc6', weight: 1.3, opacity: .9 } }).addTo(map);
const selectedLayer = L.geoJSON(null, { interactive: false, style: { color: '#f08c36', weight: 4, opacity: 1 } }).addTo(map);
map.createPane('selection-points').style.zIndex = '460';
const selectionPointRenderer = L.svg({ pane: 'selection-points' });
let pointMarker, requestedPointMarker;
function pointText(point) {
  return `${point.longitude.toFixed(5)}°, ${point.latitude.toFixed(5)}°`;
}
function extractionModes(report = {}) {
  return {
    outlet: report.outlet_mode || report.station?.outlet_mode || (report.station ? 'point' : 'reach'),
    extraction: report.extraction_mode || (report.scope === 'custom_station_d8'
      || (report.station && !report.station.model_domain && report.scope !== 'merit_unit_upstream') ? 'd8' : 'merit'),
  };
}
function renderExtractionMode(mode = 'merit') {
  uiText($('extraction-mode'), mode === 'd8' ? 'D8 站点汇水区（历史）' : 'MERIT 完整上游');
}
function showRequestedPoint(coordinates) {
  if (!coordinates || $('outlet-mode').value !== 'point') {
    requestedPointMarker?.remove();
    requestedPointMarker = null;
    return;
  }
  const [longitude, latitude] = coordinates;
  if (requestedPointMarker) requestedPointMarker.setLatLng([latitude, longitude]).bringToFront();
  else {
    requestedPointMarker = L.circleMarker([latitude, longitude], {
      radius: 7, color: '#fff', weight: 2.5, fillColor: '#0080ff', fillOpacity: 1, interactive: false,
      pane: 'selection-points', renderer: selectionPointRenderer, className: 'requested-point-marker',
    }).addTo(map);
  }
  const element = requestedPointMarker.getElement();
  element.setAttribute('role', 'img');
  uiAttr(element, 'aria-label', '选定点：{point}', {point: pointText({ longitude, latitude })});
}
function renderSelectionPoints() {
  pointMarker?.remove();
  pointMarker = null;
  const station = state.result?.report.station;
  const snapped = station ? [station.outlet.longitude, station.outlet.latitude] : state.selected?.snapped;
  if (snapped) {
    pointMarker = L.circleMarker([snapped[1], snapped[0]], {
      radius: 6, color: '#fff', weight: 2, fillColor: '#f08c36', fillOpacity: 1, interactive: false,
      pane: 'selection-points', renderer: selectionPointRenderer,
    }).addTo(map);
    if (station) {
      const label = document.createElement('span');
      uiText(label, extractionModes(state.result.report).outlet === 'reach' ? '河段出口' : '汇流点');
      pointMarker.bindTooltip(label, { permanent: true, direction: 'right' });
    }
  }
  showRequestedPoint(station?.requested || state.selected?.requested);
}
function restoreSelection(job) {
  const station = job.result.report.station;
  const pointOutlet = extractionModes(job.result.report).outlet === 'point';
  selectReach({ comid: job.comid, uparea_km2: job.result.report.published_uparea_km2,
    reach: job.result.reach, distance_m: pointOutlet ? station?.snap_distance_m ?? null : null,
    requested: pointOutlet ? station?.requested || null : null,
    ...(station?.grdc_station_id ? {grdc_station_id: station.grdc_station_id,
      grdc_registered_area_km2: job.result.report.grdc_registered_area_km2 ?? null} : {}),
    snapped: station ? [station.outlet.longitude, station.outlet.latitude] : job.result.reach.features[0].geometry.coordinates[0] });
}
map.createPane('grdc').style.zIndex = '450';
const grdcRenderer = L.svg({ pane: 'grdc' });
const grdcPopupGate = window.WorkbenchCalibration.popupViewportGate();
const grdcLayer = L.geoJSON(null, {
  pointToLayer(feature, latlng) {
    return L.circleMarker(latlng, { radius: feature.properties.cluster ? 10 : 5,
      weight: 1.5, color: '#fff', fillColor: '#dc2626', fillOpacity: .95, bubblingMouseEvents: false,
      pane: 'grdc', renderer: grdcRenderer });
  },
  onEachFeature(feature, layer) {
    const p = feature.properties;
    layer.on('add', () => {
      const element = layer.getElement();
      element.setAttribute('role', 'button'); element.setAttribute('tabindex', '0');
      if (p.cluster) uiAttr(element, 'aria-label', '{count} 个 GRDC 站点', {count: p.count});
      else element.setAttribute('aria-label', `GRDC ${p.grdc_no} ${p.name}`);
      element.addEventListener('keydown', (event) => {
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault(); layer.fire('click', { latlng: layer.getLatLng(), originalEvent: event });
        }
      });
    });
    if (p.cluster) {
      layer.bindTooltip(() => t('{count} 个 GRDC 站点', {count: number(p.count)}));
      layer.on('click', (event) => { L.DomEvent.stopPropagation(event); map.setView(event.latlng, Math.max(6, map.getZoom() + 2)); });
      return;
    }
    const box = document.createElement('div'); box.className = 'grdc-popup';
    const title = document.createElement('strong'); title.textContent = `GRDC ${p.grdc_no}`;
    const name = document.createElement('p'); name.textContent = p.name;
    const river = document.createElement('p'); river.textContent = [p.river, p.country].filter(Boolean).join(' · ');
    const area = document.createElement('p');
    if (p.area_km2) uiText(area, '登记面积 {area} km²', {area: number(p.area_km2, 1)});
    const observations = document.createElement('div'); observations.className = 'grdc-observation-summary'; observations.setAttribute('aria-live', 'polite');
    let observationRequest = 0, observationAbort, observationSummary;
    function renderObservations() {
      if (!observationSummary) return;
      const lines = window.WorkbenchCalibration.observationSummary(observationSummary).map((message) => {
        const line = document.createElement('p'); line.textContent = message; return line;
      });
      observations.replaceChildren(...lines);
      layer.getPopup()?.update();
    }
    layer.on('popupopen', async () => {
      grdcPopupGate.open(layer);
      document.addEventListener('vic:languagechange', renderObservations);
      observationSummary = null;
      const request = ++observationRequest; observationAbort?.abort(); observationAbort = new AbortController();
      const pending = document.createElement('p');
      uiText(pending, '正在读取日流量信息…');
      observations.replaceChildren(pending); observations.dataset.status = 'loading';
      try {
        const summary = await api(`/api/grdc/${encodeURIComponent(p.grdc_no)}/observations`, {signal: observationAbort.signal});
        if (request !== observationRequest) return;
        observationSummary = summary;
        observations.dataset.status = summary.status;
        renderObservations();
      } catch (error) {
        if (request !== observationRequest || error.name === 'AbortError') return;
        uiText(pending, '日流量信息暂不可用：{error}', {get error() { return t(error.message); }});
        observations.dataset.status = 'blocked';
        layer.getPopup()?.update();
      }
    });
    layer.on('popupclose', () => {
      observationRequest++; observationAbort?.abort();
      document.removeEventListener('vic:languagechange', renderObservations);
      // Refresh after another popup has had a chance to open; its identity keeps
      // a previous station's close event from replacing the new station layer.
      if (grdcPopupGate.close(layer)) setTimeout(loadGrdc, 0);
    });
    const button = document.createElement('button'); button.className = 'button secondary full'; uiText(button, '按此位置选点');
    button.addEventListener('click', async () => {
      if (state.busy) { toast('请等待当前提取完成'); return; }
      map.closePopup(); $('outlet-mode').value = 'point';
      if (await locate(...feature.geometry.coordinates, null, String(p.grdc_no), p.area_km2)) {
        $('station-name').value = `GRDC ${p.grdc_no} ${p.name}`.slice(0, 80);
      }
    });
    box.append(title, name, river, area, observations, button);
    layer.bindPopup(() => { window.vicI18n.refresh(box); return box; });
    layer.bindTooltip(`GRDC ${p.grdc_no} · ${p.name}`);
    layer.on('click', (event) => L.DomEvent.stopPropagation(event));
  },
}).addTo(map);
let grdcAbort, grdcSequence = 0, grdcErrorShown = false;
async function loadGrdc() {
  const toggle = $('grdc-visible');
  if (toggle.disabled || !toggle.checked) return;
  // Leaflet pans to keep the popup in view. Replacing its marker in response to
  // that movement would close the popup before the observation summary arrives.
  if (grdcPopupGate.hold()) return;
  const seq = ++grdcSequence;
  grdcAbort?.abort();
  grdcAbort = new AbortController();
  const b = map.getBounds();
  const bbox = [Math.max(-180, b.getWest()), Math.max(-84, b.getSouth()), Math.min(180, b.getEast()), Math.min(84, b.getNorth())].join(',');
  try {
    const data = await api(`/api/grdc?bbox=${bbox}&zoom=${map.getZoom()}`, { signal: grdcAbort.signal });
    if (seq !== grdcSequence) return;
    if (grdcPopupGate.hold()) return;
    grdcLayer.clearLayers().addData(data); grdcLayer.bringToFront();
  } catch (error) {
    if (error.name !== 'AbortError' && !grdcErrorShown) { toast(error.message, true); grdcErrorShown = true; }
  }
}
$('grdc-visible').addEventListener('change', () => {
  $('grdc-legend').hidden = !$('grdc-visible').checked;
  if ($('grdc-visible').checked) { grdcLayer.addTo(map); loadGrdc(); }
  else { grdcAbort?.abort(); grdcSequence += 1; map.removeLayer(grdcLayer); }
});
function setCoordinates(lon, lat) {
  $('longitude').value = lon.toFixed(5);
  $('latitude').value = lat.toFixed(5);
}
function clearResult() {
  locationSequence++;
  state.candidateLookup = null;
  state.stationRefresh = null;
  document.body.classList.remove('has-result');
  state.result = null;
  state.job = null;
  state.draft = null;
  state.configReady = false;
  state.configurationRevision = 0;
  renderExtractionMode();
  stationReference.render(null);
  boundaryLayer.clearLayers();
  networkLayer.clearLayers();
  $('result-summary').hidden = true;
  $('context-card').hidden = true;
  $('draft-card').hidden = true;
  $('fit-basin').disabled = true;
  $('station-outlet').hidden = true;
  $('station-settings').hidden = $('outlet-mode').value !== 'point';
  renderSelectionPoints();
  renderExtractionButton();
  window.dispatchEvent(new CustomEvent('recordchange'));
}
function clearSelection() {
  if (state.busy) { toast('请等待当前提取完成'); return; }
  locationSequence += 1;
  state.selected = null;
  stationReference.reset();
  document.body.classList.remove('has-selection');
  $('location-tools').open = true;
  clearResult();
  selectedLayer.clearLayers();
  $('selection').hidden = true;
  $('selection-empty').hidden = false;
  $('candidate-label').hidden = true;
}
function selectReach(candidate) {
  state.selected = candidate;
  stationReference.mode(!!candidate.grdc_station_id, state.busy, candidate.grdc_registered_area_km2 ?? null);
  uiText($('station-settings-label'), candidate.grdc_station_id ? `GRDC ${candidate.grdc_station_id}` : '自定义站点');
  clearResult();
  renderExtractionButton();
  document.body.classList.add('has-selection');
  $('location-tools').open = false;
  $('selection-empty').hidden = true;
  $('selection').hidden = false;
  $('selected-comid').textContent = candidate.comid;
  $('selected-area').textContent = number(candidate.uparea_km2, 1);
  $('distance-row').hidden = candidate.distance_m === null;
  $('selected-distance').textContent = `${number(candidate.distance_m, 1)} m`;
  selectedLayer.clearLayers().addData(candidate.reach);
  selectedLayer.bringToFront();
}
let locationSequence = 0;
async function locate(lon, lat, preferredComid = null, grdcStationId = null, grdcRegisteredArea = null, point = null) {
  if (state.busy) { toast('请等待当前提取完成'); return; }
  if (!point) {
    $('outlet-mode').value = 'point';
    const snapRadius = $('snap-radius');
    snapRadius.value = snapRadius.defaultValue;
    $('station-name').value = '';
    state.reachManuallySelected = preferredComid !== null;
    clearSelection();
  }
  const sequence = ++locationSequence;
  state.candidateLookup = sequence;
  renderExtractionButton();
  setCoordinates(lon, lat);
  showRequestedPoint([lon, lat]);
  mapStatus('定位河段');
  try {
    const query = new URLSearchParams({ lon, lat });
    if (grdcStationId) query.set('grdc_station_id', grdcStationId);
    if (point) {
      query.set('name', point.name);
      if (point.reference_area_km2 !== undefined) query.set('reference_area_km2', point.reference_area_km2);
    }
    const data = await api(`/api/locate?${query}`);
    if (sequence !== locationSequence) return;
    state.candidates = data.candidates.map((c) => ({ ...c, requested: data.requested,
      ...(grdcStationId ? {grdc_station_id: grdcStationId, grdc_registered_area_km2: grdcRegisteredArea} : {}) }));
    $('candidates').replaceChildren(...data.candidates.map((candidate) => {
      const option = document.createElement('option');
      option.value = candidate.comid;
      option.textContent = `${candidate.comid} · ${number(candidate.distance_m)} m · ${number(candidate.uparea_km2, 1)} km²`;
      return option;
    }));
    $('candidate-label').hidden = data.candidates.length < 2;
    const recommendedComid = data.recommended_comid ?? state.candidates[0]?.comid;
    const candidate = state.candidates.find((c) => c.comid === (preferredComid ?? recommendedComid))
      || state.candidates[0];
    $('candidates').value = candidate.comid;
    selectReach(candidate);
    mapStatus('');
    return true;
  } catch (error) {
    if (sequence === locationSequence) mapStatus(error.message, 'error');
  } finally {
    if (state.candidateLookup === sequence) {
      state.candidateLookup = null;
      renderExtractionButton();
    }
  }
}
map.on('click', (event) => locate(event.latlng.lng, event.latlng.lat));
map.on('mousemove', (event) => {
  const { lng, lat } = event.latlng;
  $('coordinate-readout').textContent = `${Math.abs(lng).toFixed(4)}° ${lng < 0 ? 'W' : 'E'}  /  ${Math.abs(lat).toFixed(4)}° ${lat < 0 ? 'S' : 'N'}`;
});
$('coordinate-form').addEventListener('submit', (event) => {
  event.preventDefault();
  const lon = Number($('longitude').value), lat = Number($('latitude').value);
  map.setView([lat, lon], Math.max(map.getZoom(), 9));
  locate(lon, lat);
});
$('candidates').addEventListener('change', () => {
  const candidate = state.candidates.find((value) => value.comid === Number($('candidates').value));
  if (candidate) {
    state.reachManuallySelected = true;
    selectReach(candidate);
  }
});
$('clear-selection').addEventListener('click', clearSelection);
$('outlet-mode').addEventListener('change', () => {
  if (state.busy) return;
  clearResult();
  stationReference.mode(!!state.selected?.grdc_station_id, false, state.selected?.grdc_registered_area_km2 ?? null);
  $('station-settings').hidden = $('outlet-mode').value !== 'point';
  renderExtractionButton();
});
async function refreshStationCandidate() {
  try {
    const point = {name: $('station-name').value, ...stationReference.payload(false)};
    return locate(...state.selected.requested, null, null, null, point);
  } catch (error) { mapStatus(error.message, 'error'); return false; }
}
for (const id of ['station-name', 'snap-radius', 'channel-area', 'reference-area']) {
  $(id).addEventListener('input', () => {
    if (state.result && !state.busy) clearResult();
  });
  $(id).addEventListener('change', () => {
    if (state.busy) return;
    const prepared = !!state.result;
    const refresh = !!state.stationRefresh || ['station-name', 'reference-area'].includes(id);
    clearResult();
    const selected = state.selected;
    if (prepared || state.reachManuallySelected || $('outlet-mode').value !== 'point'
        || !selected?.requested || selected.grdc_station_id || !refresh) return;
    state.stationRefresh = refreshStationCandidate();
  });
}

let mapSequence = 0, mapTimer, mapAbort;
function scheduleMap() { clearTimeout(mapTimer); mapTimer = setTimeout(() => { loadMap(); loadGrdc(); }, 320); }
async function loadMap() {
  clearTimeout(mapTimer);
  if ($('map-view').hidden || !map.getSize().x || !map.getSize().y) return;
  const sequence = ++mapSequence;
  if (mapAbort) mapAbort.abort();
  mapAbort = new AbortController();
  const b = map.getBounds();
  const bbox = [Math.max(-180, b.getWest()), Math.max(-84, b.getSouth()), Math.min(180, b.getEast()), Math.min(84, b.getNorth())].map((n) => n.toFixed(4)).join(',');
  if (!state.busy) mapStatus('加载河网');
  try {
    const data = await api(`/api/map?bbox=${bbox}&zoom=${map.getZoom()}&units=${$('units-visible').checked ? 1 : 0}`, { signal: mapAbort.signal });
    if (sequence !== mapSequence) return;
    riverLayer.clearLayers().addData(data.rivers);
    unitLayer.clearLayers().addData(data.units);
    boundaryLayer.bringToFront();
    networkLayer.bringToFront();
    selectedLayer.bringToFront();
    if (!state.busy) mapStatus(data.message || '', 'info');
  } catch (error) {
    if (error.name === 'AbortError' || sequence !== mapSequence) return;
    if (error.retry) {
      mapTimer = setTimeout(loadMap, 1500);
    } else if (!state.busy) {
      mapStatus(error.message || '地图服务未连接', 'error');
    }
  }
}
map.on('moveend', scheduleMap);
$('layer-toggle').addEventListener('click', () => {
  $('layer-menu').hidden = !$('layer-menu').hidden;
  $('layer-toggle').setAttribute('aria-expanded', String(!$('layer-menu').hidden));
});
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape') {
    $('layer-menu').hidden = true;
    $('layer-toggle').setAttribute('aria-expanded', 'false');
  }
});
document.querySelectorAll('input[name="basemap"]').forEach((radio) => radio.addEventListener('change', () => {
  if (baseLayers[baseName]) map.removeLayer(baseLayers[baseName]);
  baseName = radio.value;
  tileErrorShown = false;
  if (baseLayers[baseName]) baseLayers[baseName].addTo(map);
}));
$('rivers-visible').addEventListener('change', () => {
  for (const layer of [riverLayer, networkLayer]) $('rivers-visible').checked ? layer.addTo(map) : map.removeLayer(layer);
});
$('units-visible').addEventListener('change', () => { unitLayer.clearLayers(); loadMap(); });
$('basin-visible').addEventListener('change', () => $('basin-visible').checked ? boundaryLayer.addTo(map) : map.removeLayer(boundaryLayer));
$('reset-map').addEventListener('click', () => map.setView([state.initial.lat, state.initial.lon], state.initial.zoom));
$('fit-basin').addEventListener('click', () => { if (boundaryLayer.getLayers().length) map.fitBounds(boundaryLayer.getBounds(), { padding: [35, 35], maxZoom: 12 }); });

function renderExtractionButton() {
  const button = $('delineate'), complete = !!state.result;
  button.disabled = !state.selected || state.busy || complete;
  button.dataset.state = state.busy ? 'busy' : complete ? 'complete' : 'ready';
  uiText(button.querySelector('span'), state.busy ? '提取中…' : complete ? '已提取' : '提取上游流域');
  button.querySelector('use').setAttribute('href', complete ? '#i-check' : '#i-river');
}
function busy(value) {
  state.busy = value;
  renderExtractionButton();
  $('coordinate-form').querySelector('button').disabled = value;
  $('candidates').disabled = value;
  $('clear-selection').disabled = value;
  for (const id of ['outlet-mode', 'station-name', 'snap-radius', 'channel-area']) $(id).disabled = value;
  stationReference.mode(!!state.selected?.grdc_station_id, value, state.selected?.grdc_registered_area_km2 ?? null);
}
function applyResult(job) {
  state.job = job.id;
  state.result = job.result;
  state.draft = null;
  state.configReady = false;
  state.configurationRevision = 0;
  document.body.classList.add('has-result');
  safeStorage.set('vic-map-last-job', job.id);
  const report = job.result.report;
  const station = report.station;
  const modes = extractionModes(report), pointOutlet = modes.outlet === 'point';
  if (state.selected && station?.grdc_station_id) state.selected.grdc_registered_area_km2 = report.grdc_registered_area_km2 ?? null;
  stationReference.restore(station, report);
  $('outlet-mode').value = modes.outlet;
  renderExtractionMode(modes.extraction);
  const historicalD8 = modes.extraction === 'd8';
  $('configure').hidden = historicalD8;
  $('edit-draft').hidden = historicalD8;
  $('export-saved-draft').hidden = !historicalD8;
  $('station-settings').hidden = !pointOutlet;
  $('station-settings').open = false;
  $('station-outlet').hidden = !station;
  if (station) {
    if (pointOutlet) {
      $('station-name').value = station.name;
      $('snap-radius').value = station.settings.snap_radius_m;
      $('channel-area').value = station.settings.minimum_channel_area_km2;
    }
    $('station-coordinate').textContent = pointText(station.outlet);
    $('selected-distance').textContent = `${number(station.snap_distance_m, 1)} m`;
    $('distance-row').hidden = !pointOutlet;
  }
  renderSelectionPoints();
  boundaryLayer.clearLayers().addData(job.result.boundary);
  networkLayer.clearLayers().addData(job.result.network);
  selectedLayer.clearLayers().addData(job.result.reach);
  selectedLayer.bringToFront();
  $('result-summary').hidden = false;
  const fullUnitDomain = modes.extraction === 'merit';
  uiText($('basin-area-label'), fullUnitDomain ? '建模流域面积' : '上游流域');
  uiText($('context-area-label'), fullUnitDomain ? '建模面积' : '面积');
  $('basin-area').textContent = number(report.polygon_area_km2, 1);
  $('station-area-summary').hidden = !fullUnitDomain || !station;
  $('station-area').textContent = fullUnitDomain && station ? number(report.station_area_km2, 1) : '—';
  stationReference.render(report);
  const pixelDomain = station && !fullUnitDomain;
  const count = pixelDomain ? report.native_cell_count : report.merged_unit_catchments;
  const unitLabel = pixelDomain ? '汇水像元' : '汇水单元';
  uiText($('unit-label'), unitLabel);
  uiText($('context-unit-label'), unitLabel);
  $('unit-count').textContent = number(count);
  $('fit-basin').disabled = false;
  $('context-card').hidden = false;
  if (station && !pointOutlet) uiText($('context-comid'), '河段出口 · {point}', {point: pointText(station.outlet)});
  else uiText($('context-comid'), station ? '{station} · {point}' : 'COMID {comid}', station
    ? {station: station.name, point: pointText(station.outlet)} : {comid: report.comid});
  $('context-area').textContent = `${number(report.polygon_area_km2, 1)} km²`;
  $('context-units').textContent = number(count);
  renderExtractionButton();
  window.dispatchEvent(new CustomEvent('recordchange'));
  loadConfiguration(job);
  map.fitBounds(boundaryLayer.getBounds(), { padding: [35, 35], maxZoom: 12 });
}
function addHistory(job) {
  state.history = state.history.filter((item) => item.id !== job.id);
  document.querySelector(`.history-item[data-job-id="${job.id}"]`)?.remove();
  state.history.unshift(job);
  $('history-empty').hidden = true;
  $('history-count').hidden = false;
  $('history-count').textContent = state.history.length;
  const row = document.createElement('article');
  row.className = 'history-item';
  row.dataset.jobId = job.id;
  const title = document.createElement('strong');
  const report = job.result?.report;
  const modes = extractionModes(report || {...job, station: job.point});
  title.textContent = modes.outlet === 'point' ? report?.station?.name || job.point?.name || `COMID ${job.comid}` : `COMID ${job.comid}`;
  const meta = document.createElement('p');
  const station = report?.station;
  if (report) uiText(meta, '{area} km² · {method} · {outlet}', {
    area: number(report.polygon_area_km2, 1),
    get method() { return t(modes.extraction === 'd8' ? 'D8 站点汇水区（历史）' : 'MERIT 完整上游'); },
    get outlet() { return modes.outlet === 'reach' ? t('河段出口') : pointText(station.outlet); },
  });
  else if (job.status === 'failed') uiText(meta, '提取失败：{error}', {get error() { return t(job.error || '请查看提取错误'); }});
  else uiText(meta, '正在提取');
  const button = document.createElement('button');
  button.className = 'button secondary';
  uiText(button, report ? '查看' : job.status === 'failed' ? '查看错误' : '查看进度');
  button.addEventListener('click', async () => {
    if (!report) {
      showView('map');
      if (job.status === 'failed') { toast(job.error || '提取失败', true); mapStatus(job.error || '提取失败', 'error'); }
      else if (extraction.job && extraction.job !== job.id) toast('该提取任务正在排队，当前任务结束后将自动更新。');
      else trackExtraction(job.id);
      return;
    }
    if (state.busy) { toast('请等待当前提取完成'); return; }
    const sequence = ++locationSequence;
    try {
      if (!job.result.reach) job = await api(`/api/jobs/${job.id}`);
      if (sequence !== locationSequence || state.busy) return;
      state.candidates = [];
      $('candidate-label').hidden = true;
      restoreSelection(job);
      showView('map');
      applyResult(job);
    } catch (error) { if (sequence === locationSequence && !state.busy) toast(error.message, true); }
  });
  const actions = document.createElement('div'); actions.className = 'history-actions';
  const remove = document.createElement('button'); remove.className = 'button subtle delete-record';
  uiText(remove, '删除'); uiAttr(remove, 'aria-label', '删除提取记录 {comid}', {comid: job.comid});
  remove.hidden = !report;
  remove.addEventListener('click', () => openDeletion(job));
  actions.append(button);
  if (job.spatial_evidence_id || job.spatial_review_id) {
    const figure = document.createElement('a');
    figure.className = 'button subtle';
    figure.href = `/api/jobs/${encodeURIComponent(job.id)}/spatial-review.png`;
    figure.target = '_blank';
    figure.rel = 'noopener';
    uiText(figure, '空间复核图');
    actions.append(figure);
  }
  actions.append(remove);
  row.append(title, meta, actions);
  $('history-list').prepend(row);
}
const extraction = {job: null, sequence: 0, timer: null, queue: []};
async function recoverExtractions() {
  const jobs = await api('/api/jobs');
  jobs.forEach(addHistory);
  if (!extraction.job) {
    const pending = jobs.filter((job) => ['queued', 'running'].includes(job.status));
    if (pending.length) {
      extraction.queue = pending.slice(1).map((job) => job.id);
      trackExtraction(pending[0].id);
    }
  }
  return jobs;
}
function trackExtraction(jobId) {
  if (extraction.job) return;
  clearTimeout(extraction.timer);
  const sequence = ++extraction.sequence;
  extraction.job = jobId;
  locationSequence++;
  safeStorage.set('vic-map-active-job', jobId);
  busy(true);
  mapStatus('提取上游流域');
  let previousStatus = null;
  const finish = () => {
    extraction.job = null;
    safeStorage.set('vic-map-active-job', '');
    busy(false);
  };
  const advance = () => {
    const next = extraction.queue.shift();
    if (next) trackExtraction(next);
  };
  const poll = async () => {
    let job;
    try {
      job = await api(`/api/jobs/${encodeURIComponent(jobId)}`);
    } catch (error) {
      if (sequence !== extraction.sequence) return;
      if (error.status && error.status < 500 && ![408, 429].includes(error.status)) {
        finish(); mapStatus(error.message, 'error'); toast(error.message, true);
        if (error.status === 404) removeHistory(jobId);
        advance();
      } else {
        mapStatus('提取状态暂不可用，正在重新连接…', 'loading');
        extraction.timer = setTimeout(poll, 2500);
      }
      return;
    }
    if (sequence !== extraction.sequence) return;
    if (previousStatus !== job.status) addHistory(job);
    previousStatus = job.status;
    if (['queued', 'running'].includes(job.status)) {
      const progress = job.progress;
      const stage = progress?.stage || '提取上游流域';
      if (progress?.total_bytes) mapStatus('{stage} · {copied} / {total} MB', 'loading', {
        get stage() { return t(stage); },
        copied: number(progress.copied_bytes / 1048576), total: number(progress.total_bytes / 1048576),
      });
      else if (progress?.units) mapStatus('{stage} · {count} 个单元', 'loading', {
        get stage() { return t(stage); }, count: number(progress.units),
      });
      else mapStatus(stage);
      extraction.timer = setTimeout(poll, 1200);
      return;
    }
    finish();
    if (job.status !== 'completed') {
      const message = job.error || '提取已停止，请查看提取记录。';
      mapStatus(message, 'error'); toast(message, true);
      advance();
      return;
    }
    state.candidates = [];
    $('candidate-label').hidden = true;
    restoreSelection(job);
    applyResult(job);
    mapStatus('');
    toast('上游流域已提取');
    advance();
  };
  return poll();
}
$('delineate').addEventListener('click', async () => {
  if (!state.selected || state.busy || state.result) return;
  // Blurring a station field can start a lookup just before this click arrives.
  let pending = state.stationRefresh;
  if (pending && !state.candidateLookup) pending = refreshStationCandidate();
  busy(true);
  if (pending && !await pending) { busy(false); return; }
  locationSequence++;
  mapStatus('提取上游流域');
  const comid = state.selected.comid;
  try {
    const body = { comid, extraction_mode: 'merit', outlet_mode: $('outlet-mode').value };
    if ($('outlet-mode').value === 'point') {
      if (!state.selected.requested) throw new Error('请在地图上选择汇流点。');
      for (const id of ['station-name', 'snap-radius', 'channel-area']) if (!$(id).reportValidity()) throw new Error('请检查站点参数。');
      body.point = { longitude: state.selected.requested[0], latitude: state.selected.requested[1],
        name: $('station-name').value, snap_radius_m: Number($('snap-radius').value),
        minimum_channel_area_km2: Number($('channel-area').value),
        ...(state.selected.grdc_station_id ? {grdc_station_id: state.selected.grdc_station_id} : {}),
        ...stationReference.payload(!!state.selected.grdc_station_id) };
    }
    const submitted = await api('/api/delineate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    trackExtraction(submitted.job_id);
  } catch (error) {
    if (!error.status || error.status >= 500 || [408, 429].includes(error.status)) {
      try {
        // The POST may have succeeded even when its response was lost. Never resubmit it automatically.
        await recoverExtractions();
        if (extraction.job) return;
      } catch { /* Keep the submission error when the read-only lookup is also unavailable. */ }
    }
    busy(false); mapStatus(error.message, 'error');
  }
});
$('export-boundary').addEventListener('click', () => {
  if (!state.job || !state.result) return;
  const anchor = document.createElement('a');
  anchor.href = `/api/jobs/${state.job}/boundary.geojson`;
  anchor.download = `MERIT_${state.result.report.comid}_boundary.geojson`;
  document.body.append(anchor); anchor.click(); anchor.remove();
});

function showView(view) {
  $('map-view').hidden = view !== 'map';
  $('history-view').hidden = view !== 'history';
  document.querySelectorAll('.top-link').forEach((button) => {
    const selected = button.dataset.view === view;
    button.classList.toggle('active', selected);
    if (selected) button.setAttribute('aria-current', 'page'); else button.removeAttribute('aria-current');
  });
  if (view === 'map') {
    map.invalidateSize();
    scheduleMap();
  } else {
    clearTimeout(mapTimer);
    ++mapSequence;
    if (mapAbort) mapAbort.abort();
  }
}
document.querySelectorAll('[data-view]').forEach((button) => button.addEventListener('click', () => showView(button.dataset.view)));
const resizeObserver = new ResizeObserver(() => {
  if (!$('map-view').hidden) map.invalidateSize();
});
resizeObserver.observe($('map'));

async function openConfig() {
  if (!state.result || extractionModes(state.result.report).extraction === 'd8') return;
  const job = state.job;
  await loadConfiguration({ id: job, comid: state.selected.comid });
  if (!state.result || state.job !== job) return;
  if (!state.configReady || !state.calibrationSettings) { toast('配置尚未载入，请重新打开这条记录', true); return; }
  $('config-comid').textContent = state.selected.comid;
  const station = state.result.report.station;
  const parentComid = station?.model_domain?.comid ?? state.result.report.comid;
  const grid = state.exampleSingleAxisGrids?.[parentComid];
  const notice = $('config-grid-notice');
  notice.hidden = !(Array.isArray(grid) && grid.length === 2 && grid.every(n => Number.isInteger(n) && n > 0) && grid.includes(1));
  if (!notice.hidden) uiText(notice, '该流域的 0.1° 模型网格有 {rows} 行、{cols} 列。准备雪带和气象驱动数据至少需要 2 行、2 列。可以保留当前流域提取结果，或尝试选择更下游的出口进行模拟。',
    {rows: grid[0], cols: grid[1]});
  $('task-name').value = state.draft?.task_name || station?.name || `流域 ${state.selected.comid}`;
  if (!station) uiText($('config-outlet'), '河段出口');
  else uiText($('config-outlet'), extractionModes(state.result.report).outlet === 'reach' ? '河段出口 · {point}' : '{point}',
    {point: pointText(station.outlet)});
  const period = state.draft?.period || state.exampleSimulationPeriod;
  $('start-date').value = period?.start || '2000-01-01';
  $('end-date').value = period?.end || '2001-12-31';
  calibrationUI.load(state.draft, station);
  $('config-error').hidden = true;
  $('end-date').setCustomValidity('');
  $('config-dialog').showModal();
}
function buildDraft(validate = true) {
  if (!state.result || !state.selected || extractionModes(state.result.report).extraction === 'd8') return null;
  if (validate) {
    validateSimulationDates();
    calibrationUI.validate();
    if (!$('config-form').reportValidity()) return null;
  }
  return { type: 'vic-ui-draft', schema_version: 1, task_name: $('task-name').value.trim(),
    basin: { comid: state.selected.comid, selection_job_id: state.job,
      ...(state.result.report.station ? { station: state.result.report.station } : {}) },
    period: { start: $('start-date').value, end: $('end-date').value },
    purpose: $('purpose').value,
    ...($('purpose').value === 'calibration' ? {calibration: calibrationUI.collect()} : {}),
    grid_degrees: .1,
    status: 'draft', submitted: false };
}
function renderDraft(draft) {
  state.draft = draft;
  $('draft-card').hidden = !draft;
  const period = {calibration: '率定 · {start}–{end}', evaluation: '评价 · {start}–{end}'}[draft?.purpose];
  uiText($('draft-period'), draft ? period || '{start}–{end}' : '', draft?.period);
  window.dispatchEvent(new CustomEvent('configurationchange'));
}
async function loadConfiguration(job) {
  const request = ++state.configurationRequest;
  try {
    let saved = await api(`/api/jobs/${job.id}/configuration`);
    if (state.job !== job.id || request !== state.configurationRequest) return;
    // Reuse legacy browser settings only when both the current task ID and COMID match.
    if (!saved.configuration) {
      let old;
      try { old = JSON.parse(safeStorage.get(`vic-map-draft-${job.comid}`)); } catch { /* Ignore malformed legacy storage. */ }
      if (old?.basin?.selection_job_id === job.id && old.basin.comid === job.comid) {
        const purpose = old.purpose ?? 'engineering';
        if (extractionModes(state.result?.report).extraction === 'd8') {
          // Historical D8 records only display or export local settings and retain the server revision.
          if (saved.revision === 0 && ['engineering', 'calibration', 'evaluation'].includes(purpose)) {
            saved = {...saved, configuration: old};
          }
        } else if (['engineering', 'calibration'].includes(purpose)) {
          saved = await api(`/api/jobs/${job.id}/configuration`, { method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ configuration: old, revision: saved.revision }) });
        }
      }
    }
    if (state.job !== job.id || request !== state.configurationRequest || saved.revision < state.configurationRevision) return;
    state.configurationRevision = saved.revision; state.configReady = true;
    renderDraft(saved.configuration);
  } catch (error) { if (state.job === job.id && request === state.configurationRequest) toast(error.message, true); }
}
async function saveDraft(draft) {
  const jobId = draft.basin.selection_job_id;
  if (state.job !== jobId) return false;
  state.configurationRequest++;
  const saved = await api(`/api/jobs/${jobId}/configuration`, { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ configuration: draft, revision: state.configurationRevision }) });
  if (state.job !== jobId || saved.revision < state.configurationRevision) return false;
  state.configurationRevision = saved.revision;
  state.configReady = true;
  renderDraft(saved.configuration);
  return true;
}
const calibrationUI = window.WorkbenchCalibration.createController({state, api, getDraft: buildDraft, $});
$('configure').addEventListener('click', openConfig);
$('edit-draft').addEventListener('click', openConfig);
$('close-config').addEventListener('click', () => $('config-dialog').close());
{
  const dialog = $('config-dialog');
  let backdropPressed = false;
  const onBackdrop = (event) => {
    if (event.target !== dialog) return false;
    const bounds = dialog.getBoundingClientRect();
    return event.clientX < bounds.left || event.clientX > bounds.right || event.clientY < bounds.top || event.clientY > bounds.bottom;
  };
  dialog.addEventListener('pointerdown', (event) => { backdropPressed = event.button === 0 && onBackdrop(event); });
  dialog.addEventListener('click', (event) => {
    const dismiss = backdropPressed && onBackdrop(event); backdropPressed = false;
    if (dismiss) dialog.close();
  });
  dialog.addEventListener('pointercancel', () => { backdropPressed = false; });
  dialog.addEventListener('close', () => { backdropPressed = false; });
}
function validateSimulationDates() {
  const start = $('start-date').value, end = $('end-date');
  end.setCustomValidity(start && end.value && end.value <= start ? t('模拟须至少包含两天，结束日期须晚于开始日期') : '');
}
['start-date', 'end-date'].forEach((id) => $(id).addEventListener('input', () => $('end-date').setCustomValidity('')));
document.addEventListener('vic:languagechange', () => {
  if ($('config-dialog').open && $('end-date').validity.customError) validateSimulationDates();
});
$('config-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const draft = buildDraft();
  if (!draft) return;
  const button = event.submitter || $('config-form').querySelector('[type="submit"]'); button.disabled = true;
  try {
    $('config-error').hidden = true;
    if (!await calibrationUI.ensureChecked(draft)) {
      if (state.job === draft.basin.selection_job_id) { uiText($('config-error'), '请先完成当前配置的流量数据检查。'); $('config-error').hidden = false; }
      return;
    }
    if (JSON.stringify(buildDraft(false)) !== JSON.stringify(draft)) {
      uiText($('config-error'), '配置已更改，请重新保存。'); $('config-error').hidden = false; return;
    }
    if (await saveDraft(draft)) { $('config-dialog').close(); toast('配置已保存'); }
  }
  catch (error) { uiText($('config-error'), error.message); $('config-error').hidden = false; }
  finally { button.disabled = false; }
});
function downloadDraft(draft) {
  if (!draft) return;
  const url = URL.createObjectURL(new Blob([JSON.stringify(draft, null, 2)], { type: 'application/json' }));
  const anchor = document.createElement('a');
  anchor.href = url; anchor.download = `COMID_${draft.basin.comid}.config.json`;
  document.body.append(anchor); anchor.click(); anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
$('download-draft').addEventListener('click', () => downloadDraft(buildDraft()));
$('export-saved-draft').addEventListener('click', () => downloadDraft(state.draft));

let deletion = null;
async function openDeletion(job) {
  try {
    deletion = await api(`/api/jobs/${job.id}/deletion`);
    uiText($('delete-title'), '删除 COMID {comid}', {comid: job.comid});
    $('clear-results').checked = false;
    $('clear-results').disabled = !deletion.can_clear;
    $('clear-results-option').hidden = !deletion.runs.length;
    $('delete-output-list').replaceChildren();
    for (const run of deletion.runs) {
      const item = document.createElement('li'); item.textContent = run.output_dir;
      if (run.shared) {
        const shared = document.createElement('span');
        uiText(shared, '（其他记录仍在使用）');
        item.append(shared);
      }
      $('delete-output-list').append(item);
    }
    $('delete-output-list').hidden = true;
    $('delete-error').hidden = true;
    uiText($('delete-confirm'), '删除记录');
    $('delete-dialog').showModal();
  } catch (error) { toast(error.message, true); }
}
$('close-delete').addEventListener('click', () => $('delete-dialog').close());
$('cancel-delete').addEventListener('click', () => $('delete-dialog').close());
$('clear-results').addEventListener('change', () => {
  $('delete-output-list').hidden = !$('clear-results').checked;
  uiText($('delete-confirm'), $('clear-results').checked ? '删除并清除结果' : '删除记录');
});
function removeHistory(key) {
  state.history = state.history.filter((item) => item.id !== key);
  document.querySelector(`.history-item[data-job-id="${key}"]`)?.remove();
  $('history-count').textContent = state.history.length;
  $('history-count').hidden = !state.history.length;
  $('history-empty').hidden = !!state.history.length;
}
$('delete-confirm').addEventListener('click', async () => {
  if (!deletion) return;
  const { job_id: key, token } = deletion, clear = $('clear-results').checked;
  const wasSelected = state.job === key;
  $('delete-confirm').disabled = true;
  try {
    await api(`/api/jobs/${key}/delete`, { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ clear_results: clear, token }) });
    removeHistory(key);
    if (wasSelected) { clearSelection(); safeStorage.set('vic-map-last-job', ''); }
    $('delete-dialog').close(); deletion = null;
    toast(clear ? '记录及模型结果已清除' : '记录已删除', false, clear ? null : async () => {
      try {
        await api(`/api/jobs/${key}/restore`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
        const job = await api(`/api/jobs/${key}`); addHistory(job);
        if (wasSelected && !state.job) {
          restoreSelection(job);
          applyResult(job);
        }
        toast('记录已恢复');
      } catch (error) { toast(error.message, true); }
    });
  } catch (error) { uiText($('delete-error'), error.message); $('delete-error').hidden = false; }
  finally { $('delete-confirm').disabled = false; }
});

function applySpatialDefaults(health) {
  const radius = $('snap-radius');
  const snapRadius = health.point_defaults?.snap_radius_m;
  const searchRadius = health.reach_search_radius_m;
  if (!Number.isFinite(snapRadius) || snapRadius <= 0 || !Number.isFinite(searchRadius) || searchRadius <= 0) {
    throw new Error('地图服务缺少有效的吸附或搜索半径。请重启工作台服务，再刷新页面。');
  }
  radius.defaultValue = String(snapRadius);
  if (!radius.value) radius.value = radius.defaultValue;
  uiText($('reach-search-hint'), '候选河段搜索范围 {km} km（固定）', {km: searchRadius / 1000});
}
async function connect() {
  const sequence = ++locationSequence;
  busy(true);
  try {
    const health = await api('/api/health');
    if (health?.service !== 'vic-merit-map') throw new Error('端口上运行的不是地图服务');
    applySpatialDefaults(health);
    if (![health.initial_view?.lat, health.initial_view?.lon, health.initial_view?.zoom].every(Number.isFinite)) {
      throw new Error('地图服务未提供有效的初始视图，请检查工作台配置。');
    }
    uiText($('runtime-name'), '{runtime} · 本地', {runtime: health.runtime});
    $('service-status').classList.add('online');
    state.initial = health.initial_view;
    state.exampleSimulationPeriod = health.example_simulation_period;
    state.exampleSingleAxisGrids = health.example_single_axis_grids;
    state.calibrationSettings = health.calibration_settings;
    const grdcAvailable = health.grdc_layer_available !== false;
    $('grdc-visible').disabled = !grdcAvailable;
    $('grdc-visible').checked = grdcAvailable;
    $('grdc-layer-note').hidden = grdcAvailable;
    $('grdc-legend').hidden = !grdcAvailable;
    map.setView([state.initial.lat, state.initial.lon], state.initial.zoom);
    loadMap();
    loadGrdc();
    const jobs = await recoverExtractions();
    if (extraction.job) return;
    busy(false);
    mapStatus('');
    const remembered = safeStorage.get('vic-map-active-job');
    const last = jobs.some((job) => job.id === remembered && job.status === 'completed') ? remembered : safeStorage.get('vic-map-last-job');
    safeStorage.set('vic-map-active-job', '');
    if (last && jobs.some((job) => job.id === last && job.status === 'completed')) {
      const job = await api(`/api/jobs/${last}`);
      if (sequence !== locationSequence) return;
      restoreSelection(job);
      applyResult(job);
    }
  } catch (error) {
    uiText($('runtime-name'), '服务未连接');
    mapStatus(error.message || '地图服务未连接', 'error');
  } finally {
    if (!extraction.job) busy(false);
  }
}
connect();
