'use strict';

(() => {
  const clamp = (value, min, max) => Math.min(max, Math.max(min, value));
  function scrollbarMetrics(viewport, content, track, scrollTop = 0) {
    const range = Math.max(0, content - viewport);
    const visible = viewport > 0 && track > 0 && range > 0;
    const height = visible ? Math.min(track, Math.max(28, track * viewport / content)) : 0;
    const travel = Math.max(0, track - height);
    return {visible, range, height, travel, offset: visible ? clamp(scrollTop, 0, range) / range * travel : 0};
  }

  if (typeof module !== 'undefined' && module.exports) module.exports = {scrollbarMetrics};
  if (typeof document === 'undefined' || typeof ResizeObserver === 'undefined') return;

  for (const panel of document.querySelectorAll('.basin-panel, #config-dialog')) {
    const scroller = panel.querySelector('.basin-panel-scroll, .dialog-scroll');
    const content = scroller?.querySelector('.basin-panel-content, .config-scroll-content');
    if (!content || panel.classList.contains('has-overlay-scrollbar')) continue;
    const track = document.createElement('div');
    const thumb = document.createElement('div');
    track.className = 'panel-scrollbar';
    thumb.className = 'panel-scrollbar-thumb';
    track.setAttribute('aria-hidden', 'true');
    track.append(thumb);
    panel.append(track);
    scroller.tabIndex = 0;
    const label = panel.id === 'config-dialog' ? '模拟配置内容' : '流域选择面板';
    const updateLabel = () => scroller.setAttribute('aria-label', window.vicI18n?.t(label) ?? label);
    document.addEventListener('vic:languagechange', updateLabel);
    updateLabel();
    scroller.classList.add('overlay-scroll-viewport');
    panel.classList.add('has-overlay-scrollbar');
    let frame = 0, drag = null;

    function measure() {
      return scrollbarMetrics(scroller.clientHeight, scroller.scrollHeight, track.clientHeight, scroller.scrollTop);
    }
    function update() {
      frame = 0;
      track.hidden = scroller.clientHeight <= 0 || scroller.scrollHeight <= scroller.clientHeight;
      if (track.hidden) return;
      const metrics = measure();
      thumb.style.height = `${metrics.height}px`;
      thumb.style.transform = `translateY(${metrics.offset}px)`;
    }
    function schedule() { if (!frame) frame = requestAnimationFrame(update); }

    thumb.addEventListener('pointerdown', (event) => {
      if (event.button !== 0 || !measure().travel) return;
      event.preventDefault();
      drag = {id: event.pointerId, y: event.clientY, top: scroller.scrollTop};
      panel.dataset.dragging = 'true';
      thumb.setPointerCapture(event.pointerId);
    });
    thumb.addEventListener('pointermove', (event) => {
      if (!drag || event.pointerId !== drag.id) return;
      const {range, travel} = measure();
      if (travel) scroller.scrollTop = clamp(drag.top + (event.clientY - drag.y) * range / travel, 0, range);
      schedule();
    });
    function endDrag(event) {
      if (!drag || event.pointerId !== drag.id) return;
      drag = null;
      delete panel.dataset.dragging;
      if (thumb.hasPointerCapture(event.pointerId)) thumb.releasePointerCapture(event.pointerId);
    }
    for (const event of ['pointerup', 'pointercancel', 'lostpointercapture']) thumb.addEventListener(event, endDrag);
    panel.addEventListener('close', () => { if (drag) endDrag({pointerId: drag.id}); });
    track.addEventListener('pointerdown', (event) => {
      if (event.target !== track || event.button !== 0) return;
      event.preventDefault();
      const {height, travel, range} = measure();
      if (travel) scroller.scrollTop = clamp((event.clientY - track.getBoundingClientRect().top - height / 2) / travel, 0, 1) * range;
      schedule();
    });
    track.addEventListener('wheel', (event) => {
      if (event.ctrlKey || !event.deltaY) return;
      const unit = event.deltaMode === 2 ? scroller.clientHeight : event.deltaMode === 1
        ? parseFloat(getComputedStyle(scroller).lineHeight) || 20 : 1;
      const top = clamp(scroller.scrollTop + event.deltaY * unit, 0, Math.max(0, scroller.scrollHeight - scroller.clientHeight));
      event.preventDefault();
      if (top === scroller.scrollTop) return;
      scroller.scrollTop = top;
      schedule();
    }, {passive: false});
    scroller.addEventListener('scroll', schedule, {passive: true});
    const observer = new ResizeObserver(schedule);
    observer.observe(scroller);
    observer.observe(content);
    update();
  }
})();
