import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { Terrain, parseSector, type Phase } from '#core';
import { lightAt } from '../src/signals.ts';

const sector = parseSector(JSON.parse(readFileSync(new URL('../../../assets-src/sectors/parliament-street.json', import.meta.url), 'utf8')));
const terrain = new Terrain(sector);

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
