import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { measureBus, TOLERANCE_MM, wheelContact } from '../bus.ts';
import { Glb } from '../glb.ts';

const file = (p: string): string => fileURLToPath(new URL(`../../../assets-src/buses/${p}/exterior.glb`, import.meta.url));
const WHEELS = ['wheel_FL', 'wheel_FR', 'wheel_RL', 'wheel_RR'];

for (const level of ['player', 'lod1']) {
  const path = file(level);

  test(`autobús ${level}: cotas oficiales con ±${TOLERANCE_MM} mm`, () => {
    assert.ok(existsSync(path), `no existe ${path}`);
    for (const m of measureBus(path)) {
      assert.ok(Math.abs(m.error) <= TOLERANCE_MM, `${m.name}: ${m.model} mm frente a ${m.official} mm`);
    }
  });

  test(`autobús ${level}: origen, orientación y ruedas en el suelo`, () => {
    for (const [wheel, mm] of Object.entries(wheelContact(path))) assert.ok(Math.abs(mm) <= 2, `${wheel} a ${mm} mm del suelo`);
    const g = new Glb(path);
    const front = g.origin('wheel_FL');
    assert.ok(Math.abs(g.origin('wheel_RL')[2]) < 0.001, 'el origen no está bajo el eje trasero');
    assert.ok(front[2] < 0, 'el morro debe mirar a −Z');
    assert.ok(front[0] < 0, 'FL es el lado de la acera: −X');
  });

  test(`autobús ${level}: cada rueda gira sobre su centro`, () => {
    const g = new Glb(path);
    for (const wheel of WHEELS) {
      const o = g.origin(wheel);
      const b = g.box([wheel]);
      for (const k of [1, 2] as const) assert.ok(Math.abs((b.min[k] + b.max[k]) / 2 - o[k]) < 0.003, `${wheel}: pivote descentrado`);
    }
  });
}

test('autobús: las puertas tienen el pivote en un canto de la hoja', () => {
  const g = new Glb(file('player'));
  for (const door of ['door_front_a', 'door_front_b', 'door_middle_a', 'door_middle_b', 'door_rear_a', 'door_rear_b']) {
    const o = g.origin(door);
    const b = g.box([door]);
    const edge = Math.min(...([0, 2] as const).flatMap((k) => [Math.abs(b.min[k] - o[k]), Math.abs(b.max[k] - o[k])]));
    assert.ok(edge < 0.03, `${door}: pivote a ${edge.toFixed(3)} m del canto`);
  }
});
