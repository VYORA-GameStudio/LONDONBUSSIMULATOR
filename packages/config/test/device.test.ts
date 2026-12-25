import assert from 'node:assert/strict';
import { test } from 'node:test';
import { allowedQuality, isMobile, nextScale } from '#config';

test('el móvil solo admite calidad media; el PC, las tres', () => {
  for (const asked of ['low', 'medium', 'high', 'otra', null]) assert.equal(allowedQuality(true, asked), 'medium');
  assert.deepEqual(['low', 'medium', 'high', 'otra', null].map((q) => allowedQuality(false, q)), ['low', 'medium', 'high', 'medium', 'medium']);
});

test('un portátil táctil con ratón sigue siendo un PC', () => {
  assert.equal(isMobile({ coarse: true, hover: false }), true);
  assert.equal(isMobile({ coarse: true, hover: true }), false);
  assert.equal(isMobile({ coarse: false, hover: true }), false);
  assert.equal(isMobile({ coarse: false, hover: true, forced: '1' }), true);
  assert.equal(isMobile({ coarse: true, hover: false, forced: '0' }), false);
});

test('la resolución del móvil baja, se recupera y no sale de sus límites', () => {
  let scale = 1;
  for (let i = 0; i < 20; i++) scale = nextScale(scale, 15);
  assert.equal(scale, 0.6);
  assert.equal(nextScale(scale, 40), 0.6);
  for (let i = 0; i < 20; i++) scale = nextScale(scale, 60);
  assert.equal(scale, 1);
});
