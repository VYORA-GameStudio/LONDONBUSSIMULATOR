import { BufferAttribute, BufferGeometry, Group, type InterleavedBufferAttribute, Matrix4, Mesh, type MeshStandardMaterial } from 'three';
import materialsUrl from '../../../assets-src/far/materials.glb?url';
import lod2Url from '../../../assets-src/far/lod2.glb?url';
import lod3Url from '../../../assets-src/far/lod3.glb?url';

export const FAR_URLS = [lod2Url, lod3Url] as const;
/** Todos los materiales de los edificios, con sus imágenes (`pipeline/blender/materials.ts`). */
export const MATERIALS_URL = materialsUrl;

/** Copia los vértices pedidos tal como vienen, sin convertirlos ni arrastrar los demás. */
export function pick(source: BufferGeometry, vertices: ArrayLike<number>, index: Uint32Array): BufferGeometry {
  const out = new BufferGeometry();
  for (const [name, a] of Object.entries(source.attributes) as [string, BufferAttribute | InterleavedBufferAttribute][]) {
    const [array, stride, offset] = 'data' in a ? [a.data.array, a.data.stride, a.offset] : [a.array, a.itemSize, 0];
    const own = new (array.constructor as Float32ArrayConstructor)(vertices.length * a.itemSize);
    for (let i = 0; i < vertices.length; i++) for (let k = 0; k < a.itemSize; k++) own[i * a.itemSize + k] = array[vertices[i]! * stride + offset + k]!;
    out.setAttribute(name, new BufferAttribute(own, a.itemSize, a.normalized));
  }
  return out.setIndex(new BufferAttribute(index, 1));
}

/** Piezas de un nivel lejano por su nombre, `bloque/pieza`. El archivo guarda cada forma una vez (`pipeline/blender/far.ts`). */
export function farPieces(root: Group): Map<string, Group> {
  const { pieces } = root.userData as { pieces: [string, number[], number[]][] };
  root.updateMatrixWorld(true);
  const lots = root.children.map((o) => {
    const mesh = o as Mesh<BufferGeometry, MeshStandardMaterial>;
    const sizes = mesh.userData['shapes'] as number[];
    const all = mesh.geometry.index!.array;
    const starts: [number, number][] = [];
    for (let i = 0, v = 0, k = 0; i < sizes.length; v += sizes[i]!, k += sizes[i + 1]!, i += 2) starts.push([v, k]);
    const shapes: BufferGeometry[] = [];
    return {
      mesh,
      shape: (i: number) => (shapes[i] ??= pick(mesh.geometry, Uint32Array.from({ length: sizes[i * 2]! }, (_, n) => starts[i]![0] + n), Uint32Array.from(all.slice(starts[i]![1], starts[i]![1] + sizes[i * 2 + 1]!)))),
    };
  });
  return new Map(pieces.map(([name, matrix, parts]) => {
    const group = new Group();
    new Matrix4().fromArray(matrix).decompose(group.position, group.quaternion, group.scale);
    for (let i = 0; i < parts.length; i += 2) {
      const { mesh, shape } = lots[parts[i]!]!;
      const part = new Mesh(shape(parts[i + 1]!), mesh.material);
      mesh.matrixWorld.decompose(part.position, part.quaternion, part.scale);
      group.add(part);
    }
    return [name, group];
  }));
}
