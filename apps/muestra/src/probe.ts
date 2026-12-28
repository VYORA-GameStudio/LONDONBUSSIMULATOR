import { type PerspectiveCamera, Raycaster, type Scene, Vector3 } from 'three';
import type { Dash, Rect } from './game.ts';
import type { PlayerBus } from './drive.ts';
import type { Engine } from './engine.ts';
import type { Place, Player } from './player.ts';
import { SERVICES, type Shift } from './shift.ts';
import type { Mood } from './sky.ts';
import type { World } from './world.ts';

export interface Inside {
  readonly engine: Engine;
  readonly scene: Scene;
  readonly camera: PerspectiveCamera;
  readonly world: World;
  readonly bus: PlayerBus;
  readonly player: Player;
  readonly shift: Shift;
  readonly detail: number;
  readonly draw: () => void;
  readonly step: (time: number, dt: number) => void;
  readonly screen: () => Rect;
  readonly dash: () => Dash;
  readonly light: () => Mood;
  readonly setMood: (mood: Mood) => void;
  readonly live: () => boolean;
  readonly clock: (to?: number) => number;
  readonly state: () => object;
}

interface View {
  readonly x: number;
  readonly y: number | null;
  readonly z: number;
  readonly to: readonly [number, number, number];
  readonly fov: number;
}

/** Gancho para capturas y pruebas automáticas: el juego no lo usa. */
export function probe(game: Inside): void {
  const { engine, scene, camera, world, bus, player, shift, detail } = game;
  const { walker } = player;
  const settle = async (draw = true): Promise<{ calls: number; triangles: number }> => {
    game.step(game.clock(), 0.0001);
    await world.settle(camera.position, detail, true);
    player.cab?.show(game.dash());
    world.changed = true;
    if (draw) game.draw();
    return engine.counts();
  };
  Object.assign(window, {
    muestra: {
      ready: true,
      /** Coloca la vista y espera a tener todo el detalle, para que las capturas salgan siempre iguales. */
      set: async (v: View, light: Mood, time = 0, draw = true) => {
        if (light !== game.light()) (game.setMood(light), bus.model.castShadows(light === 'sol'));
        game.clock(Math.max(game.clock(), time));
        if (player.driving) player.see('calle');
        player.close = true;
        const y = v.y ?? world.terrain.height(v.x, v.z) + 1.65;
        const [dx, dy, dz] = [v.to[0] - v.x, v.to[1] - y, v.to[2] - v.z];
        walker.place(v.x, v.y, v.z, Math.atan2(-dx, -dz), Math.atan2(dy, Math.hypot(dx, dz)), v.fov);
        return settle(draw);
      },
      /** Dibuja desde una cámara del autobús, girada lo que se pida. */
      board: async (where: Place, yaw = 0, pitch: number | null = null, eye?: [number, number, number]) => {
        player.see(where);
        player.gaze = [yaw, pitch ?? player.gaze[1]];
        player.probe = eye ?? null;
        return settle();
      },
      /** A pie en la salida, como al empezar. */
      start: async (close = false) => {
        player.restart();
        player.close = close;
        return settle();
      },
      /** Simula sin dibujar: `controls` manda en el volante y los pedales durante esos segundos. */
      drive: async (seconds: number, controls: { wheel?: number; throttle?: number; brake?: number } = {}) => {
        const { input } = bus;
        if (!player.driving) player.board();
        const gaze = [...player.gaze] as [number, number];
        for (let t = 0; t < seconds; t += 1 / 60) {
          Object.assign(input, { touchWheel: controls.wheel ?? null, touchThrottle: controls.throttle ?? 0, touchBrake: controls.brake ?? 0 });
          bus.update(1 / 60, true);
          player.update(1 / 60);
          shift.update();
        }
        player.gaze = gaze;
        return settle();
      },
      place: (x: number, z: number, heading: number) => (bus.place(x, z, heading), settle()),
      serve: (line: string, way: string) => (shift.login('1234'), shift.start(SERVICES.find((s) => s.line === line && s.way === way)!), settle()),
      /** Lleva a quien va a pie a un sitio. */
      stand: (x: number, z: number) => walker.place(x, null, z, walker.yaw, 0, camera.fov),
      doors: () => bus.toggleDoors(),
      volumes: (on: boolean) => (world.volumes.visible = on),
      /** Separación en metros entre cada rueda y el asfalto dibujado. */
      wheelGaps: () => bus.model.wheels().map((w) => {
        const [hit] = new Raycaster(w, new Vector3(0, -1, 0), 0, 3).intersectObjects(world.road);
        return hit ? hit.distance - 0.475 : NaN;
      }),
      /** Milisegundos de procesador por fotograma al recorrer una línea recta, dejando que lleguen y se monten los edificios: `step` es el juego y `gap`, todo lo que pasa entre dos fotogramas. */
      cost: async (from: [number, number], to: [number, number], speed = 12) => {
        const [steps, gaps]: number[][] = [[], []];
        const length = Math.hypot(to[0] - from[0], to[1] - from[1]);
        const heading = Math.atan2(from[0] - to[0], from[1] - to[1]);
        player.see('conductor');
        const { port1, port2 } = new MessageChannel();
        let last = performance.now();
        for (let s = 0; s < length; s += speed / 60) {
          await new Promise((done) => ((port1.onmessage = done), port2.postMessage(0)));
          const start = performance.now();
          gaps!.push(start - last);
          bus.body.place(from[0] + ((to[0] - from[0]) * s) / length, from[1] + ((to[1] - from[1]) * s) / length, heading);
          game.step(game.clock(game.clock() + 1 / 60), 1 / 60);
          last = performance.now();
          steps!.push(last - start);
        }
        const sum = (list: number[]): object => {
          const sorted = [...list].sort((a, b) => b - a);
          return { worst: sorted.slice(0, 6).map((v) => Math.round(v * 10) / 10), high: Math.round(sorted[Math.floor(list.length / 100)]! * 10) / 10, mean: Math.round((list.reduce((a, b) => a + b, 0) / list.length) * 100) / 100 };
        };
        return { step: sum(steps!), gap: sum(gaps!) };
      },
      device: () => ({
        ...game.state(), playing: game.live(), place: player.place, x: camera.position.x, y: camera.position.y, z: camera.position.z, yaw: player.driving ? player.gaze[0] : walker.yaw, fov: camera.fov, short: player.person.short,
        running: walker.running, pending: world.pending, feet: [walker.eyes.x, walker.eyes.z], free: !player.blocked(walker.eyes.x, walker.eyes.z), offer: player.offer(),
        bus: { x: bus.body.pose.x, z: bus.body.pose.z, heading: bus.body.pose.heading, speed: bus.speed, doors: bus.doors, wheel: bus.input.wheel, reverse: bus.input.reverse, parked: bus.input.parked, signal: bus.signal },
        line: shift.service?.line ?? null, next: shift.trip?.stop?.name ?? null, screen: player.driving ? game.screen() : null,
      }),
      pixels: (w: number, h: number) => engine.pixels?.(scene, camera, w, h),
    },
  });
}
