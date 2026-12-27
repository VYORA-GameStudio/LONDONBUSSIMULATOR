/** Dos versiones lejanas de todos los edificios y de los árboles, a partir de `lod1.glb` y `piezas.glb`. Uso: node pipeline/blender/far.ts
 *
 * La tolerancia es el tamaño de un píxel a la distancia desde la que se usan: 15 cm a 150 m y 60 cm a 500 m. */
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { type Accessor, Document, Logger, type Node, NodeIO, type Primitive } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { dequantize, quantize } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';

const ASSETS = fileURLToPath(new URL('../../assets-src/', import.meta.url));
const LEVELS = [{ name: 'lod2', error: 0.15 }, { name: 'lod3', error: 0.6 }] as const;
/** Piezas finas y largas que se reconocen de lejos y desaparecerían con la tolerancia general: mástiles, tirantes y celosía del puente, y aros y forjados del gran arco. */
const FINE: Readonly<Record<string, Readonly<Record<string, readonly [number, number]>>>> = {
  'buildings/hungerford': { blanco: [0.02, 0.02], verde_puente: [0.1, 0.12] },
  'buildings/embankment_place': { piedra_lisa: [0.06, 0.25] },
};
const PIECES = 'street/piezas.glb';

interface Mark { asset: string; at: [number, number]; toward: [number, number]; base: number }
const marks = (): Mark[] => (JSON.parse(readFileSync(`${ASSETS}sectors/parliament-street.json`, 'utf8')) as { landmarks: Mark[] }).landmarks.filter((m) => m.asset.startsWith('buildings/'));
export const blocks = (): string[] => marks().map((m) => m.asset);

/** Huella de los modelos de partida y de su sitio. */
export function fingerprint(): string {
  const hash = createHash('sha256').update(JSON.stringify(marks().map(({ asset, at, toward, base }) => [asset, at, toward, base])));
  for (const file of [...blocks().flatMap((b) => [`${b}/lod0.glb`, `${b}/lod1.glb`]), PIECES]) hash.update(readFileSync(ASSETS + file));
  return hash.digest('hex').slice(0, 16);
}

/** Índices que quedan al quitar todo lo que mide menos que la tolerancia, en metros. */
function simplify(source: Primitive, scale: number, error: number): Uint32Array {
  const position = source.getAttribute('POSITION')!;
  const index = source.getIndices();
  const all = index ? new Uint32Array(index.getArray()!) : Uint32Array.from({ length: position.getCount() }, (_, i) => i);
  return MeshoptSimplifier.simplify(all, new Float32Array(position.getArray()!), 3, 0, error / scale, ['ErrorAbsolute', 'Prune', 'Permissive'])[0];
}

/** Una de cada dos hojas, más grande: la copa tapa lo mismo con la mitad de triángulos. */
function thin(source: Primitive): { index: Uint32Array; position: Float32Array } {
  const position = new Float32Array(source.getAttribute('POSITION')!.getArray()!);
  const index = source.getIndices()!.getArray()!;
  const kept: number[] = [];
  for (let i = 0; i + 5 < index.length; i += 12) {
    const quad = [...index.slice(i, i + 6)];
    const corners = [...new Set(quad)];
    for (const k of [0, 1, 2]) {
      const centre = corners.reduce((sum, c) => sum + position[c * 3 + k]!, 0) / corners.length;
      for (const c of corners) position[c * 3 + k] = centre + (position[c * 3 + k]! - centre) * 1.38;
    }
    kept.push(...quad);
  }
  return { index: Uint32Array.from(kept), position };
}

/** Lo que lleva cada material: todas las formas seguidas, y cuántos vértices e índices mide cada una. */
interface Stock {
  position: number[];
  normal: number[];
  uv: number[];
  color: number[];
  index: number[];
  /** [vértices, índices]… */
  shapes: number[];
  /** Forma ya guardada con ese mismo contenido: una columna se guarda una vez. */
  known: Map<string, number>;
}

const snap = (value: number, steps: number): number => Math.round(value * steps) / steps;

/**
 * Guarda una forma en sus propios ejes y devuelve su número. Redondea lo que de lejos no se distingue (1,5 cm en planta
 * y en la textura, 1/24 en la orientación, 1/16 en el tono) y junta los vértices que quedan iguales.
 */
function store(stock: Stock, source: Primitive, scale: number, raw: Uint32Array, position = source.getAttribute('POSITION')!.getArray()!): number | undefined {
  const [normal, uv, color] = ['NORMAL', 'TEXCOORD_0', 'COLOR_0'].map((q) => source.getAttribute(q));
  const known = new Map<string, number>();
  const vertices: number[][] = [];
  const leaves = source.getMaterial()!.getName() === 'follaje'; // la orientación de las hojas imita una copa redonda
  const at = (v: number, k: number): number => position[v * 3 + k]!;
  /** Al simplificar, una esquina puede heredar la orientación de otra cara y brillaría distinta: entonces manda la de su triángulo. */
  const facing = (v: number, face: readonly number[]): readonly number[] => {
    const own = normal!.getElement(v, [0, 0, 0]);
    return leaves || own[0]! * face[0]! + own[1]! * face[1]! + own[2]! * face[2]! > 0.8 ? own : face;
  };
  const vertex = (v: number, face: readonly number[]): number => {
    const all = [
      ...[0, 1, 2].map((k) => snap(at(v, k), 64 * scale)),
      ...facing(v, face).map((q) => snap(q, 24)),
      ...(uv?.getElement(v, [0, 0]) ?? [0, 0]).map((q) => snap(q, 64)),
      ...(color?.getElement(v, [1, 1, 1, 1]) ?? [1, 1, 1]).slice(0, 3).map((q) => snap(q, 16)),
    ];
    const key = all.join();
    if (!known.has(key)) known.set(key, vertices.push(all) - 1);
    return known.get(key)!;
  };
  const index: number[] = [];
  for (let i = 0; i < raw.length; i += 3) {
    const [p, q, r] = [raw[i]!, raw[i + 1]!, raw[i + 2]!];
    const [u, w] = [[0, 1, 2].map((k) => at(q, k) - at(p, k)), [0, 1, 2].map((k) => at(r, k) - at(p, k))] as [number[], number[]];
    const cross = [u[1]! * w[2]! - u[2]! * w[1]!, u[2]! * w[0]! - u[0]! * w[2]!, u[0]! * w[1]! - u[1]! * w[0]!];
    const length = Math.hypot(...cross) || 1;
    const face = cross.map((k) => k / length);
    const [a, b, c] = [vertex(p, face), vertex(q, face), vertex(r, face)];
    if (a !== b && b !== c && a !== c) index.push(a, b, c);
  }
  if (!index.length) return undefined;
  const content = createHash('sha256').update(JSON.stringify([vertices, index])).digest('base64');
  const twin = stock.known.get(content);
  if (twin !== undefined) return twin;
  const sorted = Uint32Array.from(index);
  const [remap, count] = MeshoptEncoder.reorderMesh(sorted, true, true);
  const order: number[] = [];
  remap.forEach((to, from) => to < count && (order[to] = from));
  for (const v of order) {
    const all = vertices[v]!;
    stock.position.push(...all.slice(0, 3));
    stock.normal.push(...all.slice(3, 6));
    stock.uv.push(...all.slice(6, 8));
    stock.color.push(...all.slice(8));
  }
  for (const v of sorted) stock.index.push(v);
  stock.known.set(content, stock.shapes.length / 2);
  return stock.shapes.push(count, sorted.length) / 2 - 1;
}

/** Caja de cada pieza detallada, ya en su sitio: con ella se decide qué dibujar y qué descargar sin tener la pieza. */
async function boxes(io: NodeIO): Promise<Map<string, number[]>> {
  const out = new Map<string, number[]>();
  for (const { asset, at, toward, base } of marks()) {
    const turn = Math.atan2(-(toward[1] - at[1]), toward[0] - at[0]);
    const [s, c] = [Math.sin(turn), Math.cos(turn)];
    for (const node of (await io.read(`${ASSETS}${asset}/lod0.glb`)).getRoot().listNodes().filter((n) => n.getMesh())) {
      const m = node.getWorldMatrix();
      const box = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity];
      for (const p of node.getMesh()!.listPrimitives()) {
        const position = p.getAttribute('POSITION')!;
        const [low, high] = [position.getMinNormalized([]), position.getMaxNormalized([])];
        for (let i = 0; i < 8; i++) {
          const [x, y, z] = [0, 1, 2].map((k) => (i & (1 << k) ? high : low)[k]!) as [number, number, number];
          const [u, v, w] = [0, 1, 2].map((k) => m[k]! * x + m[k + 4]! * y + m[k + 8]! * z + m[k + 12]!) as [number, number, number];
          [at[0] + u * c + w * s, v + base, at[1] - u * s + w * c].forEach((q, k) => ((box[k] = Math.min(box[k]!, q)), (box[k + 3] = Math.max(box[k + 3]!, q))));
        }
      }
      out.set(`${asset.replace('buildings/', '')}/${node.getName()}`, box.map((q) => snap(q, 100)));
    }
  }
  return out;
}

async function build(level: (typeof LEVELS)[number]): Promise<void> {
  await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready, MeshoptSimplifier.ready]);
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
  const open = async (path: string): Promise<Node[]> => (await (await io.read(ASSETS + path)).setLogger(new Logger(Logger.Verbosity.ERROR)).transform(dequantize())).getRoot().listNodes().filter((n) => n.getMesh());
  const stocks = new Map<string, Stock>();
  /** Cada pieza: nombre, matriz y [lote, forma]… Si no queda nada por encima de la tolerancia, va sin formas. */
  const pieces: [string, number[], number[]][] = [];
  const add = (block: string, node: Node, cut: (p: Primitive, scale: number) => readonly [Uint32Array, Float32Array?]): void => {
    const m = block === 'piezas' ? node.getMatrix() : node.getWorldMatrix(); // las piezas sueltas están separadas entre sí en su archivo
    const scale = Math.max(Math.hypot(m[0], m[1], m[2]), Math.hypot(m[4], m[5], m[6]), Math.hypot(m[8], m[9], m[10]));
    const parts: number[] = [];
    for (const p of node.getMesh()!.listPrimitives()) {
      const name = `${p.getMaterial()!.getName()}|${p.getAttribute('COLOR_0') ? 'color' : ''}`;
      const [index, position] = cut(p, scale);
      const stock = stocks.get(name) ?? { position: [], normal: [], uv: [], color: [], index: [], shapes: [], known: new Map() };
      const shape = store(stock, p, scale, index, position);
      if (shape === undefined) continue;
      stocks.set(name, stock);
      parts.push([...stocks.keys()].indexOf(name), shape);
    }
    pieces.push([`${block}/${node.getName()}`, m.map((q) => snap(q, 1e5)), parts]);
  };
  for (const asset of blocks()) {
    for (const node of await open(`${asset}/lod1.glb`)) add(asset.replace('buildings/', ''), node, (p, scale) => [simplify(p, scale, FINE[asset]?.[p.getMaterial()!.getName()]?.[LEVELS.indexOf(level)] ?? level.error)]);
  }
  for (const node of (await open(PIECES)).filter((n) => /^arbol\d_lejos/.test(n.getName()))) {
    add('piezas', node, (p, scale) => {
      if (p.getMaterial()!.getName() !== 'follaje') return [simplify(p, scale, 0.15)]; // el tronco fino se perdería
      const { index, position } = thin(p);
      return [index, position];
    });
  }
  const doc = new Document().setLogger(new Logger(Logger.Verbosity.ERROR));
  const buffer = doc.createBuffer();
  const near = level.name === 'lod2' ? Object.fromEntries(await boxes(io)) : undefined;
  const scene = doc.createScene('lejos').setExtras({ source: fingerprint(), pieces, ...(near && { boxes: near }) });
  for (const [key, stock] of stocks) {
    const [name, tinted] = key.split('|') as [string, string];
    const accessor = (type: 'VEC2' | 'VEC3', values: number[]): Accessor => doc.createAccessor().setBuffer(buffer).setType(type).setArray(Float32Array.from(values));
    const material = doc.getRoot().listMaterials().find((m) => m.getName() === name) ?? doc.createMaterial(name);
    const primitive = doc.createPrimitive().setMaterial(material).setAttribute('POSITION', accessor('VEC3', stock.position)).setAttribute('NORMAL', accessor('VEC3', stock.normal)).setAttribute('TEXCOORD_0', accessor('VEC2', stock.uv));
    if (tinted) primitive.setAttribute('COLOR_0', accessor('VEC3', stock.color));
    primitive.setIndices(doc.createAccessor().setBuffer(buffer).setType('SCALAR').setArray(Uint32Array.from(stock.index)));
    scene.addChild(doc.createNode(key).setMesh(doc.createMesh(key).addPrimitive(primitive)).setExtras({ shapes: stock.shapes }));
  }
  await doc.transform(quantize({ quantizePosition: 16, quantizeNormal: 8, quantizeColor: 8, pattern: /^(POSITION|NORMAL|COLOR)/ }));
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  const bytes = await io.writeBinary(doc);
  mkdirSync(`${ASSETS}far`, { recursive: true });
  writeFileSync(`${ASSETS}far/${level.name}.glb`, bytes);
  const triangles = [...stocks.values()].reduce((sum, q) => sum + q.index.length / 3, 0);
  console.log(`${level.name}: ${pieces.length} piezas, ${triangles} triángulos distintos, ${stocks.size} lotes, ${(bytes.length / 1e6).toFixed(1)} MB`);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) await Promise.all(LEVELS.map(build));
