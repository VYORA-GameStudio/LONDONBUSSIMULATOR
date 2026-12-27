import { BatchedMesh, type BufferAttribute, BufferGeometry, Group, InstancedMesh, type InterleavedBufferAttribute, Matrix4, Mesh, type MeshStandardMaterial, type Object3D, Sphere } from 'three';

interface Item {
  readonly mesh: Mesh;
  readonly matrix: Matrix4;
}
type Place = readonly [Lot, number];

/** Lote en el que cada pieza se ve, da sombra, las dos cosas o ninguna. */
class Lot extends BatchedMesh {
  /** Piezas que se ven o dan sombra: sin ninguna, el lote ni se recorre. */
  readonly #active = new Set<number>();
  readonly #differs = new Map<number, readonly [draw: boolean, cast: boolean]>();

  place(id: number, draw: boolean, cast: boolean): void {
    this.setVisibleAt(id, draw);
    if (draw || cast) this.#active.add(id);
    else this.#active.delete(id);
    this.visible = this.#active.size > 0;
    if (draw === cast || !this.castShadow) this.#differs.delete(id);
    else this.#differs.set(id, [draw, cast]);
  }

  override onBeforeShadow(...args: Parameters<BatchedMesh['onBeforeShadow']>): void {
    for (const [id, [, cast]] of this.#differs) this.setVisibleAt(id, cast);
    super.onBeforeShadow(...args);
  }

  override onAfterShadow(): void {
    for (const [id, [draw]] of this.#differs) this.setVisibleAt(id, draw);
  }

  /** Las copias en memoria principal sobran una vez en la gráfica: en un teléfono son cientos de megas. */
  release(): void {
    const sphere = new Sphere();
    for (let i = 0; i < this.instanceCount; i++) this.getBoundingSphereAt(this.getGeometryIdAt(i), sphere); // quedan calculadas
    this.computeBoundingSphere();
    for (const a of [...Object.values(this.geometry.attributes), this.geometry.index] as (BufferAttribute | null)[]) a?.onUpload(() => (a.array = a.array.slice(0, 0)));
  }
}

const MIRROR = new Matrix4().makeScale(-1, 1, 1);

/** Mallas que caben en un lote: mismo material, mismos atributos, mismo sentido de giro y misma sombra. */
function signature(mesh: Mesh, mirrored: boolean): string {
  const attributes = Object.entries((mesh.geometry as BufferGeometry).attributes as Record<string, BufferAttribute | InterleavedBufferAttribute>);
  const layout = attributes.map(([name, a]) => `${name}${a.itemSize}${a.normalized}${a.array.constructor.name}`).sort();
  return [(mesh.material as MeshStandardMaterial).uuid, mirrored, Boolean(mesh.geometry.index), mesh.castShadow, ...layout].join('|');
}

/**
 * Junta las piezas en un lote por material: el dibujo es el mismo con una orden por lote en vez de una por pieza.
 * Cada pieza conserva su visibilidad, para cambiar de nivel de detalle, y se descarta sola si queda fuera de cámara.
 */
export class Batches {
  readonly root = new Group();
  readonly #places = new Map<Object3D, Place[]>();

  /** Añade piezas de una vez. */
  add(nodes: readonly Object3D[]): this {
    for (const _ of this.adding(nodes)); // de principio a fin
    return this;
  }

  /** Añade piezas en pasos cortos, para repartir el trabajo entre fotogramas. Nacen sin dibujarse. */
  *adding(nodes: readonly Object3D[]): Generator<void, void> {
    const groups = new Map<string, Item[]>();
    const owner = new Map<Mesh, Object3D>();
    for (const node of nodes) {
      node.updateWorldMatrix(true, true);
      this.#places.set(node, []);
      node.traverse((o) => {
        if (!(o instanceof Mesh)) return;
        if (o instanceof InstancedMesh) throw new Error(`pieza repetida sin separar: ${o.name}`);
        const mirrored = o.matrixWorld.determinant() < 0;
        const key = signature(o, mirrored);
        // una matriz reflejada invierte las caras: su lote va reflejado entero, que es lo que el motor sabe corregir
        const item = { mesh: o, matrix: mirrored ? MIRROR.clone().multiply(o.matrixWorld) : o.matrixWorld.clone() };
        const group = groups.get(key);
        if (group) group.push(item);
        else groups.set(key, [item]);
        owner.set(o, node);
      });
      yield;
    }
    for (const items of groups.values()) {
      const shapes = [...new Set(items.map((i) => i.mesh.geometry as BufferGeometry))];
      const count = (pick: (g: BufferGeometry) => number): number => shapes.reduce((sum, g) => sum + pick(g), 0);
      const first = items[0]!;
      const batch = new Lot(items.length, count((g) => g.attributes['position']!.count), count((g) => g.index?.count ?? 0), first.mesh.material as MeshStandardMaterial);
      batch.sortObjects = false;
      batch.castShadow = first.mesh.castShadow;
      batch.receiveShadow = first.mesh.receiveShadow;
      batch.name = (first.mesh.material as MeshStandardMaterial).name;
      if (first.mesh.matrixWorld.determinant() < 0) batch.scale.x = -1;
      const ids = new Map<BufferGeometry, number>();
      for (const g of shapes) {
        ids.set(g, batch.addGeometry(g));
        yield;
      }
      for (const { mesh, matrix } of items) {
        const id = batch.addInstance(ids.get(mesh.geometry as BufferGeometry)!);
        batch.setVisibleAt(id, false);
        batch.setMatrixAt(id, matrix);
        this.#places.get(owner.get(mesh)!)!.push([batch, id]);
      }
      batch.visible = false;
      batch.release();
      this.root.add(batch);
      yield;
    }
    const empty = new BufferGeometry();
    for (const mesh of owner.keys()) mesh.geometry = empty; // ya están en los lotes
  }

  /** Quita piezas añadidas juntas y devuelve su memoria a la gráfica. */
  remove(nodes: readonly Object3D[]): void {
    const lots = new Set(nodes.flatMap((n) => (this.#places.get(n) ?? []).map(([lot]) => lot)));
    for (const n of nodes) this.#places.delete(n);
    for (const lot of lots) lot.removeFromParent(), lot.dispose();
  }

  show(node: Object3D, draw: boolean, cast = draw): void {
    for (const [batch, id] of this.#places.get(node) ?? []) batch.place(id, draw, cast);
  }
}
