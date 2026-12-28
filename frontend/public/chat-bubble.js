'use strict';

(() => {
  const bubble = document.getElementById('chat-toggle');
  const storageKey = 'vic-chat-bubble';
  let position = null, drag = null, suppressClick = false;
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey));
    if (saved && Number.isFinite(saved.left) && Number.isFinite(saved.top)) position = saved;
  } catch (_) { /* Browser storage is optional. */ }

  function rectangle() {
    const {left, top} = bubble.getBoundingClientRect();
    return {left, top};
  }

  function apply(value) {
    const width = document.documentElement.clientWidth, height = window.innerHeight;
    const margin = Math.max(0, Math.min(12, (width - bubble.offsetWidth) / 2, (height - bubble.offsetHeight) / 2));
    position = {
      left: Math.max(margin, Math.min(width - bubble.offsetWidth - margin, value.left)),
      top: Math.max(margin, Math.min(height - bubble.offsetHeight - margin, value.top)),
    };
    bubble.dataset.positioned = 'true';
    bubble.style.left = `${position.left}px`;
    bubble.style.top = `${position.top}px`;
  }

  function save() {
    try { localStorage.setItem(storageKey, JSON.stringify(position)); } catch (_) { /* Optional. */ }
  }

  function finish(cancel = false) {
    if (!drag) return;
    const previous = drag; drag = null;
    if (previous.moved) {
      suppressClick = true;
      if (cancel) apply(previous.start); else save();
    }
    delete bubble.dataset.dragging;
    document.documentElement.classList.remove('chat-bubble-dragging');
    if (bubble.hasPointerCapture(previous.id)) bubble.releasePointerCapture(previous.id);
  }

  function fit() {
    finish(true);
    apply(position || rectangle());
  }

  bubble.addEventListener('pointerdown', event => {
    if (event.button !== 0 || event.isPrimary === false || drag) return;
    // A new pointer action must remain clickable even if a cancelled drag emitted no click.
    suppressClick = false;
    drag = {id: event.pointerId, x: event.clientX, y: event.clientY, start: rectangle(), moved: false};
    bubble.setPointerCapture(event.pointerId);
  });
  bubble.addEventListener('pointermove', event => {
    if (!drag || drag.id !== event.pointerId) return;
    const dx = event.clientX - drag.x, dy = event.clientY - drag.y;
    if (!drag.moved && Math.hypot(dx, dy) < 5) return;
    event.preventDefault();
    drag.moved = true;
    bubble.dataset.dragging = 'true';
    document.documentElement.classList.add('chat-bubble-dragging');
    apply({left: drag.start.left + dx, top: drag.start.top + dy});
  });
  bubble.addEventListener('pointerup', event => { if (drag?.id === event.pointerId) finish(); });
  for (const type of ['pointercancel', 'lostpointercapture']) {
    bubble.addEventListener(type, event => { if (drag?.id === event.pointerId) finish(true); });
  }
  bubble.addEventListener('click', event => {
    if (!suppressClick || event.detail === 0) return;
    suppressClick = false;
    event.preventDefault(); event.stopImmediatePropagation();
  }, true);

  bubble.addEventListener('keydown', event => {
    if (drag || event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === 'Home') {
      event.preventDefault(); position = null;
      bubble.style.removeProperty('left'); bubble.style.removeProperty('top');
      delete bubble.dataset.positioned;
      try { localStorage.removeItem(storageKey); } catch (_) { /* Optional. */ }
      fit(); return;
    }
    const step = event.shiftKey ? 40 : 10;
    const dx = event.key === 'ArrowLeft' ? -step : event.key === 'ArrowRight' ? step : 0;
    const dy = event.key === 'ArrowUp' ? -step : event.key === 'ArrowDown' ? step : 0;
    if (!dx && !dy) return;
    event.preventDefault();
    const current = rectangle();
    apply({left: current.left + dx, top: current.top + dy}); save();
  });
  document.addEventListener('keydown', event => {
    if (drag && event.key === 'Escape') {
      event.preventDefault(); event.stopImmediatePropagation();
      suppressClick = true; finish(true);
    }
  }, true);
  window.addEventListener('blur', () => finish(true));
  window.addEventListener('resize', fit);
  fit();
})();
