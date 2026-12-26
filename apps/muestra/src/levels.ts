import { Box3, Group, InstancedMesh, Matrix4, Mesh, type Object3D, Vector3 } from 'three';
import { Horizon, type OccluderData } from '#core';
import raw from '../../../assets-src/sectors/occluders.json';
import { type Batches } from './batches.ts';
import { pick } from './far.ts';

/** De la más detallada a la más simple. `undefined`: a esa distancia no se dibuja; `null`: aún no se ha descargado y se usa la siguiente. */
export type Versions = [Object3D | null, Object3D | null | undefined, Object3D | undefined, Object3D | undefined];

export interface Source {
  readonly versions: Versions;
  readonly box: Box3;
  /** El suelo asoma por debajo de los muros: solo se descarta el que queda lejos de lo que lo tapa. */
  readonly ground?: boolean;
}

interface Piece extends Source {
  readonly ground: boolean;
  level: number;
  /** Lo que se dibuja y lo que da sombra ahora. */
  drawn: Object3D | undefined;
  casting: Object3D | undefined;
}

/** Más allá del radio de detalle, a partir de qué distancia se pasa a cada versión lejana, con ese radio en 80 m. */
export const REACH = [80, 150, 500] as const;
/** Distancia mínima entre lo que tapa y lo tapado: por las juntas de una fachada asoma lo que tiene justo detrás. */
const GAP = { building: 45, ground: 90 } as const;
/** La sombra sale de la versión media salvo muy cerca, y no llega más lejos que la zona que cubre el sol. */
const [SHADOW_DETAIL, SHADOW_REACH] = [25, 270];

/** La versión pedida o, si no ha llegado, la siguiente más simple que haya. */
function available(versions: Versions, level: number): Object3D | undefined {
  while (versions[level] === null) level++;
  return versions[level] ?? undefined;
}

/** Decide qué versión de cada pieza se dibuja y se ahorra lo que tapan otros edificios. */
export class Levels {
  readonly #batches: Batches;
  readonly #horizon: Horizon;
  readonly #pieces: Piece[];

  constructor(batches: Batches, horizon: Horizon, pieces: readonly Source[]) {
    this.#batches = batches;
    this.#horizon = horizon;
    this.#pieces = pieces.map((p) => ({ ground: false, ...p, level: -1, drawn: undefined, casting: undefined }));
  }

  /** Solo hace falta cuando la cámara se ha movido lo bastante para volver a mirar alrededor. */
  update(eye: Vector3, detail: number, covered: boolean): void {
    for (const piece of this.#pieces) {
      const distance = piece.box.distanceToPoint(eye);
      const hidden = covered && this.#horizon.hides(piece.box, piece.ground ? GAP.ground : GAP.building);
      let level: number = 0;
      // un margen de 6 m evita que una pieza cambie de versión una y otra vez en el límite
      while (level < 3 && distance >= (REACH[level]! * detail) / 80 + (piece.level >= 0 && piece.level <= level ? 6 : 0)) level++;
      const drawn = hidden ? undefined : available(piece.versions, level);
      const casting = distance > SHADOW_REACH ? undefined : available(piece.versions, distance < SHADOW_DETAIL ? 0 : 1);
      const before = [piece.drawn, piece.casting];
      piece.level = hidden ? -1 : level;
      if (drawn === piece.drawn && casting === piece.casting) continue;
      for (const v of new Set([...before, drawn, casting])) if (v) this.#batches.show(v, drawn === v, casting === v);
      Object.assign(piece, { drawn, casting });
    }
  }
}

export const createHorizon = (): Horizon => new Horizon(raw as OccluderData);

const CELL = 80;
/** Los bolardos, vallas y señales vienen repetidos: cada uno pasa a ser una pieza suelta, que el lote dibuja junto a las demás. */
function apart(o: InstancedMesh): Group {
  const root = new Group();
  const [own, all] = [new Matrix4(), new Matrix4()];
  for (let i = 0; i < o.count; i++) {
    o.getMatrixAt(i, own);
    const mesh = new Mesh(o.geometry, o.material);
    all.multiplyMatrices(o.matrixWorld, own).decompose(mesh.position, mesh.quaternion, mesh.scale);
    Object.assign(mesh, { castShadow: o.castShadow, receiveShadow: o.receiveShadow, name: o.name });
    root.add(mesh);
  }
  return root;
}
/** Lo que no se distingue a medio kilómetro. */
const SMALL = /^(flor_|interior|hierro|tactil|pintura_amarilla|lente|boton)/;

/** Trocea el suelo en cuadros, y separa sus piezas repetidas, para no dibujar lo que no se ve. */
export function tiles(root: Object3D): Source[] {
  root.updateMatrixWorld(true);
  const cells = new Map<string, Group>();
  const at = new Vector3();
  const loose: Group[] = [];
  root.traverse((o) => {
    if (o instanceof InstancedMesh) loose.push(apart(o));
    if (!(o instanceof Mesh) || o instanceof InstancedMesh) return;
    const { position } = o.geometry.attributes;
    const [xs, zs] = [new Float32Array(position.count), new Float32Array(position.count)];
    for (let i = 0; i < position.count; i++) at.fromBufferAttribute(position, i).applyMatrix4(o.matrixWorld), (xs[i] = at.x), (zs[i] = at.z);
    const index: ArrayLike<number> = o.geometry.index?.array ?? Uint32Array.from({ length: position.count }, (_, i) => i);
    const lists = new Map<string, number[]>();
    for (let i = 0; i < index.length; i += 3) {
      const [a, b, c] = [index[i]!, index[i + 1]!, index[i + 2]!];
      const key = [xs, zs].map((q) => Math.floor((q[a]! + q[b]! + q[c]!) / 3 / CELL)).join();
      const list = lists.get(key);
      if (list) list.push(a, b, c);
      else lists.set(key, [a, b, c]);
    }
    for (const [key, list] of lists) {
      const used = [...new Set(list)];
      const place = new Map(used.map((v, i) => [v, i]));
      const mesh = new Mesh(pick(o.geometry, used, Uint32Array.from(list, (v) => place.get(v)!)), o.material);
      Object.assign(mesh, { castShadow: o.castShadow, receiveShadow: o.receiveShadow, name: o.name });
      o.matrixWorld.decompose(mesh.position, mesh.quaternion, mesh.scale);
      const small = SMALL.test((Array.isArray(o.material) ? o.material[0] : o.material).name);
      const cell = cells.get(`${key}|${small}`) ?? new Group();
      cells.set(`${key}|${small}`, cell.add(mesh));
    }
  });
  const piece = (o: Object3D, small: boolean): Source => ({ ground: true, versions: [o, o, o, small ? undefined : o], box: new Box3().setFromObject(o) });
  return [...loose.flatMap(({ children }) => children.map((o) => piece(o, true))), ...[...cells].map(([key, cell]) => piece(cell, key.endsWith('true')))];
}

/** Piezas con una sola versión, como los monumentos. */
export const single = (o: Object3D): Source => ({ versions: [o, o, o, o], box: new Box3().setFromObject(o) });
