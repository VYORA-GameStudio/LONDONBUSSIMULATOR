import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

interface Json {
  nodes: { name?: string; mesh?: number }[];
  meshes: { primitives: { attributes: Record<string, number>; material: number }[] }[];
  materials: { name: string; pbrMetallicRoughness?: { baseColorTexture?: object }; extras?: { mapa?: string } }[];
}
const root = new URL('../../../assets-src/', import.meta.url);
const read = (path: string): Json => {
  const data = readFileSync(fileURLToPath(new URL(path, root)));
  return JSON.parse(data.subarray(20, 20 + data.readUInt32LE(12)).toString('utf8')) as Json;
};
const sector = JSON.parse(readFileSync(new URL('sectors/parliament-street.json', root), 'utf8')) as { landmarks: { asset: string }[]; solids: [number, number][][] };
const blocks = sector.landmarks.map((m) => m.asset).filter((a) => a.startsWith('buildings/'));
const TEXTURED = /^(piedra|ladrillo|pizarra|terracota|arenisca)/;

test('los edificios llevan coordenadas de textura aunque la imagen viaje en otro activo', () => {
  assert.equal(blocks.length, 26);
  for (const block of blocks) for (const level of ['lod0', 'lod1']) {
    const g = read(`${block}/${level}.glb`);
    for (const { attributes, material } of g.meshes.flatMap((m) => m.primitives)) {
      const { name } = g.materials[material]!;
      if (TEXTURED.test(name)) assert.ok('TEXCOORD_0' in attributes, `${block}/${level}: ${name} sin UV`);
    }
  }
});

test('cada imagen que falta en un bloque está en otro', () => {
  const near = blocks.flatMap((b) => read(`${b}/lod0.glb`).materials);
  const owned = new Set(near.filter((m) => m.pbrMetallicRoughness?.baseColorTexture).map((m) => m.name));
  for (const m of near.filter((q) => TEXTURED.test(q.name))) assert.ok(owned.has(m.name) || owned.has(m.extras?.mapa ?? ''), `${m.name}: ningún bloque trae su imagen`);
});

test('la compresión conserva cada piedra y la pizarra con su nombre', () => {
  const names = (path: string): string[] => read(path).materials.map((m) => m.name);
  for (const level of ['lod0', 'lod1']) {
    for (const name of ['piedra_lisa', 'piedra_sillar', 'piedra_rustica', 'pizarra']) assert.ok(names(`buildings/horse_guards/${level}.glb`).includes(name), `${level}: ${name}`);
    assert.ok(names(`buildings/foreign_office/${level}.glb`).includes('piedra_sillar') || names(`buildings/foreign_office/${level}.glb`).includes('piedra_lisa'), level);
  }
});

test('los dos niveles de detalle tienen las mismas piezas', () => {
  const pieces = (path: string): string[] => read(path).nodes.filter((n) => n.mesh !== undefined).map((n) => n.name!).sort();
  for (const block of blocks) assert.deepEqual(pieces(`${block}/lod1.glb`), pieces(`${block}/lod0.glb`), block);
});
