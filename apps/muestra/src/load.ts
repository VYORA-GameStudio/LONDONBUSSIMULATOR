import { DefaultLoadingManager, type Group } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

MeshoptDecoder.useWorkers(2); // descomprimir un edificio no para el juego
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
/** La versión web publica cada modelo también en gzip, que pesa la mitad (`vite.config.ts`). */
const packed = import.meta.env.MODE === 'web' && 'DecompressionStream' in globalThis;

export async function load(url: string): Promise<Group> {
  if (!packed) return (await loader.loadAsync(url)).scene;
  DefaultLoadingManager.itemStart(url);
  try {
    const answer = await fetch(url.replace(/\.glb$/, '.glz'));
    if (!answer.ok) throw new Error(`${answer.status} al descargar ${url}`);
    let data = await answer.arrayBuffer();
    // algún servidor podría haberlo descomprimido ya
    if (new DataView(data).getUint16(0) === 0x1f8b) data = await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
    return (await loader.parseAsync(data, '')).scene;
  } finally {
    DefaultLoadingManager.itemEnd(url);
  }
}
