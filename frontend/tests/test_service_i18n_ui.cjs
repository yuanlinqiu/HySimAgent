'use strict';

const assert = require('node:assert/strict');
const test = require('node:test');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const context = vm.createContext({window: {}});
for (const script of ['i18n-en.js', 'i18n-service-en.js']) {
  vm.runInContext(fs.readFileSync(path.join(__dirname, '../public', script), 'utf8'), context);
}
const translate = context.window.vicServiceMessage;

test('the product title, home link, supported model label and workbench tab switch languages', () => {
  const labels = [
    ['HySimAgent · Workbench', 'HySimAgent · 工作台'],
    ['Supported hydrological model', '支持的水文模型'],
    ['HySimAgent home', 'HySimAgent 首页'],
    ['Workbench', '工作台'],
  ];
  for (const [en, zh] of labels) {
    assert.equal(translate(en, 'en'), en);
    assert.equal(translate(en, 'zh-CN'), zh);
  }
});

test('hydrologic labels preserve the distinction between unit catchments, native cells and outlet drainage area', () => {
  const labels = [
    ['汇水单元', 'MERIT unit catchments'],
    ['汇水像元', 'Upstream grid cells'],
    ['站点汇水面积', 'Drainage area at the station'],
    ['参考上游面积（km²，可选）', 'Reference drainage area (km², optional)'],
    ['删除提取记录 {comid}', 'Delete delineation record {comid}'],
    ['RVIC 汇流计算', 'Route runoff with RVIC'],
  ];
  for (const [zh, en] of labels) {
    assert.equal(translate(zh, 'en'), en);
    assert.equal(translate(zh, 'zh-CN'), zh);
  }
});

test('live English service messages and historic Chinese records use the same display terms', () => {
  const messages = [
    ['Engineering trial runs are limited to three years.', '工程试运行时段不得超过三年。', 'Test runs can span up to three years.'],
    ['Select a completed extraction record first.', '请先选择一条已完成的提取记录。', 'Select a completed delineation record first.'],
  ];
  for (const [live, saved, display] of messages) {
    assert.equal(translate(live, 'en'), display);
    assert.equal(translate(saved, 'en'), display);
    assert.equal(translate(live, 'zh-CN'), saved);
    assert.equal(translate(saved, 'zh-CN'), saved);
    const note = 'My project note: ' + live;
    assert.equal(translate(note, 'en'), note);
  }
});

test('localizes a live reach search result with the actual radius', () => {
  const message = '附近 2.5 km 内没有 MERIT 河段，请靠近河网选点。';
  assert.equal(translate(message, 'en'), 'No MERIT reach was found within 2.5 km. Select a point closer to the river network.');
  assert.equal(translate(message, 'zh-CN'), message);
  assert.equal(translate('放大地图以显示单元面', 'en'), 'Zoom in to see catchment polygons.');
});

test('snap diagnostics preserve candidates, distances, areas and deviation signs', () => {
  const diagnostic = '吸附半径内没有符合面积条件的原生河道像元。目标上游面积 1800 km²，允许面积偏差 10%，允许范围 1,620–1,980 km²。'
    + '半径内面积最接近的像元为 2,500.00 km²，偏差 +38.89%，距吸附参考点 37.5 m。已停止提取，请复核站点坐标、上游面积和所选河段。';
  const result = translate(diagnostic, 'en');
  assert.doesNotMatch(result, /\p{Script=Han}/u);
  for (const value of ['1800 km²', '10%', '1,620–1,980 km²', '2,500.00 km²', '+38.89%', '37.5 m']) {
    assert.ok(result.includes(value), value);
  }
  const candidates = '附近有多条距离相近的原生河道，无法唯一确定汇流点。候选：距吸附参考点 5.0 m、上游面积 110.00 km²；距吸附参考点 6.2 m、上游面积 123.00 km²。已停止提取。';
  assert.match(translate(candidates, 'en'), /Candidates: 5\.0 m.*110\.00 km².*6\.2 m.*123\.00 km²/);
});

test('localizes readiness and calibration diagnostics without changing file names or dates', () => {
  const span = '2022-10-03–2023-12-31（含 MetSim 历史）；8 个年文件的完整日序列、单位和日界已核对';
  assert.match(translate(span, 'en'), /2022-10-03–2023-12-31 .*all 8 annual files/);
  assert.equal(translate('缺少 3 个气象文件：径流$1.nc、风速.nc', 'en'), 'Missing meteorological files (3): 径流$1.nc、风速.nc');
  assert.equal(translate('温度.nc：原始变量或时间坐标缺失', 'en'), '温度.nc: The source variable or time coordinate is missing.');
  assert.equal(translate('率定期 10/30 天有效，覆盖率低于设定比例 0.9。', 'en'), 'Only 10 of 30 calibration days have valid observations. Coverage is below the configured fraction of 0.9.');
  const blocked = translate('暂不能运行：气象来源登记不完整；本地建模数据尚未登记', 'en');
  assert.match(blocked, /^Run blocked: Meteorological source registration is incomplete; Local modelling data registration is pending$/);
});

test('translates service errors in either direction and keeps unrecognised data verbatim', () => {
  assert.equal(translate('Codex 连接已断开，请重新连接。', 'en'), 'Codex disconnected. Reconnect to continue.');
  assert.equal(translate('Unknown endpoint', 'zh-CN'), '工作台服务不支持此请求，请核对前后端版本。');
  assert.equal(translate('Unknown endpoint', 'en'), 'Unknown endpoint');
  const diagnostics = [
    ['Authentication failed (HTTP 401). Check that this API key was issued for the configured endpoint.', '身份验证失败（HTTP 401）'],
    ["Payment required (HTTP 402). Check the provider account's billing status or available balance.", '需要付款（HTTP 402）'],
    ['Access denied (HTTP 403). The request was refused. Check provider access and network restrictions.', '访问被拒绝（HTTP 403）'],
  ];
  for (const [message, translatedPrefix] of diagnostics) {
    assert.ok(translate(message, 'zh-CN').startsWith(translatedPrefix));
    assert.equal(translate(message, 'en'), message);
  }
  assert.equal(translate('已有 5 个流域提取任务正在运行或排队。', 'en'), '5 basin delineation jobs are running or queued.');
  assert.equal(translate('流域并发已达上限（5），请在有空闲席位后提交。', 'en'), 'All 5 basin run slots are occupied. Submit when a slot is available.');
  assert.equal(translate('原任务的总墙钟预算已耗尽。', 'en'), 'The original run has reached its wall-clock time limit.');
  const note = '我的记录：附近 2.5 km 内没有 MERIT 河段，请靠近河网选点。';
  assert.equal(translate(note, 'en'), note);
  assert.equal(translate('/mnt/j/河段/$1/原始.log', 'en'), '/mnt/j/河段/$1/原始.log');
  assert.equal(translate('模型任务未完成：/mnt/j/输出$1/报告.json', 'en'), 'The model task did not finish: /mnt/j/输出$1/报告.json');
});

test('localizes the complete runtime displacement diagnostic with its known reason', () => {
  const message = 'The vector snap point on the reach is outside the station snap radius. Check the candidate reach or radius. Actual displacement 221.15 m; configured limit 100 m.';
  assert.equal(translate(message, 'zh-CN'), '所选河段的矢量吸附点超过原始站点的吸附半径，请复核候选河段或半径。 实际偏移 221.15 m，设定上限 100 m。');
  assert.equal(translate(message, 'en'), message);
});

test('localizes complete runtime area diagnostics without rounding or changing signs', () => {
  const message = 'No native channel cell within the snap radius meets the area criterion. Target upstream area 1.72995 km²; allowed area difference 10%; allowed range 1.55696–1.90295 km². The cell with the closest area within the radius has 0.19 km² upstream area; difference -89.29%; distance from the snap reference point 111.3 m. Delineation stopped. Review the station coordinates, upstream area and selected reach.';
  const expected = '吸附半径内没有符合面积条件的原生河道像元。目标上游面积 1.72995 km²，允许面积偏差 10%，允许范围 1.55696–1.90295 km²。半径内面积最接近的像元为 0.19 km²，偏差 -89.29%，距吸附参考点 111.3 m。已停止提取，请复核站点坐标、上游面积和所选河段。';
  assert.equal(translate(message, 'zh-CN'), expected);
  assert.equal(translate(message, 'en'), message);
  const scientific = message.replace('0.19 km²', '1.90e-1 km²').replace('-89.29%', '+8.929e1%');
  assert.equal(translate(scientific, 'zh-CN'), expected.replace('0.19 km²', '1.90e-1 km²').replace('-89.29%', '+8.929e1%'));
});

test('leaves unknown displacement reasons, paths and partial diagnostics verbatim', () => {
  for (const source of [
    '/mnt/j/报告$1/Actual displacement 221.15 m; configured limit 100 m.',
    '/mnt/j/报告$1/file.nc. Actual displacement 221.15 m; configured limit 100 m.',
    'My note. Actual displacement 221.15 m; configured limit 100 m.',
    'No native channel cell within the snap radius meets the area criterion. Target upstream area /mnt/j/面积$1.nc km²; allowed area difference 10%; allowed range 1–2 km².',
    'My note: No native channel cell within the snap radius meets the area criterion. Delineation stopped.',
  ]) {
    assert.equal(translate(source, 'zh-CN'), source);
  }
});

test('localizes missing meteorological files without interpreting the filename list', () => {
  const names = 'precipitation_2010.nc, tmin_2010.nc, wind_2010.nc';
  assert.equal(translate('Missing 3 meteorological files: ' + names, 'zh-CN'), '缺少 3 个气象文件：' + names);
  const unusual = '/data/径流$1/2009–2010.nc, tmin,+1e-2.nc';
  const message = 'Missing 2 meteorological files: ' + unusual;
  assert.equal(translate(message, 'zh-CN'), '缺少 2 个气象文件：' + unusual);
  assert.equal(translate(message, 'en'), message);
  assert.equal(translate('My note: ' + message, 'zh-CN'), 'My note: ' + message);
});

test('localizes only known metadata errors after a NetCDF filename', () => {
  const message = 'precipitation_2010.nc: The source variable or time coordinate is missing.';
  assert.equal(translate(message, 'zh-CN'), 'precipitation_2010.nc：原始变量或时间坐标缺失');
  assert.equal(translate(message, 'en'), message);
  const file = '/data/径流$1/2009–2010,+1e-2.nc4';
  assert.equal(translate(file + ': The meteorological file must contain 366 daily records and lat/lon dimensions', 'zh-CN'), file + '：气象文件须含 366 个日记录和 lat/lon 维度');
  assert.equal(translate(file + ': MSWX wind speed must be referenced to a height of 10 m.', 'zh-CN'), file + '：MSWX 风速须为 10 m 高度');
  for (const unknown of [file, file + ': user note $1, 366 days, 10 m', file + ': precipitation_2010.nc: The source variable or time coordinate is missing.']) {
    assert.equal(translate(unknown, 'zh-CN'), unknown);
  }
});

test('localizes the complete PBIAS convention without changing its scientific sign', () => {
  const common = 'All metrics use the same valid paired days within each period.';
  const note = 'Positive PBIAS means overestimation; negative PBIAS means underestimation; ' + common;
  assert.equal(translate(note, 'zh-CN'), 'PBIAS 正值表示高估，负值表示低估；各指标使用同一分期的有效配对日。');
  assert.equal(translate(common, 'zh-CN'), '各指标使用同一分期的有效配对日。');
  assert.equal(translate(note, 'en'), note);
  assert.equal(translate(note + ' My value: -0.25%.', 'zh-CN'), note + ' My value: -0.25%.');
});
