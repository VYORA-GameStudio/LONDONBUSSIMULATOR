import { Box3, DefaultLoadingManager, DirectionalLight, FogExp2, PerspectiveCamera, Raycaster, Scene, Vector3 } from 'three';
import type { DataTexture } from 'three';
import { QUALITY, ResolutionGovernor, allowedQuality, isMobile } from '#config';
import { parseSector } from '#core';
import raw from '../../../assets-src/sectors/parliament-street.json';
import { BusModel } from './bus.ts';
import { type EngineName, createEngine } from './engine.ts';
import { MobileUi } from './mobile.ts';
import type { Casts } from './scatter.ts';
import { MOODS, type Mood, createSky } from './sky.ts';
import { GuidedBus } from './vehicles.ts';
import { VIEWS } from './views.ts';
import { Walker } from './walker.ts';
import { World } from './world.ts';

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
const params = new URLSearchParams(location.hash.slice(1));
const mobile = isMobile({ coarse: matchMedia('(pointer: coarse)').matches, hover: matchMedia('(hover: hover)').matches, forced: params.get('movil') });
const quality = allowedQuality(mobile, params.get('calidad'));
const preset = QUALITY[quality];
/** Alrededor de la cámara; más lejos se usa la versión sin talla menuda. */
const DETAIL = { low: 45, medium: 80, high: 140 }[quality];
const SHADOW = { low: 45, medium: 60, high: 75 }[quality];

/** Caja que envuelve a un autobús mire hacia donde mire. */
const BUS_SIZE = new Vector3(11, 4.6, 11);

function setHash(key: string, value: string): void {
  params.set(key, value);
  history.replaceState(null, '', `#${params}`);
}

function fail(reason: string): void {
  $('gate').hidden = true;
  $('load').hidden = false;
  $('load').textContent = `No se puede continuar: ${reason}`;
}

/** Instalable en el móvil; solo por HTTP, porque un fichero suelto no puede leer su manifiesto. */
function installable(): void {
  if (!location.protocol.startsWith('http')) return;
  for (const [rel, href] of [['manifest', 'manifest.webmanifest'], ['apple-touch-icon', 'icono-192.png']] as const) document.head.append(Object.assign(document.createElement('link'), { rel, href }));
}

async function main(): Promise<void> {
  document.body.classList.add(mobile ? 'tactil' : 'raton');
  installable();
  DefaultLoadingManager.onProgress = (_, done, total) => ($('load').textContent = `Cargando Londres… ${done} de ${total}`);
  const engine = await createEngine((mobile ? 'WebGL' : (params.get('motor') ?? 'WebGL')) as EngineName);
  engine.canvas.addEventListener('webglcontextlost', () => fail('el dispositivo se ha quedado sin memoria gráfica. Recarga la página.'));
  document.body.prepend(engine.canvas);
  const scene = new Scene();
  const camera = new PerspectiveCamera(55, 1, 0.25, 1500);
  const sector = parseSector(raw);
  const world = await World.create(scene, sector);
  const walker = new Walker(camera, engine.canvas, world.terrain, world.blocked, sector.bounds);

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
    for (const { model } of fleet) model.night(mood === 'noche');
    document.querySelectorAll<HTMLButtonElement>('[data-mood]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset['mood'] === mood)));
    setHash('luz', mood);
  };

  const stops = sector.props.filter((p) => p.kind === 'parada').map((p) => p.at);
  const west = stops.find(([x, z]) => x < 160 && z < 250)!;
  const east = stops.find(([x, z]) => x > 160 && z < 200)!;
  const models = await BusModel.pair();
  const fleet = ([['N0', west, 60, models.north], ['S0', east, 120, models.south]] as const).map(([lane, stop, start, model]) => {
    scene.add(model.root);
    return { model, guide: new GuidedBus(model.root, sector, world.terrain, lane, stop, start) };
  });
  const buses = fleet.map((b) => b.guide);

  let follow = false;
  /** Vuelta que da el dedo alrededor del autobús mientras se le sigue. */
  let orbit = 0;
  const setFollow = (on: boolean): void => {
    if (follow && !on) walker.land();
    [follow, orbit] = [on, 0];
    walker.steer = on ? (yaw) => (orbit += yaw) : null;
  };
  const setFlying = (on: boolean): void => {
    setFollow(false);
    if (on) walker.flying = true;
    else walker.land();
  };
  let current = 0;
  const goTo = (i: number): void => {
    const v = VIEWS[i];
    if (!v) return;
    setFollow(false);
    current = i;
    const y = v.y ?? world.terrain.height(v.x, v.z) + 1.65;
    const [dx, dy, dz] = [v.to[0] - v.x, v.to[1] - y, v.to[2] - v.z];
    walker.place(v.x, v.y, v.z, Math.atan2(-dx, -dz), Math.atan2(dy, Math.hypot(dx, dz)), v.fov);
    setHash('vista', String(i + 1));
  };

  VIEWS.forEach((v, i) => {
    const button = document.createElement('button');
    button.textContent = String(i + 1);
    button.title = v.name;
    button.onclick = () => goTo(i);
    $('views').append(button);
  });
  document.querySelectorAll<HTMLButtonElement>('[data-mood]').forEach((b) => (b.onclick = () => setMood(b.dataset['mood'] as Mood)));
  const volumes = $('volumes');
  volumes.onclick = () => {
    world.volumes.visible = !world.volumes.visible;
    volumes.setAttribute('aria-pressed', String(world.volumes.visible));
  };
  for (const [id, key, value] of [['quality', 'calidad', quality], ['engine', 'motor', engine.name]] as const) {
    const select = $<HTMLSelectElement>(id);
    select.value = value;
    select.onchange = () => (setHash(key, select.value), location.reload());
  }
  addEventListener('keydown', (e) => {
    if (/^Digit\d$/.test(e.code)) goTo((Number(e.code.slice(5)) + 9) % 10);
    if (mobile) return; // en el móvil mandan los botones
    if (e.code === 'KeyV') setFlying(!walker.flying || follow);
    if (e.code === 'KeyB') setFollow(!follow);
    if (e.code === 'KeyH') document.body.classList.toggle('clean');
  });
  const p = Object.entries(sector.provenance).reduce((sum, [, c]) => sum + (c['real'] ?? 0), 0);
  $('note').textContent = `Modelado: las Government Offices de Great George Street y el Foreign Office por todos sus lados, el frente de la Cabinet Office, el Ministerio de Defensa, Banqueting House, Horse Guards, el Old Admiralty Building, la Admiralty Citadel, Admiralty Arch, Admiralty House, el Ripley Building con la pantalla de Adam, Trafalgar Square con la Columna de Nelson, la National Gallery y St Martin-in-the-Fields, el Parlamento con Westminster Hall, la Abadía, St Margaret’s, diez monumentos y diecinueve estatuas (varias, figuras neutras), Elizabeth Tower, puente de Westminster, Downing Street 10, 11 y 12, London Eye, Old War Office, County Hall, hospital St Thomas’, Duck Island Cottage, Blue Bridge, St James’s Park, palacio de Buckingham, Victoria Memorial, río, árboles, autobús y calle. Las casas corrientes (${sector.buildings.filter((b) => !b.pending).length}) comparten un mismo modelo en cuatro acabados: planta real, aspecto no. Del palacio, el frente a The Mall sigue referencias; los demás lados van simplificados. La composición de varias casas de la acera este es estimada, y el letrero del pub, ficticio. ${p} elementos con posición real; semáforos, marcas y fases, estimados. Autobuses guiados por el carril, sin física; interior provisional.`;

  const ui = mobile ? new MobileUi(walker, { view: (step) => goTo((current + step + VIEWS.length) % VIEWS.length), follow: () => setFollow(!follow), fly: () => setFlying(!walker.flying || follow) }) : null;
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
  setMood(params.get('luz') && params.get('luz')! in MOODS ? (params.get('luz') as Mood) : 'sol');
  goTo(Number(params.get('vista') ?? 1) - 1);

  const focus = new Vector3();
  const shade = new Vector3();
  const busBox = new Box3();
  /** La zona con sombras es una columna de base cuadrada a lo largo del sol; aquí, el cilindro que la envuelve. */
  const casts: Casts = (centre, radius) => shade.subVectors(centre, sun.target.position).cross(MOODS[mood].sun).length() < SHADOW * Math.SQRT2 + radius;
  const place = (time: number, dt: number): void => {
    for (const bus of buses) bus.update(dt, time);
    if (follow && walker.moving) setFollow(false); // andar es dejar de seguirlo
    if (follow) {
      const { position, rotation } = buses[0]!.object;
      const [s, c] = [Math.sin(rotation.y + orbit), Math.cos(rotation.y + orbit)];
      const [ahead, side] = [Math.sin(rotation.y) * 4, Math.cos(rotation.y) * 4];
      camera.position.lerp(focus.set(position.x + s * 13 - c * 5, position.y + 4.2, position.z + c * 13 + s * 5), Math.min(1, dt * 3));
      const [dx, dy, dz] = [position.x - ahead - camera.position.x, position.y + 2.4 - camera.position.y, position.z - side - camera.position.z];
      [walker.yaw, walker.pitch, walker.flying] = [Math.atan2(-dx, -dz), Math.atan2(dy, Math.hypot(dx, dz)), true];
    }
    walker.update(dt);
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
      model.apply(guide, distance);
    }
  };

  let last = performance.now();
  let clock = 0;
  let frames = 0;
  let since = last;
  let drawn = 0;
  const frame = (now: number): void => {
    const dt = Math.min(0.1, (now - last) / 1000);
    last = now;
    requestAnimationFrame(frame);
    ui?.check();
    if (ui && !ui.playing) return void ([frames, since] = [0, now]); // en vertical o en la entrada no gasta batería
    clock += dt;
    place(clock, dt);
    if (ui) {
      engine.shadows?.(drawn++ % 2 === 0);
      ui.sync(world.pending ? 'Cargando detalle…' : follow ? 'Siguiendo al autobús' : VIEWS[current]!.name, follow);
    }
    if (stale) resize();
    engine.render(scene, camera);
    frames++;
    if (ui && now - since > 1500) stale = governor.measure((frames * 1000) / (now - since)) || stale;
    if (now - since > (ui ? 1500 : 500)) {
      const { calls, triangles } = engine.counts();
      $('stats').textContent = `${((frames * 1000) / (now - since)).toFixed(0)} FPS  ${engine.name}\n${calls} llamadas\n${(triangles / 1e6).toFixed(2)} M triángulos${world.pending ? '\ncargando detalle…' : ''}`;
      [frames, since] = [0, now];
    }
  };
  // lo de alrededor llega antes de quitar la espera; el resto, sobre la marcha
  camera.updateMatrixWorld();
  await world.settle(camera.position, DETAIL);
  place(clock, 0.0001);
  DefaultLoadingManager.onProgress = () => undefined;
  engine.warm(scene, camera); // compila los materiales durante la carga, no al girarse por primera vez
  for (const id of ['top', 'info', 'stats']) $(id).hidden = false;
  $('load').hidden = true;
  // gancho para capturas y pruebas automáticas
  Object.assign(window, {
    muestra: {
      ready: true,
      /** Coloca la vista y espera a tener todo el detalle, para que las capturas salgan siempre iguales. */
      set: async (view: number, light: Mood, time = 0, draw = true) => {
        if (light !== mood) setMood(light);
        for (let t = clock; t < time; t += 0.05) for (const bus of buses) bus.update(0.05, t);
        clock = Math.max(clock, time);
        goTo(view);
        place(clock, 0.0001);
        await world.settle(camera.position, DETAIL, true);
        if (draw) engine.render(scene, camera);
        return engine.counts();
      },
      /** Coloca la cámara junto a un autobús, en sus ejes: acera −X, morro −Z. */
      beside: (index: number, from: readonly [number, number, number], to: readonly [number, number, number]) => {
        const { root } = fleet[index]!.model;
        root.updateMatrixWorld(true);
        camera.position.copy(root.localToWorld(focus.set(...from)));
        root.localToWorld(focus.set(...to)).sub(camera.position);
        [walker.yaw, walker.pitch, walker.flying] = [Math.atan2(-focus.x, -focus.z), Math.atan2(focus.y, Math.hypot(focus.x, focus.z)), true];
        place(clock, 0.0001);
        engine.render(scene, camera);
        return engine.counts();
      },
      /** Separación en metros entre cada rueda y el asfalto dibujado. */
      wheelGaps: () => fleet.map(({ model }) => model.wheels().map((w) => {
        const [hit] = new Raycaster(w, new Vector3(0, -1, 0), 0, 3).intersectObjects(world.road);
        return hit ? hit.distance - 0.475 : NaN;
      })),
      device: () => ({ mobile, quality, scale: governor.scale, playing: ui?.playing ?? true, x: camera.position.x, y: camera.position.y, z: camera.position.z, yaw: walker.yaw, fov: camera.fov, follow, flying: walker.flying, running: walker.running, pending: world.pending, free: !world.blocked(camera.position.x, camera.position.z) }),
      pixels: (w: number, h: number) => engine.pixels?.(scene, camera, w, h),
      buses: () => buses.map((b) => [b.object.position.x, b.object.position.z, b.speed, b.doors]),
    },
  });
  if (!params.has('quieto')) requestAnimationFrame(frame);
}

main().catch((error: unknown) => {
  fail(error instanceof Error ? error.message : String(error));
  console.error(error);
});
