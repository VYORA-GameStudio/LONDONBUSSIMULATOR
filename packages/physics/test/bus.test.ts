import assert from 'node:assert/strict';
import { test } from 'node:test';
import { FixedClock } from '#core';
import { BUS, BusBody, type Controls, type Ground, MAX_STEER, Obstacles } from '../src/index.ts';

const FLAT: Ground = { height: () => 0, forbidden: () => false };
const IDLE: Controls = { steer: 0, throttle: 0, brake: 0, reverse: false, parked: false };
const STEP = 1 / 60;
const make = (ground: Ground = FLAT, obstacles = new Obstacles()): BusBody => new BusBody(ground, obstacles, 0, 0, 0);
const run = (bus: BusBody, seconds: number, controls: Partial<Controls>, each?: () => void): void => {
  for (let t = 0; t < seconds; t += STEP) bus.step(STEP, { ...IDLE, ...controls }), each?.();
};

test('el círculo de giro es el oficial', () => {
  const bus = make();
  run(bus, 4, { steer: 1 });
  let [far, x0, x1] = [0, Infinity, -Infinity];
  run(bus, 60, { steer: 1, throttle: 0.12, brake: bus.speed > 2 ? 0.2 : 0 }, () => {
    const [x] = bus.at(BUS.track, BUS.wheelbase);
    [x0, x1, far] = [Math.min(x0, x), Math.max(x1, x), Math.max(far, bus.speed)];
  });
  assert.ok(Math.abs(x1 - x0 - BUS.turningCircle) < BUS.turningCircle * 0.1, `${(x1 - x0).toFixed(1)} m a ${far.toFixed(1)} m/s`);
  assert.ok(MAX_STEER > 0.55 && MAX_STEER < 0.75);
});

test('acelera y frena como un autobús', () => {
  const bus = make();
  let time = 0;
  while (bus.speed < 13.4 && time < 60) run(bus, STEP, { throttle: 1 }), (time += STEP);
  assert.ok(time > 11 && time < 20, `de 0 a 30 mph en ${time.toFixed(1)} s`);
  const from = bus.pose.z;
  run(bus, 8, { brake: 1 });
  assert.equal(bus.speed, 0);
  const distance = from - bus.pose.z;
  assert.ok(distance > 15 && distance < 25, `para en ${distance.toFixed(1)} m`);
  const { z } = bus.pose;
  run(bus, 3, {});
  assert.equal(bus.pose.z, z); // y se queda quieto
});

test('suelta el acelerador y se va parando; marcha atrás va despacio', () => {
  const bus = make();
  run(bus, 10, { throttle: 1 });
  const { speed } = bus;
  run(bus, 5, {});
  assert.ok(bus.speed < speed - 1 && bus.speed > 0);
  run(bus, 20, { brake: 0.5 });
  run(bus, 15, { throttle: 1, reverse: true });
  assert.ok(bus.speed < -2 && bus.speed > -3);
});

test('con el freno de estacionamiento no se mueve, tampoco en cuesta', () => {
  const hill = make({ ...FLAT, height: (_, z) => -z * 0.06 });
  run(hill, 4, { parked: true, throttle: 1 });
  assert.equal(hill.speed, 0);
  run(hill, 4, {});
  assert.ok(hill.speed < 0, 'suelto, cae hacia atrás');
});

test('da igual a cuántos fotogramas por segundo se juegue', () => {
  const end = [30, 60, 144].map((fps) => {
    const bus = make();
    const clock = new FixedClock({ step: STEP, maxSteps: 8 });
    for (let i = 0; i < fps * 12; i++) clock.advance(1 / fps, (dt, tick) => bus.step(dt, { ...IDLE, throttle: 0.7, steer: Math.sin(tick / 90) * 0.4 }));
    return bus.pose;
  });
  for (const pose of end) assert.ok(Math.hypot(pose.x - end[0]!.x, pose.z - end[0]!.z) < 0.15);
});

test('no atraviesa un muro, venga como venga', () => {
  for (const angle of [0, 0.15, 0.5, 1, 1.4]) {
    const wall = new Obstacles().line([[-900, -60], [900, -60]]);
    const bus = make(FLAT, wall);
    bus.place(0, 0, angle);
    run(bus, 40, { throttle: 1 }, () => {
      for (const [right, ahead] of [[-BUS.half, BUS.front], [BUS.half, BUS.front], [-BUS.half, -BUS.rear], [BUS.half, -BUS.rear]] as const) assert.ok(bus.at(right, ahead)[1] > -60.15, `ángulo ${angle}`);
    });
    if (angle === 0) assert.ok(bus.speed < 0.5 && bus.jolts().hit > 5);
  }
});

test('un poste lo detiene de frente y el agua también', () => {
  const pole = make(FLAT, new Obstacles().post(0.5, -40, 0.15));
  run(pole, 20, { throttle: 1 });
  assert.ok(pole.pose.z > -40 + BUS.front && pole.speed < 0.5);
  const river = make({ ...FLAT, forbidden: (_, z) => z < -50 });
  run(river, 20, { throttle: 1 });
  assert.ok(river.at(0, BUS.front)[1] >= -50);
  run(river, 6, { throttle: 1, reverse: true });
  assert.ok(river.speed < -1, 'puede salir marcha atrás');
});

test('se inclina hacia fuera en las curvas y sube un bordillo sin saltar', () => {
  const bus = make();
  run(bus, 9, { throttle: 0.6 });
  run(bus, 2, { throttle: 0.3, steer: 0.25 });
  assert.ok(bus.pose.lean < -0.005 && bus.pose.lean > -0.09, `${bus.pose.lean}`);
  assert.ok(Math.abs(bus.side) <= 3.61);
  const kerb = make({ ...FLAT, height: (_, z) => (z < -20 ? 0.125 : 0) });
  let top = 0;
  run(kerb, 14, { throttle: 0.5 }, () => (top = Math.max(top, Math.abs(kerb.pose.nod), Math.abs(kerb.pose.bounce))));
  assert.ok(Math.abs(kerb.pose.y - 0.125) < 0.002 && top < 0.14);
  assert.ok(kerb.jolts().bump > 0.1);
});
