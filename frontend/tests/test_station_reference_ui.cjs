const assert = require('node:assert/strict');
const test = require('node:test');
const {referencePayload, comparisonView, createController} = require('../public/station-reference.js');

function fixture() {
  const input = {value: '', disabled: false, validity: {badInput: false}, events: {},
    setCustomValidity(message) { this.message = message; }, reportValidity() { this.reported = true; },
    addEventListener(type, listener) { this.events[type] = listener; }};
  const field = {hidden: false}, registeredField = {hidden: true}, registeredValue = {}, hint = {},
    summary = {hidden: true, dataset: {}}, referenceLabel = {}, reference = {}, difference = {}, warning = {};
  const controller = createController({input, field, registeredField, registeredValue, hint, summary, referenceLabel, reference, difference, warning});
  return {input, field, registeredField, registeredValue, hint, summary, referenceLabel, reference, difference, warning, controller};
}
const comparison = (status, ratio) => ({reference_area_comparison: {reference_area_km2: 100,
  delineated_area_km2: 100 * (1 + ratio), relative_difference: ratio, warning_threshold: .1, status}});

test('optional reference area is omitted when blank and accepts finite positive values', () => {
  assert.deepEqual(referencePayload(''), {});
  assert.deepEqual(referencePayload('  '), {});
  assert.deepEqual(referencePayload('123.45'), {reference_area_km2: 123.45});
  for (const value of ['0', '-1', 'NaN', 'Infinity', '1e309', 'not a number']) assert.throws(() => referencePayload(value), /大于 0/);
});

test('the snap hint explains the active constraints when a GRDC station has no registered area', () => {
  const f = fixture();
  f.controller.mode(true, false, null);
  assert.match(f.hint.textContent, /最小成河面积/);
  assert.doesNotMatch(f.hint.textContent, /10%/);
  f.controller.restore({grdc_station_id: '123'}, {grdc_registered_area_km2: 340});
  assert.match(f.hint.textContent, /登记面积.*10%/);
  f.controller.mode(false);
  assert.match(f.hint.textContent, /参考面积/);
});

test('GRDC binding ignores reference input and restoring another station never carries an old reference', () => {
  const f = fixture();
  f.controller.restore({reference_area_km2: 245.6});
  assert.equal(f.input.value, '245.6');
  assert.deepEqual(f.controller.payload(), {reference_area_km2: 245.6});
  f.controller.mode(true);
  assert.equal(f.field.hidden, true); assert.equal(f.input.disabled, true); assert.equal(f.input.value, '');
  assert.equal(f.registeredField.hidden, false); assert.equal(f.registeredValue.textContent, '未登记');
  f.input.value = 'invalid leftover';
  assert.deepEqual(f.controller.payload(true), {});
  f.controller.restore({grdc_station_id: '1234567', reference_area_km2: 900});
  assert.equal(f.input.value, '');
  f.controller.restore({id: 'another-custom-station'});
  assert.equal(f.field.hidden, false); assert.equal(f.input.disabled, false);
  assert.equal(f.registeredField.hidden, true); assert.equal(f.registeredValue.textContent, '');
  assert.deepEqual(f.controller.payload(), {});
});

test('a new map selection resets reference values and the previous comparison', () => {
  const f = fixture();
  f.controller.restore({reference_area_km2: 100});
  f.controller.render(comparison('warning', .2));
  f.controller.reset();
  assert.equal(f.input.value, ''); assert.equal(f.summary.hidden, true); assert.equal(f.warning.hidden, true);
  assert.equal(f.registeredField.hidden, true); assert.equal(f.registeredValue.textContent, '');
  assert.deepEqual(f.controller.payload(), {});
});

test('browser-invalid number input cannot be mistaken for an omitted optional reference', () => {
  const f = fixture();
  // HTML number inputs can expose an empty value while the user has typed "1e".
  f.input.validity.badInput = true;
  assert.throws(() => f.controller.payload(), /有限数值/);
  assert.equal(f.input.reported, true);
  assert.match(f.input.message, /有限数值/);
  f.input.events.input(); assert.equal(f.input.message, '');
});

test('invalid-reference errors are cleared when selecting a new location, restoring history, or binding GRDC', () => {
  const f = fixture();
  for (const reset of [() => f.controller.reset(), () => f.controller.restore({id: 'new-custom'}), () => f.controller.mode(true)]) {
    f.input.value = '-1';
    assert.throws(() => f.controller.payload());
    assert.ok(f.input.message);
    reset(); assert.equal(f.input.message, ''); assert.equal(f.input.value, '');
  }
});

test('backend warning remains visible beside the result and does not disable station controls', () => {
  const f = fixture();
  f.controller.restore({reference_area_km2: 100});
  f.controller.render(comparison('warning', .25));
  assert.equal(f.summary.hidden, false); assert.equal(f.summary.dataset.status, 'warning');
  assert.equal(f.reference.textContent, '100 km²'); assert.equal(f.difference.textContent, '25%');
  assert.equal(f.referenceLabel.textContent, '参考面积');
  assert.equal(f.warning.hidden, false); assert.match(f.warning.textContent, /核对站点位置和参考面积/);
  assert.equal(f.input.disabled, false);
  assert.deepEqual(f.controller.payload(), {reference_area_km2: 100});
});

test('at the ten-percent boundary, the backend consistent result shows comparison without a warning', () => {
  const f = fixture();
  f.controller.render(comparison('consistent', .1));
  assert.equal(f.summary.hidden, false); assert.equal(f.summary.dataset.status, 'consistent');
  assert.equal(f.difference.textContent, '10%'); assert.equal(f.warning.hidden, true);
  f.controller.render({});
  assert.equal(f.summary.hidden, true); assert.equal(f.reference.textContent, ''); assert.equal(f.difference.textContent, '');
  assert.equal(comparisonView({...comparison('warning', .2).reference_area_comparison, reference_area_km2: NaN}), null);
});

test('overflowed relative differences remain visible warnings without displaying Infinity, NaN, or zero', () => {
  const f = fixture();
  f.controller.render({reference_area_comparison: {reference_area_km2: 5e-324, delineated_area_km2: 100,
    relative_difference: null, relative_difference_overflow: true, warning_threshold: .1, status: 'warning'}});
  assert.equal(f.summary.hidden, false); assert.equal(f.warning.hidden, false);
  assert.equal(f.difference.textContent, '过大');
  assert.match(f.warning.textContent, /相对偏差过大/);
  assert.doesNotMatch(f.reference.textContent + f.difference.textContent, /Infinity|NaN|^0 km²/);
  f.controller.render({reference_area_comparison: {reference_area_km2: 1e-308, delineated_area_km2: 1,
    relative_difference: 1e308, warning_threshold: .1, status: 'warning'}});
  assert.equal(f.difference.textContent, '过大');
  assert.match(f.warning.textContent, /相对偏差过大/);
});

test('GRDC settings display catalogue area and authoritative history clears missing or outdated values', () => {
  const f = fixture();
  f.input.value = '999';
  f.controller.mode(true, false, 1234.5);
  assert.equal(f.field.hidden, true); assert.equal(f.registeredField.hidden, false);
  assert.equal(f.input.value, ''); assert.equal(f.registeredValue.textContent, '1,234.5 km²');
  assert.deepEqual(f.controller.payload(true), {});
  const station = {grdc_station_id: '1234567', reference_area_km2: 999};
  f.controller.restore(station, {grdc_registered_area_km2: 250});
  assert.equal(f.registeredValue.textContent, '250 km²');
  f.controller.restore(station, {grdc_registered_area_km2: null});
  assert.equal(f.registeredValue.textContent, '未登记'); assert.equal(f.input.value, '');
  f.controller.restore({reference_area_km2: 700});
  assert.equal(f.registeredField.hidden, true); assert.equal(f.registeredValue.textContent, '');
  assert.equal(f.field.hidden, false); assert.equal(f.input.value, '700');
});

test('GRDC comparison labels and warnings identify registered area and do not substitute custom references', () => {
  const f = fixture();
  const report = {station: {grdc_station_id: '1234567'}, grdc_registered_area_km2: 100,
    reference_area_comparison: {...comparison('warning', .25).reference_area_comparison, source: 'grdc'}};
  f.controller.render(report);
  assert.equal(f.summary.hidden, false); assert.equal(f.summary.dataset.status, 'warning');
  assert.equal(f.referenceLabel.textContent, '登记面积'); assert.equal(f.reference.textContent, '100 km²');
  assert.match(f.warning.textContent, /站点汇水面积与登记面积相差超过 10%/);
  assert.match(f.warning.textContent, /核对站点位置和登记面积/); assert.doesNotMatch(f.warning.textContent, /参考面积/);
  f.controller.render({...report, reference_area_comparison: {...report.reference_area_comparison, status: 'consistent', relative_difference: .1}});
  assert.equal(f.summary.hidden, false); assert.equal(f.warning.hidden, true);
  f.controller.render({...report, grdc_registered_area_km2: null});
  assert.equal(f.summary.hidden, true);
  f.controller.render({...report, reference_area_comparison: comparison('warning', .25).reference_area_comparison});
  assert.equal(f.summary.hidden, true);
  f.controller.render(comparison('consistent', .05));
  assert.equal(f.referenceLabel.textContent, '参考面积'); assert.equal(f.warning.hidden, true);
});
