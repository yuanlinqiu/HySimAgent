const assert = require('node:assert/strict');
const test = require('node:test');
const fs = require('node:fs');
const vm = require('node:vm');

function fixture() {
  function element(text = '') {
    const classes = new Set();
    return {children: [], hidden: false, textWrites: 0,
      get textContent() { return text; },
      set textContent(value) { text = String(value); this.textWrites++; },
      append(...children) { this.children.push(...children); },
      replaceChildren(...children) { this.children = children; },
      classList: {toggle(name, on) { if (on) classes.add(name); else classes.delete(name); }, contains(name) { return classes.has(name); }},
    };
  }
  const status = element(), spinner = element(), label = element('加载河网');
  status.append(spinner, label);
  const elements = {'map-state': status, 'map-state-spinner': spinner, 'map-state-label': label};
  const source = fs.readFileSync(require.resolve('../public/app.js'), 'utf8');
  const match = source.match(/function mapStatus\([^]*?\n\}/);
  assert.ok(match, 'the actual mapStatus function must be present in app.js');
  const context = vm.createContext({
    $: id => elements[id],
    window: {vicEnglish: {}},
    document: {documentElement: {}, getElementById: () => ({addEventListener() {}}),
      createTreeWalker: () => ({nextNode: () => null})},
    Node: {ELEMENT_NODE: 1, TEXT_NODE: 3}, NodeFilter: {SHOW_ELEMENT: 1, SHOW_TEXT: 4},
  });
  for (const script of ['../public/i18n-service-en.js', '../public/i18n.js']) {
    vm.runInContext(fs.readFileSync(require.resolve(script), 'utf8'), context);
  }
  const mapStatus = vm.runInContext(`const uiText = window.vicI18n.text; (${match[0]})`, context);
  return {mapStatus, status, spinner, label};
}

test('repeated map polls and phase changes preserve the static indicator and label without rewriting unchanged text', () => {
  const {mapStatus, status, spinner, label} = fixture();
  mapStatus('加载河网');
  assert.strictEqual(status.children[0], spinner);
  assert.strictEqual(status.children[1], label);
  assert.equal(label.textWrites, 0);
  mapStatus('准备原生窗口');
  assert.equal(label.textContent, '准备原生窗口');
  assert.equal(label.textWrites, 1);
  for (let poll = 0; poll < 3; poll++) mapStatus('准备原生窗口');
  assert.equal(label.textWrites, 1);
  mapStatus('追踪上游像元');
  assert.equal(label.textContent, '追踪上游像元');
  assert.equal(label.textWrites, 2);
  assert.equal(status.children.length, 2);
  assert.strictEqual(status.children[0], spinner);
  assert.strictEqual(status.children[1], label);
  assert.equal(status.hidden, false);
  assert.equal(spinner.hidden, false);
});

test('map loading, errors, information, clearing, and reloading update visibility while reusing the same nodes', () => {
  const {mapStatus, status, spinner, label} = fixture();
  const transitions = [
    ['提取上游流域', 'loading', false, false, false],
    ['提取失败，请检查数据', 'error', false, true, true],
    ['当前区域暂无河段', 'info', false, true, false],
    ['', 'loading', true, true, false],
    ['重新加载河网', 'loading', false, false, false],
  ];
  for (const [message, mode, hidden, spinnerHidden, error] of transitions) {
    mapStatus(message, mode);
    assert.equal(status.hidden, hidden, `${mode}: container visibility`);
    assert.equal(spinner.hidden, spinnerHidden, `${mode}: indicator visibility`);
    assert.equal(status.classList.contains('error'), error, `${mode}: error styling`);
    assert.equal(label.textContent, message, `${mode}: current status text`);
    assert.strictEqual(status.children[0], spinner);
    assert.strictEqual(status.children[1], label);
  }
});
