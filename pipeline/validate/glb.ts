import { readFileSync } from 'node:fs';

/** Lectura mínima de un GLB sin compresión: basta para medir piezas en metros. */
interface Json {
  nodes: { name?: string; mesh?: number; children?: number[]; translation?: number[]; rotation?: number[]; scale?: number[]; matrix?: number[] }[];
  meshes: { primitives: { attributes: Record<string, number>; indices?: number; material?: number }[] }[];
  accessors: { bufferView: number; byteOffset?: number; componentType: number; count: number; type: string }[];
  bufferViews: { byteOffset?: number; byteStride?: number }[];
  materials: { name: string; extensions?: Record<string, unknown>; alphaMode?: string }[];
}

export interface Box {
  readonly min: [number, number, number];
  readonly max: [number, number, number];
}

type M4 = readonly number[];
const IDENTITY: M4 = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];

function multiply(a: M4, b: M4): M4 {
  return Array.from({ length: 16 }, (_, i) => [0, 1, 2, 3].reduce((s, k) => s + a[k * 4 + (i % 4)]! * b[Math.floor(i / 4) * 4 + k]!, 0));
}

function local(n: Json['nodes'][number]): M4 {
  if (n.matrix) return n.matrix;
  const [x, y, z, w] = (n.rotation ?? [0, 0, 0, 1]) as [number, number, number, number];
  const [a, b, c] = (n.scale ?? [1, 1, 1]) as [number, number, number];
  const [p, q, r] = (n.translation ?? [0, 0, 0]) as [number, number, number];
  return [
    (1 - 2 * (y * y + z * z)) * a, 2 * (x * y + z * w) * a, 2 * (x * z - y * w) * a, 0,
    2 * (x * y - z * w) * b, (1 - 2 * (x * x + z * z)) * b, 2 * (y * z + x * w) * b, 0,
    2 * (x * z + y * w) * c, 2 * (y * z - x * w) * c, (1 - 2 * (x * x + y * y)) * c, 0,
    p, q, r, 1,
  ];
}

export class Glb {
  readonly json: Json;
  private readonly bin: DataView;
  private readonly world: M4[] = [];

  constructor(path: string) {
    const raw = readFileSync(path);
    const n = raw.readUInt32LE(12);
    this.json = JSON.parse(raw.toString('utf8', 20, 20 + n)) as Json;
    this.bin = new DataView(raw.buffer, raw.byteOffset + 28 + n);
    const children = new Set(this.json.nodes.flatMap((x) => x.children ?? []));
    const walk = (i: number, parent: M4): void => {
      const m = multiply(parent, local(this.json.nodes[i]!));
      this.world[i] = m;
      for (const c of this.json.nodes[i]!.children ?? []) walk(c, m);
    };
    this.json.nodes.forEach((_, i) => {
      if (!children.has(i)) walk(i, IDENTITY);
    });
  }

  names(): string[] {
    return this.json.nodes.flatMap((n) => (n.name ? [n.name] : []));
  }

  origin(name: string): [number, number, number] {
    const m = this.world[this.index(name)]!;
    return [m[12]!, m[13]!, m[14]!];
  }

  /** Vértices de un nodo en coordenadas del vehículo. */
  points(name: string): [number, number, number][] {
    const i = this.index(name);
    const m = this.world[i]!;
    const mesh = this.json.nodes[i]!.mesh;
    if (mesh === undefined) return [];
    const out: [number, number, number][] = [];
    for (const p of this.json.meshes[mesh]!.primitives) {
      const a = this.json.accessors[p.attributes['POSITION']!]!;
      const v = this.json.bufferViews[a.bufferView]!;
      const start = (v.byteOffset ?? 0) + (a.byteOffset ?? 0);
      const stride = v.byteStride ?? 12;
      for (let k = 0; k < a.count; k++) {
        const [x, y, z] = [0, 4, 8].map((o) => this.bin.getFloat32(start + k * stride + o, true)) as [number, number, number];
        out.push([0, 1, 2].map((r) => m[r]! * x + m[4 + r]! * y + m[8 + r]! * z + m[12 + r]!) as [number, number, number]);
      }
    }
    return out;
  }

  box(names: readonly string[]): Box {
    const min: [number, number, number] = [Infinity, Infinity, Infinity];
    const max: [number, number, number] = [-Infinity, -Infinity, -Infinity];
    for (const p of names.flatMap((n) => this.points(n))) {
      for (const k of [0, 1, 2] as const) {
        min[k] = Math.min(min[k], p[k]);
        max[k] = Math.max(max[k], p[k]);
      }
    }
    return { min, max };
  }

  private index(name: string): number {
    const i = this.json.nodes.findIndex((n) => n.name === name);
    if (i < 0) throw new Error(`falta la pieza «${name}»`);
    return i;
  }
}
