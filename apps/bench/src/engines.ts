import { PCFShadowMap, WebGLRenderer, WebGLRenderTarget } from 'three';
import type { Camera, Scene } from 'three';

export type EngineName = 'WebGL' | 'WebGPU';

export interface Engine {
  readonly name: EngineName;
  readonly canvas: HTMLCanvasElement;
  /** GPU que usa este motor, según el navegador. */
  readonly gpu: string;
  /** Dibuja fuera de pantalla a tamaño fijo: no lo limita la frecuencia del monitor. */
  offscreen(scene: Scene, camera: Camera): void;
  onscreen(scene: Scene, camera: Camera): void;
  /** Espera a que la GPU termine lo enviado. */
  finish(): Promise<void>;
  /** Fin en la GPU del fotograma recién enviado a pantalla. Mismo criterio en ambos motores. */
  presented(): Promise<void>;
  counts(): { calls: number; triangles: number };
  dispose(): void;
}

function fence(gl: WebGL2RenderingContext): Promise<void> {
  const sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
  if (!sync) return Promise.reject(new Error('contexto WebGL perdido'));
  gl.flush();
  return new Promise((done, fail) => {
    const poll = (): void => {
      const state = gl.clientWaitSync(sync, 0, 0);
      if (state === gl.TIMEOUT_EXPIRED) return void setTimeout(poll, 1);
      gl.deleteSync(sync);
      if (state === gl.WAIT_FAILED) fail(new Error('contexto WebGL perdido'));
      else done();
    };
    poll();
  });
}

function webgl(width: number, height: number): Engine {
  const renderer = new WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFShadowMap;
  renderer.setSize(width, height, false);
  const target = new WebGLRenderTarget(width, height, { samples: 4 });
  const pixel = new Uint8Array(4);
  const gl = renderer.getContext() as WebGL2RenderingContext;
  const info = gl.getExtension('WEBGL_debug_renderer_info');
  return {
    name: 'WebGL',
    canvas: renderer.domElement,
    gpu: String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER)),
    offscreen(scene, camera) {
      renderer.setRenderTarget(target);
      renderer.render(scene, camera);
      renderer.setRenderTarget(null);
    },
    onscreen: (scene, camera) => renderer.render(scene, camera),
    // Leer un píxel obliga a terminar; es lo único fiable en WebGL.
    finish: async () => void renderer.readRenderTargetPixels(target, 0, 0, 1, 1, pixel),
    presented: () => fence(gl),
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
    gpu: [device.adapterInfo.vendor, device.adapterInfo.architecture, device.adapterInfo.description].filter(Boolean).join(' ') || 'no indicada',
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
