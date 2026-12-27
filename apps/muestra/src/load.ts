import type { Group } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

MeshoptDecoder.useWorkers(2); // descomprimir un edificio no para el juego
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
/** La versión web publica cada modelo también en gzip, que pesa la mitad (`vite.config.ts`). */
const packed = import.meta.env.MODE === 'web' && 'DecompressionStream' in globalThis;

/** Parte descargada de cada modelo pedido, de 0 a 1. */
const parts = new Map<string, number>();

/** Avance medio de todo lo pedido hasta ahora. */
export const downloaded = (): number => (parts.size ? [...parts.values()].reduce((a, b) => a + b, 0) / parts.size : 0);

export async function load(url: string): Promise<Group> {
  parts.set(url, 0);
  try {
    if (!packed) return (await loader.loadAsync(url, (e) => e.total && parts.set(url, (0.9 * e.loaded) / e.total))).scene;
    const answer = await fetch(url.replace(/\.glb$/, '.glz'));
    if (!answer.ok) throw new Error(`${answer.status} al descargar ${url}`);
    let data = await counted(answer, url).arrayBuffer();
    // algún servidor podría haberlo descomprimido ya
    if (new DataView(data).getUint16(0) === 0x1f8b) data = await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
    return (await loader.parseAsync(data, '')).scene;
  } finally {
    parts.set(url, 1);
  }
}

/** La misma respuesta, apuntando lo que va llegando. */
function counted(answer: Response, url: string): Response {
  const total = Number(answer.headers.get('content-length'));
  if (!total || !answer.body) return answer;
  let got = 0;
  return new Response(answer.body.pipeThrough(new TransformStream<Uint8Array<ArrayBuffer>, Uint8Array<ArrayBuffer>>({
    transform(chunk, out) {
      parts.set(url, Math.min(0.9, (0.9 * (got += chunk.byteLength)) / total));
      out.enqueue(chunk);
    },
  })));
}
