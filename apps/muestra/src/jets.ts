import { BufferAttribute, BufferGeometry, DataTexture, DoubleSide, LinearFilter, LinearMipmapLinearFilter, Mesh, MeshStandardMaterial, RGBAFormat, RepeatWrapping, Sphere, Vector3 } from 'three';
import type { Camera } from 'three';
import type { Mood } from './sky.ts';

/** Fuente: centro del agua de la taza alta. Medidas de la fuente en metros respecto a él. */
const PLUME = 7.5; // estimado: el chorro puede subir 24 m, pero desde hace años se deja más bajo
const RIMS = [{ from: 2.2, to: 2.62, drop: 1.78 }] as const; // cortina de la taza alta a la baja
const SPOUTS = { count: 16, radius: 3.62, level: -2.46, reach: 2.1, drop: 1.42 } as const;
const VISIBLE = 420;
/** Brillo propio: de noche las fuentes llevan LED desde 2009. */
const GLOW: Readonly<Record<Mood, number>> = { nublado: 0.05, sol: 0.05, noche: 0.2 };

/** Agua en movimiento de las fuentes: superficies fijas cuya textura de vetas corre a favor de la corriente. Una sola llamada de dibujo. */
export class Jets {
  readonly root: Mesh;
  readonly #material: MeshStandardMaterial;
  readonly #centre: Vector3;

  constructor(centres: readonly Vector3[]) {
    const sheets = new Sheets();
    for (const c of centres) fountain(sheets, c);
    const geometry = sheets.geometry();
    this.#centre = (geometry.boundingSphere ?? new Sphere()).center.clone();
    this.#material = new MeshStandardMaterial({ name: 'chorros', map: streaks(), vertexColors: true, transparent: true, depthWrite: false, side: DoubleSide, forceSinglePass: true, roughness: 0.5, emissive: 0xdfeaff });
    this.root = new Mesh(geometry, this.#material);
    this.root.name = 'chorros';
    this.root.renderOrder = 2;
  }

  setMood(mood: Mood): void {
    this.#material.emissiveIntensity = GLOW[mood];
  }

  update(camera: Camera, time: number): void {
    this.root.visible = camera.position.distanceTo(this.#centre) < VISIBLE;
    this.#material.map!.offset.y = -(time * 1.15) % 1;
  }
}

/** Tiras de superficie con opacidad por vértice; `v` crece en el sentido de la corriente. */
class Sheets {
  readonly #position: number[] = [];
  readonly #uv: number[] = [];
  readonly #color: number[] = [];
  readonly #index: number[] = [];

  /** `at(i, j)` da punto, coordenada y opacidad; `i` va a lo ancho y `j` a favor del agua. */
  add(columns: number, rows: number, at: (i: number, j: number) => { readonly p: readonly [number, number, number]; readonly u: number; readonly v: number; readonly a: number }): void {
    const first = this.#position.length / 3;
    for (let j = 0; j <= rows; j++) for (let i = 0; i <= columns; i++) {
      const { p, u, v, a } = at(i, j);
      this.#position.push(...p);
      this.#uv.push(u, v);
      this.#color.push(1, 1, 1, a);
    }
    for (let j = 0; j < rows; j++) for (let i = 0; i < columns; i++) {
      const a = first + j * (columns + 1) + i;
      const b = a + columns + 1;
      this.#index.push(a, a + 1, b + 1, a, b + 1, b);
    }
  }

  geometry(): BufferGeometry {
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new BufferAttribute(new Float32Array(this.#position), 3));
    geometry.setAttribute('uv', new BufferAttribute(new Float32Array(this.#uv), 2));
    geometry.setAttribute('color', new BufferAttribute(new Float32Array(this.#color), 4));
    geometry.setIndex(this.#index);
    geometry.computeVertexNormals();
    geometry.computeBoundingSphere();
    return geometry;
  }
}

function fountain(sheets: Sheets, c: Vector3): void {
  /** Superficie de revolución por un perfil [radio, alto, opacidad]. */
  const turned = (profile: readonly (readonly [number, number, number])[], segments: number, wraps: number, pace: number, shift = 0): void => {
    let run = 0;
    const v = profile.map(([r, y], j) => (run += j ? Math.hypot(r - profile[j - 1]![0], y - profile[j - 1]![1]) * pace : shift));
    sheets.add(segments, profile.length - 1, (i, j) => {
      const angle = (2 * Math.PI * i) / segments;
      const [r, y, a] = profile[j]!;
      const wave = 1 + 0.07 * Math.sin(angle * 5 + j * 1.3 + shift * 9) + 0.05 * Math.sin(angle * 9 - j);
      return { p: [c.x + r * wave * Math.cos(angle), c.y + y, c.z + r * wave * Math.sin(angle)], u: (wraps * i) / segments, v: v[j]!, a };
    });
  };
  // chorro central: sube en haz y cae abierto, cada vez más disperso
  turned([[0.09, 0, 1], [0.12, PLUME * 0.35, 1], [0.17, PLUME * 0.7, 0.95], [0.26, PLUME * 0.93, 0.8], [0.12, PLUME, 0.5]], 10, 1, 0.2);
  for (const [width, top, shift] of [[0.55, 0.99, 0.2], [0.95, 0.9, 0.55], [1.45, 0.74, 0.8]] as const) {
    turned(Array.from({ length: 9 }, (_, j) => {
      const t = j / 8;
      return [0.1 + width * Math.sqrt(t), PLUME * top * (1 - t * t) - 0.02, 0.85 * Math.min(1, 0.35 + t * 2) * (1 - 0.35 * t)] as const;
    }), 18, 3, 0.13, shift);
  }
  for (const { from, to, drop } of RIMS) turned([[from, 0.08, 0.75], [from + (to - from) * 0.55, -drop * 0.3, 0.7], [from + (to - from) * 0.82, -drop * 0.65, 0.55], [to, -drop, 0.5]], 40, 9, 0.3, 0.4);
  // caños de la taza baja, en arco hacia el estanque
  for (let n = 0; n < SPOUTS.count; n++) {
    const angle = (2 * Math.PI * n) / SPOUTS.count;
    const [cos, sin] = [Math.cos(angle), Math.sin(angle)];
    for (const flat of [true, false]) sheets.add(1, 7, (i, j) => {
      const t = j / 7;
      const half = (i - 0.5) * (0.07 + 0.16 * t);
      const r = SPOUTS.radius + SPOUTS.reach * t + (flat ? 0 : half * 0.8);
      const side = flat ? half : 0;
      return { p: [c.x + r * cos - side * sin, c.y + SPOUTS.level + 0.35 * t - (SPOUTS.drop + 0.35) * t * t + (flat ? 0 : half * 0.6), c.z + r * sin + side * cos], u: 0.1 + n * 0.37 + i * 0.12, v: t * 0.8, a: 0.95 - 0.3 * t };
    });
  }
}

/** Vetas blancas repetibles: ruido alargado en el sentido de la corriente, con gotas sueltas. */
function streaks(): DataTexture {
  const [w, h] = [128, 128];
  let seed = 23;
  const random = (): number => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const field = new Float32Array(w * h);
  for (let n = 0; n < 620; n++) {
    const [x, y, wide, long, power] = [random() * w, random() * h, 0.7 + random() * 1.5, 4 + random() * 22, 0.25 + random() * 0.6];
    for (let j = -Math.ceil(long); j <= long; j++) for (let i = -4; i <= 4; i++) {
      const k = ((Math.floor(y + j) + 2 * h) % h) * w + ((Math.floor(x + i) + w) % w);
      field[k] = field[k]! + power * Math.exp(-((i / wide) ** 2)) * (1 - (j / long) ** 2);
    }
  }
  const data = new Uint8Array(w * h * 4);
  for (let i = 0; i < w * h; i++) data.set([255, 255, 255, 255 * Math.min(1, Math.max(0, field[i]! * 0.62 - 0.22))], i * 4);
  const texture = new DataTexture(data, w, h, RGBAFormat);
  Object.assign(texture, { wrapS: RepeatWrapping, wrapT: RepeatWrapping, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter, generateMipmaps: true, anisotropy: 4, needsUpdate: true });
  return texture;
}
