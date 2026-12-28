import assert from 'node:assert/strict';
import { test } from 'node:test';
import { type Bounds, Horizon, type OccluderData } from '#core';

/** Un muro macizo de 20 m de alto, 60 de ancho y 10 de fondo, a 40 m al este del origen. */
function wall(): OccluderData {
  const [columns, rows, cell] = [200, 200, 2];
  const heights = Array.from({ length: columns * rows }, (_, i) => {
    const [x, z] = [(i % columns) * cell - 200, Math.floor(i / columns) * cell - 200];
    return x >= 40 && x < 50 && Math.abs(z + 1) < 30 ? 40 : 0;
  });
  return { source: '', x: -200, z: -200, cell, columns, rows, runs: heights.flatMap((h) => [1, h]) };
}
const box = (x: number, z: number, size: number, top: number): Bounds => ({ min: { x: x - size, y: 0, z: z - size }, max: { x: x + size, y: top, z: z + size } });
const from = (x: number, y: number, z: number): Horizon => {
  const horizon = new Horizon(wall());
  assert.ok(horizon.look(x, y, z));
  return horizon;
};

test('desde la calle, un edificio alto tapa lo que queda detrás y nada más', () => {
  const horizon = from(0, 1.7, 0);
  assert.ok(horizon.hides(box(100, 0, 10, 15)));
  assert.ok(!horizon.hides(box(100, 0, 10, 60)), 'asoma por encima');
  assert.ok(!horizon.hides(box(100, 75, 10, 15)), 'asoma por un lado');
  assert.ok(!horizon.hides(box(-100, 0, 10, 15)), 'está a la espalda');
  assert.ok(!horizon.hides(box(30, 0, 4, 5)), 'está delante');
  assert.ok(!horizon.hides(box(55, 0, 4, 5)), 'pegado al muro: puede ser su propio pórtico');
});

test('desde el aire solo tapa lo que está a su sombra', () => {
  const horizon = from(0, 60, 0);
  assert.ok(horizon.hides(box(67, 0, 2, 3)));
  assert.ok(!horizon.hides(box(130, 0, 10, 15)));
});

test('metido en un edificio, ese no tapa la calle', () => assert.ok(!from(46, 1.7, 0).hides(box(100, 0, 10, 15))));

test('quieto no vuelve a mirar; al moverse, sí', () => {
  const horizon = from(0, 1.7, 0);
  assert.ok(!horizon.look(0.1, 1.7, 0));
  assert.ok(!horizon.look(0.7, 1.7, 0, 0.8), 'en marcha basta con mirar cada menos');
  assert.ok(horizon.look(1, 1.7, 0));
});

test('unas alturas a medias se rechazan', () => assert.throws(() => new Horizon({ ...wall(), runs: [10, 0] })));
