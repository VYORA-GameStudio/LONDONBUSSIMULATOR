/** Dos versiones lejanas de todos los edificios y de los árboles, a partir de `lod1.glb` y `piezas.glb`. Uso: node pipeline/blender/far.ts
 *
 * La tolerancia es el tamaño de un píxel a la distancia desde la que se usan: 15 cm a 150 m y 60 cm a 500 m. */
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { type Accessor, Document, Logger, type Mesh, type Node, NodeIO, type Primitive } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression, KHRMeshQuantization } from '@gltf-transform/extensions';
import { dequantize } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';

const ASSETS = fileURLToPath(new URL('../../assets-src/', import.meta.url));
const LEVELS = [{ name: 'lod2', error: 0.15, grid: 32 }, { name: 'lod3', error: 0.6, grid: 16 }] as const;
/** Partes en que se divide una repetición de la textura. */
const UV = 64;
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
  /** Cuadrícula de la posición: partes de un metro. */
  grid: number;
  position: number[];
  normal: number[];
  uv: number[] | undefined;
  /** Tono de cada vértice, por su número en `tones`. */
  tone: number[];
  tones: Map<string, number>;
  index: number[];
  /** [vértices, índices]… */
  shapes: number[];
  /** Forma ya guardada con ese mismo contenido: una columna se guarda una vez. */
  known: Map<string, number>;
}

const snap = (value: number, steps: number): number => Math.round(value * steps) / steps;

/**
 * Guarda una forma en metros, en sus propios ejes, y devuelve su número. Redondea lo que de lejos no se distingue (3 cm a
 * 150 m y 6 cm a 500 m, 1/64 en la textura, 1/24 en la orientación, 1/16 en el tono) y junta los vértices que quedan iguales.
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
  /** La textura se repite: basta con la parte que queda tras quitar las vueltas enteras. */
  const turns = [Infinity, Infinity];
  if (stock.uv) for (const v of raw) uv!.getElement(v, [0, 0]).forEach((q, k) => (turns[k] = Math.min(turns[k]!, Math.floor(q + 1e-3))));
  const vertex = (v: number, face: readonly number[]): number => {
    const tone = color ? color.getElement(v, [1, 1, 1, 1]).slice(0, 3).map((q) => Math.round(snap(q, 16) * 255)).join() : '';
    if (!stock.tones.has(tone)) stock.tones.set(tone, stock.tones.size);
    const all = [
      ...[0, 1, 2].map((k) => Math.round(at(v, k) * scale * stock.grid)),
      ...facing(v, face).map((q) => Math.round(snap(q, 24) * 127)),
      stock.tones.get(tone)!,
      ...(stock.uv ? uv!.getElement(v, [0, 0]).map((q, k) => Math.round((q - turns[k]!) * UV)) : []),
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
    const same = (m: number, n: number): boolean => [0, 1, 2].every((k) => vertices[m]![k] === vertices[n]![k]);
    if (!same(a, b) && !same(b, c) && !same(a, c)) index.push(a, b, c);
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
    stock.tone.push(all[6]!);
    stock.uv?.push(...all.slice(7));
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

/** Enteros de 16 bits, sin que ninguno se salga en silencio. */
function small(values: readonly number[]): Int16Array {
  if (values.some((q) => Math.abs(q) > 32767)) throw new Error('una forma no cabe en 16 bits');
  return Int16Array.from(values);
}

async function build(level: (typeof LEVELS)[number]): Promise<void> {
  await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready, MeshoptSimplifier.ready]);
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
  const open = async (path: string): Promise<Node[]> => (await (await io.read(ASSETS + path)).setLogger(new Logger(Logger.Verbosity.ERROR)).transform(dequantize())).getRoot().listNodes().filter((n) => n.getMesh());
  const stocks = new Map<string, Stock>();
  /** Materiales de color liso: no necesitan coordenadas de textura. Las hojas y el tronco traen su imagen en otro archivo. */
  const bare = new Set((await io.read(`${ASSETS}far/materials.glb`)).getRoot().listMaterials().filter((m) => !m.getBaseColorTexture() && !m.getNormalTexture() && !m.getExtras()['mapa']).map((m) => m.getName()));
  /** Cada pieza: nombre, matriz y [lote, forma]… Si no queda nada por encima de la tolerancia, va sin formas. */
  const pieces: [string, number[], number[]][] = [];
  const unit = new Map<Mesh, number>();
  const add = (block: string, node: Node, cut: (p: Primitive, scale: number) => readonly [Uint32Array, Float32Array?]): void => {
    const m = block === 'piezas' ? node.getMatrix() : node.getWorldMatrix(); // las piezas sueltas están separadas entre sí en su archivo
    const scale = Math.max(Math.hypot(m[0], m[1], m[2]), Math.hypot(m[4], m[5], m[6]), Math.hypot(m[8], m[9], m[10]));
    // los modelos vienen encogidos a una caja de lado 1, cada uno con su escala: aquí van en metros, y así se reconocen las formas repetidas
    const metres = unit.get(node.getMesh()!) ?? scale;
    unit.set(node.getMesh()!, metres);
    const parts: number[] = [];
    for (const p of node.getMesh()!.listPrimitives()) {
      const name = p.getMaterial()!.getName();
      const [index, position] = cut(p, scale);
      const stock = stocks.get(name) ?? { grid: level.grid, position: [], normal: [], uv: bare.has(name) || !p.getAttribute('TEXCOORD_0') ? undefined : [], tone: [], tones: new Map(), index: [], shapes: [], known: new Map() };
      const shape = store(stock, p, metres, index, position);
      if (shape === undefined) continue;
      stocks.set(name, stock);
      parts.push([...stocks.keys()].indexOf(name), shape);
    }
    pieces.push([`${block}/${node.getName()}`, m.map((q, i) => (i < 12 ? snap(q / metres, 1e5) : snap(q, 1e3))).filter((_, i) => i % 4 < 3), parts]);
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
  doc.createExtension(KHRMeshQuantization).setRequired(true);
  for (const [name, stock] of stocks) {
    const accessor = (type: 'SCALAR' | 'VEC2' | 'VEC3', values: Int16Array | Int8Array | Uint8Array): Accessor => doc.createAccessor().setBuffer(buffer).setType(type).setArray(values);
    if (stock.tones.size > 256) throw new Error(`demasiados tonos en ${name}`);
    const primitive = doc.createPrimitive().setMaterial(doc.createMaterial(name))
      .setAttribute('POSITION', accessor('VEC3', small(stock.position)))
      .setAttribute('NORMAL', accessor('VEC3', Int8Array.from(stock.normal)).setNormalized(true))
      .setAttribute('_TONO', accessor('SCALAR', Uint8Array.from(stock.tone)));
    if (stock.uv) primitive.setAttribute('TEXCOORD_0', accessor('VEC2', small(stock.uv)));
    primitive.setIndices(doc.createAccessor().setBuffer(buffer).setType('SCALAR').setArray(Uint32Array.from(stock.index)));
    const tones = [...stock.tones.keys()].flatMap((q) => (q ? q.split(',').map(Number) : [255, 255, 255]));
    scene.addChild(doc.createNode(name).setScale([1 / level.grid, 1 / level.grid, 1 / level.grid]).setMesh(doc.createMesh(name).addPrimitive(primitive)).setExtras({ shapes: stock.shapes, tones }));
  }
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  const bytes = await io.writeBinary(doc);
  mkdirSync(`${ASSETS}far`, { recursive: true });
  writeFileSync(`${ASSETS}far/${level.name}.glb`, bytes);
  const triangles = [...stocks.values()].reduce((sum, q) => sum + q.index.length / 3, 0);
  console.log(`${level.name}: ${pieces.length} piezas, ${triangles} triángulos distintos, ${stocks.size} lotes, ${(bytes.length / 1e6).toFixed(1)} MB`);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) await Promise.all(LEVELS.map(build));
