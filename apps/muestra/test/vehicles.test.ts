import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { Object3D } from 'three';
import { Path, Terrain, parseSector, type Phase } from '#core';
import { GuidedBus, lightAt } from '../src/vehicles.ts';

const sector = parseSector(JSON.parse(readFileSync(new URL('../../../assets-src/sectors/parliament-street.json', import.meta.url), 'utf8')));
const terrain = new Terrain(sector);
const axis = new Path(sector.axis);

for (const [lane, z] of [['N0', 244], ['S0', 200]] as const) {
  test(`${lane}: diez minutos por la izquierda, sin pisar la acera ni saltarse un rojo`, () => {
    const bus = new GuidedBus(new Object3D(), sector, terrain, lane, [0, z], 3);
    const { position, rotation } = bus.object;
    let stopped = 0;
    let laps = 0;
    let last = position.z;
    for (let t = 0; t < 600; t += 0.05) {
      const before = position.z;
      bus.update(0.05, t);
      if (t > 0 && Math.abs(position.z - before) > 20) laps++;
      if (bus.speed === 0) stopped++;
      const [sin, cos] = [Math.sin(rotation.y), Math.cos(rotation.y)];
      const nose = position.z - cos * 8.611;
      for (const along of [-2.621, 0, 3, 6, 8.611]) {
        for (const side of [-1.26, 1.26]) {
          const [x, zz] = [position.x - sin * along + cos * side, position.z - cos * along - sin * side];
          assert.ok(!terrain.onPavement(x, zz), `t=${t.toFixed(1)}: pisa la acera en (${x.toFixed(1)}, ${zz.toFixed(1)})`);
        }
      }
      const s = axis.crossingZ(position.z);
      if (s !== null) assert.equal(position.x < axis.at(s)[0], lane === 'N0', `t=${t.toFixed(1)}: lado contrario`);
      const line = lane === 'N0' ? 4.1 : -4.1;
      sector.crossings.forEach((c, i) => {
        const z = c.stops ? c.stops[lane === 'N0' ? 'N' : 'S'] : c.z + line;
        if (!c.stops && (position.x < c.x[0] || position.x > c.x[1]) || Math.abs(nose - last) > 2) return;
        const crossed = (last - z) * (nose - z) < 0;
        if (crossed) assert.notEqual(lightAt(i, t), 'rojo', `t=${t.toFixed(1)}: cruza en rojo el paso ${i}`);
      });
      last = nose;
    }
    assert.ok(laps >= 3 && stopped > 200, `vueltas ${laps}, detenido ${stopped}`);
  });
}

test('en un mismo cruce nunca coinciden movimientos que se cortan', () => {
  for (let t = 0; t < 88; t += 0.25) {
    const [main, side, walk, walkSide, walkAll] = [undefined, 'side', 'walk', 'walk-side', 'walk-all'].map((p) => lightAt(5, t, p as Phase | undefined));
    if (main !== 'rojo' && main !== 'rojo y ámbar') for (const other of [side, walk, walkAll]) assert.equal(other, 'rojo', `t=${t}`);
    if (side !== 'rojo') for (const other of [walkSide, walkAll]) assert.equal(other, 'rojo', `t=${t}`);
  }
  for (const phase of ['side', 'walk', 'walk-side', 'walk-all'] as const) assert.ok(Array.from({ length: 88 }, (_, t) => lightAt(5, t, phase)).includes('verde'), phase);
});

test('los báculos están en la acera o en un refugio y no invaden la calzada', () => {
  for (const s of sector.signals.filter((q) => q.crossing === 5)) assert.ok(terrain.onPavement(...s.at) && terrain.kerbDistance(...s.at) > 0.25, `${s.at}: ${terrain.kerbDistance(...s.at)}`);
});
