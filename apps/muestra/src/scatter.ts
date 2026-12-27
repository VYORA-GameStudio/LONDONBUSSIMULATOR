import { Box3, Frustum, Group, InstancedMesh, Matrix4, Mesh, Quaternion, Sphere, Vector3 } from 'three';
import type { BufferGeometry, Camera, MeshStandardMaterial, Object3D } from 'three';
import type { Horizon, Point2, SectorData, Terrain } from '#core';

/** Piezas de `piezas.glb`: hasta dónde se dibuja la versión detallada, respecto al radio de detalle, y hasta dónde la pieza. */
const KINDS = {
  arbol: { near: 0.55, limit: Infinity, radius: 14, up: 9 },
  farola: { near: 0.4, limit: 420, radius: 5, up: 4 },
  delfin: { near: 0.4, limit: 420, radius: 3, up: 3 },
  verja: { near: 0.3, limit: 170, radius: 2, up: 0.7 },
  banco: { near: 0.3, limit: 200, radius: 1.2, up: 0.5 },
  balaustrada: { near: 0.3, limit: 320, radius: 2, up: 0.5 },
  tapia: { near: 0.3, limit: 420, radius: 2.5, up: 1.5 },
  murete: { near: 0.3, limit: 260, radius: 2, up: 0.5 },
} as const;
type Kind = keyof typeof KINDS;

interface Item {
  readonly kind: Kind;
  readonly variant: string;
  readonly matrix: Matrix4;
  readonly centre: Vector3;
}

/** Los árboles tienen otras dos versiones para lo lejano (`far.ts`), con el radio de detalle en 80 m. */
const FAR = [[150, 'lod2'], [500, 'lod3']] as const;
/** Si algo de ese centro y ese radio puede dar sombra en la zona que cubre el sol. */
export type Casts = (centre: Vector3, radius: number) => boolean;

/** Reparte árboles, farolas y verjas por la zona con instancias: en cada momento solo están las visibles, en su nivel de detalle. */
export class Scatter {
  readonly root = new Group();
  /** Centros de los faroles. */
  readonly lamps: Vector3[] = [];
  readonly #items: (Item & { hidden: boolean })[];
  /** Cada malla, con su matriz dentro de la pieza: la compresión la guarda a otra escala. Va doble, con sombra y sin ella. */
  readonly #meshes = new Map<string, { mesh: InstancedMesh; local: Matrix4 }[]>();
  readonly #horizon: Horizon;
  readonly #matrix = new Matrix4();
  /** Lo que ve la cámara y, si están a la vista, lo que ven los retrovisores. */
  readonly #frustums = [new Frustum(), new Frustum(), new Frustum()];
  readonly #view = new Matrix4();
  readonly #last = new Matrix4();
  readonly #sphere = new Sphere();

  constructor(pieces: readonly Object3D[], sector: SectorData, terrain: Terrain, horizon: Horizon) {
    this.#horizon = horizon;
    this.#items = place(sector, terrain).map((item) => ({ ...item, hidden: false }));
    for (const piece of pieces) {
      piece.updateMatrixWorld(true);
      const count = this.#items.filter((i) => piece.name.startsWith(`${i.variant}_`)).length;
      if (!count) continue;
      const home = piece.matrixWorld.clone().invert();
      for (const shadow of [true, false]) {
        const list: { mesh: InstancedMesh; local: Matrix4 }[] = [];
        piece.traverse((o) => {
          if (!(o instanceof Mesh)) return;
          const mesh = new InstancedMesh(o.geometry as BufferGeometry, o.material as MeshStandardMaterial, count);
          mesh.name = piece.name;
          mesh.count = 0;
          mesh.castShadow = shadow;
          mesh.receiveShadow = true;
          mesh.frustumCulled = false; // ya se descarta pieza a pieza
          list.push({ mesh, local: new Matrix4().multiplyMatrices(home, o.matrixWorld) });
          this.root.add(mesh);
        });
        this.#meshes.set(`${piece.name}|${shadow}`, list);
      }
    }
    for (const { kind, matrix } of this.#items) {
      if (kind === 'farola' || kind === 'delfin') this.lamps.push(new Vector3(0, kind === 'farola' ? 7.5 : 4.75, 0).applyMatrix4(matrix));
    }
  }

  /** `looked` indica que hay que volver a preguntar qué queda tapado; `fresh`, que ha cambiado el sol. */
  update(camera: Camera, detail: number, casts: Casts, looked: boolean, covered: boolean, fresh: boolean, mirrors: readonly Camera[]): void {
    camera.updateMatrixWorld();
    this.#view.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    if (!looked && !fresh && this.#view.equals(this.#last)) return;
    this.#last.copy(this.#view);
    const frustums = this.#frustums.slice(0, 1 + mirrors.length);
    frustums[0]!.setFromProjectionMatrix(this.#view, camera.coordinateSystem);
    mirrors.forEach((m, i) => frustums[i + 1]!.setFromProjectionMatrix(this.#view.multiplyMatrices(m.projectionMatrix, m.matrixWorldInverse), m.coordinateSystem));
    const used = new Map<string, number>();
    for (const item of this.#items) {
      const { kind, variant, matrix, centre } = item;
      const { near, limit, radius } = KINDS[kind];
      const distance = centre.distanceTo(camera.position) - radius;
      if (distance > limit) continue;
      if (looked) item.hidden = covered && this.#horizon.hides(BOX.setFromCenterAndSize(centre, SIZE.setScalar(radius * 1.6)));
      const shadow = casts(centre, radius);
      if (!shadow && (item.hidden || !frustums.some((f) => f.intersectsSphere(this.#sphere.set(centre, radius))))) continue;
      const far = kind === 'arbol' && FAR.findLast(([reach]) => distance > (reach * detail) / 80)?.[1];
      const name = `${variant}_${distance < detail * near ? 'cerca' : far || 'lejos'}|${shadow}`;
      const index = used.get(name) ?? 0;
      used.set(name, index + 1);
      const meshes = this.#meshes.get(name);
      if (!meshes?.length) throw new Error(`falta la pieza ${name}`);
      for (const { mesh, local } of meshes) mesh.setMatrixAt(index, this.#matrix.multiplyMatrices(matrix, local));
    }
    for (const [name, meshes] of this.#meshes) for (const { mesh } of meshes) {
      mesh.count = used.get(name) ?? 0;
      mesh.visible = mesh.count > 0;
      mesh.instanceMatrix.needsUpdate = true;
    }
  }
}

const [BOX, SIZE] = [new Box3(), new Vector3()];

function place(sector: SectorData, terrain: Terrain): Item[] {
  const items: Item[] = [];
  const up = new Vector3(0, 1, 0);
  const add = (kind: Kind, variant: string, x: number, y: number, z: number, turn: number, scale = new Vector3(1, 1, 1)): void => {
    const at = new Vector3(x, y, z);
    items.push({ kind, variant, matrix: new Matrix4().compose(at, new Quaternion().setFromAxisAngle(up, turn), scale), centre: at.clone().setY(y + KINDS[kind].up) });
  };
  let seed = 3;
  const random = (): number => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const lamps: Point2[] = [];
  for (const { kind, at: [x, z], turn = 0 } of sector.props) {
    if (kind === 'arbol') {
      seed = 1 + (Math.abs(Math.round(x * 100) * 7919 + Math.round(z * 100) * 104729) % 2147483000); // cada árbol depende solo de su sitio, no de cuántos haya
      random();
      const size = 0.72 + 0.4 * random();
      add('arbol', `arbol${Math.floor(random() * 3)}`, x, terrain.height(x, z), z, random() * 2 * Math.PI, new Vector3(size, size * (0.9 + 0.2 * random()), size));
    }
    if (kind === 'farola' && !lamps.some(([u, v]) => Math.hypot(u - x, v - z) < 3)) {
      lamps.push([x, z]);
      add('farola', 'farola', x, terrain.height(x, z), z, Math.PI / 2);
    }
    if (kind === 'banco') add('banco', 'banco', x, terrain.height(x, z), z, (turn * Math.PI) / 180);
    if (kind === 'delfin') add('delfin', 'delfin', x, bank(terrain, x, z), z, 0);
  }
  for (const { kind, line } of sector.barriers) {
    if (kind !== 'verja' && kind !== 'murete' && kind !== 'tapia' && kind !== 'balaustrada') continue;
    line.slice(1).forEach((b, i) => {
      const a = line[i]!;
      const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
      const n = Math.max(1, Math.round(length / 2));
      const [dx, dz] = [(b[0] - a[0]) / n, (b[1] - a[1]) / n];
      for (let k = 0; k < n; k++) {
        const [x, z] = [a[0] + dx * k, a[1] + dz * k];
        add(kind, kind, x, terrain.height(x + dx / 2, z + dz / 2), z, Math.atan2(-dz, dx), new Vector3(length / n / 2, 1, 1));
      }
    });
  }
  return items;
}

/** Altura de la acera junto al pretil: la mayor alrededor, porque el punto cae en el borde del agua. */
function bank(terrain: Terrain, x: number, z: number): number {
  for (const [dx, dz] of [[-1.5, 0], [1.5, 0], [0, 1.5], [0, -1.5]] as const) if (!terrain.onWater(x + dx, z + dz)) return terrain.height(x + dx, z + dz);
  return terrain.height(x, z);
}
