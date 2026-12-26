/** Alturas macizas de los edificios, para no dibujar lo que tapan. Uso: node pipeline/geo/occluders.ts
 *
 * Una casilla solo cuenta si cae entera dentro de una planta sin paso, y vale lo que su vecina más baja: agujas y antepechos no tapan. */
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { NodeIO, type vec3 } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { type OccluderData, type Point2, contains, groundHeight, parseSector } from '#core';

const ASSETS = fileURLToPath(new URL('../../assets-src/', import.meta.url));
const OUTPUT = `${ASSETS}sectors/occluders.json`;
const CELL = 2;
/** Las casas corrientes: mansarda o antepecho por encima de la cornisa (`apps/muestra/src/houses.ts`). */
const ROOF = 3;

/** Huella de todo lo que decide las alturas. */
export function fingerprint(): string {
  const raw = readFileSync(`${ASSETS}sectors/parliament-street.json`, 'utf8');
  const { landmarks, solids, buildings } = JSON.parse(raw) as { landmarks: { asset: string }[]; solids: unknown; buildings: unknown };
  const hash = createHash('sha256').update(JSON.stringify([landmarks, solids, buildings]));
  for (const { asset } of landmarks) if (asset.startsWith('buildings/')) hash.update(readFileSync(`${ASSETS}${asset}/lod1.glb`));
  return hash.digest('hex').slice(0, 16);
}

async function build(): Promise<OccluderData> {
  await MeshoptDecoder.ready;
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
  const sector = parseSector(JSON.parse(readFileSync(`${ASSETS}sectors/parliament-street.json`, 'utf8')));
  const [x, z] = [sector.bounds[0], sector.bounds[1]];
  const [columns, rows] = [Math.ceil((sector.bounds[2] - x) / CELL), Math.ceil((sector.bounds[3] - z) / CELL)];
  const tops = new Float32Array(columns * rows);
  for (const { asset, at, toward, base } of sector.landmarks) {
    if (!asset.startsWith('buildings/')) continue;
    const turn = Math.atan2(-(toward[1] - at[1]), toward[0] - at[0]);
    const [s, c] = [Math.sin(turn), Math.cos(turn)];
    for (const node of (await io.read(`${ASSETS}${asset}/lod1.glb`)).getRoot().listNodes()) {
      const m = node.getWorldMatrix();
      for (const primitive of node.getMesh()?.listPrimitives() ?? []) {
        const position = primitive.getAttribute('POSITION')!;
        const index = primitive.getIndices();
        const point = (i: number): vec3 => {
          const [u, v, w] = position.getElement(index ? index.getScalar(i) : i, [0, 0, 0]) as vec3;
          const [px, py, pz] = [m[0] * u + m[4] * v + m[8] * w + m[12], m[1] * u + m[5] * v + m[9] * w + m[13], m[2] * u + m[6] * v + m[10] * w + m[14]];
          return [at[0] + px * c + pz * s, base + py, at[1] - px * s + pz * c];
        };
        for (let i = 0; i < (index ?? position).getCount(); i += 3) stamp(point(i), point(i + 1), point(i + 2));
      }
    }
  }
  /** Altura de un triángulo en el centro de cada casilla que pisa. */
  function stamp(a: vec3, b: vec3, d: vec3): void {
    const area = (b[0] - a[0]) * (d[2] - a[2]) - (d[0] - a[0]) * (b[2] - a[2]);
    if (Math.abs(area) < 1e-6) return;
    const range = (k: 0 | 2, from: number): [number, number] => [Math.max(0, Math.ceil((Math.min(a[k], b[k], d[k]) - from) / CELL - 0.5)), Math.floor((Math.max(a[k], b[k], d[k]) - from) / CELL - 0.5)];
    const [[u0, u1], [v0, v1]] = [range(0, x), range(2, z)];
    for (let v = v0; v <= Math.min(v1, rows - 1); v++) for (let u = u0; u <= Math.min(u1, columns - 1); u++) {
      const [px, pz] = [x + (u + 0.5) * CELL, z + (v + 0.5) * CELL];
      const t = ((px - a[0]) * (d[2] - a[2]) - (d[0] - a[0]) * (pz - a[2])) / area;
      const w = ((b[0] - a[0]) * (pz - a[2]) - (px - a[0]) * (b[2] - a[2])) / area;
      if (t < 0 || w < 0 || t + w > 1) continue;
      const k = v * columns + u;
      tops[k] = Math.max(tops[k]!, a[1] + t * (b[1] - a[1]) + w * (d[1] - a[1]));
    }
  }
  // esquinas dentro de alguna planta; las casas llevan su altura medida
  const corners = new Uint8Array((columns + 1) * (rows + 1));
  const fill = (outline: readonly Point2[], mark: (u: number, v: number) => void, offset: number): void => {
    const [xs, zs] = [outline.map((p) => (p[0] - x) / CELL), outline.map((p) => (p[1] - z) / CELL)];
    for (let v = Math.max(0, Math.floor(Math.min(...zs))); v <= Math.min(rows - 1 + (offset ? 0 : 1), Math.max(...zs)); v++) for (let u = Math.max(0, Math.floor(Math.min(...xs))); u <= Math.min(columns - 1 + (offset ? 0 : 1), Math.max(...xs)); u++) if (contains(outline, x + (u + offset) * CELL, z + (v + offset) * CELL)) mark(u, v);
  };
  const corner = (u: number, v: number): void => void (corners[v * (columns + 1) + u] = 1);
  for (const solid of sector.solids) fill(solid, corner, 0);
  for (const { outline, height } of sector.buildings) {
    fill(outline, corner, 0);
    const top = groundHeight(sector.ground, ...outline[0]!) + height - (height > 11 ? ROOF : 1);
    fill(outline, (u, v) => (tops[v * columns + u] = Math.max(tops[v * columns + u]!, top)), 0.5);
  }
  const inside = (u: number, v: number): boolean => u >= 0 && v >= 0 && u < columns && v < rows && [[0, 0], [1, 0], [0, 1], [1, 1]].every(([i, j]) => corners[(v + j!) * (columns + 1) + u + i!]);
  const runs: number[] = [];
  for (let v = 0; v < rows; v++) for (let u = 0; u < columns; u++) {
    let low = Infinity;
    if (!inside(u, v)) low = 0;
    else for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) if (inside(u + i, v + j)) low = Math.min(low, tops[(v + j) * columns + u + i]!);
    const ground = low && groundHeight(sector.ground, x + (u + 0.5) * CELL, z + (v + 0.5) * CELL);
    const value = low < ground + 3 ? 0 : Math.min(255, Math.floor((low - 0.3) * 2));
    if (runs.length && runs.at(-1) === value) runs[runs.length - 2]!++;
    else runs.push(1, value);
  }
  return { source: fingerprint(), x, z, cell: CELL, columns, rows, runs };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const data = await build();
  writeFileSync(OUTPUT, `${JSON.stringify(data)}\n`);
  console.log(`${OUTPUT}: ${data.columns}×${data.rows}, ${data.runs.length / 2} tiras`);
}
