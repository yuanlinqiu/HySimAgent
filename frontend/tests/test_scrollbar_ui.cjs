const assert = require('node:assert/strict');
const test = require('node:test');
const {scrollbarMetrics} = require('../public/scrollbar.js');

test('no overflow or a hidden panel does not produce a draggable scrollbar', () => {
  assert.equal(scrollbarMetrics(300, 300, 280).visible, false);
  assert.equal(scrollbarMetrics(300, 200, 280).range, 0);
  assert.equal(scrollbarMetrics(0, 500, 0).visible, false);
});

test('thumb position reaches both ends even when its minimum size is active', () => {
  const first = scrollbarMetrics(300, 10000, 280, -30);
  const last = scrollbarMetrics(300, 10000, 280, 12000);
  assert.equal(first.height, 28);
  assert.equal(first.offset, 0);
  assert.equal(last.offset + last.height, 280);
  assert.equal(scrollbarMetrics(300, 10000, 280, 4850).offset, last.travel / 2);
});

test('short tracks cannot produce a thumb or travel outside the track', () => {
  const metrics = scrollbarMetrics(10, 100, 20, 90);
  assert.equal(metrics.height, 20);
  assert.equal(metrics.travel, 0);
  assert.equal(metrics.offset, 0);
});
