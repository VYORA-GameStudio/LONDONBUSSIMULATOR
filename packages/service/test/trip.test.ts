import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { Path } from '#core';
import { type Call, type Service, Trip } from '../src/index.ts';

const root = new URL('../../../assets-src/', import.meta.url);
const { services } = JSON.parse(readFileSync(new URL('service/lines.json', root), 'utf8')) as { services: Service[] };
const voices = JSON.parse(readFileSync(new URL('service/voz.json', root), 'utf8')) as Record<string, Record<string, [number, number]>>;
const find = (line: string, way: string): Service => services.find((s) => s.line === line && s.way === way)!;

/** Recorre el trazado y abre las puertas en cada parada que toca. */
function drive(service: Service, from: number, stopping: boolean): { calls: Call[]; trip: Trip } {
  const path = new Path(service.path!.points);
  const trip = new Trip(service, ...path.at(from));
  const calls: Call[] = [];
  for (let s = from; s < path.length; s += 2) {
    const [x, z] = path.at(s);
    calls.push(...trip.update(x, z, false));
    if (stopping && trip.stop && Math.abs(trip.along - trip.stop.along) < 3) {
      const [sx, sz] = trip.stop.at;
      calls.push(...trip.update(sx, sz, true), ...trip.update(sx, sz, false));
    }
  }
  return { calls, trip };
}

test('están las cuatro líneas en los dos sentidos, y cada aviso tiene su voz', () => {
  assert.equal(services.length, 8);
  for (const { line, way, stops } of services) {
    assert.ok(voices[line]![`hacia-${way}`]);
    for (const { name } of stops) assert.ok(voices[line]![name], `${line}: sin voz para ${name}`);
    for (let i = 1; i < stops.length; i++) assert.ok(stops[i]!.along > stops[i - 1]!.along, `${line} ${way}: ${stops[i]!.name} fuera de orden`);
  }
  assert.equal(find('17', 'outbound').path, null); // la 17 no pasa por la zona
});

test('la 24 anuncia cada parada una vez, en orden, y la atiende', () => {
  const { calls, trip } = drive(find('24', 'outbound'), 0, true);
  const names = calls.flatMap((c) => (c.kind === 'siguiente' ? [c.stop] : []));
  assert.deepEqual(names, trip.stops.map((s) => s.name));
  assert.equal(calls.filter((c) => c.kind === 'llegada').length, trip.stops.length);
  assert.equal(trip.served, trip.stops.length);
  assert.equal(calls.at(-1)!.kind, 'fin');
});

test('si no se para, la parada se da por pasada y toca la siguiente', () => {
  const { calls, trip } = drive(find('24', 'inbound'), 0, false);
  assert.equal(trip.served, 0);
  assert.deepEqual(calls.flatMap((c) => (c.kind === 'siguiente' ? [c.stop] : [])), trip.stops.map((s) => s.name));
});

test('la 29 termina en Trafalgar Square', () => {
  const trip = new Trip(find('29', 'outbound'), 78, -560);
  assert.ok(trip.terminus && /^Trafalgar/.test(trip.stop!.name));
});

test('desde el Big Ben, la 24 hacia el norte empieza en Parliament Square', () => {
  const trip = new Trip(find('24', 'outbound'), 200, 335);
  assert.equal(trip.stop!.name, 'Westminster Station / Parliament Square');
});
