import assert from 'node:assert/strict';
import { test } from 'node:test';
import { stickVector } from '../src/stick.ts';

test('la palanca ignora el temblor del dedo y no pasa de uno', () => {
  assert.deepEqual(stickVector(4, 3, 56), [0, 0]);
  const [x, y] = stickVector(300, 400, 56);
  assert.ok(Math.abs(Math.hypot(x, y) - 1) < 1e-9 && Math.abs(x - 0.6) < 1e-9);
  const half = Math.hypot(...stickVector(0, 32, 56));
  assert.ok(half > 0.4 && half < 0.6, String(half));
});
