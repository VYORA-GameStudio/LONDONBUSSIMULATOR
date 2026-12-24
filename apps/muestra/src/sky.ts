import { DataTexture, DataUtils, EquirectangularReflectionMapping, HalfFloatType, LinearFilter, RGBAFormat, RepeatWrapping, Vector3 } from 'three';
import { createRandom } from './noise.ts';

export type Mood = 'nublado' | 'sol' | 'noche';

export interface MoodLook {
  readonly sun: Vector3;
  readonly sunColor: number;
  readonly sunIntensity: number;
  readonly environment: number;
  readonly exposure: number;
  readonly fog: number;
  readonly fogDensity: number;
}

/** Sol de media mañana al sureste: ilumina la fachada, que mira al este. */
const SUN = new Vector3(0.62, 0.62, 0.5).normalize();

export const MOODS: Readonly<Record<Mood, MoodLook>> = {
  nublado: { sun: new Vector3(0.35, 1, 0.35).normalize(), sunColor: 0xe9eef5, sunIntensity: 1.1, environment: 1.15, exposure: 1.1, fog: 0xb3bac1, fogDensity: 0.0016 },
  sol: { sun: SUN, sunColor: 0xffe7c4, sunIntensity: 6.2, environment: 1.05, exposure: 0.92, fog: 0xa9bfd6, fogDensity: 0.0009 },
  noche: { sun: new Vector3(-0.4, 0.8, 0.3).normalize(), sunColor: 0x9fb4d8, sunIntensity: 0.25, environment: 2.4, exposure: 1.5, fog: 0x10131a, fogDensity: 0.003 },
};

/** Cielo panorámico HDR calculado en el navegador: vale para ambos motores y no necesita sombreador. */
export function createSky(mood: Mood): DataTexture {
  const [w, h] = [1024, 512];
  const data = new Uint16Array(w * h * 4);
  const noise = createRandom(mood === 'sol' ? 7 : 21);
  const { sun } = MOODS[mood];
  const d = new Vector3();
  const c: [number, number, number] = [0, 0, 0];
  for (let y = 0; y < h; y++) {
    const elevation = ((y + 0.5) / h - 0.5) * Math.PI; // la fila 0 es el nadir
    for (let x = 0; x < w; x++) {
      const azimuth = ((x + 0.5) / w - 0.5) * 2 * Math.PI;
      d.set(Math.cos(elevation) * Math.cos(azimuth), Math.sin(elevation), Math.cos(elevation) * Math.sin(azimuth));
      shade(mood, d, sun, noise, c);
      const i = (y * w + x) * 4;
      for (let k = 0; k < 3; k++) data[i + k] = DataUtils.toHalfFloat(Math.min(c[k]!, 600));
      data[i + 3] = DataUtils.toHalfFloat(1);
    }
  }
  const texture = new DataTexture(data, w, h, RGBAFormat, HalfFloatType);
  texture.mapping = EquirectangularReflectionMapping;
  texture.wrapS = RepeatWrapping;
  texture.magFilter = texture.minFilter = LinearFilter;
  texture.needsUpdate = true;
  return texture;
}

function shade(mood: Mood, d: Vector3, sun: Vector3, fbm: (x: number, y: number, z: number, octaves: number) => number, out: [number, number, number]): void {
  const up = Math.max(d.y, 0);
  const horizon = Math.exp(-up * 5);
  const mix = (a: readonly number[], b: readonly number[], t: number): void => {
    for (let k = 0; k < 3; k++) out[k] = a[k]! * (1 - t) + b[k]! * t;
  };
  if (d.y < 0) {
    const ground = { nublado: [0.23, 0.235, 0.24], sol: [0.3, 0.29, 0.27], noche: [0.014, 0.013, 0.013] }[mood];
    const haze = { nublado: [0.58, 0.62, 0.66], sol: [0.55, 0.68, 0.84], noche: [0.05, 0.04, 0.035] }[mood];
    return mix(ground, haze, Math.exp(d.y * 14));
  }
  // plano de nubes: proyección a altura constante
  const s = 1 / (up + 0.16);
  const cloud = fbm(d.x * s * 1.25, d.z * s * 1.25, 0, 6);
  if (mood === 'nublado') {
    const light = 0.78 + 0.42 * cloud + 0.35 * Math.max(0, d.dot(sun)) ** 3;
    mix([0.66 * light, 0.71 * light, 0.78 * light], [0.6, 0.64, 0.68], horizon * 0.8);
    return;
  }
  if (mood === 'noche') {
    const light = 0.5 + cloud;
    mix([0.018 * light, 0.021 * light, 0.032 * light], [0.085 * light, 0.056 * light, 0.036 * light], horizon * 0.85);
    return;
  }
  const facing = Math.max(0, d.dot(sun));
  mix([0.14, 0.27, 0.56], [0.7, 0.79, 0.88], horizon * 0.9);
  const glow = 0.5 * facing ** 24 + 0.22 * facing ** 4;
  out[0] += glow * 1.0;
  out[1] += glow * 0.86;
  out[2] += glow * 0.62;
  const cover = Math.min(1, Math.max(0, (cloud - 0.53) * 5)) * Math.min(1, up * 7);
  const inner = 0.72 + 0.55 * (1 - Math.min(1, Math.max(0, (cloud - 0.55) * 4))) + 0.5 * facing ** 6;
  for (let k = 0; k < 3; k++) out[k] = out[k]! * (1 - cover) + [1.02, 1.0, 0.98][k]! * inner * cover;
  const disc = Math.min(1, Math.max(0, (facing - 0.9992) / 0.0007)) ** 2; // más ancho que el real: suaviza el borde
  for (let k = 0; k < 3; k++) out[k] = out[k]! + [60, 52, 40][k]! * disc;
}
