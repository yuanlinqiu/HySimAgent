const assert = require('node:assert/strict');
const test = require('node:test');
const fs = require('node:fs');
const vm = require('node:vm');

// Execute the production renderer directly so the test does not validate a separate Markdown parser.
function render(text) {
  class Element {
    constructor(tag) { this.tagName = tag; this.children = []; this.textContent = ''; }
    append(...nodes) { this.children.push(...nodes); }
    replaceChildren(...nodes) { this.children = nodes; }
  }
  const document = {createElement: tag => new Element(tag), createTextNode: text => ({textContent:text,children:[]})};
  const code = fs.readFileSync(require.resolve('../public/chat.js'),'utf8');
  const source = code.slice(code.indexOf('  function inline('),code.indexOf('  function nearBottom('));
  const renderText = vm.runInNewContext(source+'\nrenderText',{document,chat:{jobId:'a'.repeat(32)}});
  const root = new Element('div'); renderText(root,text,'assistant');
  const find = tag => { const walk=node=>[...(node.tagName===tag?[node]:[]),...node.children.flatMap(walk)]; return walk(root); };
  return {root,find};
}
test('table rows with optional leading and trailing pipes render together', () => {
  const view=render('| 参数 | 数值 |\n|---|---|\n`Dsmax` | 6.397 |\n| `infilt` | 0.2 |\n`depth` | 0.1 / 0.2 / 0.7\n\n说明文字');
  assert.equal(view.find('tbody')[0].children.length,3);
  assert.equal(view.find('td').length,6);
  assert.equal(view.find('p').length,1);
});
test('paragraphs headings lists fences and escaped pipes retain their boundaries', () => {
  for (const suffix of ['\n\n普通段落','\n## 标题','\n- 列表','\n```text\n例子 | 不是表格\n```']) {
    const view=render('参数 | 数值\n---|---\na \\| b | 2'+suffix);
    assert.equal(view.find('tbody')[0].children.length,1);
    assert.equal(view.find('td')[0].children[0].textContent,'a | b');
  }
});

test('assistant can deliver a saved analysis using a scoped download link', () => {
  const href='/api/analysis-files/'+ 'a'.repeat(32)+'/'+'b'.repeat(32)+'/july.csv';
  const links=render('[逐年结果]('+href+') [其他](javascript:alert(1))').find('a');
  assert.equal(links.length,1);
  assert.equal(links[0].href,href);
  assert.equal(links[0].textContent,'逐年结果');
});

test('signed files open inside inline code, Markdown and lists; other jobs remain plain text', () => {
  const job = 'a'.repeat(32);
  const url = '/api/analysis-files/' + job + '/' + 'b'.repeat(32) + '/hydrograph.png';
  const other = url.replace(job, 'f'.repeat(32));
  const tick = String.fromCharCode(96);
  const msg = [tick + url + tick, '[时期对照](' + url + ')', '[图](' + tick + url + tick + ')', url + '.', tick + other + tick].join('\n\n');
  const view = render(msg);
  assert.deepEqual(view.find('a').map(node => [node.href,node.textContent]),
                   [[url,'hydrograph.png'],[url,'时期对照'],[url,'图'],[url,'hydrograph.png']]);
});
