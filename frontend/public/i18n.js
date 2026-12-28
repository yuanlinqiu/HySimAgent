'use strict';

(() => {
  const english = window.vicEnglish;
  const storageKey = 'vic-map-language';
  const selector = document.getElementById('language-select');
  const textBindings = new WeakMap();
  const attributeBindings = new WeakMap();
  const attributes = ['aria-label', 'title', 'placeholder'];
  let locale = 'en';
  try { if (localStorage.getItem(storageKey) === 'zh-CN') locale = 'zh-CN'; } catch { /* Storage is optional. */ }

  function t(source, values = {}) {
    const template = locale === 'en' && Object.hasOwn(english, source) ? english[source] : window.vicServiceMessage(source, locale);
    return template.replace(/\{(\w+)\}/g, (slot, key) => Object.hasOwn(values, key) ? values[key] : slot);
  }
  function updateText(node, message) {
    if (node.textContent !== message) node.textContent = message;
  }
  function text(node, source, values) {
    const message = () => t(source, values);
    textBindings.set(node, message);
    updateText(node, message());
  }
  function attribute(node, name, source, values) {
    if (!attributeBindings.has(node)) attributeBindings.set(node, new Map());
    attributeBindings.get(node).set(name, {source, values});
    node.setAttribute(name, t(source, values));
  }
  function visit(root, callback) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
    for (let node = root; node; node = walker.nextNode()) callback(node);
  }
  function refresh(root) {
    visit(root, (node) => {
      const message = textBindings.get(node);
      if (message) updateText(node, message());
      for (const [name, {source, values}] of attributeBindings.get(node) || []) {
        node.setAttribute(name, t(source, values));
      }
    });
  }

  // Capture the shipped markup before other scripts insert application data.
  visit(document, (node) => {
    if (node.nodeType === Node.TEXT_NODE) {
      if (node.parentElement?.matches('script, style, [lang]')) return;
      const original = node.data;
      const source = original.trim();
      if (Object.hasOwn(english, source) || (source && node.parentElement?.closest?.('[data-i18n]'))) {
        textBindings.set(node, () => original.replace(source, () => t(source)));
      }
    } else if (node.nodeType === Node.ELEMENT_NODE) {
      for (const name of attributes) {
        const source = node.getAttribute(name);
        if (source && (Object.hasOwn(english, source) || node.closest?.('[data-i18n]'))) attribute(node, name, source);
      }
    }
  });

  function render() {
    document.documentElement.lang = locale;
    selector.value = locale;
    refresh(document);
  }
  window.vicI18n = {t, text, attribute, refresh, get locale() { return locale; }};
  render();
  selector.addEventListener('change', () => {
    locale = selector.value === 'en' ? 'en' : 'zh-CN';
    try { localStorage.setItem(storageKey, locale); } catch { /* Storage is optional. */ }
    render();
    document.dispatchEvent(new Event('vic:languagechange'));
  });
})();
