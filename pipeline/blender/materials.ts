/** Reúne en un archivo todos los materiales de los edificios con sus imágenes, para que cada edificio se descargue por separado y sin ellas.
 * Uso: node pipeline/blender/materials.ts
 *
 * Si se reconstruye un edificio, sus imágenes nuevas sustituyen a las del archivo; las demás se conservan. */
import { existsSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { Document, Logger, type Material, NodeIO, type Texture } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression, KHRTextureTransform } from '@gltf-transform/extensions';
import { copyToDocument } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { blocks } from './far.ts';

const ASSETS = fileURLToPath(new URL('../../assets-src/', import.meta.url));
const OUTPUT = `${ASSETS}far/materials.glb`;

await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const quiet = new Logger(Logger.Verbosity.ERROR);
const kept = new Map<string, Material>();
const stripped: { path: string; doc: Document }[] = [];
// de cada nombre vale el primero con imagen y, si ninguno la tiene, el primero
const collect = (doc: Document): void => {
  for (const material of doc.getRoot().listMaterials()) {
    const name = material.getName();
    if (!kept.has(name) || (!kept.get(name)!.getBaseColorTexture() && material.getBaseColorTexture())) kept.set(name, material);
  }
};
for (const level of [0, 1]) {
  for (const block of blocks()) {
    const path = `${ASSETS}${block}/lod${level}.glb`;
    const doc = (await io.read(path)).setLogger(quiet);
    collect(doc);
    if (doc.getRoot().listTextures().length) stripped.push({ path, doc });
  }
}
// la calle repite la piedra lisa de los edificios
const street = { path: `${ASSETS}street/street.glb`, doc: (await io.read(`${ASSETS}street/street.glb`)).setLogger(quiet) };
const repeated = (m: Material): boolean => Boolean(m.getBaseColorTexture() && kept.has(m.getName()) && !['losa', 'granito_claro'].includes(m.getName()));
if (street.doc.getRoot().listMaterials().some(repeated)) stripped.push(street);
if (existsSync(OUTPUT)) collect((await io.read(OUTPUT)).setLogger(quiet));

const library = new Document().setLogger(quiet);
library.createExtension(KHRTextureTransform);
const buffer = library.createBuffer();
const scene = library.createScene('materiales');
// cada material necesita una malla que lo use para que el cargador lo lea; no se dibuja
const vector = (type: 'VEC2' | 'VEC3', values: number[]) => library.createAccessor().setBuffer(buffer).setType(type).setArray(Float32Array.from(values));
const triangle = { POSITION: vector('VEC3', [0, 0, 0, 1, 0, 0, 0, 1, 0]), NORMAL: vector('VEC3', [0, 0, 1, 0, 0, 1, 0, 0, 1]), TEXCOORD_0: vector('VEC2', [0, 0, 1, 0, 0, 1]), COLOR_0: vector('VEC3', [1, 1, 1, 1, 1, 1, 1, 1, 1]) };
const images = new Map<string, Texture>();
for (const [name, source] of [...kept].sort(([a], [b]) => (a < b ? -1 : 1))) {
  const from = Document.fromGraph(source.getGraph())!;
  const material = copyToDocument(library, from, [source]).get(source) as Material;
  // la misma imagen puede venir de dos archivos: viaja una vez
  for (const slot of ['BaseColorTexture', 'NormalTexture', 'MetallicRoughnessTexture'] as const) {
    const texture = material[`get${slot}`]();
    if (!texture) continue;
    const twin = images.get(texture.getName()) ?? texture;
    images.set(texture.getName(), twin);
    material[`set${slot}`](twin);
  }
  const primitive = library.createPrimitive().setMaterial(material);
  for (const [semantic, accessor] of Object.entries(triangle)) primitive.setAttribute(semantic, accessor);
  scene.addChild(library.createNode(name).setMesh(library.createMesh(name).addPrimitive(primitive)));
}
for (const texture of library.getRoot().listTextures()) if (images.get(texture.getName()) !== texture) texture.dispose();
const bytes = await io.writeBinary(library);
writeFileSync(OUTPUT, bytes);

for (const { path, doc } of stripped) {
  for (const material of doc.getRoot().listMaterials()) if (path !== street.path || repeated(material)) material.setBaseColorTexture(null).setNormalTexture(null).setMetallicRoughnessTexture(null);
  for (const texture of doc.getRoot().listTextures()) if (texture.listParents().length < 2) texture.dispose(); // solo le queda la raíz
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  await io.write(path, doc);
}
console.log(`materials: ${kept.size} materiales, ${images.size} imágenes, ${(bytes.length / 1e6).toFixed(1)} MB; sin imágenes: ${stripped.length} archivos`);
