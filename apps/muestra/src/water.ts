import { BufferAttribute, BufferGeometry, DataTexture, LinearFilter, LinearMipmapLinearFilter, Mesh, MeshStandardMaterial, RGBAFormat, RepeatWrapping, ShapeUtils, Vector2 } from 'three';
import type { Point2, SectorData } from '#core';
import type { Mood } from './sky.ts';

const SIZE = 512;
/** Metros que cubre la textura de oleaje. */
const SPAN = 34;
const LOOK: Readonly<Record<Mood, { color: number; reflection: number }>> = {
  nublado: { color: 0x3d4336, reflection: 0.85 },
  sol: { color: 0x44493a, reflection: 0.9 },
  noche: { color: 0x0b0f10, reflection: 1.1 },
};

/** Color del agua limpia respecto al del río. */
const CLEAR = [1.7, 3.4, 5.6] as const;

/** Láminas del Támesis y del lago: material estándar con un mapa de oleaje calculado al cargar, que se desplaza con la marea. */
export class Water {
  readonly root: Mesh;
  readonly #material: MeshStandardMaterial;

  constructor(water: SectorData['water']) {
    const position: number[] = [];
    const uv: number[] = [];
    const tint: number[] = [];
    const flat = (p: Point2): Vector2 => new Vector2(p[0], -p[1]);
    for (const { outline, holes = [], level, clear } of water) {
      const ring = outline.map(flat);
      const inner = holes.map((h) => h.map(flat));
      if (ShapeUtils.isClockWise(ring)) ring.reverse();
      for (const h of inner) if (!ShapeUtils.isClockWise(h)) h.reverse();
      const all = [ring, ...inner].flat();
      for (const face of ShapeUtils.triangulateShape(ring, inner)) for (const i of face) {
        const p = all[i!]!;
        position.push(p.x, level, -p.y);
        uv.push(p.x / SPAN, p.y / SPAN);
        tint.push(...(clear ? CLEAR : [1, 1, 1]));
      }
    }
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new BufferAttribute(new Float32Array(position), 3));
    geometry.setAttribute('uv', new BufferAttribute(new Float32Array(uv), 2));
    geometry.setAttribute('color', new BufferAttribute(new Float32Array(tint), 3));
    geometry.computeVertexNormals();
    this.#material = new MeshStandardMaterial({ name: 'agua', vertexColors: true, roughness: 0.16, metalness: 0, normalMap: ripples(), normalScale: new Vector2(0.24, 0.24) });
    this.root = new Mesh(geometry, this.#material);
    this.root.receiveShadow = true;
    this.root.name = 'agua';
  }

  setMood(mood: Mood): void {
    this.#material.color.set(LOOK[mood].color);
    this.#material.envMapIntensity = LOOK[mood].reflection;
  }

  update(time: number): void {
    this.#material.normalMap!.offset.set((time * 0.12) / SPAN, (time * 0.42) / SPAN);
  }
}

/** Suma de ondas con periodos enteros: se repite sin costura. */
function ripples(): DataTexture {
  let seed = 11;
  const random = (): number => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const sine = Float32Array.from({ length: SIZE }, (_, i) => Math.cos((2 * Math.PI * i) / SIZE));
  const slope = new Float32Array(SIZE * SIZE * 2);
  for (let i = 0; i < 72; i++) {
    const [k, angle] = [5 + 90 * random() ** 1.7, 1.1 + (random() - 0.5) * 2.8];
    const [kx, ky, phase] = [Math.round(k * Math.cos(angle)), Math.round(k * Math.sin(angle)), Math.floor(random() * SIZE)];
    const steep = 0.16 / Math.hypot(kx, ky) ** 1.1;
    for (let y = 0, at = 0; y < SIZE; y++) for (let x = 0; x < SIZE; x++, at += 2) {
      const s = steep * sine[(kx * x + ky * y + phase) & (SIZE - 1)]!; // SIZE es potencia de dos: vale también en negativos
      slope[at] = slope[at]! + s * kx;
      slope[at + 1] = slope[at + 1]! + s * ky;
    }
  }
  const data = new Uint8Array(SIZE * SIZE * 4);
  for (let i = 0; i < SIZE * SIZE; i++) {
    const [sx, sy] = [slope[i * 2]!, slope[i * 2 + 1]!];
    const n = 127.5 / Math.hypot(sx, sy, 1);
    data.set([127.5 - sx * n, 127.5 - sy * n, 127.5 + n, 255], i * 4);
  }
  const texture = new DataTexture(data, SIZE, SIZE, RGBAFormat);
  Object.assign(texture, { wrapS: RepeatWrapping, wrapT: RepeatWrapping, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter, generateMipmaps: true, anisotropy: 8, needsUpdate: true });
  return texture;
}
