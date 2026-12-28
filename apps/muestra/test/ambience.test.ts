import assert from 'node:assert/strict';
import { test } from 'node:test';
import { chimes, londonTime, mix } from '../src/ambience.ts';

test('campanas: los cuartos crecen y a la hora en punto se suman los golpes', () => {
  assert.equal(chimes(10, 7).length, 0);
  assert.deepEqual([15, 30, 45].map((m) => chimes(10, m).length), [4, 8, 12]);
  assert.equal(chimes(15, 0).filter((s) => s.hour).length, 3);
  assert.equal(chimes(0, 0).filter((s) => s.hour).length, 12);
});

test('ambiente: de noche hay menos ciudad y menos pájaros que de día', () => {
  for (const key of ['city', 'birds'] as const) assert.ok(mix(3)[key] < mix(8)[key] / 1.5, key);
  assert.ok(mix(3).night > 0.9 && mix(13).night < 0.1);
});

test('la hora es la de Londres, también en verano', () => {
  assert.equal(londonTime(new Date('2026-07-01T12:00:00Z')).hour, 13);
  assert.equal(londonTime(new Date('2026-12-01T12:00:00Z')).hour, 12);
});
