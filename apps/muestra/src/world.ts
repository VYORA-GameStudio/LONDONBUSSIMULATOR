import { Box3, CircleGeometry, Color, Group, InstancedMesh, Mesh, MeshBasicMaterial, MeshStandardMaterial, Object3D, Path, PointLight, Shape, ShapeGeometry, Vector3 } from 'three';
import type { Camera, Scene, Texture } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { type Horizon, type Point2, type SectorData, Terrain, contains } from '#core';
import streetUrl from '../../../assets-src/street/street.glb?url';
import parkUrl from '../../../assets-src/street/park.glb?url';
import piecesUrl from '../../../assets-src/street/piezas.glb?url';
import monumentsUrl from '../../../assets-src/landmarks/monuments.glb?url';
import eyeUrl from '../../../assets-src/landmarks/london_eye.glb?url';
import towerUrl from '../../../assets-src/landmarks/elizabeth_tower.glb?url';
import { Batches } from './batches.ts';
import { FAR_URLS, farPieces } from './far.ts';
import { buildHouses, loadHouses, outsideLevel } from './houses.ts';
import { Levels, type Source, type Versions, createHorizon, single, tiles } from './levels.ts';
import { type Casts, Scatter } from './scatter.ts';
import type { Mood } from './sky.ts';
import { lightAt } from './vehicles.ts';
import { Jets } from './jets.ts';
import { Water } from './water.ts';

/** Agua de la taza alta de las dos fuentes, en el sistema de Trafalgar Square (`FOUNTAINS` en trafalgar.py). */
const JETS = [[-25, 13.03, -34.4], [25.5, 13.03, -34.7]] as const;

/** Dos niveles de detalle por bloque: `buildings/<bloque>/lod0.glb` y `lod1.glb`. */
const BLOCKS = import.meta.glob<string>('../../../assets-src/buildings/*/lod*.glb', { query: '?url', import: 'default', eager: true });

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
export const load = async (url: string): Promise<Group> => (await loader.loadAsync(url)).scene;

const LENS_Z = [3.18, 2.86, 2.54] as const;
const WALK_Z = [2.52, null, 2.24] as const; // hombre rojo y hombre verde
/** London Eye: cota del eje y duración de una vuelta, unos 30 minutos. */
const AXLE = 73.5;
const TURN_TIME = 1800;
/** Giro de un semáforo según el lado al que mira. */
const TURN = { S: 0, E: Math.PI / 2, N: Math.PI, W: -Math.PI / 2 } as const;
const LENS_ON = [0xff2a1c, 0xffa21a, 0x19e07c] as const;

/** Luz de una farola. */
const LAMP = { color: 0xffc48a, intensity: 150, range: 42, decay: 1.7 } as const;
/** Focos nocturnos por monumento: sitio local [derecha, alto, delante]. La fachada del palacio lleva LED de blanco cálido (LEDs Magazine); sitios e intensidades, estimados. */
const FLOODS: Readonly<Record<string, readonly { readonly at: readonly [number, number, number]; readonly color: number; readonly intensity: number; readonly range: number; readonly decay: number; readonly out?: readonly [number, number, number]; readonly reach?: number }[]>> = {
  'victoria-memorial': [[0, 5, 15], [-13, 5, -7.5], [13, 5, -7.5]].map(([x, y, z]) => ({ at: [x!, y!, z!], color: 0xffe2bb, intensity: 150, range: 40, decay: 1.6 })),
  'buckingham-palace': [26, 81.7].map((x) => ({ at: [x, 1.5, 21], color: 0xffd6a0, intensity: 110, range: 62, decay: 1 })),
  // emisores bajo la rasante: bañan la fachada sin charcos de luz en el suelo. La explanada y el patio de Whitehall no se ven a la vez: cada lado se enciende solo delante de su fachada
  'horse-guards': [
    ...[18, 44, 70].map((x) => ({ at: [x, -4.5, -72] as const, color: 0xffd9a8, intensity: 52, range: 46, decay: 1, out: [0, 0, -1] as const })),
    ...[30, 58].map((x) => ({ at: [x, -4.5, 0] as const, color: 0xffd9a8, intensity: 40, range: 40, decay: 1, out: [0, 0, 1] as const })),
  ],
  'trafalgar-square': [
    ...([[-13, 12], [13, -14]] as const).map(([x, z]) => ({ at: [x, 12, z] as const, color: 0xffe2bb, intensity: 60, range: 70, decay: 1, reach: 190 })),
    ...[-46, 0, 46].map((x) => ({ at: [x, 9, -86] as const, color: 0xffd9a8, intensity: 60, range: 62, decay: 1, reach: 190, out: [0, 0, 1] as const })),
    { at: [76, 9, -99] as const, color: 0xffe2bb, intensity: 55, range: 66, decay: 1, reach: 190, out: [-1, 0, 0.6] as const },
    { at: [70.5, 10.8, -3] as const, color: 0xffe2bb, intensity: 34, range: 46, decay: 1, reach: 150, out: [-0.7, 0, 0.7] as const }, // esquina de South Africa House
  ],
  'dover-house': [{ at: [22.24, 8.9, 1.4], color: 0xffd9a8, intensity: 9, range: 16, decay: 1.2, reach: 110 }], // bajo el pórtico
};
/** Desde qué distancia se encienden los focos de un monumento. */
const FLOOD_REACH = 360;

interface Flood {
  readonly at: Vector3;
  readonly color: number;
  readonly intensity: number;
  readonly range: number;
  readonly decay: number;
  /** Distancia desde la que se enciende; por defecto, FLOOD_REACH. */
  readonly reach?: number;
  /** Hacia dónde queda el público: con la cámara detrás de la fachada, el foco no gasta luz. */
  readonly out?: Vector3;
}

export class World {
  readonly terrain: Terrain;
  /** Casas corrientes. */
  readonly volumes: Group;
  /** Piezas de asfalto. */
  readonly road: Mesh[] = [];
  readonly #sector: SectorData;
  readonly #materials = new Map<string, MeshStandardMaterial[]>();
  readonly #original = new Map<MeshStandardMaterial, { color: Color; roughness: number }>();
  readonly #horizon: Horizon = createHorizon();
  readonly #levels: Levels;
  readonly #houseLevels: Levels;
  /** Lo que se mueve o no va en lotes: se apaga entero cuando queda tapado. */
  readonly #loose: { root: Object3D; box: Box3 }[];
  #covered = true;
  readonly #monuments: readonly Box3[];
  readonly #lenses: InstancedMesh;
  readonly #scatter: Scatter;
  readonly #water: Water;
  readonly #jets: Jets;
  readonly #wheel = new Group();
  readonly #lamps: Vector3[] = [];
  readonly #floods: readonly Flood[];
  readonly #pool: PointLight[] = [];
  readonly #houses: readonly MeshStandardMaterial[];
  #night = false;

  private constructor(scene: Scene, sector: SectorData, street: Group, park: Group, pieces: Group, tower: Group, eye: Group, monuments: Group, far: readonly Group[], blocks: readonly Block[], houses: MeshStandardMaterial[]) {
    this.#sector = sector;
    this.terrain = new Terrain(sector);
    // el parque toma las imágenes del suelo de la calle
    const paving = new Map<string, Mesh['material']>();
    street.traverse((o) => o instanceof Mesh && paving.set(materialName(o), o.material));
    park.traverse((o) => o instanceof Mesh && (o.material = paving.get(materialName(o)) ?? o.material));
    this.#shareTextures(blocks, monuments, pieces, street, ...far);
    monuments.updateMatrixWorld(true);
    const [middle, distant] = far.map(farPieces) as [Map<string, Group>, Map<string, Group>];
    const swaps: Source[] = [];
    for (const { mark, near, far } of blocks) {
      const pivot = placed(mark);
      const byName = new Map(far.children.map((o) => [o.name, o]));
      const pairs = near.children.map((node) => {
        const name = `${mark.asset.replace('buildings/', '')}/${(byName.get(node.name) ?? node).userData['name'] as string}`;
        const lesser = [middle, distant].map((m) => m.get(name));
        if (lesser.includes(undefined)) throw new Error(`falta la versión lejana de ${name}`);
        return [node, byName.get(node.name) ?? node, ...(lesser as Group[])] as const;
      });
      pivot.add(near, far, ...pairs.flatMap((q) => q.slice(2))); // no entra en la escena: lo dibujan los lotes
      pivot.updateMatrixWorld(true);
      for (const versions of pairs) swaps.push({ versions: versions as unknown as Versions, box: new Box3().setFromObject(versions[0]) });
    }
    this.#monuments = sector.monuments.flatMap(({ id }) => [monuments, ...blocks.map((b) => b.near)].flatMap((g) => g.getObjectByName(id) ?? [])).map((o) => new Box3().setFromObject(o));
    this.#loose = [this.#clockTower(tower), this.#londonEye(eye)].map((root) => ({ root, box: new Box3().setFromObject(root) }));
    scene.add(...this.#loose.map((q) => q.root));
    for (const root of [street, park, tower, eye, this.#wheel, monuments, pieces, ...swaps.flatMap(({ versions }) => [...versions] as Object3D[])]) this.#prepare(root);
    const pieceSets = [...swaps, ...monuments.children.map(single), ...tiles(street), ...tiles(park)];
    const batches = new Batches([...new Set(pieceSets.flatMap(({ versions }) => versions.filter((v) => v !== undefined)))]);
    this.#levels = new Levels(batches, this.#horizon, pieceSets);
    scene.add(batches.root);
    const trees = [middle, distant].flatMap((pieces, i) => [0, 1, 2].map((k) => {
      const tree = new Group();
      tree.name = `arbol${k}_lod${i + 2}`;
      tree.add(...[...pieces].filter(([name]) => name.startsWith(`piezas/arbol${k}_`)).map(([, part]) => part)); // tronco y copa
      this.#prepare(tree);
      return tree;
    }));
    this.#scatter = new Scatter([...pieces.children, ...trees], sector, this.terrain, this.#horizon);
    this.#lamps.push(...this.#scatter.lamps);
    for (const { versions: [near], box } of swaps) if (/^(candelabro|farola)/.test(near.name)) this.#lamps.push(box.getCenter(new Vector3()).setY(box.min.y + 4)); // farolas del puente, del Arco y de la plaza
    this.#water = new Water(sector.water);
    const square = sector.landmarks.find((q) => q.id === 'trafalgar-square')!;
    this.#jets = new Jets(JETS.map((q) => placed(square).position.clone().add(new Vector3(...q).applyEuler(placed(square).rotation))));
    scene.add(this.#scatter.root, this.#water.root, this.#jets.root);
    this.#floods = sector.landmarks.flatMap((mark) => {
      const root = placed(mark);
      root.updateMatrixWorld(true);
      return (FLOODS[mark.id] ?? []).map(({ out, ...f }) => ({ ...f, at: root.localToWorld(new Vector3(...f.at)), ...(out && { out: new Vector3(...out).transformDirection(root.matrixWorld) }) }));
    });
    for (let i = 0; i < 10; i++) {
      const light = new PointLight(LAMP.color, 0, LAMP.range, LAMP.decay);
      light.visible = false; // de día no cuentan en los materiales
      this.#pool.push(light);
      scene.add(light);
    }
    // más allá del sector no hay calles modeladas: un plano neutro evita que los edificios lejanos floten
    scene.add(surroundings(sector));
    this.#houses = houses;
    const homes = buildHouses(sector, houses);
    const homeBatches = new Batches([...new Set(homes.flatMap(({ versions }) => [...versions] as Object3D[]))]);
    this.#houseLevels = new Levels(homeBatches, this.#horizon, homes);
    this.volumes = homeBatches.root;
    scene.add(this.volumes);
    this.#lenses = this.#buildLenses();
    scene.add(this.#lenses);
  }

  static async create(scene: Scene, sector: SectorData): Promise<World> {
    const marks = sector.landmarks.filter((m) => m.asset.startsWith('buildings/'));
    const level = (asset: string, n: number): Promise<Group> => load(BLOCKS[`../../../assets-src/${asset}/lod${n}.glb`]!);
    const [street, park, pieces, tower, eye, monuments, lod2, lod3, houses, ...blocks] = await Promise.all([
      load(streetUrl), load(parkUrl), load(piecesUrl), load(towerUrl), load(eyeUrl), load(monumentsUrl), ...FAR_URLS.map(load), loadHouses(),
      ...marks.map(async (mark) => ({ mark, near: await level(mark.asset, 0), far: await level(mark.asset, 1) })),
    ] as const);
    return new World(scene, sector, street as Group, park as Group, pieces as Group, tower as Group, eye as Group, monuments as Group, [lod2 as Group, lod3 as Group], blocks as Block[], houses as MeshStandardMaterial[]);
  }

  /** Elizabeth Tower en su sitio, con las agujas en hora de Londres. */
  #clockTower(tower: Group): Group {
    const root = placed(this.#sector.landmarks.find((m) => m.id === 'elizabeth-tower')!);
    const at = root.position.clone();
    const turn = root.rotation.y;
    root.position.set(0, 0, 0);
    root.rotation.y = 0;
    root.add(tower);
    const parts = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/London', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }).formatToParts().map((q) => [q.type, Number(q.value)]));
    const minutes = parts['hour']! * 60 + parts['minute']!;
    const hands: Object3D[] = [];
    tower.traverse((o) => /^aguja_/.test(o.name) && hands.push(o));
    root.updateMatrixWorld(true);
    for (const hand of hands) {
      const [, kind, index] = hand.name.split('_');
      const side = (Number(index) * Math.PI) / 2;
      // eje propio en el centro de la esfera: la compresión desplaza el origen de la pieza
      const axis = new Group();
      axis.position.set(Math.sin(side) * 6.65, 56, Math.cos(side) * 6.65);
      axis.rotation.order = 'YXZ';
      axis.rotation.y = side;
      root.add(axis);
      axis.updateMatrixWorld(true);
      axis.attach(hand);
      axis.rotation.z = -(kind === 'hora' ? minutes / 720 : minutes / 60) * 2 * Math.PI;
    }
    root.position.copy(at);
    root.rotation.y = turn;
    return root;
  }

  /** London Eye en su sitio; la rueda cuelga de un grupo centrado en su eje para poder girar. */
  #londonEye(eye: Group): Group {
    const root = placed(this.#sector.landmarks.find((m) => m.id === 'london-eye')!);
    root.add(eye);
    this.#wheel.position.y = AXLE;
    root.add(this.#wheel);
    root.updateMatrixWorld(true);
    this.#wheel.attach(eye.getObjectByName('rueda')!);
    return root;
  }

  /** Un solo material por nombre: las imágenes van una vez, en el primer bloque que las usa. */
  #shareTextures(blocks: readonly Block[], ...others: readonly Group[]): void {
    const known = new Map<string, MeshStandardMaterial>();
    const roots = [...blocks.map((b) => b.near), ...blocks.map((b) => b.far), ...others];
    for (const root of roots) root.traverse((o) => o instanceof Mesh && !known.get(materialName(o))?.map && (!known.has(materialName(o)) || (o.material as MeshStandardMaterial).map) && known.set(materialName(o), o.material as MeshStandardMaterial));
    for (const material of known.values()) {
      const source = known.get(material.userData['mapa'] as string);
      if (source && source !== material) Object.assign(material, { map: source.map, normalMap: source.normalMap, roughnessMap: source.roughnessMap, metalnessMap: source.metalnessMap, roughness: source.roughness, metalness: source.metalness });
      material.normalScale.copy(source?.normalScale ?? material.normalScale);
    }
    for (const root of roots) root.traverse((o) => o instanceof Mesh && (o.material = known.get(materialName(o))!));
  }

  #prepare(root: Object3D): void {
    root.traverse((o) => {
      if (!(o instanceof Mesh)) return;
      const material = o.material as MeshStandardMaterial;
      const flat = /pintura|tactil|asfalto|losa|grava|cesped/.test(material.name);
      o.castShadow = !flat && material.name !== 'vidrio';
      o.receiveShadow = true;
      if (this.#original.has(material)) return;
      for (const map of [material.map, material.normalMap, material.roughnessMap] as (Texture | null)[]) if (map) map.anisotropy = 8;
      if (/pintura|tactil/.test(material.name)) Object.assign(material, { polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 });
      if (material.name === 'follaje') {
        Object.assign(material, { transparent: false, alphaTest: 0.45, alphaToCoverage: true, roughness: 1, envMapIntensity: 0.7 });
        material.color.setRGB(1.35, 1.25, 0.8); // sin el velo azul del cielo en la copa
      }
      if (material.name === 'vidrio') Object.assign(material, { depthWrite: false, opacity: 0.62, envMapIntensity: 1.5 });
      if (material.name === 'asfalto') this.road.push(o), (material.envMapIntensity = 0.8);
      this.#original.set(material, { color: material.color.clone(), roughness: material.roughness });
      this.#materials.set(material.name, [...(this.#materials.get(material.name) ?? []), material]);
    });
  }

  #buildLenses(): InstancedMesh {
    const geometry = new CircleGeometry(0.104, 18);
    const mesh = new InstancedMesh(geometry, new MeshBasicMaterial({ toneMapped: false }), this.#sector.signals.length * 3);
    const o = new Object3D();
    this.#sector.signals.forEach((s, i) => {
      const [x, z] = s.at;
      const walk = s.phase?.startsWith('walk');
      (walk ? WALK_Z : LENS_Z).forEach((y, k) => {
        const turn = TURN[s.faces];
        o.position.set(x + Math.sin(turn) * 0.289, this.terrain.height(x, z) + (y ?? 0), z + Math.cos(turn) * 0.289);
        o.rotation.y = turn;
        o.scale.setScalar(y === null ? 0 : walk ? 0.85 : 1);
        o.updateMatrix();
        mesh.setMatrixAt(i * 3 + k, o.matrix);
        mesh.setColorAt(i * 3 + k, new Color(0x050505));
      });
    });
    mesh.frustumCulled = false;
    return mesh;
  }

  setMood(mood: Mood): void {
    this.#night = mood === 'noche';
    for (const [material, base] of this.#original) {
      material.color.copy(base.color);
      material.roughness = base.roughness;
    }
    const each = (pattern: RegExp, change: (m: MeshStandardMaterial) => void): void => {
      for (const [name, list] of this.#materials) if (pattern.test(name)) list.forEach(change);
    };
    if (this.#night) {
      each(/asfalto|losa|granito_claro|tactil|pintura|grava/, (m) => {
        m.color.multiplyScalar(0.6);
        m.roughness *= m.name === 'asfalto' ? 0.24 : 0.34;
      });
    }
    for (const light of this.#pool) light.visible = this.#night;
    this.#water.setMood(mood);
    this.#jets.setMood(mood);
    for (const m of this.#houses) m.emissiveIntensity = this.#night ? 0.55 : 0;
    each(/^cristal_farola$/, (m) => (m.emissive.set(0xffc27a), (m.emissiveIntensity = this.#night ? 9 : 0)));
    each(/^esfera$/, (m) => (m.emissive.set(0xfff0c8), (m.emissiveIntensity = this.#night ? 1.6 : 0)));
    each(/^luz_noria$/, (m) => (m.emissive.set(0x9db8ff), (m.emissiveIntensity = this.#night ? 4 : 0)));
    each(/^estor$/, (m) => (m.emissive.set(0xffb46a), (m.emissiveIntensity = this.#night ? 0.9 : 0)));
  }

  /** Si ese volumen queda detrás de los edificios. */
  hides = (box: Box3): boolean => this.#covered && this.#horizon.hides(box);

  /** Nivel de detalle, semáforos y farolas cercanas. */
  update(camera: Camera, time: number, detailRadius: number, casts: Casts, sunMoved: boolean): void {
    const eye = camera.position;
    const covered = this.volumes.visible; // sin las casas se ve lo que hay detrás
    const looked = this.#horizon.look(eye.x, eye.y, eye.z) || covered !== this.#covered;
    this.#covered = covered;
    this.#scatter.update(camera, detailRadius, casts, looked, covered, sunMoved);
    if (looked) {
      this.#levels.update(eye, detailRadius, covered);
      this.#houseLevels.update(eye, detailRadius, covered);
      for (const { root, box } of this.#loose) root.visible = !(covered && box.distanceToPoint(eye) > 270 && this.#horizon.hides(box));
    }
    this.#water.update(time);
    this.#jets.update(camera, time);
    this.#wheel.rotation.z = (time / TURN_TIME) * 2 * Math.PI;
    this.#sector.signals.forEach((s, i) => {
      const light = lightAt(s.crossing, time, s.phase);
      const on = [light.startsWith('rojo'), light.endsWith('ámbar'), light === 'verde'];
      on.forEach((lit, k) => this.#lenses.setColorAt(i * 3 + k, COLOR.set(lit ? LENS_ON[k]! : 0x070707)));
    });
    this.#lenses.instanceColor!.needsUpdate = true;
    if (this.#night) this.#light(camera.position);
  }

  /** Reparte la reserva de luces: primero los focos de un monumento cercano, que entran poco a poco, y el resto a las farolas más próximas. */
  #light(eye: Vector3): void {
    const strength = (f: Flood): number => {
      const front = f.out ? (f.out.dot(eye) - f.out.dot(f.at) + 22) / 10 : 1;
      return Math.max(0, Math.min(1, ((f.reach ?? FLOOD_REACH) - f.at.distanceTo(eye)) / 60, front));
    };
    const floods = this.#floods.filter((f) => strength(f) > 0);
    const lamps = [...this.#lamps].sort((a, b) => a.distanceToSquared(eye) - b.distanceToSquared(eye));
    this.#pool.forEach((light, i) => {
      const flood = floods[i];
      const at = flood?.at ?? lamps[i - floods.length];
      const look = flood ?? LAMP;
      light.color.set(look.color);
      light.distance = look.range;
      light.decay = look.decay;
      light.intensity = !at ? 0 : flood ? look.intensity * strength(flood) : look.intensity;
      if (at) light.position.copy(at);
    });
  }

  /** Dentro de un edificio, de una fachada terminada o de un monumento, en el agua o fuera de la zona. */
  blocked = (x: number, z: number): boolean => {
    const inside = (outline: readonly Point2[]): boolean => near(outline, x, z) && contains(outline, x, z);
    const [x0, z0, x1, z1] = this.#sector.bounds;
    if (x < x0 + 1 || z < z0 + 1 || x > x1 - 1 || z > z1 - 1 || !contains(this.#sector.outline, x, z) || this.terrain.onWater(x, z)) return true;
    if (this.#sector.solids.some(inside) || this.#monuments.some((b) => x > b.min.x && x < b.max.x && z > b.min.z && z < b.max.z)) return true;
    return this.volumes.visible && this.#sector.buildings.some((b) => inside(b.outline));
  };
}

type Landmark = SectorData['landmarks'][number];
interface Block {
  readonly mark: Landmark;
  readonly near: Group;
  readonly far: Group;
}

/** Fuera de la zona no hay calles modeladas: un plano neutro, abierto en la zona y en el río, evita que lo lejano flote. */
function surroundings(sector: SectorData): Mesh {
  const ring = (shape: Path, points: readonly Point2[]): Path => {
    points.forEach(([x, z], i) => (i ? shape.lineTo(x, -z) : shape.moveTo(x, -z)));
    shape.closePath();
    return shape;
  };
  const shape = ring(new Shape(), [[-1900, -1300], [1800, -1300], [1800, 1700], [-1900, 1700]]) as Shape;
  shape.holes.push(ring(new Path(), sector.outline));
  const mesh = new Mesh(new ShapeGeometry(shape).rotateX(-Math.PI / 2), new MeshStandardMaterial({ color: 0x8b8a84, roughness: 1 }));
  mesh.position.y = outsideLevel(sector); // el río pasa por encima
  return mesh;
}

/** Marco de un activo: X local de `at` a `toward`, Z hacia la calle. */
function placed({ at, toward, base }: Landmark): Group {
  const root = new Group();
  root.position.set(at[0], base, at[1]);
  root.rotation.y = Math.atan2(-(toward[1] - at[1]), toward[0] - at[0]);
  return root;
}

const COLOR = new Color();
const near = (outline: readonly Point2[], x: number, z: number): boolean => Math.abs(outline[0]![0] - x) < 260 && Math.abs(outline[0]![1] - z) < 260;
const materialName = (o: Mesh): string => (o.material as MeshStandardMaterial).name;
