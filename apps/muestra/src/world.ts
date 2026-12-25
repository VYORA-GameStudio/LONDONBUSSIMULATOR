import { Box3, BufferGeometry, CircleGeometry, Color, DoubleSide, Float32BufferAttribute, Group, InstancedMesh, Matrix4, Mesh, MeshBasicMaterial, MeshStandardMaterial, Object3D, PointLight, RepeatWrapping, SRGBColorSpace, ShapeUtils, TextureLoader, Vector2, Vector3 } from 'three';
import type { Camera, Scene, Texture } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { type Point2, type SectorData, Terrain, contains, groundHeight } from '#core';
import streetUrl from '../../../assets-src/street/street.glb?url';
import facadeColorUrl from '../../../assets-src/facades/corriente_color.jpg?url';
import facadeNormalUrl from '../../../assets-src/facades/corriente_normal.jpg?url';
import facadeRoughUrl from '../../../assets-src/facades/corriente_rugosidad.jpg?url';
import monumentsUrl from '../../../assets-src/landmarks/monuments.glb?url';
import towerUrl from '../../../assets-src/landmarks/elizabeth_tower.glb?url';
import { Batches } from './batches.ts';
import type { Mood } from './sky.ts';
import { lightAt } from './vehicles.ts';

/** Dos niveles de detalle por bloque: `buildings/<bloque>/lod0.glb` y `lod1.glb`. */
const BLOCKS = import.meta.glob<string>('../../../assets-src/buildings/*/lod*.glb', { query: '?url', import: 'default', eager: true });

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
export const load = async (url: string): Promise<Group> => (await loader.loadAsync(url)).scene;

const LENS_Z = [3.18, 2.86, 2.54] as const;
const LENS_ON = [0xff2a1c, 0xffa21a, 0x19e07c] as const;

export class World {
  readonly terrain: Terrain;
  readonly volumes: Mesh;
  /** Piezas de asfalto. */
  readonly road: Mesh[] = [];
  readonly #sector: SectorData;
  readonly #materials = new Map<string, MeshStandardMaterial[]>();
  readonly #original = new Map<MeshStandardMaterial, { color: Color; roughness: number }>();
  readonly #swaps: { near: Object3D; far: Object3D | undefined; box: Box3; close: boolean }[] = [];
  readonly #batches: Batches;
  readonly #monuments: readonly Box3[];
  readonly #lenses: InstancedMesh;
  readonly #lamps: Vector3[] = [];
  readonly #pool: PointLight[] = [];
  #night = false;

  private constructor(scene: Scene, sector: SectorData, street: Group, tower: Group, monuments: Group, blocks: readonly Block[], facade: MeshStandardMaterial) {
    this.#sector = sector;
    this.terrain = new Terrain(sector);
    scene.add(street, monuments);
    this.#shareTextures(blocks, monuments);
    monuments.updateMatrixWorld(true);
    this.#monuments = sector.monuments.flatMap(({ id }) => monuments.getObjectByName(id) ?? []).map((o) => new Box3().setFromObject(o));
    for (const { mark, near, far } of blocks) {
      const pivot = placed(mark);
      pivot.add(near, far); // no entra en la escena: lo dibujan los lotes
      pivot.updateMatrixWorld(true);
      const byName = new Map(far.children.map((o) => [o.name, o]));
      for (const node of near.children) this.#swaps.push({ near: node, far: byName.get(node.name), box: new Box3().setFromObject(node), close: true });
    }
    scene.add(this.#clockTower(tower));
    for (const root of [street, tower, monuments, ...blocks.flatMap(({ near, far }) => [near, far])]) this.#prepare(root);
    this.#batches = new Batches(blocks.flatMap(({ near, far }) => [...near.children, ...far.children]));
    for (const { far } of this.#swaps) if (far) this.#batches.show(far, false);
    scene.add(this.#batches.root);
    street.traverse((o) => {
      if (o instanceof InstancedMesh && /farola/.test(`${o.name}${o.parent?.name}`) && materialName(o) === 'cristal_farola') {
        const m = new Matrix4();
        o.geometry.computeBoundingBox(); // la compresión cambia la escala local: se usa el centro del farol
        const lantern = o.geometry.boundingBox!.getCenter(new Vector3());
        for (let i = 0; i < o.count; i++) {
          o.getMatrixAt(i, m);
          this.#lamps.push(lantern.clone().applyMatrix4(m.premultiply(o.matrixWorld)));
        }
      }
    });
    for (let i = 0; i < 8; i++) {
      const light = new PointLight(0xffc48a, 0, 42, 1.7);
      this.#pool.push(light);
      scene.add(light);
    }
    // más allá del sector no hay calles modeladas: un plano neutro evita que los edificios lejanos floten
    const plain = new Mesh(new CircleGeometry(1500, 48).rotateX(-Math.PI / 2), new MeshStandardMaterial({ color: 0x8b8a84, roughness: 1 }));
    plain.position.set(160, 2.6, 160);
    scene.add(plain);
    this.volumes = this.#buildVolumes(facade);
    scene.add(this.volumes);
    this.#lenses = this.#buildLenses();
    scene.add(this.#lenses);
  }

  static async create(scene: Scene, sector: SectorData): Promise<World> {
    const marks = sector.landmarks.filter((m) => m.asset.startsWith('buildings/'));
    const level = (asset: string, n: number): Promise<Group> => load(BLOCKS[`../../../assets-src/${asset}/lod${n}.glb`]!);
    const [street, tower, monuments, facade, ...blocks] = await Promise.all([
      load(streetUrl), load(towerUrl), load(monumentsUrl), loadFacade(),
      ...marks.map(async (mark) => ({ mark, near: await level(mark.asset, 0), far: await level(mark.asset, 1) })),
    ] as const);
    return new World(scene, sector, street as Group, tower as Group, monuments as Group, blocks as Block[], facade as MeshStandardMaterial);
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

  /** Un solo material por nombre: las imágenes van una vez, en el primer bloque que las usa. */
  #shareTextures(blocks: readonly Block[], ...others: readonly Group[]): void {
    const known = new Map<string, MeshStandardMaterial>();
    const roots = [...blocks.map((b) => b.near), ...blocks.map((b) => b.far), ...others];
    for (const root of roots) root.traverse((o) => o instanceof Mesh && !known.has(materialName(o)) && known.set(materialName(o), o.material as MeshStandardMaterial));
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
      const flat = /pintura|tactil|asfalto|losa/.test(material.name);
      o.castShadow = !flat && material.name !== 'vidrio';
      o.receiveShadow = true;
      if (this.#original.has(material)) return;
      for (const map of [material.map, material.normalMap, material.roughnessMap] as (Texture | null)[]) if (map) map.anisotropy = 8;
      if (/pintura|tactil/.test(material.name)) Object.assign(material, { polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 });
      if (material.name === 'follaje') Object.assign(material, { transparent: false, alphaTest: 0.45, alphaToCoverage: true });
      if (material.name === 'vidrio') Object.assign(material, { depthWrite: false, opacity: 0.62, envMapIntensity: 1.5 });
      if (material.name === 'asfalto') this.road.push(o), (material.envMapIntensity = 0.8);
      this.#original.set(material, { color: material.color.clone(), roughness: material.roughness });
      this.#materials.set(material.name, [...(this.#materials.get(material.name) ?? []), material]);
    });
  }

  /**
   * Edificios corrientes: planta y altura medidas; la fachada es la misma para todos y cambia el tono.
   * Una malla y un material para los 169, con una cornisa sencilla en el remate.
   */
  #buildVolumes(material: MeshStandardMaterial): Mesh {
    const position: number[] = [];
    const uv: number[] = [];
    const color: number[] = [];
    const tint = new Color();
    const quad = (points: readonly (readonly [number, number, number])[], maps: readonly (readonly [number, number])[], shade: Color): void => {
      for (const i of [0, 1, 2, 0, 2, 3]) {
        position.push(...points[i]!);
        uv.push(...maps[i]!);
        color.push(shade.r, shade.g, shade.b);
      }
    };
    const plain = [PLAIN, PLAIN, PLAIN, PLAIN] as const;
    for (const b of this.#sector.buildings) {
      const ring = b.outline.map(([x, z]) => new Vector2(x, -z));
      if (ShapeUtils.isClockWise(ring)) ring.reverse(); // visto desde arriba, el exterior queda a la derecha del avance
      const key = [...b.id].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7);
      tint.set(b.pending ? 0xc9c7c0 : TINTS[key % TINTS.length]!).multiplyScalar(0.92 + ((key >>> 8) % 16) / 100);
      const roof = ROOFS[(key >>> 4) % ROOFS.length]!;
      const trim = tint.clone().lerp(WHITE, 0.45);
      const ground = groundHeight(this.#sector.ground, ring[0]!.x, -ring[0]!.y);
      const top = ground + b.height;
      const floors = Math.max(1, Math.round(b.height / FLOOR)) / 4;
      const under = (1.5 / b.height) * floors;
      ring.forEach((p, i) => {
        const q = ring[(i + 1) % ring.length]!;
        const length = p.distanceTo(q);
        const bays = b.pending ? 0 : Math.round(length / BAY); // los monumentos pendientes van lisos: su fachada no es corriente
        const start = ((key >>> 6) % 4) / 4;
        const face = (h0: number, h1: number, out: number): [number, number, number][] => {
          const [nx, ny] = [((q.y - p.y) / length) * out, (-(q.x - p.x) / length) * out];
          return [[p.x + nx, h0, -(p.y + ny)], [q.x + nx, h0, -(q.y + ny)], [q.x + nx, h1, -(q.y + ny)], [p.x + nx, h1, -(p.y + ny)]];
        };
        quad(face(ground - 1.5, top, 0), bays ? [[start, -under], [start + bays / 4, -under], [start + bays / 4, floors], [start, floors]] : plain, tint);
        const [a, c] = [face(top - 0.5, top, 0.28), face(top - 0.5, top, 0)];
        quad(a, plain, trim);
        quad([c[0]!, c[1]!, a[1]!, a[0]!], plain, trim);
        quad([a[3]!, a[2]!, c[2]!, c[3]!], plain, trim);
      });
      for (const f of ShapeUtils.triangulateShape(ring, [])) for (const i of f) {
        position.push(ring[i!]!.x, top, -ring[i!]!.y);
        uv.push(...PLAIN);
        color.push(roof.r, roof.g, roof.b);
      }
    }
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new Float32BufferAttribute(position, 3));
    geometry.setAttribute('uv', new Float32BufferAttribute(uv, 2));
    geometry.setAttribute('color', new Float32BufferAttribute(color, 3));
    geometry.computeVertexNormals();
    const mesh = new Mesh(geometry, material);
    mesh.castShadow = mesh.receiveShadow = true;
    return mesh;
  }

  #buildLenses(): InstancedMesh {
    const geometry = new CircleGeometry(0.104, 18);
    const mesh = new InstancedMesh(geometry, new MeshBasicMaterial({ toneMapped: false }), this.#sector.signals.length * 3);
    const o = new Object3D();
    this.#sector.signals.forEach((s, i) => {
      const south = s.faces === 'S';
      const [x, z] = s.at;
      LENS_Z.forEach((y, k) => {
        o.position.set(x, this.terrain.height(x, z) + y, z + (south ? 0.289 : -0.289));
        o.rotation.y = south ? 0 : Math.PI;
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
      each(/asfalto|losa|granito_claro|tactil|pintura/, (m) => {
        m.color.multiplyScalar(0.6);
        m.roughness *= m.name === 'asfalto' ? 0.24 : 0.34;
      });
    }
    each(/^cristal_farola$/, (m) => (m.emissive.set(0xffc27a), (m.emissiveIntensity = this.#night ? 9 : 0)));
    each(/^esfera$/, (m) => (m.emissive.set(0xfff0c8), (m.emissiveIntensity = this.#night ? 1.6 : 0)));
    each(/^estor$/, (m) => (m.emissive.set(0xffb46a), (m.emissiveIntensity = this.#night ? 0.9 : 0)));
  }

  /** Nivel de detalle, semáforos y farolas cercanas. */
  update(camera: Camera, time: number, detailRadius: number): void {
    for (const swap of this.#swaps) {
      const distance = swap.box.distanceToPoint(camera.position);
      // un margen de 6 m evita que una pieza cambie de detalle una y otra vez en el límite
      const close = !swap.far || distance < detailRadius + (swap.close ? 6 : 0);
      if (close === swap.close) continue;
      swap.close = close;
      this.#batches.show(swap.near, close);
      if (swap.far) this.#batches.show(swap.far, !close);
    }
    this.#sector.signals.forEach((s, i) => {
      const light = lightAt(s.crossing, time);
      const on = [light.startsWith('rojo'), light.endsWith('ámbar'), light === 'verde'];
      on.forEach((lit, k) => this.#lenses.setColorAt(i * 3 + k, COLOR.set(lit ? LENS_ON[k]! : 0x070707)));
    });
    this.#lenses.instanceColor!.needsUpdate = true;
    const nearest = this.#night ? [...this.#lamps].sort((a, b) => a.distanceToSquared(camera.position) - b.distanceToSquared(camera.position)) : [];
    this.#pool.forEach((light, i) => {
      const at = nearest[i];
      light.intensity = at ? 150 : 0;
      if (at) light.position.copy(at);
    });
  }

  /** Dentro de un edificio, de una fachada terminada o de un monumento. */
  blocked = (x: number, z: number): boolean => {
    const inside = (outline: readonly Point2[]): boolean => near(outline, x, z) && contains(outline, x, z);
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

/** Marco de un activo: X local de `at` a `toward`, Z hacia la calle. */
function placed({ at, toward, base }: Landmark): Group {
  const root = new Group();
  root.position.set(at[0], base, at[1]);
  root.rotation.y = Math.atan2(-(toward[1] - at[1]), toward[0] - at[0]);
  return root;
}

/** Fachada corriente: 4 vanos de 3,2 m por 4 plantas de 3,4 m (`pipeline/blender/city/build_facade.py`). */
const [BAY, FLOOR] = [3.2, 3.4];
/** Punto de la tesela sin ventanas ni molduras, para tejados y cornisas. */
const PLAIN = [0.005, 0.1] as const;
const TINTS = [0xd3c9b4, 0xdcd6c8, 0xb39a88, 0xc4bdb0, 0xa98c7e, 0xe4e0d6, 0xbfae95, 0xcdc7bb] as const;
const ROOFS = [0x6d7278, 0x7d7a74, 0x5f656b].map((c) => new Color(c));
const WHITE = new Color(0xf2efe6);

async function loadFacade(): Promise<MeshStandardMaterial> {
  const [map, normalMap, rough] = await Promise.all([facadeColorUrl, facadeNormalUrl, facadeRoughUrl].map((url) => new TextureLoader().loadAsync(url)));
  for (const texture of [map!, normalMap!, rough!]) Object.assign(texture, { wrapS: RepeatWrapping, wrapT: RepeatWrapping, anisotropy: 8 });
  map!.colorSpace = SRGBColorSpace;
  return new MeshStandardMaterial({ map: map!, normalMap: normalMap!, roughnessMap: rough!, roughness: 1, vertexColors: true, shadowSide: DoubleSide });
}

const COLOR = new Color();
const near = (outline: readonly Point2[], x: number, z: number): boolean => Math.abs(outline[0]![0] - x) < 260 && Math.abs(outline[0]![1] - z) < 260;
const materialName = (o: Mesh): string => (o.material as MeshStandardMaterial).name;
