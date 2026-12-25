import assert from 'node:assert/strict';
import { test } from 'node:test';
import { nearestFree } from '../src/walker.ts';

test('al dejar de volar se cae en el punto libre más cercano', () => {
  const block = (x: number, z: number): boolean => Math.abs(x) < 20 && Math.abs(z) < 50;
  assert.deepEqual(nearestFree(30, 0, block), [30, 0]);
  const [x, z] = nearestFree(12, 0, block);
  assert.ok(!block(x, z) && Math.hypot(x - 12, z) < 10, `${x}, ${z}`);
  assert.deepEqual(nearestFree(5, 5, () => true, 10), [5, 5]);
});
