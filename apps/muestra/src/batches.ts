import { BatchedMesh, type BufferAttribute, type BufferGeometry, Group, InstancedMesh, type InterleavedBufferAttribute, Matrix4, Mesh, type MeshStandardMaterial, type Object3D } from 'three';

interface Item {
  readonly mesh: Mesh;
  readonly matrix: Matrix4;
}
type Place = readonly [BatchedMesh, number];

const MIRROR = new Matrix4().makeScale(-1, 1, 1);

/** Mallas que caben en un lote: mismo material, mismos atributos, mismo sentido de giro y misma sombra. */
function signature(mesh: Mesh, mirrored: boolean): string {
  const attributes = Object.entries((mesh.geometry as BufferGeometry).attributes as Record<string, BufferAttribute | InterleavedBufferAttribute>);
  const layout = attributes.map(([name, a]) => `${name}${a.itemSize}${a.normalized}${a.array.constructor.name}`).sort();
  return [(mesh.material as MeshStandardMaterial).uuid, mirrored, Boolean(mesh.geometry.index), mesh.castShadow, ...layout].join('|');
}

/**
 * Junta los edificios en un lote por material: el dibujo es el mismo con una orden por lote en vez de una por pieza.
 * Cada pieza conserva su visibilidad, para cambiar de nivel de detalle, y se descarta sola si queda fuera de cámara.
 */
export class Batches {
  readonly root = new Group();
  readonly #places = new Map<Object3D, Place[]>();

  constructor(nodes: readonly Object3D[]) {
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
    }
    for (const items of groups.values()) {
      const shapes = [...new Set(items.map((i) => i.mesh.geometry as BufferGeometry))];
      const count = (pick: (g: BufferGeometry) => number): number => shapes.reduce((sum, g) => sum + pick(g), 0);
      const first = items[0]!;
      const batch = new BatchedMesh(items.length, count((g) => g.attributes['position']!.count), count((g) => g.index?.count ?? 0), first.mesh.material as MeshStandardMaterial);
      batch.sortObjects = false;
      batch.castShadow = first.mesh.castShadow;
      batch.receiveShadow = first.mesh.receiveShadow;
      batch.name = (first.mesh.material as MeshStandardMaterial).name;
      if (first.mesh.matrixWorld.determinant() < 0) batch.scale.x = -1;
      const ids = new Map(shapes.map((g) => [g, batch.addGeometry(g)]));
      for (const { mesh, matrix } of items) {
        const id = batch.addInstance(ids.get(mesh.geometry as BufferGeometry)!);
        batch.setMatrixAt(id, matrix);
        this.#places.get(owner.get(mesh)!)!.push([batch, id]);
      }
      this.root.add(batch);
    }
    for (const g of new Set([...owner.keys()].map((m) => m.geometry as BufferGeometry))) g.dispose();
  }

  show(node: Object3D, visible: boolean): void {
    for (const [batch, id] of this.#places.get(node) ?? []) batch.setVisibleAt(id, visible);
  }
}
