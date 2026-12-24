import { PCFShadowMap, WebGLRenderer, WebGLRenderTarget } from 'three';
import type { Camera, Scene } from 'three';

export type EngineName = 'WebGL' | 'WebGPU';

export interface Engine {
  readonly name: EngineName;
  readonly canvas: HTMLCanvasElement;
  /** Dibuja fuera de pantalla a tamaño fijo: no lo limita la frecuencia del monitor. */
  offscreen(scene: Scene, camera: Camera): void;
  onscreen(scene: Scene, camera: Camera): void;
  /** Espera a que la GPU termine lo enviado. */
  finish(): Promise<void>;
  /**
   * Fin del último fotograma en pantalla. WebGPU no frena por sí solo el envío: sin esperar,
   * se contarían fotogramas encolados que aún no se han dibujado.
   */
  presented(): Promise<void>;
  counts(): { calls: number; triangles: number };
  dispose(): void;
}

function webgl(width: number, height: number): Engine {
  const renderer = new WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFShadowMap;
  renderer.setSize(width, height, false);
  const target = new WebGLRenderTarget(width, height, { samples: 4 });
  const pixel = new Uint8Array(4);
  return {
    name: 'WebGL',
    canvas: renderer.domElement,
    offscreen(scene, camera) {
      renderer.setRenderTarget(target);
      renderer.render(scene, camera);
      renderer.setRenderTarget(null);
    },
    onscreen: (scene, camera) => renderer.render(scene, camera),
    // Leer un píxel obliga a terminar; es lo único fiable en WebGL.
    finish: async () => void renderer.readRenderTargetPixels(target, 0, 0, 1, 1, pixel),
    // En WebGL el navegador ya limita los fotogramas pendientes.
    presented: () => Promise.resolve(),
    counts: () => ({ calls: renderer.info.render.calls, triangles: renderer.info.render.triangles }),
    dispose() {
      target.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
    },
  };
}

async function webgpu(width: number, height: number): Promise<Engine | null> {
  const adapter = await navigator.gpu?.requestAdapter({ powerPreference: 'high-performance' }).catch(() => null);
  if (!adapter) return null;
  const { WebGPURenderer, RenderTarget } = await import('three/webgpu');
  const renderer = new WebGPURenderer({ antialias: true, powerPreference: 'high-performance' });
  await renderer.init();
  const backend = renderer.backend as unknown as { isWebGPUBackend?: boolean; device?: GPUDevice };
  // Sin WebGPU real, Three.js pasa a WebGL en silencio: eso no sería una comparación.
  if (!backend.isWebGPUBackend || !backend.device) {
    renderer.dispose();
    return null;
  }
  const device = backend.device;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFShadowMap;
  renderer.setSize(width, height, false);
  const target = new RenderTarget(width, height, { samples: 4 });
  return {
    name: 'WebGPU',
    canvas: renderer.domElement,
    offscreen(scene, camera) {
      renderer.setRenderTarget(target);
      renderer.render(scene, camera);
      renderer.setRenderTarget(null);
    },
    onscreen: (scene, camera) => void renderer.render(scene, camera),
    finish: () => device.queue.onSubmittedWorkDone().then(() => undefined),
    presented: () => device.queue.onSubmittedWorkDone().then(() => undefined),
    counts: () => ({ calls: renderer.info.render.drawCalls, triangles: renderer.info.render.triangles }),
    dispose() {
      target.dispose();
      renderer.dispose();
    },
  };
}

export async function createEngine(name: EngineName, width: number, height: number): Promise<Engine | null> {
  return name === 'WebGL' ? webgl(width, height) : webgpu(width, height);
}
