import { Box3, DirectionalLight, Euler, FogExp2, MathUtils, PerspectiveCamera, Quaternion, Raycaster, Scene, Vector3 } from 'three';
import type { DataTexture } from 'three';
import { QUALITY, ResolutionGovernor } from '#config';
import { parseSector } from '#core';
import raw from '../../../assets-src/sectors/parliament-street.json';
import { BusModel } from './bus.ts';
import { type EngineName, createEngine } from './engine.ts';
import { downloaded } from './load.ts';
import { MobileUi } from './mobile.ts';
import type { Casts } from './scatter.ts';
import type { Settings } from './settings.ts';
import { MOODS, type Mood, createSky } from './sky.ts';
import { GuidedBus } from './vehicles.ts';
import { Walker } from './walker.ts';
import { World } from './world.ts';

/** Dónde está el jugador: a pie o en una de las cámaras del autobús. */
export type Place = 'calle' | 'fuera' | 'conductor' | 'abajo' | 'arriba';

export interface GameUi {
  progress(part: number, phase: string): void;
  fail(reason: string): void;
  place(place: Place): void;
  stats(text: string): void;
}

export interface Game {
  resume(): void;
  pause(): void;
  /** Vuelve al punto de partida. */
  restart(): void;
  apply(settings: Settings): void;
  /** Sube al autobús o se baja. */
  ride(): void;
  /** Cambia de cámara a bordo. */
  look(): void;
  /** Cambia entre andar y correr; devuelve si corre. */
  run(): boolean;
}

export interface GameOptions {
  readonly mobile: boolean;
  /** Sin animación: solo se dibuja lo que pidan las pruebas. */
  readonly still: boolean;
  readonly settings: Settings;
  readonly engine: EngineName;
  /** Luz de partida; el juego usa siempre `sol`, las pruebas recorren las tres. */
  readonly night: string | null;
}

/** Caja que envuelve a un autobús mire hacia donde mire. */
const BUS_SIZE = new Vector3(11, 4.6, 11);
/** Punto de partida: acera norte, a la entrada del puente, con Elizabeth Tower al sol. */
const START = { x: 326, z: 321, to: [271.7, 359.2], pitch: 0.36, fov: 62 } as const;
/** Ojos de cada cámara de a bordo, en los ejes del autobús: acera −X, morro −Z. */
const SEATS: Readonly<Record<'conductor' | 'abajo' | 'arriba', { readonly eye: readonly [number, number, number]; readonly pitch: number }>> = {
  conductor: { eye: [0.62, 1.8, -7.1], pitch: -0.24 },
  abajo: { eye: [0, 1.95, 0.7], pitch: -0.08 },
  arriba: { eye: [-0.55, 3.76, -7.3], pitch: -0.1 },
};
const ROUND: readonly Place[] = ['fuera', 'conductor', 'abajo', 'arriba'];

export async function createGame(options: GameOptions, host: HTMLElement, ui: GameUi): Promise<Game> {
  const { mobile, still } = options;
  const quality = options.settings.quality;
  const preset = QUALITY[quality];
  /** Alrededor de la cámara; más lejos se usa la versión sin talla menuda. */
  const DETAIL = { low: 45, medium: 80, high: 140 }[quality];
  const SHADOW = { low: 45, medium: 60, high: 75 }[quality];

  const engine = await createEngine(options.engine);
  engine.canvas.addEventListener('webglcontextlost', () => ui.fail('El dispositivo se ha quedado sin memoria gráfica.'));
  host.replaceChildren(engine.canvas);
  const scene = new Scene();
  const camera = new PerspectiveCamera(START.fov, 1, 0.25, 1500);
  const sector = parseSector(raw);
  const watch = setInterval(() => ui.progress(downloaded() * 0.66, downloaded() < 0.5 ? 'Trazando las calles…' : 'Levantando los edificios…'), 120);
  const [world, models] = await Promise.all([World.create(scene, sector), BusModel.pair()]).finally(() => clearInterval(watch));
  ui.progress(0.66, 'Sacando el autobús de cocheras…');
  const walker = new Walker(camera, engine.canvas, world.terrain, world.blocked, sector.bounds);

  const sun = new DirectionalLight(0xffffff, 1);
  sun.castShadow = true;
  sun.shadow.mapSize.setScalar(preset.shadowMapSize * (quality === 'high' ? 2 : 1));
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.035;
  Object.assign(sun.shadow.camera, { left: -SHADOW, right: SHADOW, top: SHADOW, bottom: -SHADOW, near: 1, far: 320 });
  scene.add(sun, sun.target);

  const stops = sector.props.filter((p) => p.kind === 'parada').map((p) => p.at);
  const west = stops.find(([x, z]) => x < 160 && z < 250)!;
  const east = stops.find(([x, z]) => x > 160 && z < 200)!;
  const fleet = ([['N0', west, 60, models.north], ['S0', east, 120, models.south]] as const).map(([lane, stop, start, model]) => {
    scene.add(model.root);
    return { model, guide: new GuidedBus(model.root, sector, world.terrain, lane, stop, start) };
  });
  const buses = fleet.map((b) => b.guide);

  const skies = new Map<Mood, DataTexture>();
  let mood: Mood = 'sol';
  const setMood = (next: Mood): void => {
    mood = next;
    const look = MOODS[mood];
    if (!skies.has(mood)) skies.set(mood, createSky(mood));
    scene.background = scene.environment = skies.get(mood)!;
    scene.environmentIntensity = look.environment;
    scene.fog = new FogExp2(look.fog, look.fogDensity);
    sun.color.set(look.sunColor);
    sun.intensity = look.sunIntensity;
    engine.exposure(look.exposure);
    world.setMood(mood);
    for (const { model } of fleet) model.night(mood === 'noche');
  };

  // ------------------------------------------------------------ a pie y a bordo

  let place: Place = 'calle';
  /** Hacia dónde mira el jugador a bordo, respecto al autobús. */
  let gaze: [number, number] = [0, 0];
  let aboard = fleet[0]!;
  /** Punto de vista que piden las pruebas en lugar del asiento. */
  let probe: [number, number, number] | null = null;
  /** Al salir afuera, la cámara va directa a su sitio: no atraviesa el autobús. */
  let jump = false;
  const inside = (): keyof typeof SEATS | null => (place === 'calle' || place === 'fuera' ? null : place);
  const move = (next: Place): void => {
    if (place !== 'calle' && next === 'calle') {
      // se baja junto a las puertas, no donde estuviera la cámara
      const { root } = aboard.model;
      root.updateMatrixWorld(true);
      camera.position.copy(root.localToWorld(focus.set(-3.2, 1.6, -4)));
      walker.land();
      [walker.yaw, walker.pitch] = [root.rotation.y, 0];
    }
    if (place === 'calle' && next !== 'calle') aboard = fleet.reduce((a, b) => (a.model.root.position.distanceTo(camera.position) <= b.model.root.position.distanceTo(camera.position) ? a : b));
    place = next;
    jump = next === 'fuera';
    const seat = inside();
    gaze = [0, seat ? SEATS[seat].pitch : 0];
    walker.steer = next === 'calle' ? null : (yaw, pitch) => (gaze = [gaze[0] + yaw, MathUtils.clamp(gaze[1] + pitch, -1.2, 1.1)]);
    camera.near = seat ? 0.06 : 0.25; // por dentro, el volante queda a un palmo
    camera.fov = seat ? 68 : START.fov;
    camera.updateProjectionMatrix();
    ui.place(place);
  };
  const restart = (): void => {
    if (place !== 'calle') move('calle');
    walker.running = false;
    walker.place(START.x, null, START.z, Math.atan2(START.x - START.to[0], START.z - START.to[1]), START.pitch, START.fov);
  };

  const governor = new ResolutionGovernor();
  let stale = false;
  const resize = (): void => {
    stale = false;
    const [width, height] = [engine.canvas.clientWidth || innerWidth, engine.canvas.clientHeight || innerHeight]; // lo que ocupa de verdad: en iPhone, innerHeight llega tarde al girar
    engine.resize(width, height, Math.min(devicePixelRatio, 2) * preset.renderScale * governor.scale);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
  };
  // cambiar el tamaño borra el lienzo: se hace justo antes de dibujar, o se vería un fotograma negro
  new ResizeObserver(() => (stale = true)).observe(engine.canvas);
  resize();

  const focus = new Vector3();
  const shade = new Vector3();
  const turn = new Quaternion();
  const gazeAt = new Euler(0, 0, 0, 'YXZ');
  const busBox = new Box3();
  setMood(options.night && options.night in MOODS ? (options.night as Mood) : 'sol');
  restart();

  /** La zona con sombras es una columna de base cuadrada a lo largo del sol; aquí, el cilindro que la envuelve. */
  const casts: Casts = (centre, radius) => shade.subVectors(centre, sun.target.position).cross(MOODS[mood].sun).length() < SHADOW * Math.SQRT2 + radius;
  const step = (time: number, dt: number): void => {
    for (const bus of buses) bus.update(dt, time);
    const { root } = aboard.model;
    const seat = inside();
    if (place === 'fuera') {
      const { position, rotation } = root;
      const [s, c] = [Math.sin(rotation.y + gaze[0]), Math.cos(rotation.y + gaze[0])];
      const [ahead, side] = [Math.sin(rotation.y) * 4, Math.cos(rotation.y) * 4];
      const height = MathUtils.clamp(4.2 - gaze[1] * 14, 1.6, 12);
      camera.position.lerp(focus.set(position.x + s * 13 - c * 5, position.y + height, position.z + c * 13 + s * 5), jump ? 1 : Math.min(1, dt * 3));
      jump = false;
      const [dx, dy, dz] = [position.x - ahead - camera.position.x, position.y + 2.4 - camera.position.y, position.z - side - camera.position.z];
      [walker.yaw, walker.pitch, walker.flying] = [Math.atan2(-dx, -dz), Math.atan2(dy, Math.hypot(dx, dz)), true];
    }
    if (seat) {
      root.updateMatrixWorld(true);
      camera.position.copy(root.localToWorld(focus.set(...(probe ?? SEATS[seat].eye))));
      camera.quaternion.copy(root.getWorldQuaternion(turn)).multiply(turn.setFromEuler(gazeAt.set(gaze[1], gaze[0], 0)));
    } else walker.update(dt);
    // la sombra sigue a la cámara por pasos, para que no tiemble
    camera.getWorldDirection(focus);
    const ahead = SHADOW * 0.55;
    const cell = 2;
    const [x, z] = [camera.position.x + focus.x * ahead, camera.position.z + focus.z * ahead].map((v) => Math.round(v / cell) * cell) as [number, number];
    sun.target.position.set(x, 5, z);
    const before = shade.copy(sun.position);
    sun.position.copy(sun.target.position).addScaledVector(MOODS[mood].sun, 150);
    world.update(camera, time, DETAIL, casts, !before.equals(sun.position));
    for (const { model, guide } of fleet) {
      const { position } = model.root;
      const distance = camera.position.distanceTo(position);
      model.root.visible = distance < 60 || !world.hides(busBox.setFromCenterAndSize(shade.copy(position).setY(position.y + 2.2), BUS_SIZE));
      model.apply(guide, distance, !!seat && model === aboard.model);
    }
  };

  const touch = mobile ? new MobileUi(walker) : null;
  let playing = false;
  let last = performance.now();
  let clock = 0;
  let frames = 0;
  let since = last;
  let drawn = 0;
  let stats = options.settings.stats;
  /** En pausa o en vertical no se dibuja: no gasta batería. */
  const live = (): boolean => playing && (!mobile || innerWidth > innerHeight);
  const frame = (now: number): void => {
    const dt = Math.min(0.1, (now - last) / 1000);
    last = now;
    requestAnimationFrame(frame);
    if (!live()) {
      [frames, since] = [0, now];
      if (stale) (resize(), engine.render(scene, camera)); // el lienzo se ve detrás de la pausa
      return;
    }
    clock += dt;
    step(clock, dt);
    if (mobile) engine.shadows?.(drawn++ % 2 === 0);
    if (stale) resize();
    engine.render(scene, camera);
    frames++;
    if (now - since < 1000) return;
    const fps = (frames * 1000) / (now - since);
    if (mobile) stale = governor.measure(fps) || stale;
    if (stats) {
      const { calls, triangles } = engine.counts();
      ui.stats(`${fps.toFixed(0)} FPS\n${calls} llamadas\n${(triangles / 1e6).toFixed(2)} M triángulos`);
    }
    [frames, since] = [0, now];
  };

  // lo de alrededor llega antes de quitar la espera; el resto, sobre la marcha
  camera.updateMatrixWorld();
  await world.settle(camera.position, DETAIL, false, (part) => ui.progress(0.68 + part * 0.27, 'Acercándonos a Westminster…'));
  if (!still) await Promise.all(fleet.map(({ model }) => model.furnish()));
  ui.progress(0.95, 'Encendiendo el día…');
  await new Promise((done) => setTimeout(done, 30)); // deja pintar la barra
  step(clock, 0.0001);
  engine.warm(scene, camera); // compila los materiales durante la carga, no al girarse por primera vez
  if (!still) engine.render(scene, camera); // las texturas suben a la tarjeta con la espera puesta

  // gancho para capturas y pruebas automáticas
  Object.assign(window, {
    muestra: {
      ready: true,
      /** Coloca la vista y espera a tener todo el detalle, para que las capturas salgan siempre iguales. */
      set: async (v: { x: number; y: number | null; z: number; to: readonly [number, number, number]; fov: number }, light: Mood, time = 0, draw = true) => {
        if (light !== mood) setMood(light);
        for (let t = clock; t < time; t += 0.05) for (const bus of buses) bus.update(0.05, t);
        clock = Math.max(clock, time);
        if (place !== 'calle') move('calle');
        const y = v.y ?? world.terrain.height(v.x, v.z) + 1.65;
        const [dx, dy, dz] = [v.to[0] - v.x, v.to[1] - y, v.to[2] - v.z];
        walker.place(v.x, v.y, v.z, Math.atan2(-dx, -dz), Math.atan2(dy, Math.hypot(dx, dz)), v.fov);
        step(clock, 0.0001);
        await world.settle(camera.position, DETAIL, true);
        if (draw) engine.render(scene, camera);
        return engine.counts();
      },
      /** Dibuja desde una cámara del autobús, girada lo que se pida. */
      board: async (where: Place, yaw = 0, pitch: number | null = null, eye?: [number, number, number]) => {
        await Promise.all(fleet.map(({ model }) => model.furnish()));
        move(where);
        gaze = [yaw, pitch ?? gaze[1]];
        probe = eye ?? null;
        step(clock, 0.0001);
        await world.settle(camera.position, DETAIL, true);
        engine.render(scene, camera);
        return engine.counts();
      },
      volumes: (on: boolean) => (world.volumes.visible = on),
      /** Separación en metros entre cada rueda y el asfalto dibujado. */
      wheelGaps: () => fleet.map(({ model }) => model.wheels().map((w) => {
        const [hit] = new Raycaster(w, new Vector3(0, -1, 0), 0, 3).intersectObjects(world.road);
        return hit ? hit.distance - 0.475 : NaN;
      })),
      device: () => ({ mobile, quality, engine: engine.name, scale: governor.scale, playing: live(), place, x: camera.position.x, y: camera.position.y, z: camera.position.z, yaw: place === 'calle' ? walker.yaw : gaze[0], fov: camera.fov, running: walker.running, pending: world.pending, free: !world.blocked(camera.position.x, camera.position.z) }),
      pixels: (w: number, h: number) => engine.pixels?.(scene, camera, w, h),
      buses: () => buses.map((b) => [b.object.position.x, b.object.position.z, b.speed, b.doors]),
    },
  });
  if (!still) requestAnimationFrame(frame);

  return {
    resume: () => {
      playing = true;
      last = performance.now();
      void touch?.stayAwake();
    },
    pause: () => {
      playing = false;
      walker.release();
    },
    restart,
    apply: (next) => {
      walker.sensitivity = next.look;
      stats = next.stats;
    },
    ride: () => move(place === 'calle' ? 'fuera' : 'calle'),
    look: () => {
      if (place !== 'calle') move(ROUND[(ROUND.indexOf(place) + 1) % ROUND.length]!);
    },
    run: () => (walker.running = !walker.running),
  };
}
