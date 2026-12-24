import { DirectionalLight, FogExp2, Group, Mesh, PerspectiveCamera, Scene, Vector3 } from 'three';
import type { DataTexture } from 'three';
import { QUALITY, type QualityName } from '#config';
import { parseSector } from '#core';
import raw from '../../../assets-src/sectors/parliament-street.json';
import { type EngineName, createEngine } from './engine.ts';
import { MOODS, type Mood, createSky } from './sky.ts';
import { GuidedBus } from './vehicles.ts';
import { VIEWS } from './views.ts';
import { Walker } from './walker.ts';
import { World, load } from './world.ts';

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
const params = new URLSearchParams(location.hash.slice(1));
const quality = (params.get('calidad') ?? 'medium') as QualityName;
const preset = QUALITY[quality] ?? QUALITY.medium;
/** Alrededor de la cámara; más lejos se usa la versión sin talla menuda. */
const DETAIL = { low: 45, medium: 80, high: 140 }[quality] ?? 80;
const SHADOW = { low: 45, medium: 60, high: 75 }[quality] ?? 60;

/** Solo existe si el activo del autobús ya está integrado. */
const busFiles = import.meta.glob<string>('../../../assets-src/buses/player/exterior.glb', { query: '?url', import: 'default' });

function setHash(key: string, value: string): void {
  params.set(key, value);
  history.replaceState(null, '', `#${params}`);
}

async function main(): Promise<void> {
  const engine = await createEngine((params.get('motor') ?? 'WebGL') as EngineName);
  document.body.prepend(engine.canvas);
  const scene = new Scene();
  const camera = new PerspectiveCamera(55, 1, 0.1, 1500);
  const sector = parseSector(raw);
  const world = await World.create(scene, sector);
  const walker = new Walker(camera, engine.canvas, world.terrain, world.blocked);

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
    document.querySelectorAll<HTMLButtonElement>('[data-mood]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset['mood'] === mood)));
    setHash('luz', mood);
  };

  const buses: GuidedBus[] = [];
  const busUrl = Object.values(busFiles)[0];
  if (busUrl) {
    const model = await load(await busUrl());
    model.traverse((o) => o instanceof Mesh && ((o.castShadow = !/glass|vidrio|cristal/i.test(o.name)), (o.receiveShadow = true)));
    const stops = sector.props.filter((p) => p.kind === 'parada').map((p) => p.at);
    const west = stops.find(([x, z]) => x < 160 && z < 250)!;
    const east = stops.find(([x, z]) => x > 160 && z < 200)!;
    for (const [lane, stop, start] of [['N0', west, 60], ['S0', east, 120]] as const) {
      const holder = new Group();
      holder.add(model.clone());
      scene.add(holder);
      const bus = new GuidedBus(holder, sector, world.terrain, lane, stop, start);
      buses.push(bus);
    }
  }

  let follow = false;
  const goTo = (i: number): void => {
    const v = VIEWS[i];
    if (!v) return;
    follow = false;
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
    if (e.code === 'KeyV') walker.flying = !walker.flying;
    if (e.code === 'KeyB') follow = !follow && buses.length > 0;
    if (e.code === 'KeyH') document.body.classList.toggle('clean');
  });
  const p = Object.entries(sector.provenance).reduce((sum, [, c]) => sum + (c['real'] ?? 0), 0);
  $('note').textContent = `Modelado: fachada de las Government Offices, Elizabeth Tower${buses.length ? ', autobús' : ''} y calle. En gris: ${sector.buildings.length} volúmenes sin modelar, con planta real y parte de las alturas estimadas. ${p} elementos con posición real; semáforos, marcas y fases, estimados. Movimiento guiado, sin física.`;

  const resize = (): void => {
    engine.resize(innerWidth, innerHeight, Math.min(devicePixelRatio, 2) * preset.renderScale);
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
  };
  addEventListener('resize', resize);
  resize();
  setMood(params.get('luz') && params.get('luz')! in MOODS ? (params.get('luz') as Mood) : 'sol');
  goTo(Number(params.get('vista') ?? 1) - 1);

  const focus = new Vector3();
  const place = (time: number, dt: number): void => {
    for (const bus of buses) bus.update(dt, time);
    if (follow && !walker.moving) {
      const { position, rotation } = buses[0]!.object;
      const [s, c] = [Math.sin(rotation.y), Math.cos(rotation.y)];
      camera.position.lerp(focus.set(position.x + s * 13 - c * 5, position.y + 4.2, position.z + c * 13 + s * 5), Math.min(1, dt * 3));
      const [dx, dy, dz] = [position.x - s * 4 - camera.position.x, position.y + 2.4 - camera.position.y, position.z - c * 4 - camera.position.z];
      [walker.yaw, walker.pitch, walker.flying] = [Math.atan2(-dx, -dz), Math.atan2(dy, Math.hypot(dx, dz)), true];
    }
    walker.update(dt);
    world.update(camera, time, DETAIL);
    // la sombra sigue a la cámara por pasos, para que no tiemble
    camera.getWorldDirection(focus);
    const ahead = SHADOW * 0.55;
    const cell = 2;
    const [x, z] = [camera.position.x + focus.x * ahead, camera.position.z + focus.z * ahead].map((v) => Math.round(v / cell) * cell) as [number, number];
    sun.target.position.set(x, 5, z);
    sun.position.copy(sun.target.position).addScaledVector(MOODS[mood].sun, 150);
  };

  let last = performance.now();
  let clock = 0;
  let frames = 0;
  let since = last;
  const frame = (now: number): void => {
    const dt = Math.min(0.1, (now - last) / 1000);
    last = now;
    clock += dt;
    place(clock, dt);
    engine.render(scene, camera);
    frames++;
    if (now - since > 500) {
      const { calls, triangles } = engine.counts();
      $('stats').textContent = `${((frames * 1000) / (now - since)).toFixed(0)} FPS  ${engine.name}\n${calls} llamadas\n${(triangles / 1e6).toFixed(2)} M triángulos`;
      [frames, since] = [0, now];
    }
    requestAnimationFrame(frame);
  };
  for (const id of ['top', 'info', 'stats']) $(id).hidden = false;
  $('load').hidden = true;
  // gancho para capturas y pruebas automáticas
  Object.assign(window, {
    muestra: {
      ready: true,
      set: (view: number, light: Mood, time = 0, draw = true) => {
        if (light !== mood) setMood(light);
        for (let t = clock; t < time; t += 0.05) for (const bus of buses) bus.update(0.05, t);
        clock = Math.max(clock, time);
        goTo(view);
        place(clock, 0.0001);
        if (draw) engine.render(scene, camera);
        return engine.counts();
      },
      pixels: (w: number, h: number) => engine.pixels?.(scene, camera, w, h),
      buses: () => buses.map((b) => [b.object.position.x, b.object.position.z, b.speed, b.doors]),
    },
  });
  if (!params.has('quieto')) requestAnimationFrame(frame);
}

main().catch((error: unknown) => {
  $('load').hidden = false;
  $('load').textContent = `No se ha podido iniciar: ${error instanceof Error ? error.message : String(error)}`;
  console.error(error);
});
