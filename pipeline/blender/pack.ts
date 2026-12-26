/** Suelda, ordena, cuantiza y comprime (Meshopt) un GLB. Uso: node pipeline/blender/pack.ts entrada.glb salida.glb [imagen,imagen]
 *
 * Las imágenes nombradas ya viajan en otro activo: se quitan, y el material anota de cuál las toma (`mapa`). */
import { Logger, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, meshopt, prune, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

/** Materiales que se exportan sin imagen y la toman de otro con distinto nombre. */
const OWNER: Record<string, string> = { ladrillo_negro: 'ladrillo_rojo', teja: 'ladrillo_rojo', terracota: 'piedra_lisa', terracota_roja: 'piedra_lisa', piedra_bath: 'piedra_lisa' };
const [input, output, shared] = process.argv.slice(2);
if (!input || !output) throw new Error('uso: pack.ts entrada.glb salida.glb');
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(input);
doc.setLogger(new Logger(Logger.Verbosity.ERROR));
for (const material of shared ? doc.getRoot().listMaterials() : []) {
  const image = material.getBaseColorTexture()?.getName().replace(/_color.*$/, '');
  if (!image || !shared!.split(',').includes(image)) continue;
  material.setBaseColorTexture(null).setNormalTexture(null).setMetallicRoughnessTexture(null).setExtras({ mapa: image === 'ladrillo' ? 'ladrillo_gris' : image });
}
for (const material of doc.getRoot().listMaterials()) if (OWNER[material.getName()]) material.setExtras({ mapa: OWNER[material.getName()] });
await doc.transform(
  dedup({ keepUniqueNames: true }), // dos materiales sin imagen se distinguen solo por el nombre
  prune({ keepLeaves: true, keepAttributes: true }), // las UV hacen falta aunque la imagen viaje en otro activo
  weld(),
  // 14 bits: 0,7 cm en un módulo de 100 m. Las UV van en metros y se repiten: necesitan los 16 bits.
  meshopt({ encoder: MeshoptEncoder, level: 'high', quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 16, quantizeColor: 8 }),
);
await io.write(output, doc);
