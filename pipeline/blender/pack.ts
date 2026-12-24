/** Suelda, ordena, cuantiza y comprime (Meshopt) un GLB. Uso: node pipeline/blender/pack.ts entrada.glb salida.glb */
import { Logger, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, meshopt, prune, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

const [input, output] = process.argv.slice(2);
if (!input || !output) throw new Error('uso: pack.ts entrada.glb salida.glb');
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(input);
doc.setLogger(new Logger(Logger.Verbosity.ERROR));
await doc.transform(
  dedup(),
  prune({ keepLeaves: true, keepAttributes: false }),
  weld(),
  // 14 bits: 0,7 cm en un módulo de 100 m. Las UV van en metros y se repiten: necesitan los 16 bits.
  meshopt({ encoder: MeshoptEncoder, level: 'high', quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 16, quantizeColor: 8 }),
);
await io.write(output, doc);
