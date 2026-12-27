import { Box3, DirectionalLight, FogExp2, Frustum, Matrix4, PerspectiveCamera, Scene, Vector3 } from 'three';
import type { DataTexture } from 'three';
import { QUALITY, ResolutionGovernor } from '#config';
import { parseSector } from '#core';
import { groundOf, obstaclesOf } from '#physics';
import raw from '../../../assets-src/sectors/parliament-street.json';
import { Audio } from './audio.ts';
import { BusModel } from './bus.ts';
import { Cab, type Panel } from './cab.ts';
import type { DriverInput } from './controls.ts';
import { PlayerBus } from './drive.ts';
import { type EngineName, createEngine } from './engine.ts';
import { downloaded } from './load.ts';
import { MiniMap } from './map.ts';
import { MobileUi } from './mobile.ts';
import { Person } from './person.ts';
import { type Offer, type Place, Player, START } from './player.ts';
import { probe } from './probe.ts';
import type { Casts } from './scatter.ts';
import type { Settings } from './settings.ts';
import { Shift } from './shift.ts';
import { MOODS, type Mood, createSky } from './sky.ts';
import { World } from './world.ts';

export type { Offer, Place } from './player.ts';

/** Lo que enseña la interfaz mientras se conduce. */
export interface Dash extends Panel {
  readonly wheel: number;
}

export interface Rect {
  readonly x: number;
  readonly y: number;
  readonly width: number;
  readonly height: number;
}

export interface GameUi {
  progress(part: number, phase: string): void;
  fail(reason: string): void;
  place(place: Place): void;
  stats(text: string): void;
  offer(offer: Offer, moving: boolean): void;
  dash(dash: Dash): void;
  say(text: string): void;
  /** Han tocado la pantalla del equipo de a bordo, que ocupa ese sitio en la imagen. */
  terminal(from: Rect): void;
}

export interface Game {
  readonly input: DriverInput;
  readonly shift: Shift;
  readonly map: (canvas: HTMLCanvasElement) => MiniMap;
  resume(): void;
  pause(): void;
  /** Vuelve al punto de partida. */
  restart(): void;
  /** Deja el autobús en su ruta, o en la salida si no tiene. */
  rescue(): void;
  apply(settings: Settings): void;
  /** Hace lo que se ofrece ahora: subir o salir. */
  act(): void;
  look(): void;
  /** Cambia entre andar y correr; devuelve si corre. */
  run(): boolean;
  doors(): void;
  gear(): void;
  signal(side: 'izquierda' | 'derecha'): void;
  horn(on: boolean): void;
  /** Sitio y rumbo del autobús. */
  where(): { x: number; z: number; heading: number };
  /** Dónde queda en la imagen la pantalla del equipo de a bordo. */
  screen(): Rect;
}

export interface GameOptions {
  readonly mobile: boolean;
  /** Sin animación: solo se dibuja lo que pidan las pruebas. */
  readonly still: boolean;
  readonly settings: Settings;
  readonly engine: EngineName;
  /** Luz de partida; el juego usa siempre `nublado`, las pruebas recorren las tres. */
  readonly light: string | null;
}

/** Caja que envuelve al autobús mire hacia donde mire. */
const BUS_SIZE = new Vector3(11, 4.6, 11);
const MPH = 2.23694;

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
  const [world, model, person] = await Promise.all([World.create(scene, sector), BusModel.create(), Person.create(), document.fonts.load('700 40px "Barlow Semi Condensed"').catch(() => null)]).finally(() => clearInterval(watch));
  ui.progress(0.66, 'Sacando el autobús de cocheras…');

  const audio = new Audio(sector);
  const bus = new PlayerBus(model, groundOf(sector, world.terrain), obstaclesOf(sector, world.monuments), ...START.bus);
  scene.add(model.root);
  const player = new Player(camera, engine.canvas, world, bus, person, sector.bounds);
  const { walker } = player;
  const shift = new Shift(bus, audio);

  const sun = new DirectionalLight(0xffffff, 1);
  sun.castShadow = true;
  sun.shadow.mapSize.setScalar(preset.shadowMapSize * (quality === 'high' ? 2 : 1));
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.035;
  Object.assign(sun.shadow.camera, { left: -SHADOW, right: SHADOW, top: SHADOW, bottom: -SHADOW, near: 1, far: 320 });
  scene.add(sun, sun.target);

  const skies = new Map<Mood, DataTexture>();
  let mood: Mood = 'nublado';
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
    model.night(mood === 'noche');
    world.changed = true;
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
  const busBox = new Box3();
  const seen = new Frustum();
  const view = new Matrix4();
  setMood(options.light && options.light in MOODS ? (options.light as Mood) : 'nublado');
  player.onplace = ui.place;
  player.restart();

  /** La zona con sombras es una columna de base cuadrada a lo largo del sol; aquí, el cilindro que la envuelve. */
  const casts: Casts = (centre, radius) => shade.subVectors(centre, sun.target.position).cross(MOODS[mood].sun).length() < SHADOW * Math.SQRT2 + radius;
  /** Retrovisores que caen en la imagen: solo se dibujan entonces. */
  let mirrors = false;
  const step = (time: number, dt: number): void => {
    bus.update(dt, player.driving);
    player.update(dt);
    camera.updateMatrixWorld();
    if (player.cab) {
      seen.setFromProjectionMatrix(view.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
      mirrors = player.place === 'conductor' && player.cab.reflects(seen);
      player.cab.mirrors = mirrors;
    }
    // la sombra sigue a la cámara a saltos: rehacerla cuesta, y así solo toca de vez en cuando
    camera.getWorldDirection(focus);
    const ahead = SHADOW * 0.5;
    const cell = 6;
    const [x, z] = [camera.position.x + focus.x * ahead, camera.position.z + focus.z * ahead];
    const old = sun.target.position;
    const moved = Math.abs(old.x - x) > cell || Math.abs(old.z - z) > cell;
    if (moved) {
      sun.target.position.set(Math.round(x), 5, Math.round(z));
      sun.position.copy(sun.target.position).addScaledVector(MOODS[mood].sun, 150);
    }
    world.update(camera, time, DETAIL, casts, moved, mirrors ? player.cab!.cameras : []);
    world.changed ||= moved;
    const { position } = model.root;
    const distance = camera.position.distanceTo(position);
    model.root.visible = distance < 60 || !world.hides(busBox.setFromCenterAndSize(shade.copy(position).setY(position.y + 2.2), BUS_SIZE));
    model.apply(bus, distance, player.inside);
  };
  const draw = (): void => {
    engine.shadows?.(world.changed);
    if (mirrors) player.cab!.reflect(engine, scene, still);
    engine.render(scene, camera);
    world.changed = false;
  };

  /** Lo que marcan los relojes y las pantallas. */
  const dash = (): Dash => {
    const { trip, service } = shift;
    const { input } = bus;
    const { stop } = trip ?? {};
    // fuera de la ruta, los metros son en línea recta
    const distance = !trip || !stop ? 0 : trip.onRoute ? trip.distance : Math.hypot(stop.at[0] - bus.body.pose.x, stop.at[1] - bus.body.pose.z);
    return {
      mph: Math.abs(bus.speed) * MPH, gear: input.reverse ? 'R' : input.parked ? 'N' : 'D', doors: bus.open, parked: input.parked, left: bus.left, right: bus.right,
      power: input.throttle > 0.03 ? input.throttle : Math.max(-1, Math.min(0, (bus.body.force * Math.sign(bus.speed)) / 4)), wheel: input.wheel,
      line: service?.line ?? null, to: service?.to.split(' / ')[0] ?? '', next: stop?.name ?? '', distance,
    };
  };

  /** Sitio en la imagen de la pantalla del equipo de a bordo. */
  const screen = (): Rect => {
    const { clientWidth: w, clientHeight: h } = engine.canvas;
    const at = model.body.localToWorld(focus.copy(player.cab!.screen));
    const height = (0.21 * h) / (2 * camera.position.distanceTo(at) * Math.tan((camera.fov * Math.PI) / 360));
    const { x, y, z } = at.project(camera);
    const width = height * 1.5;
    return z > 1 ? { x: w / 2, y: h, width: 0, height: 0 } : { x: ((x + 1) * w) / 2 - width / 2, y: ((1 - y) * h) / 2 - height / 2, width, height };
  };
  // un toque corto sobre la pantalla del autobús la abre; arrastrar sigue siendo mirar
  let touched: { x: number; y: number; at: number } | null = null;
  engine.canvas.addEventListener('pointerdown', (e) => (touched = { x: e.clientX, y: e.clientY, at: performance.now() }));
  engine.canvas.addEventListener('pointerup', (e) => {
    if (!touched || player.place !== 'conductor' || performance.now() - touched.at > 450 || Math.hypot(e.clientX - touched.x, e.clientY - touched.y) > 14) return;
    const r = screen();
    const grow = Math.max(12, 34 - r.height / 4); // en el móvil, algo más de margen para el dedo
    if (e.clientX > r.x - grow && e.clientX < r.x + r.width + grow && e.clientY > r.y - grow && e.clientY < r.y + r.height + grow) ui.terminal(r);
  });

  const touch = mobile ? new MobileUi(walker) : null;
  let playing = false;
  let last = performance.now();
  let clock = 0;
  let frames = 0;
  let since = last;
  let told = 0;
  let stats = options.settings.stats;
  /** En pausa o en vertical no se dibuja: no gasta batería. */
  const live = (): boolean => playing && (!mobile || innerWidth > innerHeight);
  /** Reparte el estado: diez veces por segundo basta para textos y pantallas. */
  const tell = (now: number): void => {
    const d = dash();
    if (now - told < 100) return;
    told = now;
    player.cab?.show(d);
    ui.dash(d);
    ui.offer(player.offer(), Math.abs(bus.speed) > 0.3);
    if (bus.held) ui.say('Cierra las puertas para arrancar.');
    shift.update();
  };
  const frame = (now: number): void => {
    const dt = Math.min(0.1, (now - last) / 1000);
    last = now;
    requestAnimationFrame(frame);
    if (!live()) {
      [frames, since] = [0, now];
      if (stale) (resize(), draw()); // el lienzo se ve detrás de la pausa
      return;
    }
    clock += dt;
    step(clock, dt);
    tell(now);
    audio.update(clock, bus, camera.position.x, camera.position.z, player.inside);
    if (stale) resize();
    draw();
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
  await Promise.all([
    world.settle(camera.position, DETAIL, false, (part) => ui.progress(0.68 + part * 0.27, 'Acercándonos a Westminster…')),
    model.furnish(),
  ]);
  player.cab = new Cab(model, mobile);
  model.castShadows((mood as Mood) === 'sol');
  player.cab.show(dash());
  ui.progress(0.95, 'Abriendo las puertas…');
  await new Promise((done) => setTimeout(done, 30)); // deja pintar la barra
  // el puesto y la calle compilan sus materiales durante la carga, no al subir por primera vez
  if (!still) {
    player.see('conductor');
    step(clock, 0.0001);
    engine.warm(scene, camera);
    draw();
    player.restart();
  }
  step(clock, 0.0001);
  engine.warm(scene, camera);
  if (!still) draw(); // las texturas suben a la tarjeta con la espera puesta

  probe({
    engine, scene, camera, world, bus, player, shift, detail: DETAIL, draw, step, screen, dash, light: () => mood, setMood, live,
    clock: (to) => (clock = to ?? clock), state: () => ({ mobile, quality, engine: engine.name, scale: governor.scale }),
  });
  if (!still) requestAnimationFrame(frame);

  return {
    input: bus.input,
    shift,
    map: (canvas) => new MiniMap(canvas, sector),
    resume: () => {
      playing = true;
      last = performance.now();
      audio.resume();
      void touch?.stayAwake();
    },
    pause: () => {
      playing = false;
      walker.release();
      bus.input.release();
      audio.pause();
    },
    restart: () => {
      shift.stop();
      player.restart();
    },
    rescue: () => {
      const spot = shift.trip?.berth((x, z, heading) => bus.body.fits(x, z, heading));
      const [x, z, heading] = spot ?? START.bus;
      bus.place(x, z, heading);
      shift.again();
      if (!player.driving) player.board();
      else player.see('conductor');
    },
    apply: (next) => {
      walker.sensitivity = next.look;
      stats = next.stats;
      audio.volume(next.sound, next.speech);
    },
    act: () => {
      const offer = player.offer();
      if (offer === 'subir') {
        player.board();
        if (!shift.service) ui.say('Toca la pantalla roja del salpicadero para iniciar sesión.');
      }
      if (offer === 'salir' && !player.leave()) ui.say('Detén el autobús para salir.');
    },
    look: () => player.look(),
    run: () => (walker.running = !walker.running),
    doors: () => !bus.toggleDoors() && ui.say('Detén el autobús para abrir las puertas.'),
    gear: () => !bus.toggleGear() && ui.say('Detén el autobús para cambiar de marcha.'),
    signal: (side) => bus.toggleSignal(side),
    horn: (on) => audio.bus?.horn(on),
    where: () => bus.body.pose,
    screen,
  };
}
