import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { Terrain, parseSector } from '#core';

const sector = parseSector(JSON.parse(readFileSync(new URL('../../../assets-src/sectors/parliament-street.json', import.meta.url), 'utf8')));
const terrain = new Terrain(sector);

test('cada monumento está sobre una isleta o la acera', () => {
  assert.equal(sector.monuments.length, 29);
  for (const { id, at } of sector.monuments) {
    assert.ok(terrain.onPavement(...at), id);
    assert.ok(terrain.kerbDistance(...at) > (id === 'cambridge' ? 1.1 : id === 'naval' ? 0.5 : 1.5), // la isleta de Overture es más estrecha que la real; la fuente hace esquina con la arena de la explanada
      `${id}: demasiado cerca del bordillo`);
  }
});

test('ningún carril atraviesa una isleta', () => {
  for (const lane of sector.lanes) for (const [i, [bx, bz]] of lane.points.entries()) {
    const [ax, az] = lane.points[Math.max(0, i - 1)]!;
    for (let t = 0; t <= 1; t += 0.1) {
      const [x, z] = [ax + (bx - ax) * t, az + (bz - az) * t];
      const [x0, z0, x1, z1] = sector.bounds;
      if (x < x0 || x > x1 || z < z0 || z > z1) continue;
      assert.ok(!terrain.onPavement(x, z), `${lane.id} pisa la acera en (${x.toFixed(1)}, ${z.toFixed(1)})`);
    }
  }
});

test('los monumentos con modelo propio no se dibujan además como edificio corriente', () => {
  const own = new Set(sector.landmarks.map((l) => l.id));
  for (const id of ['old-war-office', 'county-hall', 'st-thomas', 'st-thomas-modern', 'buckingham-palace', 'buckingham-ranges', 'victoria-memorial', 'admiralty', 'citadel']) assert.ok(own.has(id), id);
  assert.ok(sector.buildings.every((b) => !/^(2f30b3f5|38a99856|adbe5ea0|d711565b|d1032f3a|7f116f1b|235b1c38|a54c572d)/.test(b.id)));
  assert.deepEqual(sector.buildings.flatMap((b) => b.pending ?? []), []); // ninguno queda como volumen liso
});
