import { ACESFilmicToneMapping, PCFSoftShadowMap, WebGLRenderer } from 'three';
import type { Camera, RenderTarget, Scene, WebGLRenderTarget } from 'three';

export type EngineName = 'WebGL' | 'WebGPU';

export interface Engine {
  readonly name: EngineName;
  readonly canvas: HTMLCanvasElement;
  render(scene: Scene, camera: Camera): void;
  /** Dibuja en una imagen: los retrovisores. No rehace las sombras. */
  into(target: WebGLRenderTarget, scene: Scene, camera: Camera): void;
  resize(width: number, height: number, ratio: number): void;
  exposure(value: number): void;
  /** Prepara los materiales de toda la escena. */
  warm(scene: Scene, camera: Camera): void;
  /** Solo WebGL: si es falso, este fotograma reutiliza el mapa de sombras anterior. */
  shadows?(refresh: boolean): void;
  counts(): { calls: number; triangles: number };
  /** Solo WebGPU: dibuja fuera de pantalla y devuelve los píxeles RGBA. Sirve para probarlo donde no hay GPU. */
  pixels?(scene: Scene, camera: Camera, width: number, height: number): Promise<{ data: ArrayLike<number>; calls: number; triangles: number }>;
}

/** El motor definitivo se elige con mediciones: la muestra funciona en los dos y sin sombreadores propios. */
export async function createEngine(name: EngineName): Promise<Engine> {
  const gpu = name === 'WebGPU' && (await navigator.gpu?.requestAdapter().catch(() => null));
  const options = { antialias: true, powerPreference: 'high-performance' } as const;
  if (gpu) {
    const { RenderTarget, WebGPURenderer } = await import('three/webgpu');
    const renderer = new WebGPURenderer(options);
    await renderer.init();
    setup(renderer);
    return {
      name: 'WebGPU',
      canvas: renderer.domElement,
      render: (s, c) => void renderer.render(s, c),
      into: (target, s, c) => {
        renderer.setRenderTarget(target as unknown as RenderTarget);
        renderer.render(s, c);
        renderer.setRenderTarget(null);
      },
      resize: (w, h, r) => (renderer.setPixelRatio(r), renderer.setSize(w, h, false)),
      exposure: (v) => (renderer.toneMappingExposure = v),
      warm: () => undefined,
      counts: () => ({ calls: renderer.info.render.drawCalls, triangles: renderer.info.render.triangles }),
      pixels: async (s, c, w, h) => {
        const target = new RenderTarget(w, h);
        renderer.setOutputRenderTarget(target);
        renderer.setRenderTarget(target);
        renderer.render(s, c);
        const { drawCalls: calls, triangles } = renderer.info.render; // antes de esperar: se ponen a cero en el ciclo siguiente
        renderer.setRenderTarget(null);
        renderer.setOutputRenderTarget(null);
        return { data: await renderer.readRenderTargetPixelsAsync(target, 0, 0, w, h), calls, triangles };
      },
    };
  }
  const renderer = new WebGLRenderer(options);
  setup(renderer);
  return {
    name: 'WebGL',
    canvas: renderer.domElement,
    render: (s, c) => renderer.render(s, c),
    into: (target, s, c) => {
      const { autoUpdate, needsUpdate } = renderer.shadowMap;
      Object.assign(renderer.shadowMap, { autoUpdate: false, needsUpdate: false });
      renderer.setRenderTarget(target);
      renderer.render(s, c);
      renderer.setRenderTarget(null);
      Object.assign(renderer.shadowMap, { autoUpdate, needsUpdate });
    },
    resize: (w, h, r) => (renderer.setPixelRatio(r), renderer.setSize(w, h, false)),
    exposure: (v) => (renderer.toneMappingExposure = v),
    warm: (s, c) => void renderer.compile(s, c),
    shadows: (refresh) => ((renderer.shadowMap.autoUpdate = false), (renderer.shadowMap.needsUpdate = refresh)),
    counts: () => ({ calls: renderer.info.render.calls, triangles: renderer.info.render.triangles }),
  };
}

function setup(renderer: Pick<WebGLRenderer, 'toneMapping'> & { shadowMap: { enabled: boolean; type: unknown } }): void {
  renderer.toneMapping = ACESFilmicToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFSoftShadowMap;
}
