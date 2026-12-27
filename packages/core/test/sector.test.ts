import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { Path, SECTOR_FORMAT, Terrain, contains, parseSector, type Point2 } from '#core';

const raw = JSON.parse(readFileSync(new URL('../../../assets-src/sectors/parliament-street.json', import.meta.url), 'utf8')) as Record<string, unknown>;
const sector = parseSector(raw);
const terrain = new Terrain(sector);

test('un sector con otro formato, sin vía o con carriles rotos se rechaza', () => {
  assert.throws(() => parseSector({ ...raw, format: SECTOR_FORMAT + 1 }), /formato/);
  assert.throws(() => parseSector({ ...raw, lanes: [] }), /lanes/);
  assert.throws(() => parseSector({ ...raw, lanes: [{ ...sector.lanes[0], left: 'X9' }] }), /X9/);
  assert.throws(() => parseSector({ ...raw, ground: { ...sector.ground, heights: [1] } }), /terreno/);
  assert.throws(() => parseSector(null), /objeto/);
});

test('se circula por la izquierda', () => {
  const axisX = (z: number): number => new Path(sector.axis).at(new Path(sector.axis).crossingZ(z)!)[0];
  for (const lane of sector.lanes) {
    const path = new Path(lane.points);
    const s = path.length / 2;
    const [x, z] = path.at(s);
    const north = path.at(s + 1)[1] < z;
    assert.equal(x < axisX(z), north, `carril ${lane.id}`); // hacia el norte, la izquierda es el oeste
  }
});

test('el autobús cabe en sus carriles sin pisar ninguna acera ni isleta', () => {
  const half = 2.52 / 2;
  for (const id of ['N0', 'S0']) {
    const path = new Path(sector.lanes.find((l) => l.id === id)!.points);
    for (let s = 2.621; s < path.length - 8.7; s += 0.5) {
      const rear = path.at(s);
      const front = path.at(s + 6);
      const [ux, uz] = [(front[0] - rear[0]) / 6, (front[1] - rear[1]) / 6];
      for (let along = -2.621; along <= 8.611; along += 0.7) {
        for (const side of [-half, half]) {
          const [x, z] = [rear[0] + ux * along - uz * side, rear[1] + uz * along + ux * side];
          assert.ok(!terrain.onPavement(x, z), `${id}: invade la acera en (${x.toFixed(1)}, ${z.toFixed(1)})`);
        }
      }
    }
  }
});

test('el suelo no tiene escalones de más de 2 cm fuera de los bordillos', () => {
  for (let x = 140; x < 180; x += 1.3) {
    for (let z = 70; z < 330; z += 3.7) {
      if (terrain.kerbDistance(x, z) < 0.3) continue;
      const step = Math.abs(terrain.height(x + 0.1, z) - terrain.height(x, z));
      assert.ok(step < 0.02, `escalón de ${step.toFixed(3)} m en (${x}, ${z})`);
    }
  }
});

test('el río corta el paso y el puente lo salva', () => {
  const [[ax, az], [bx, bz]] = sector.bridge;
  const [x, z] = [(ax + bx) / 2, (az + bz) / 2];
  const river = sector.water.find((w) => w.kind === 'river')!;
  assert.ok(terrain.onWater(x, z - 60), 'al norte del puente hay agua');
  assert.ok(!terrain.onWater(x, z), 'el tablero se pisa');
  assert.ok(!terrain.onWater(160, 200), 'la calle está seca');
  assert.ok(terrain.height(x, z) > river.level + 6, 'el tablero va por encima del agua');
});

test('se llega andando de Parliament Square al puente por suelo continuo', () => {
  for (let x = 200; x < 590; x += 1) {
    const z = 336 + (x - 341) / 50;
    assert.ok(!terrain.onWater(x, z), `agua en x=${x}`);
    if (terrain.kerbDistance(x, z) > 1 && terrain.kerbDistance(x + 1, z) > 1) assert.ok(Math.abs(terrain.height(x + 1, z) - terrain.height(x, z)) < 0.12, `escalón en x=${x}`);
  }
});

test('ningún árbol ni farola cae en el agua o en la calzada nueva', () => {
  const kinds = new Set(['arbol', 'farola']);
  for (const { kind, at: [x, z] } of sector.props) if (kinds.has(kind)) assert.ok(!terrain.onWater(x, z), `${kind} en el agua (${x}, ${z})`);
  for (const { kind, at: [x, z], origin } of sector.props) if (kind === 'farola' && origin === 'estimado') assert.ok(terrain.onPavement(x, z), `farola en la calzada (${x}, ${z})`);
});

test('la calzada llega libre de Bridge Street al otro lado del puente', () => {
  const [[ax, az], [bx, bz]] = sector.bridge;
  for (let x = 336; x < bx; x += 0.5) {
    const z = az + ((x - ax) * (bz - az)) / (bx - ax);
    for (const side of [-3, 0, 3]) assert.ok(!terrain.onPavement(x, z + side), `acera en la calzada (${x}, ${(z + side).toFixed(1)})`);
  }
  for (const { kind, at: [x, z] } of sector.props) if (kind === 'delfin') assert.ok(Math.abs(x - ax) > 30 || Math.abs(z - az) > 11, `farola del pretil en la boca del puente (${x}, ${z})`);
});

test('las marcas viales tienen recorrido y ninguna cae en el agua', () => {
  for (const { kind, line } of sector.marks) {
    assert.ok(line.length > 1, kind);
    for (const [x, z] of line) assert.ok(!terrain.onWater(x, z), `${kind} en el agua (${x}, ${z})`);
  }
});

test('Path y contains', () => {
  const path = new Path([[0, 0], [3, 4], [3, 10]]);
  assert.equal(path.length, 11);
  assert.deepEqual(path.at(5), [3, 4]);
  assert.deepEqual(path.at(99), [3, 10]);
  assert.equal(path.crossingZ(7), 8);
  assert.equal(path.crossingZ(50), null);
  assert.ok(contains([[0, 0], [2, 0], [2, 2], [0, 2]], 1, 1));
  assert.ok(!contains([[0, 0], [2, 0], [2, 2], [0, 2]], 3, 1));
});

test('se cruza Horse Guards a pie, de Whitehall a la explanada', () => {
  const [[ax, az], [bx, bz]] = [[96, -94.2], [54, -84.4]] as const;
  for (let t = 0; t <= 1; t += 0.01) {
    const [x, z] = [ax + (bx - ax) * t, az + (bz - az) * t];
    for (const side of [-0.8, 0, 0.8]) assert.ok(!sector.solids.some((s) => contains(s, x, z + side)), `muro en (${x.toFixed(1)}, ${(z + side).toFixed(1)})`);
  }
});

test('el terraplén y la galería de Duck Island se cruzan a pie, sin escalones', () => {
  const routes = [[[-93, 100.5], [-101.5, 97.3], [-106.5, 95.7], [-112.9, 94.6], [-117.7, 94.3], [-121, 94.5], [-129, 96.5]], [[-113.78, 112.1], [-115.77, 115.1], [-120.9, 111.7]]] as const;
  for (const route of routes) {
    let wet = 0;
    let last: number | undefined;
    for (let i = 0; i < route.length - 1; i++) for (let t = 0; t < 1; t += 0.02) {
      const [x, z] = [route[i]![0] + (route[i + 1]![0] - route[i]![0]) * t, route[i]![1] + (route[i + 1]![1] - route[i]![1]) * t];
      assert.ok(!terrain.onWater(x, z), `agua en (${x.toFixed(1)}, ${z.toFixed(1)})`);
      assert.ok(!sector.solids.some((s) => contains(s, x, z)), `muro en (${x.toFixed(1)}, ${z.toFixed(1)})`);
      const h = terrain.height(x, z);
      if (last !== undefined) assert.ok(Math.abs(h - last) < 0.2, `escalón de ${(h - last).toFixed(2)} en (${x.toFixed(1)}, ${z.toFixed(1)})`);
      last = h;
      if (sector.water.some((w) => contains(w.outline, x, z))) wet++;
    }
    assert.ok(route === routes[0] ? wet === 0 : wet > 5, 'el terraplén es tierra y la galería va sobre el canal');
  }
});

test('el Blue Bridge se cruza a pie sobre el agua, sin escalones y sin salirse de la zona', () => {
  const deck = sector.decks.find((d) => d.levels.length > 1)!;
  const [[ax, az], [bx, bz]] = deck.axis;
  let last: number | undefined;
  let wet = 0;
  for (let t = -0.08; t <= 1.08; t += 0.004) {
    const [x, z] = [ax + (bx - ax) * t, az + (bz - az) * t];
    assert.ok(!terrain.onWater(x, z) && contains(sector.outline, x, z) && x > sector.bounds[0], `cortado en (${x.toFixed(1)}, ${z.toFixed(1)})`);
    const h = terrain.height(x, z);
    if (last !== undefined) assert.ok(Math.abs(h - last) < 0.1, `escalón de ${(h - last).toFixed(2)} en t=${t.toFixed(3)}`);
    last = h;
    if (sector.water.some((w) => contains(w.outline, x, z))) wet++;
  }
  assert.ok(wet > 180, 'la mayor parte del recorrido va sobre el lago');
});

test('el Victoria Memorial se sube por sus dos escalinatas y la verja cierra la explanada del palacio', () => {
  const [cx, cz] = sector.landmarks.find((l) => l.id === 'victoria-memorial')!.at;
  const solid = (x: number, z: number): boolean => sector.solids.some((s) => contains(s, x, z));
  for (const side of [1, -1]) { // hacia The Mall y hacia el palacio
    let last: number | undefined;
    for (let r = 32; r > 9; r -= 0.1) {
      const [x, z] = [cx + side * 0.8198 * r, cz - side * 0.5727 * r];
      assert.ok(!terrain.onWater(x, z) && !solid(x, z), `cortado a ${r.toFixed(1)} m`);
      const h = terrain.height(x, z);
      if (last !== undefined) assert.ok(Math.abs(h - last) < 0.2, `escalón de ${(h - last).toFixed(2)} a ${r.toFixed(1)} m`);
      last = h;
    }
    assert.ok(Math.abs(last! - 7.6) < 0.05, 'la plataforma queda a la cota del LiDAR');
  }
  assert.ok(solid(cx, cz), 'el pilón no se atraviesa');
  assert.equal(sector.water.filter((w) => w.kind === 'basin' && !w.clear).length, 2);
  assert.equal(sector.water.filter((w) => w.clear).length, 2, 'fuentes de Trafalgar Square');
  const [px, pz] = sector.landmarks.find((l) => l.id === 'buckingham-palace')!.at;
  const forecourt: Point2 = [px - 0.5727 * 54 + 0.8198 * 20, pz - 0.8198 * 54 - 0.5727 * 20];
  assert.ok(solid(...forecourt), 'no se entra en la explanada');
});

test('las pasarelas Golden Jubilee se cruzan de orilla a orilla con sus escaleras, y por debajo se sigue andando por la calle', () => {
  const long = sector.decks.filter(({ axis: [a, b], levels }) => levels.length === 1 && Math.hypot(b[0] - a[0], b[1] - a[1]) > 200);
  const stairs = sector.decks.filter(({ levels }) => levels[0]! < 6 && levels.at(-1) === long[0]!.levels[0]);
  assert.deepEqual([long.length, stairs.length], [2, 4]);
  const solid = (x: number, z: number): boolean => sector.solids.some((s) => contains(s, x, z)) || sector.buildings.some((b) => contains(b.outline, x, z));
  for (const { axis: [a, b], levels: [level] } of long) {
    const ends = stairs.filter(({ axis: [, top] }) => Math.min(Math.hypot(top[0] - a[0], top[1] - a[1]), Math.hypot(top[0] - b[0], top[1] - b[1])) < 9);
    assert.equal(ends.length, 2, 'una escalera en cada orilla');
    const [from, to] = [...ends].sort((p, q) => p.axis[0][0] - q.axis[0][0]).map((d) => d.axis);
    // de la acera a la otra orilla, siguiendo el eje
    const route = [from![0], from![1], nearest(a, b, from![1]), nearest(a, b, to![1]), to![1], to![0]];
    let feet = terrain.height(from![0][0], from![0][1], 6);
    let wet = 0;
    for (let i = 0; i < route.length - 1; i++) for (let t = 0; t < 1; t += 0.002) {
      const [x, z] = [route[i]![0] + (route[i + 1]![0] - route[i]![0]) * t, route[i]![1] + (route[i + 1]![1] - route[i]![1]) * t];
      const h = terrain.height(x, z, feet);
      assert.ok(Math.abs(h - feet) < 0.45, `escalón de ${(h - feet).toFixed(2)} en (${x.toFixed(1)}, ${z.toFixed(1)})`);
      assert.ok(!terrain.onWater(x, z, h) && contains(sector.outline, x, z), `cortado en (${x.toFixed(1)}, ${z.toFixed(1)})`);
      feet = h;
      if (h === level && sector.water.some((w) => contains(w.outline, x, z))) wet++;
    }
    assert.ok(wet > 200, 'casi todo el recorrido va sobre el río');
    // al pie, la acera enlaza con el primer peldaño
    for (const [foot, top] of [from!, to!]) {
      const run = Math.hypot(foot[0] - top[0], foot[1] - top[1]);
      const [x, z] = [foot[0] + ((foot[0] - top[0]) / run) * 0.8, foot[1] + ((foot[1] - top[1]) / run) * 0.8];
      assert.ok(Math.abs(terrain.height(x, z) - terrain.height(...foot)) < 0.45 && !solid(x, z), `pie de escalera en (${x.toFixed(1)}, ${z.toFixed(1)}): ${terrain.height(x, z)} y ${terrain.height(...foot)}`);
    }
    // bajo la pasarela, en el Embankment, se pisa la calle; y desde el agua no se sube
    const [ux, uz] = [(b[0] - a[0]) / Math.hypot(b[0] - a[0], b[1] - a[1]), (b[1] - a[1]) / Math.hypot(b[0] - a[0], b[1] - a[1])];
    const [x, z] = [a[0] + ux * 14, a[1] + uz * 14];
    assert.ok(terrain.height(x, z, 4.8) < 6 && terrain.height(x, z) === level && !terrain.low(x, z, 4.8) && terrain.aloft(x, z, level!));
    assert.ok(terrain.onWater(a[0] + ux * 120, a[1] + uz * 120, 4.8));
  }
});

function nearest([ax, az]: Point2, [bx, bz]: Point2, [x, z]: Point2): Point2 {
  const t = ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2);
  return [ax + (bx - ax) * t, az + (bz - az) * t];
}
