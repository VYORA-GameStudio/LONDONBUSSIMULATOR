import {
  BufferGeometry, Color, DataTexture, DirectionalLight, Fog, HemisphereLight, LinearMipmapLinearFilter, Mesh,
  MeshStandardMaterial, PerspectiveCamera, PlaneGeometry, RepeatWrapping, Scene, SRGBColorSpace, BoxGeometry,
} from 'three';
import { Random } from '#core';
import type { QualityPreset } from '#config';

export interface Load {
  readonly scene: Scene;
  readonly camera: PerspectiveCamera;
  move(seconds: number): void;
  dispose(): void;
}

function texture(rng: Random, size: number, srgb: boolean): DataTexture {
  const data = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const joint = y % 32 < 3 || (x + (Math.floor(y / 32) % 2) * 32) % 64 < 3;
      const v = (joint ? 90 : 170) + rng.int(40);
      data.set(srgb ? [v, v * 0.8, v * 0.7, 255] : [128, v, 60, 255], (y * size + x) * 4);
    }
  }
  const t = new DataTexture(data, size, size);
  t.wrapS = t.wrapT = RepeatWrapping;
  t.minFilter = LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 4;
  if (srgb) t.colorSpace = SRGBColorSpace;
  t.needsUpdate = true;
  return t;
}

/**
 * Calle artificial con el número de llamadas y triángulos del presupuesto. Sin descarte por cámara,
 * para que la carga sea siempre la misma: el 70 % va a la imagen y el 30 % a las sombras.
 */
export function buildLoad(preset: QualityPreset): Load {
  const rng = new Random(24);
  const scene = new Scene();
  scene.background = new Color(0xaab4bf);
  scene.fog = new Fog(0xaab4bf, 80, 420);
  const camera = new PerspectiveCamera(65, 16 / 9, 0.3, 600);
  camera.position.set(0, 2.6, 10);

  const visible = Math.max(2, Math.round(preset.drawCalls * 0.7));
  const casters = Math.round(preset.drawCalls * 0.3);
  const segments = Math.max(1, Math.round(Math.sqrt(preset.triangles / preset.drawCalls / 12)));
  const size = preset.renderScale < 1 ? 512 : 1024;
  const materials = Array.from({ length: 16 }, () => new MeshStandardMaterial({
    color: new Color().setHSL(rng.range(0.02, 0.12), rng.range(0.1, 0.4), rng.range(0.4, 0.7)),
    map: texture(rng, size, true),
    roughnessMap: texture(rng, size, false),
  }));
  const geometries: BufferGeometry[] = [];

  const ground = new Mesh(new PlaneGeometry(200, 700), new MeshStandardMaterial({ color: 0x55585c, roughness: 0.9 }));
  ground.rotation.x = -Math.PI / 2;
  ground.position.z = -300;
  ground.receiveShadow = true;
  scene.add(ground);

  for (let i = 0; i < visible - 1; i++) {
    const h = rng.range(9, 26);
    // Geometría propia por edificio, como en una ciudad real: no se comparte buffer.
    const geometry = new BoxGeometry(rng.range(7, 13), h, rng.range(8, 14), segments, segments, segments);
    geometries.push(geometry);
    const mesh = new Mesh(geometry, materials[i % materials.length]);
    const side = i % 2 ? 1 : -1;
    const row = Math.floor(i / 2) % 3;
    mesh.position.set(side * (15 + row * 15), h / 2, -Math.floor(i / 6) * (400 / (visible / 6)));
    mesh.castShadow = i < casters;
    mesh.receiveShadow = true;
    mesh.frustumCulled = false;
    scene.add(mesh);
  }

  const sun = new DirectionalLight(0xfff1dd, 3);
  sun.position.set(40, 70, 30);
  sun.castShadow = true;
  sun.shadow.mapSize.setScalar(preset.shadowMapSize);
  Object.assign(sun.shadow.camera, { left: -80, right: 80, top: 80, bottom: -80, near: 1, far: 220 });
  sun.shadow.bias = -0.0005;
  scene.add(sun, sun.target, new HemisphereLight(0xcfdcec, 0x4a463f, 1.4));

  return {
    scene,
    camera,
    move(seconds) {
      camera.position.z = 10 - ((seconds * 8) % 120);
      // La luz acompaña a la cámara: la carga de sombras no cambia durante el recorrido.
      sun.position.z = camera.position.z - 20;
      sun.target.position.z = camera.position.z - 50;
      camera.rotation.y = Math.sin(seconds * 0.4) * 0.25;
    },
    dispose() {
      for (const g of geometries) g.dispose();
      for (const m of materials) {
        m.map?.dispose();
        m.roughnessMap?.dispose();
        m.dispose();
      }
      ground.geometry.dispose();
      ground.material.dispose();
      sun.dispose();
    },
  };
}
