import assert from 'node:assert/strict';
import { test } from 'node:test';
import { planStream } from '#core';

const item = (distance: number, held = false, use = 80) => ({ distance, use, ahead: 70, held });

test('pide lo cercano, empezando por lo que más falta hace', () => {
  assert.deepEqual(planStream([item(140), item(300), item(10), item(100, false, 150)]).load, [2, 3, 0]);
});

test('no pide lo que ya tiene y suelta lo que queda atrás', () => {
  assert.deepEqual(planStream([item(10, true), item(400, true)]), { load: [], drop: [1] });
});

test('andar por el límite no lo descarga una y otra vez', () => {
  let held = false;
  let loads = 0;
  for (let i = 0; i < 200; i++) {
    const { load, drop } = planStream([item(150 + Math.sin(i) * 25, held)]);
    if (load.length) (held = true), loads++;
    if (drop.length) held = false;
  }
  assert.equal(loads, 1);
});
