import assert from 'node:assert/strict';
import { test } from 'node:test';
import { bngToLocal, FixedClock, localToBng, Random, sectorAt } from '../src/index.ts';

/** Integra un movimiento amortiguado durante `seconds` a la frecuencia de imagen dada. */
function run(fps: number, seconds: number): { x: number; ticks: number } {
  const clock = new FixedClock({ step: 1 / 60, maxSteps: 8 });
  let x = 0;
  let v = 20;
  for (let f = 0; f < fps * seconds; f++) {
    clock.advance(1 / fps, (dt) => {
      v -= v * 0.5 * dt;
      x += v * dt;
    });
  }
  return { x, ticks: clock.ticks };
}

test('la simulación es idéntica a 30, 60 y 144 FPS', () => {
  const reference = run(60, 10);
  assert.equal(reference.ticks, 600);
  assert.deepEqual(run(30, 10), reference);
  assert.deepEqual(run(144, 10), reference);
});

test('un parón largo no ejecuta más pasos que el máximo y registra lo descartado', () => {
  const clock = new FixedClock({ step: 1 / 60, maxSteps: 5 });
  let steps = 0;
  const alpha = clock.advance(1, () => steps++);
  assert.equal(steps, 5);
  assert.ok(Math.abs(clock.dropped - 55 / 60) < 1e-6);
  assert.ok(alpha >= 0 && alpha < 1);
});

test('tiempos no válidos no avanzan el reloj', () => {
  const clock = new FixedClock({ step: 1 / 60, maxSteps: 5 });
  for (const bad of [Number.NaN, -1, Number.POSITIVE_INFINITY]) clock.advance(bad, () => assert.fail());
  assert.throws(() => new FixedClock({ step: 0, maxSteps: 1 }), RangeError);
});

test('el aleatorio se repite con la misma semilla y queda en [0, 1)', () => {
  const a = new Random(24);
  const b = new Random(24);
  for (let i = 0; i < 1000; i++) {
    const value = a.next();
    assert.equal(value, b.next());
    assert.ok(value >= 0 && value < 1);
  }
  assert.notEqual(new Random(24).next(), new Random(29).next());
});

test('coordenadas: ida y vuelta, norte hacia -Z y sectores negativos', () => {
  const p = bngToLocal(529_003, 177_919.3);
  const back = localToBng(p);
  assert.ok(Math.abs(back.easting - 529_003) < 1e-9 && Math.abs(back.northing - 177_919.3) < 1e-9);
  assert.ok(bngToLocal(530_000, 180_100).z < 0);
  assert.deepEqual(sectorAt({ x: -1, z: 0 }), { i: -1, j: 0 });
  assert.deepEqual(sectorAt({ x: 256, z: 255.9 }), { i: 1, j: 0 });
});
