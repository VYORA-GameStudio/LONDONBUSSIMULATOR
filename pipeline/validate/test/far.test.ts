import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { fingerprint as farPrint, blocks } from '../../blender/far.ts';
import { fingerprint as occluderPrint } from '../../geo/occluders.ts';

const root = new URL('../../../assets-src/', import.meta.url);
interface Json {
  scenes: { extras: { source: string; pieces: [string, number[], number[]][]; boxes?: Record<string, number[]> } }[];
  nodes: { name: string; mesh?: number }[];
  meshes: { primitives: { attributes: Record<string, number> }[] }[];
  materials: { name: string; extras?: { mapa?: string }; pbrMetallicRoughness?: { baseColorTexture?: unknown }; normalTexture?: unknown }[];
  images?: unknown[];
}
const read = (path: string): Json => {
  const data = readFileSync(new URL(path, root));
  return JSON.parse(data.subarray(20, 20 + data.readUInt32LE(12)).toString('utf8')) as Json;
};

test('las versiones lejanas salen de los modelos actuales (si no: node pipeline/blender/far.ts)', () => {
  for (const level of ['lod2', 'lod3']) assert.equal(read(`far/${level}.glb`).scenes[0]!.extras.source, farPrint(), level);
});

test('las alturas que tapan salen de los edificios actuales (si no: node pipeline/geo/occluders.ts)', () => {
  assert.equal((JSON.parse(readFileSync(new URL('sectors/occluders.json', root), 'utf8')) as { source: string }).source, occluderPrint());
});

test('cada pieza de cada edificio tiene sus dos versiones lejanas', () => {
  for (const level of ['lod2', 'lod3']) {
    const names = new Set(read(`far/${level}.glb`).scenes[0]!.extras.pieces.map(([name]) => name));
    for (const block of blocks()) for (const { name, mesh } of read(`${block}/lod1.glb`).nodes) if (mesh !== undefined) assert.ok(names.has(`${block.replace('buildings/', '')}/${name}`), `${level}: ${name}`);
    for (const tree of [0, 1, 2]) assert.ok([...names].some((n) => n.startsWith(`piezas/arbol${tree}_lejos`)), `${level}: árbol ${tree}`);
  }
});

test('las hojas y los materiales con imagen conservan su textura de lejos', () => {
  const plain = new Set(read('far/materials.glb').materials.filter((m) => !m.extras?.mapa && !m.pbrMetallicRoughness?.baseColorTexture && !m.normalTexture).map((m) => m.name));
  for (const level of ['lod2', 'lod3']) {
    const { nodes, meshes } = read(`far/${level}.glb`);
    assert.ok(nodes.some((n) => n.name === 'follaje'), level);
    for (const { name, mesh } of nodes) assert.equal(meshes[mesh!]!.primitives[0]!.attributes['TEXCOORD_0'] === undefined, plain.has(name), `${level}: ${name}`);
  }
});

test('cada edificio se descarga sin imágenes, y sus materiales y piezas están en los archivos comunes (si no: node pipeline/blender/materials.ts)', () => {
  const materials = new Set(read('far/materials.glb').materials.map((m) => m.name));
  const { boxes } = read('far/lod2.glb').scenes[0]!.extras;
  for (const block of blocks()) {
    for (const level of [0, 1]) {
      const model = read(`${block}/lod${level}.glb`);
      assert.equal(model.images, undefined, `${block} lleva imágenes`);
      for (const { name } of model.materials) assert.ok(materials.has(name), `${block}: material ${name}`);
      for (const { name, mesh } of model.nodes) if (mesh !== undefined) assert.ok(boxes?.[`${block.replace('buildings/', '')}/${name}`], `${block}: sin caja de ${name}`);
    }
  }
});
