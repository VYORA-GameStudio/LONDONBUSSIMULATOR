import { Box3, CircleGeometry, Color, Group, InstancedMesh, Matrix4, Mesh, MeshBasicMaterial, MeshStandardMaterial, Object3D, Path, PointLight, Shape, ShapeGeometry, Vector3 } from 'three';
import type { Camera, Scene, Texture } from 'three';
import { type Horizon, type Point2, CLIMB, type SectorData, Terrain, contains } from '#core';
import streetUrl from '../../../assets-src/street/street.glb?url';
import parkUrl from '../../../assets-src/street/park.glb?url';
import piecesUrl from '../../../assets-src/street/piezas.glb?url';
import monumentsUrl from '../../../assets-src/landmarks/monuments.glb?url';
import eyeUrl from '../../../assets-src/landmarks/london_eye.glb?url';
import towerUrl from '../../../assets-src/landmarks/elizabeth_tower.glb?url';
import { Batches } from './batches.ts';
import { FAR_URLS, MATERIALS_URL, farPieces, restore } from './far.ts';
import { buildHouses, loadHouses, outsideLevel } from './houses.ts';
import { load } from './load.ts';
import { Levels, type Source, createHorizon, single, tiles } from './levels.ts';
import { Plain } from './plain.ts';
import { type Casts, Scatter } from './scatter.ts';
import type { Mood } from './sky.ts';
import { Stream } from './stream.ts';
import { lightAt } from './vehicles.ts';
import { Jets } from './jets.ts';
import { Water } from './water.ts';

/** Agua de la taza alta de las dos fuentes, en el sistema de Trafalgar Square (`FOUNTAINS` en trafalgar.py). */
const JETS = [[-25, 13.03, -34.4], [25.5, 13.03, -34.7]] as const;

/** Dos niveles de detalle por bloque: `buildings/<bloque>/lod0.glb` y `lod1.glb`. */
const BLOCKS = import.meta.glob<string>('../../../assets-src/buildings/*/lod*.glb', { query: '?url', import: 'default', eager: true });

/** Edificios contiguos: se descargan juntos y comparten lotes, para dibujar con menos órdenes. */
const QUARTERS: readonly (readonly string[])[] = [
  ['treasury', 'treasury_south', 'treasury_west', 'treasury_towers', 'treasury_courts'],
  ['foreign_office', 'foreign_office_rest', 'downing_street', 'cabinet_office'],
  ['parliament', 'parliament_towers', 'westminster_hall', 'abbey', 'st_margarets'],
  ['dover_house', 'horse_guards', 'parade'],
  ['defence', 'banqueting_house', 'old_war_office', 'whitehall_south'],
  ['admiralty', 'admiralty_house', 'citadel', 'whitehall_22'],
  ['buckingham_palace', 'buckingham_ranges', 'victoria_memorial'],
];
/** La versión media pesa poco y da casi todas las sombras: va en grupos mayores. */
const DISTRICTS: readonly (readonly string[])[] = [
  [...QUARTERS[0]!, ...QUARTERS[1]!, ...QUARTERS[2]!],
  [...QUARTERS[3]!, ...QUARTERS[4]!, 'statues', 'east'],
  [...QUARTERS[5]!, 'admiralty_arch', 'whitehall_north', 'hotel_metropole', 'hotel_victoria', 'hotel_scotland_yard', 'liberal_club', 'whitehall_court'],
  ['trafalgar_square', 'nelsons_column', 'national_gallery', 'st_martin', 'canada_house', 'south_africa_house', 'charing_cross'],
  QUARTERS[6]!,
  ['embankment_place', 'station_hotel', 'eleanor_cross', 'embankment_station', 'playhouse', 'west_strand', 'hungerford'],
];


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
  // estación: frente del hotel al Strand y gran arco al río; sitio, tono e intensidad, estimados
  'station-hotel': [12, 35, 58].map((x) => ({ at: [x, 13.6, 12] as const, color: 0xffd9a8, intensity: 24, range: 42, decay: 1, reach: 170, out: [0, 0, 1] as const })),
  'west-strand': [[-36, 60], [-14, 38], [10, 13], [40, -20], [-62, 34], [-62, 0], [20, -48]].map(([x, z]) => ({ at: [x!, 14.2, z!] as const, color: 0xffe2b8, intensity: 24, range: 32, decay: 1, reach: 170 })),
  playhouse: [[8, -6], [24, -6], [38, -4]].map(([x, z]) => ({ at: [x!, 6.6, -z!] as const, color: 0xffd9a8, intensity: 26, range: 34, decay: 1, reach: 170 })),
  'embankment-station': [{ at: [16.2, 7.4, 1.6], color: 0xfff0dc, intensity: 14, range: 16, decay: 1.2, reach: 130 }, { at: [16.6, 7.4, -27.6], color: 0xfff0dc, intensity: 14, range: 16, decay: 1.2, reach: 130 }], // bajo las marquesinas
  'eleanor-cross': [{ at: [3, 13.4, 6], color: 0xffe2bb, intensity: 22, range: 26, decay: 1, reach: 170 }],
  'embankment-place': [28, 57.6].map((x) => ({ at: [x, 31, -173] as const, color: 0xfff0dc, intensity: 130, range: 44, decay: 1, reach: 460, out: [0, 0, -1] as const })),
  // junto al tablero, en cada mástil de las pasarelas: alumbran el paso y los tirantes; sitio, tono e intensidad, estimados
  hungerford: [-7.8, 42.3].flatMap((z) => [-22, 14, 51.6, 77, 102.4, 127, 152.6, 178, 204.9, 231, 258.2, 279].map((x) => ({ at: [x, 16.5, z] as const, color: 0xfff0dc, intensity: 15, range: 34, decay: 1.1, reach: 75 }))),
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
  /** Ha cambiado lo que da sombra: hay que rehacerlas. */
  changed = true;
  /** Casas corrientes. */
  readonly volumes: Group;
  /** Piezas de asfalto. */
  readonly road: Mesh[] = [];
  readonly #sector: SectorData;
  readonly #materials = new Map<string, MeshStandardMaterial[]>();
  readonly #original = new Map<MeshStandardMaterial, { color: Color; roughness: number }>();
  readonly #horizon: Horizon = createHorizon();
  readonly #levels: Levels;
  readonly #batches = new Batches();
  readonly #stream: Stream;
  readonly #known = new Map<string, MeshStandardMaterial>();
  readonly #plain: Plain;
  readonly #houseLevels: Levels;
  /** Lo que se mueve o no va en lotes: se apaga entero cuando queda tapado. */
  readonly #loose: { root: Object3D; box: Box3 }[];
  #covered = true;
  readonly #last = new Vector3();
  /** Lo que queda por hacer de la última mirada: con 2, árboles y farolas; con 1, casas. */
  #left = 0;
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

  private constructor(scene: Scene, sector: SectorData, street: Group, park: Group, pieces: Group, tower: Group, eye: Group, monuments: Group, library: Group, far: readonly Group[], houses: MeshStandardMaterial[]) {
    this.#sector = sector;
    this.terrain = new Terrain(sector);
    // el parque toma las imágenes del suelo de la calle
    const paving = new Map<string, Mesh['material']>();
    street.traverse((o) => o instanceof Mesh && paving.set(materialName(o), o.material));
    park.traverse((o) => o instanceof Mesh && (o.material = paving.get(materialName(o)) ?? o.material));
    const near = far[0]!.userData['boxes'] as Record<string, readonly number[]>;
    far.forEach(restore);
    this.#shareTextures(library, monuments, pieces, street, ...far);
    this.#plain = new Plain(this.#known.values());
    for (const root of [monuments, ...far]) root.traverse((o) => o instanceof Mesh && this.#plain.adopt(o));
    this.#prepare(library);
    monuments.updateMatrixWorld(true);
    const [middle, distant] = far.map(farPieces) as [Map<string, Group>, Map<string, Group>];
    const places = new Map<string, { readonly prefix: string; readonly matrix: Matrix4 }>();
    this.#stream = new Stream(this.#batches, async (url) => {
      const root = await load(url);
      const { prefix, matrix } = places.get(url)!;
      root.applyMatrix4(matrix);
      return new Map(root.children.map((o) => [prefix + (o.userData['name'] as string), o]));
    }, (node) => {
      node.traverse((o) => o instanceof Mesh && ((o.material = this.#shared(o)), this.#plain.adopt(o)));
      this.#prepare(node);
    });
    const swaps = new Map<string, Source>();
    const groups = new Map<string, { level: 0 | 1; sources: Map<string, Source>; urls: string[] }>();
    for (const mark of sector.landmarks.filter((m) => m.asset.startsWith('buildings/'))) {
      const pivot = placed(mark);
      const block = mark.asset.replace('buildings/', '');
      const prefix = `${block}/`;
      const own = new Map<string, Source>();
      for (const [name, middling] of middle) {
        if (!name.startsWith(prefix)) continue;
        const [far, box] = [distant.get(name), near[name]];
        if (!far || !box) throw new Error(`falta la versión lejana o la caja de ${name}`);
        pivot.add(middling, far); // no entra en la escena: lo dibujan los lotes
        const source: Source = { versions: [null, null, middling, far], box: new Box3(new Vector3(...box.slice(0, 3)), new Vector3(...box.slice(3))) };
        own.set(name, source);
        swaps.set(name, source);
      }
      pivot.updateMatrixWorld(true);
      for (const level of [0, 1] as const) {
        const url = BLOCKS[`../../../assets-src/${mark.asset}/lod${level}.glb`]!;
        places.set(url, { prefix, matrix: pivot.matrixWorld });
        const key = `${level} ${[QUARTERS, DISTRICTS][level]!.find((q) => q.includes(block))?.[0] ?? block}`;
        const group = groups.get(key) ?? { level, sources: new Map<string, Source>(), urls: [] };
        groups.set(key, group);
        group.urls.push(url);
        for (const [name, source] of own) group.sources.set(name, source);
      }
    }
    for (const { level, sources, urls } of groups.values()) this.#stream.add(urls, level, sources);
    this.#monuments = sector.monuments.flatMap(({ id }) => {
      const o = monuments.getObjectByName(id);
      return o ? new Box3().setFromObject(o) : ([...swaps].find(([name]) => name.endsWith(`/${id}`))?.[1].box ?? []);
    });
    this.#loose = [this.#clockTower(tower), this.#londonEye(eye)].map((root) => ({ root, box: new Box3().setFromObject(root) }));
    scene.add(...this.#loose.map((q) => q.root));
    for (const root of [street, park, tower, eye, this.#wheel, monuments, pieces, ...[...swaps.values()].flatMap(({ versions }) => versions.filter((v) => v) as Object3D[])]) this.#prepare(root);
    const blockPieces = [...swaps.values()];
    const pieceSets = [...blockPieces, ...monuments.children.map(single), ...tiles(street), ...tiles(park)];
    this.#batches.add([...new Set(pieceSets.flatMap(({ versions }) => versions.filter((v) => v !== undefined && v !== null)))]);
    this.#levels = new Levels(this.#batches, this.#horizon, pieceSets);
    scene.add(this.#batches.root);
    const trees = [middle, distant].flatMap((pieces, i) => [0, 1, 2].map((k) => {
      const tree = new Group();
      tree.name = `arbol${k}_lod${i + 2}`;
      tree.add(...[...pieces].filter(([name]) => name.startsWith(`piezas/arbol${k}_`)).map(([, part]) => part)); // tronco y copa
      this.#prepare(tree);
      return tree;
    }));
    this.#scatter = new Scatter([...pieces.children, ...trees], sector, this.terrain, this.#horizon);
    this.#lamps.push(...this.#scatter.lamps);
    for (const [name, { box }] of swaps) if (/\/(candelabro|farola)/.test(name)) this.#lamps.push(box.getCenter(new Vector3()).setY(box.min.y + 4)); // farolas del puente, del Arco y de la plaza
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
    const homeBatches = new Batches().add([...new Set(homes.flatMap(({ versions }) => [...versions] as Object3D[]))]);
    this.#houseLevels = new Levels(homeBatches, this.#horizon, homes);
    this.volumes = homeBatches.root;
    scene.add(this.volumes);
    this.#lenses = this.#buildLenses();
    scene.add(this.#lenses);
  }

  static async create(scene: Scene, sector: SectorData): Promise<World> {
    const [street, park, pieces, tower, eye, monuments, library, lod2, lod3, houses] = await Promise.all([
      load(streetUrl), load(parkUrl), load(piecesUrl), load(towerUrl), load(eyeUrl), load(monumentsUrl), load(MATERIALS_URL), load(FAR_URLS[0]), load(FAR_URLS[1]), loadHouses(),
    ]);
    return new World(scene, sector, street, park, pieces, tower, eye, monuments, library, [lod2, lod3], houses);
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

  /** Un solo material por nombre: vale el primero que traiga imagen. */
  #shareTextures(...roots: readonly Group[]): void {
    const known = this.#known;
    for (const root of roots) root.traverse((o) => o instanceof Mesh && !known.get(materialName(o))?.map && (!known.has(materialName(o)) || (o.material as MeshStandardMaterial).map) && known.set(materialName(o), o.material as MeshStandardMaterial));
    for (const material of known.values()) {
      const source = known.get(material.userData['mapa'] as string);
      if (source && source !== material) Object.assign(material, { map: source.map, normalMap: source.normalMap, roughnessMap: source.roughnessMap, metalnessMap: source.metalnessMap, roughness: source.roughness, metalness: source.metalness });
      material.normalScale.copy(source?.normalScale ?? material.normalScale);
    }
    for (const root of roots) root.traverse((o) => o instanceof Mesh && (o.material = this.#shared(o)));
  }

  #shared(o: Mesh): MeshStandardMaterial {
    const material = this.#known.get(materialName(o));
    if (!material) throw new Error(`material desconocido: ${materialName(o)} (node pipeline/blender/materials.ts)`);
    return material;
  }

  #prepare(root: Object3D): void {
    root.traverse((o) => {
      if (!(o instanceof Mesh)) return;
      const material = o.material as MeshStandardMaterial;
      const flat = /pintura|tactil|asfalto|losa|grava|cesped/.test(material.name);
      o.castShadow = !flat && !/^(vidrio|estor)$/.test(material.name); // el estor queda detrás del muro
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

  /** Plantas de los monumentos, para las colisiones: [x0, z0, x1, z1]. */
  get monuments(): [number, number, number, number][] {
    return this.#monuments.filter((b) => b.min.y < this.terrain.height((b.min.x + b.max.x) / 2, (b.min.z + b.max.z) / 2) + 2).map((b) => [b.min.x, b.min.z, b.max.x, b.max.z]);
  }

  /** Si ese volumen queda detrás de los edificios. */
  hides = (box: Box3): boolean => this.#covered && this.#horizon.hides(box);

  /** Descargas que faltan para ver con detalle lo que hay alrededor. */
  get pending(): number {
    return this.#stream.missing();
  }

  /** Espera a que llegue lo cercano; con `ahead`, también lo que se pide por adelantado. Si no hay conexión, no se queda esperando. */
  async settle(eye: Vector3, detailRadius: number, ahead = false, report?: (part: number) => void): Promise<void> {
    let most = 0;
    do {
      const gone = this.#stream.look(eye, detailRadius, ahead);
      this.#stream.build(Infinity);
      this.#levels.update(eye, detailRadius, this.#covered);
      this.#batches.remove(gone);
      const missing = this.#stream.missing(ahead);
      most = Math.max(most, missing);
      report?.(most ? 1 - missing / most : 1);
      if (!missing || this.#stream.failing) return;
      await new Promise((done) => setTimeout(done, 30));
    } while (true);
  }

  /** Nivel de detalle, semáforos y farolas cercanas. */
  update(camera: Camera, time: number, detailRadius: number, casts: Casts, sunMoved: boolean, mirrors: readonly Camera[] = []): void {
    const eye = camera.position;
    const covered = this.volumes.visible; // sin las casas se ve lo que hay detrás
    // mirar alrededor es lo que más procesador gasta: en marcha se hace cada metro escaso y repartido en tres fotogramas
    const pace = this.#last.distanceTo(eye);
    this.#last.copy(eye);
    const moving = pace > 0.04 && pace < 1;
    const looked = this.#horizon.look(eye.x, eye.y, eye.z, moving ? 0.9 : 0.2) || covered !== this.#covered;
    this.#covered = covered;
    const [trees, homes] = looked && !moving ? [true, true] : [this.#left === 2, this.#left === 1];
    this.#left = looked ? (moving ? 2 : 0) : Math.max(0, this.#left - 1);
    this.#scatter.update(camera, detailRadius, casts, trees, covered, sunMoved, mirrors);
    // aunque no se mueva, se vuelve a mirar mientras falte algo: puede haber sitio para otra descarga
    const gone = looked || this.#stream.missing(true) ? this.#stream.look(eye, detailRadius) : [];
    const fresh = this.#stream.build(3);
    if (looked || fresh || gone.length) this.#levels.update(eye, detailRadius, covered);
    this.changed ||= fresh || gone.length > 0;
    if (gone.length) this.#batches.remove(gone);
    if (homes) {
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

  /** Dentro de un edificio, de una fachada terminada o de un monumento, en el agua o fuera de la zona. Desde `feet` tampoco se salta de una pasarela ni se atraviesa una escalera. */
  blocked = (x: number, z: number, feet?: number): boolean => {
    const inside = (outline: readonly Point2[]): boolean => near(outline, x, z) && contains(outline, x, z);
    const [x0, z0, x1, z1] = this.#sector.bounds;
    if (x < x0 + 1 || z < z0 + 1 || x > x1 - 1 || z > z1 - 1 || !contains(this.#sector.outline, x, z) || this.terrain.onWater(x, z, feet)) return true;
    if (feet !== undefined) {
      if (this.terrain.low(x, z, feet) || this.terrain.height(x, z, feet) < feet - CLIMB) return true;
      if (this.terrain.aloft(x, z, feet)) return false; // lo que haya debajo no estorba
    }
    if (this.#sector.solids.some(inside) || this.#monuments.some((b) => x > b.min.x && x < b.max.x && z > b.min.z && z < b.max.z)) return true;
    return this.volumes.visible && this.#sector.buildings.some((b) => inside(b.outline));
  };
}

type Landmark = SectorData['landmarks'][number];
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
