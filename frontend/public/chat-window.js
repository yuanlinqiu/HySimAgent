'use strict';

(() => {
  const t = (source) => window.vicI18n?.t(source) ?? source;
  const panel = document.getElementById('assistant-panel');
  const header = panel.querySelector('.assistant-header');
  const storageKey = 'vic-chat-window';
  const interactive = 'button, a, input, select, textarea, [contenteditable="true"]';
  const clamp = (value, min, max) => Math.max(min, Math.min(max, value));
  let layout = null, drag = null;
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey));
    if (saved && ['left', 'top', 'width', 'height'].every(key => Number.isFinite(saved[key])) &&
        saved.width > 0 && saved.height > 0) layout = saved;
  } catch (_) { /* Browser storage is optional. */ }

  function limits() {
    const width = document.documentElement.clientWidth, height = window.innerHeight;
    const margin = Math.min(12, width / 4, height / 4);
    return {left: margin, top: margin, right: width - margin, bottom: height - margin,
      minWidth: Math.min(360, width - 2 * margin), minHeight: Math.min(400, height - 2 * margin)};
  }

  function rectangle() {
    const {left, top, width, height} = panel.getBoundingClientRect();
    return {left, top, width, height};
  }

  function apply(value) {
    const bounds = limits();
    const width = clamp(value.width, bounds.minWidth, bounds.right - bounds.left);
    const height = clamp(value.height, bounds.minHeight, bounds.bottom - bounds.top);
    layout = {width, height, left: clamp(value.left, bounds.left, bounds.right - width),
      top: clamp(value.top, bounds.top, bounds.bottom - height)};
    panel.dataset.windowPositioned = 'true';
    for (const [key, number] of Object.entries(layout)) panel.style[key] = `${number}px`;
  }

  function save() {
    try { localStorage.setItem(storageKey, JSON.stringify(layout)); } catch (_) { /* Optional. */ }
  }

  function finish(cancel = false) {
    if (!drag) return;
    const previous = drag; drag = null;
    if (cancel) apply(previous.start);
    else if (previous.changed) save();
    delete panel.dataset.windowGesture;
    document.documentElement.classList.remove('chat-window-dragging');
    document.documentElement.style.removeProperty('--chat-window-cursor');
    if (previous.handle.hasPointerCapture(previous.id)) previous.handle.releasePointerCapture(previous.id);
  }

  function fit() {
    finish(true);
    if (!panel.hidden) apply(layout || rectangle());
  }

  function reset() {
    finish(true); layout = null;
    for (const key of ['left', 'top', 'width', 'height']) panel.style.removeProperty(key);
    delete panel.dataset.windowPositioned;
    try { localStorage.removeItem(storageKey); } catch (_) { /* Optional. */ }
    fit();
  }

  function resized(start, edge, dx, dy) {
    const bounds = limits();
    let left = start.left, top = start.top, right = left + start.width, bottom = top + start.height;
    if (edge.includes('w')) left = clamp(left + dx, bounds.left, right - bounds.minWidth);
    if (edge.includes('e')) right = clamp(right + dx, left + bounds.minWidth, bounds.right);
    if (edge.includes('n')) top = clamp(top + dy, bounds.top, bottom - bounds.minHeight);
    if (edge.includes('s')) bottom = clamp(bottom + dy, top + bounds.minHeight, bounds.bottom);
    return {left, top, width: right - left, height: bottom - top};
  }

  function start(event, edge = '') {
    if (event.button !== 0 || event.isPrimary === false || drag || panel.hidden) return;
    if (!edge && event.target.closest(interactive)) return;
    event.preventDefault();
    const handle = event.currentTarget;
    handle.focus({preventScroll: true});
    drag = {id: event.pointerId, edge, x: event.clientX, y: event.clientY, start: rectangle(), handle, changed: false};
    panel.dataset.windowGesture = edge ? 'resize' : 'move';
    document.documentElement.style.setProperty('--chat-window-cursor', edge ? `${edge}-resize` : 'grabbing');
    document.documentElement.classList.add('chat-window-dragging');
    handle.setPointerCapture(event.pointerId);
  }

  panel.addEventListener('pointermove', event => {
    if (!drag || event.pointerId !== drag.id) return;
    const dx = event.clientX - drag.x, dy = event.clientY - drag.y;
    if (!dx && !dy) return;
    drag.changed = true;
    apply(drag.edge ? resized(drag.start, drag.edge, dx, dy) :
      {...drag.start, left: drag.start.left + dx, top: drag.start.top + dy});
  });
  panel.addEventListener('pointerup', event => { if (drag?.id === event.pointerId) finish(); });
  for (const type of ['pointercancel', 'lostpointercapture']) {
    panel.addEventListener(type, event => { if (drag?.id === event.pointerId) finish(true); });
  }

  function keyboard(event, edge = '') {
    if (event.target !== event.currentTarget || drag) return;
    if (event.key === 'Home') { event.preventDefault(); reset(); return; }
    const step = event.shiftKey ? 40 : 10;
    const dx = event.key === 'ArrowLeft' ? -step : event.key === 'ArrowRight' ? step : 0;
    const dy = event.key === 'ArrowUp' ? -step : event.key === 'ArrowDown' ? step : 0;
    if (!dx && !dy) return;
    event.preventDefault();
    const current = rectangle();
    apply(edge ? resized(current, edge, dx, dy) : {...current, left: current.left + dx, top: current.top + dy});
    save();
  }

  header.tabIndex = 0;
  header.setAttribute('aria-describedby', 'chat-window-help');
  header.addEventListener('pointerdown', event => start(event));
  header.addEventListener('keydown', event => keyboard(event));
  header.addEventListener('dblclick', event => {
    if (!event.target.closest(interactive)) { event.preventDefault(); reset(); }
  });

  const handles = [];
  for (const edge of ['n', 's', 'e', 'w', 'nw', 'ne', 'sw', 'se']) {
    const handle = document.createElement('button');
    handle.type = 'button'; handle.className = 'chat-window-handle'; handle.dataset.edge = edge;
    handle.tabIndex = edge === 'se' ? 0 : -1;
    handle.setAttribute('aria-describedby', 'chat-window-help');
    handle.addEventListener('pointerdown', event => start(event, edge));
    handle.addEventListener('keydown', event => keyboard(event, edge));
    panel.append(handle);
    handles.push(handle);
  }
  function updateLabels() {
    header.title = t('拖动移动对话框，双击恢复默认大小和位置');
    header.setAttribute('aria-label', t('对话框标题栏'));
    for (const handle of handles) {
      handle.setAttribute('aria-label', t('调整对话框大小'));
      handle.title = t('拖动调整大小');
    }
  }
  document.addEventListener('vic:languagechange', updateLabels);
  updateLabels();
  document.addEventListener('keydown', event => {
    if (drag && event.key === 'Escape') {
      event.preventDefault(); event.stopImmediatePropagation(); finish(true);
    }
  }, true);
  window.addEventListener('blur', () => finish(true));
  window.addEventListener('resize', fit);
  new MutationObserver(() => { if (panel.hidden) finish(true); else fit(); }).observe(panel, {attributes: true, attributeFilter: ['hidden']});
  fit();
})();
