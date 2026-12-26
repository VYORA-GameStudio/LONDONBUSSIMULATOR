import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { Terrain, parseSector } from '#core';

const sector = parseSector(JSON.parse(readFileSync(new URL('../../../assets-src/sectors/parliament-street.json', import.meta.url), 'utf8')));
const terrain = new Terrain(sector);

/** Si un punto cae dentro de un muro. */
const closed = ([x, z]: readonly [number, number]) => sector.solids.some((ring) => {
  let hit = false;
  for (const [i, [ax, az]] of ring.entries()) {
    const [bx, bz] = ring[(i + 1) % ring.length]!;
    if ((az > z) !== (bz > z) && x < ((bx - ax) * (z - az)) / (bz - az) + ax) hit = !hit;
  }
  return hit;
});

test('cada monumento está sobre una isleta o la acera', () => {
  assert.equal(sector.monuments.length, 33);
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
  for (const id of ['old-war-office', 'county-hall', 'st-thomas', 'st-thomas-modern', 'buckingham-palace', 'buckingham-ranges', 'victoria-memorial', 'admiralty', 'citadel', 'admiralty-arch', 'admiralty-house', 'nelsons-column', 'trafalgar-square', 'national-gallery', 'st-martin', 'canada-house', 'south-africa-house', 'dover-house']) assert.ok(own.has(id), id);
  assert.ok(sector.buildings.every((b) => !/^(2f30b3f5|38a99856|adbe5ea0|d711565b|d1032f3a|7f116f1b|235b1c38|a54c572d|595ee7bb|eeb77dd5|f06a7b26|5706f8cd|1ffa65a7|30384bd6|22a4d794|42c71e34|ae0b967e|2a75065b|06df4ffa|34f9744d|ecfaf79d)/.test(b.id)));
  assert.deepEqual(sector.buildings.flatMap((b) => b.pending ?? []), []); // ninguno queda como volumen liso
});

test('se pasa por debajo de Admiralty Arch salvo por la verja central, y no a través de sus muros', () => {
  const at = (x: number, y: number) => [-32.02 + x * 0.57761 + y * 0.81631, 1000 - (1302.4 - x * 0.81631 + y * 0.57761)] as const;
  const ways = [[-12.7, -3.5, -13.1, 11.2], [-7.35, -1.1, -7.36, 9.95], [7.35, -1.1, 7.11, 12.7], [12.7, -3.5, 12, 16]] as const; // de fachada a fachada
  for (const [ax, ay, bx, by] of ways) for (let t = 0; t <= 1; t += 0.05) assert.ok(!closed(at(ax + (bx - ax) * t, ay + (by - ay) * t)), `cerrado en ${ax}, ${t}`);
  assert.ok(closed(at(0, 4.2)), 'la verja central se atraviesa');
  for (const y of [1, 8]) assert.ok(!closed(at(0, y)), `arco central cerrado en ${y}`);
  for (const x of [-3.7, 3.7, -20, 20]) assert.ok(closed(at(x, 5)), `abierto en ${x}`);
  for (const x of [-7.4, 0, 7.4]) assert.ok(!terrain.onPavement(...at(x, 5)), `sin calzada en ${x}`);
});

test('se pasa bajo el pórtico de Dover House y no a través de sus columnas ni de la tapia', () => {
  const at = (x: number, y: number) => [123.4 - x * 0.13891 - y * 0.9903, -10.51 - x * 0.9903 + y * 0.13891] as const;
  for (let y = -6; y < -0.6; y += 0.2) assert.ok(!closed(at(22.24, y)), `cerrado en ${y}`);
  for (const i of [-1.5, -0.5, 0.5, 1.5]) assert.ok(closed(at(22.24 + i * 2.65, -3.66)), `columna ${i}`);
  assert.ok(closed(at(20, 45.1)), 'la tapia se atraviesa');
});

test('en Trafalgar Square se baja al recinto y se sube a la terraza por sus tres escalinatas', () => {
  const at = (u: number, v: number) => [19 + u * 0.96145 - v * 0.27498, 1000 - (1419.5 + u * 0.27498 + v * 0.96145)] as const;
  const walk = (path: readonly (readonly [number, number])[], from: number, to: number) => {
    let last = NaN;
    for (const [i, [u, v]] of path.entries()) {
      const [pu, pv] = path[Math.max(0, i - 1)]!;
      for (let t = i ? 0 : 1; t <= 1; t += 0.05) {
        const p = at(pu + (u - pu) * t, pv + (v - pv) * t);
        assert.ok(!closed(p), `muro en ${u}, ${v}`);
        const h = terrain.height(...p);
        if (Number.isNaN(last)) assert.ok(Math.abs(h - from) < 0.4, `arranca a ${h}`);
        else assert.ok(Math.abs(h - last) < 0.6, `escalón de ${h - last} hacia ${u}, ${v}`);
        last = h;
      }
    }
    assert.ok(Math.abs(last - to) < 0.5, `termina a ${last}`);
  };
  walk([[0, 14], [0, 58], [0, 74]], 9.4, 12.3);
  walk([[-46, 50], [-46.5, 64.5], [-38, 67]], 9.5, 12.3);
  walk([[46, 50], [46.5, 64.5], [38, 67]], 9.5, 12.3);
  for (const [u, v] of [[0, 0], [-51.8, 40], [-25, 61.3], [-40.8, 59]] as const) assert.ok(closed(at(u, v)), `sin muro en ${u}, ${v}`);
  for (const u of [-25, 25.5]) assert.ok(closed(at(u, 40)), 'no se anda sobre el agua de las fuentes');
});

test('Grand Buildings y Trafalgar Buildings no se atraviesan y se rodea la torre por la acera', () => {
  for (const p of [[110, -402], [140, -385], [183, -371], [92, -354], [76, -353]] as const) assert.ok(closed(p), `se atraviesa en ${p}`);
  for (let a = 275; a <= 420; a += 5) {
    const p = [182.94 + 10 * Math.cos((a * Math.PI) / 180), -370.68 - 10 * Math.sin((a * Math.PI) / 180)] as const;
    assert.ok(!closed(p), `cerrado a ${a} grados`);
  }
});

test('las distancias entre monumentos son las reales', () => {
  // geodésicas sobre WGS84 entre las coordenadas de cada punto
  const at = (id: string) => (sector.landmarks.find((q) => q.id === id) ?? sector.monuments.find((q) => q.id === id))!.at;
  for (const [a, b, metres] of [['nelsons-column', 'elizabeth-tower', 818.8], ['nelsons-column', 'cenotaph', 580.3], ['cenotaph', 'elizabeth-tower', 242.8], ['elizabeth-tower', 'london-eye', 447.8]] as const) {
    const [p, q] = [at(a), at(b)];
    assert.ok(Math.abs(Math.hypot(p[0] - q[0], p[1] - q[1]) - metres) < 0.5, `${a} - ${b}`);
  }
});
