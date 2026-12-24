import { ACESFilmicToneMapping, PCFSoftShadowMap, WebGLRenderer } from 'three';
import type { Camera, Scene } from 'three';

export type EngineName = 'WebGL' | 'WebGPU';

export interface Engine {
  readonly name: EngineName;
  readonly canvas: HTMLCanvasElement;
  render(scene: Scene, camera: Camera): void;
  resize(width: number, height: number, ratio: number): void;
  exposure(value: number): void;
  counts(): { calls: number; triangles: number };
}

/** El motor definitivo se elige con mediciones: la muestra funciona en los dos y sin sombreadores propios. */
export async function createEngine(name: EngineName): Promise<Engine> {
  const gpu = name === 'WebGPU' && (await navigator.gpu?.requestAdapter().catch(() => null));
  const options = { antialias: true, powerPreference: 'high-performance' } as const;
  if (gpu) {
    const { WebGPURenderer } = await import('three/webgpu');
    const renderer = new WebGPURenderer(options);
    await renderer.init();
    setup(renderer);
    return {
      name: 'WebGPU',
      canvas: renderer.domElement,
      render: (s, c) => void renderer.render(s, c),
      resize: (w, h, r) => (renderer.setPixelRatio(r), renderer.setSize(w, h, false)),
      exposure: (v) => (renderer.toneMappingExposure = v),
      counts: () => ({ calls: renderer.info.render.drawCalls, triangles: renderer.info.render.triangles }),
    };
  }
  const renderer = new WebGLRenderer(options);
  setup(renderer);
  return {
    name: 'WebGL',
    canvas: renderer.domElement,
    render: (s, c) => renderer.render(s, c),
    resize: (w, h, r) => (renderer.setPixelRatio(r), renderer.setSize(w, h, false)),
    exposure: (v) => (renderer.toneMappingExposure = v),
    counts: () => ({ calls: renderer.info.render.calls, triangles: renderer.info.render.triangles }),
  };
}

function setup(renderer: Pick<WebGLRenderer, 'toneMapping'> & { shadowMap: { enabled: boolean; type: unknown } }): void {
  renderer.toneMapping = ACESFilmicToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFSoftShadowMap;
}
