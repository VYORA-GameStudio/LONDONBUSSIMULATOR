import { Box3, BufferGeometry, Color, DoubleSide, Float32BufferAttribute, Mesh, MeshStandardMaterial, RepeatWrapping, SRGBColorSpace, ShapeUtils, TextureLoader, Vector2 } from 'three';
import type { Texture } from 'three';
import { type SectorData, groundHeight } from '#core';
import type { Source } from './levels.ts';
import normalUrl from '../../../assets-src/facades/normal.jpg?url';
import roughUrl from '../../../assets-src/facades/rugosidad.jpg?url';
import lightUrl from '../../../assets-src/facades/luz.jpg?url';
import redUrl from '../../../assets-src/facades/rojo.jpg?url';
import stockUrl from '../../../assets-src/facades/londres.jpg?url';
import stuccoUrl from '../../../assets-src/facades/estuco.jpg?url';
import stoneUrl from '../../../assets-src/facades/portland.jpg?url';

/** Franjas del atlas, de abajo arriba y en metros (`pipeline/blender/city/build_facade.py`). Mide 6,4 m de ancho: dos vanos. */
const ROWS = { puerta: 4.2, bajo: 4.2, noble: 4, tipo: 3.4, atico: 3, pizarra: 2.2, buhardilla: 1.8 } as const;
type Row = keyof typeof ROWS;
const TOTAL = Object.values<number>(ROWS).reduce((a, b) => a + b);
const FROM = Object.fromEntries(Object.keys(ROWS).map((row, i) => [row, Object.values<number>(ROWS).slice(0, i).reduce((a, b) => a + b, 0)])) as Record<Row, number>;
const [BAY, WIDE] = [3.2, 6.4];
/** Centro de cada muestra lisa, en la franja de la buhardilla. */
const flat = (x: number): Uv => [x / WIDE, (FROM.buhardilla + 0.9) / TOTAL];
const [STONE, LEAD, WALL, POT] = [flat(3.6), flat(4.4), flat(5.2), flat(6)];
const MANSARD = { height: 2.4, run: 1.1 } as const;
/** Lo que mide el paramento por encima de la cornisa. */
const PARAPET = 0.9;

/** Reparto de acabados: rojo, londres, estuco y portland; domina el ladrillo. */
const MIX = [0, 1, 2, 1, 0, 3, 1, 0, 2, 3] as const;

type Uv = readonly [number, number];
type P3 = readonly [number, number, number];

export async function loadHouses(): Promise<MeshStandardMaterial[]> {
  const loader = new TextureLoader();
  const [normalMap, rough, emissiveMap, ...colors] = await Promise.all([normalUrl, roughUrl, lightUrl, redUrl, stockUrl, stuccoUrl, stoneUrl].map((url) => loader.loadAsync(url)));
  for (const texture of [normalMap!, rough!, emissiveMap!, ...colors]) Object.assign(texture, { wrapS: RepeatWrapping, anisotropy: 8 });
  for (const texture of [emissiveMap!, ...colors]) texture.colorSpace = SRGBColorSpace;
  return colors.map((map: Texture) => new MeshStandardMaterial({ map, normalMap: normalMap!, roughnessMap: rough!, roughness: 1, emissiveMap: emissiveMap!, emissive: 0xffffff, emissiveIntensity: 0, vertexColors: true, shadowSide: DoubleSide }));
}

/** Reparte la altura entre plantas del atlas; cada una se estira lo justo para encajar. */
export function floorsFor(height: number): { row: Row; height: number }[] {
  const rows: Row[] = ['bajo'];
  if (height > 6.4) rows.push(height > 9.5 ? 'noble' : 'atico');
  if (height > 9.5) {
    const middle = Math.max(0, Math.round((height - ROWS.bajo - ROWS.noble - ROWS.atico) / ROWS.tipo));
    rows.push(...Array<Row>(middle).fill('tipo'), 'atico');
  }
  const scale = height / rows.reduce((sum, row) => sum + ROWS[row], 0);
  return rows.map((row) => ({ row, height: ROWS[row] * scale }));
}

/** Contorno desplazado hacia dentro con ingletes, o nada si alguna arista se cierra o se da la vuelta. */
export function inset(ring: readonly Vector2[], by: number): Vector2[] | undefined {
  const n = ring.length;
  const out = ring.map((p, i) => {
    const a = p.clone().sub(ring[(i + n - 1) % n]!).normalize();
    const b = ring[(i + 1) % n]!.clone().sub(p).normalize();
    const miter = new Vector2(-a.y - b.y, a.x + b.x).divideScalar(Math.max(0.35, 1 + a.dot(b)));
    return miter.multiplyScalar(by).add(p);
  });
  const sound = out.every((p, i) => {
    const [q, r, s] = [out[(i + 1) % n]!, ring[i]!, ring[(i + 1) % n]!];
    const [x, y] = [s.x - r.x, s.y - r.y];
    return (q.x - p.x) * x + (q.y - p.y) * y > 0.25 * (x * x + y * y);
  });
  return sound ? out : undefined;
}

/** Altura del plano que rodea la zona: justo por debajo del río. */
export const outsideLevel = ({ water }: SectorData): number => Math.min(...water.filter((w) => w.kind === 'river').map((w) => w.level)) - 0.25;

/** Las casas corrientes, con cuatro acabados y dos versiones. Planta y altura medidas; el aspecto es el mismo para todas. */
export function buildHouses(sector: SectorData, materials: MeshStandardMaterial[]): Source[] {
  return sector.buildings.map((b) => {
    const [near, far] = [buildHouse(sector, b, materials, true), buildHouse(sector, b, materials, false)];
    return { versions: [near, near, far, far], box: new Box3().setFromObject(near) };
  });
}

/** Sin `fine`, la casa pierde lo que de lejos no se distingue: cañones de chimenea y molduras pequeñas. */
function buildHouse(sector: SectorData, b: SectorData['buildings'][number], materials: MeshStandardMaterial[], fine: boolean): Mesh {
  const part = { position: [] as number[], uv: [] as number[], color: [] as number[], index: [] as number[] };
  const tint = new Color();
  const ring = b.outline.map(([x, z]) => new Vector2(x, -z));
  if (ShapeUtils.isClockWise(ring)) ring.reverse(); // visto desde arriba, el exterior queda a la derecha del avance
  const n = ring.length;
  const key = [...b.id].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7);
  const finish = (): Mesh => {
    const geometry = new BufferGeometry().setIndex(part.index);
    for (const [name, size] of [['position', 3], ['uv', 2], ['color', 3]] as const) geometry.setAttribute(name, new Float32BufferAttribute(part[name], size));
    geometry.computeVertexNormals();
    const mesh = new Mesh(geometry, materials[b.pending ? 3 : MIX[(key >>> 3) % MIX.length]!]!);
    mesh.castShadow = mesh.receiveShadow = true;
    return mesh;
  };
  const shade = b.pending ? 1 : 0.78 + ((key >>> 8) % 16) / 100;
  if (b.pending) tint.setRGB(0.33, 0.31, 0.27); // hormigón
  else tint.setRGB(shade, shade, shade);
  const quad = (points: readonly P3[], maps: readonly Uv[]): void => {
    const from = part.position.length / 3;
    for (let i = 0; i < 4; i++) {
      part.position.push(...points[i]!);
      part.uv.push(...maps[i]!);
      part.color.push(tint.r, tint.g, tint.b);
    }
    for (const i of [0, 1, 2, 0, 2, 3]) part.index.push(from + i);
  };
  const plain = (points: readonly P3[], swatch: Uv): void => quad(points, [swatch, swatch, swatch, swatch]);
  const cap = (outline: Vector2[], height: number, swatch: Uv): void => {
    const from = part.position.length / 3;
    for (const { x, y } of outline) {
      part.position.push(x, height, -y);
      part.uv.push(...swatch);
      part.color.push(tint.r, tint.g, tint.b);
    }
    for (const f of ShapeUtils.triangulateShape(outline, [])) for (const i of f) part.index.push(from + i!);
  };
  const box = (x: number, y: number, ux: number, uy: number, w: number, d: number, h0: number, h1: number, swatch: Uv): void => {
    const c = ([[-w, -d], [w, -d], [w, d], [-w, d]] as const).map(([s, t]) => [x + ux * s - uy * t, y + uy * s + ux * t] as const);
    c.forEach(([px, py], i) => {
      const [qx, qy] = c[(i + 1) % 4]!;
      plain([[px, h0, -py], [qx, h0, -qy], [qx, h1, -qy], [px, h1, -py]], swatch);
    });
    plain(c.map(([px, py]) => [px, h1, -py]), swatch);
  };
  const ground = groundHeight(sector.ground, ring[0]!.x, -ring[0]!.y);
  const top = ground + b.height;
  const foot = Math.min(ground - 1.5, outsideLevel(sector)); // fuera de la zona el suelo está más bajo: sin esto, la casa flota
  /** Tira horizontal alrededor del edificio entre dos salientes y alturas. */
  const strip = (outer0: number, h0: number, outer1: number, h1: number, swatch: Uv): void => {
    const [lo, hi] = [inset(ring, -outer0) ?? ring, inset(ring, -outer1) ?? ring];
    ring.forEach((_, i) => {
      const [a, c, d, e] = [lo[i]!, lo[(i + 1) % n]!, hi[(i + 1) % n]!, hi[i]!];
      plain([[a.x, h0, -a.y], [c.x, h0, -c.y], [d.x, h1, -d.y], [e.x, h1, -e.y]], swatch);
    });
  };
  if (b.pending) { // los monumentos sin modelar van lisos: su fachada no es corriente
    strip(0.35, foot, 0.35, ground + 1.2, STONE);
    strip(0.35, ground + 1.2, 0, ground + 1.6, STONE);
    strip(0, ground + 1.6, 0, top - 1.1, STONE);
    strip(0, top - 1.1, 0.3, top - 0.9, STONE);
    strip(0.3, top - 0.9, 0.3, top, STONE);
    cap(inset(ring, -0.3) ?? ring, top, STONE);
    return finish();
  }
  // con mansarda si la planta lo permite; la altura medida es la del remate
  const roofed = b.height > 11 ? inset(ring, MANSARD.run + 0.35) : undefined;
  const eaves = roofed ? top - MANSARD.height : top - (b.height > 6 ? PARAPET : 0.3);
  const floors = floorsFor(eaves - ground);
  ring.forEach((p, i) => {
    const q = ring[(i + 1) % n]!;
    const length = p.distanceTo(q);
    const bays = length < 1.9 ? 0 : Math.max(1, Math.round(length / BAY));
    const point = (t: number, h: number): P3 => [p.x + (q.x - p.x) * t, h, -(p.y + (q.y - p.y) * t)];
    const wall = (t0: number, t1: number, u0: number, u1: number, h0: number, h1: number, row: Row): void => {
      const [v0, v1] = [(FROM[row] + 0.01) / TOTAL, (FROM[row] + ROWS[row] - 0.01) / TOTAL];
      quad([point(t0, h0), point(t1, h0), point(t1, h1), point(t0, h1)], [[u0 / 2, v0], [u1 / 2, v0], [u1 / 2, v1], [u0 / 2, v1]]);
    };
    const half = length / 2 / BAY; // sin sitio para una ventana: solo el macizo entre dos vanos
    plain([point(0, foot), point(1, foot), point(1, ground + 0.02), point(0, ground + 0.02)], STONE);
    let h = ground;
    floors.forEach(({ row, height }, f) => {
      const shift = (key >>> (f + 2)) % 2; // alterna qué vano queda encendido o con frontón curvo
      if (!bays) wall(0, 1, -half, half, h, h + height, row);
      else if (f || bays < 3) wall(0, 1, shift, shift + bays, h, h + height, row);
      else { // un portal cada ocho vanos
        for (let from = 0; from < bays; ) {
          const door = from % 8 === 2 && from + 2 <= bays;
          const to = Math.min(bays, door ? from + 2 : from < 2 ? 2 : from + 6);
          wall(from / bays, to / bays, 0, to - from, h, h + height, door ? 'puerta' : row);
          from = to;
        }
      }
      h += height;
    });
  });
  if (b.height <= 6) {
    strip(0, eaves, 0.12, eaves + 0.05, STONE);
    strip(0.12, eaves + 0.05, 0.12, top, STONE);
    cap(ring, top - 0.02, LEAD);
    return finish();
  }
  // imposta sobre el bajo y cornisa con vuelo
  const first = ground + floors[0]!.height;
  if (fine) {
    strip(0, first - 0.32, 0.18, first - 0.12, STONE);
    strip(0.18, first - 0.12, 0.18, first, STONE);
    strip(0.18, first, 0, first + 0.03, STONE);
    strip(0, eaves - 0.42, 0.14, eaves - 0.32, STONE);
    strip(0.14, eaves - 0.32, 0.2, eaves - 0.2, STONE);
    strip(0.2, eaves - 0.2, 0.46, eaves - 0.12, STONE);
    strip(0.46, eaves - 0.12, 0.52, eaves + 0.06, STONE);
  } else {
    strip(0.06, first - 0.32, 0.06, first, STONE);
    strip(0, eaves - 0.42, 0.52, eaves + 0.06, STONE);
  }
  strip(0.52, eaves + 0.06, 0, eaves + 0.1, STONE);
  if (!roofed) {
    strip(0, eaves + 0.1, 0, top, WALL);
    strip(0.06, top - 0.14, 0.06, top, STONE);
    strip(0.06, top, -0.3, top, STONE);
    cap(ring, top - 0.35, LEAD);
    return finish();
  }
  // antepecho bajo, faldón de pizarra, buhardillas y chimeneas
  const gutter = inset(ring, 0.35)!;
  strip(0, eaves + 0.1, 0, eaves + 0.55, STONE);
  strip(0, eaves + 0.55, -0.35, eaves + 0.55, STONE);
  ring.forEach((_, i) => {
    const [a, c, d, e] = [gutter[i]!, gutter[(i + 1) % n]!, roofed[(i + 1) % n]!, roofed[i]!];
    const length = a.distanceTo(c);
    const [v0, v1] = [(FROM.pizarra + 0.02) / TOTAL, (FROM.pizarra + ROWS.pizarra - 0.02) / TOTAL];
    quad([[a.x, eaves + 0.2, -a.y], [c.x, eaves + 0.2, -c.y], [d.x, top, -d.y], [e.x, top, -e.y]], [[0, v0], [length / WIDE, v0], [length / WIDE, v1], [0, v1]]);
    const bays = Math.max(1, Math.round(ring[i]!.distanceTo(ring[(i + 1) % n]!) / BAY));
    if (length < 4.5) return;
    const [ux, uy] = [(c.x - a.x) / length, (c.y - a.y) / length];
    for (let k = 1 - (bays % 2 ? 1 : 0); k < bays; k += 2) {
      const t = ((k + 0.5) / bays) * length;
      if (t < 1.8 || t > length - 1.8) continue;
      const at = (s: number, back: number, up: number): P3 => [a.x + ux * (t + s) - uy * back, eaves + up, -(a.y + uy * (t + s) + ux * back)];
      const [v2, v3] = [(FROM.buhardilla + 0.03) / TOTAL, (FROM.buhardilla + 1.58) / TOTAL];
      quad([at(-0.75, 0.12, 0.45), at(0.75, 0.12, 0.45), at(0.75, 0.12, 2.05), at(-0.75, 0.12, 2.05)], [[0.004, v2], [0.246, v2], [0.246, v3], [0.004, v3]]);
      plain([at(-0.75, 1, 0.45), at(-0.75, 0.12, 0.45), at(-0.75, 0.12, 2.05), at(-0.75, 1, 2.05)], LEAD);
      plain([at(0.75, 0.12, 0.45), at(0.75, 1, 0.45), at(0.75, 1, 2.05), at(0.75, 0.12, 2.05)], LEAD);
      plain([at(-0.85, 0, 2.05), at(0.85, 0, 2.05), at(0.85, 1.1, 2.15), at(-0.85, 1.1, 2.15)], LEAD);
    }
    if (length > 9) { // chimenea en la medianera, con cuatro cañones
      const [x, y] = [d.x - ux * 1.1 - uy * 0.9, d.y - uy * 1.1 + ux * 0.9];
      box(x, y, -uy, ux, 0.95, 0.38, top - 0.6, top + 1.7, WALL);
      if (!fine) return box(x, y, -uy, ux, 0.55, 0.12, top + 1.7, top + 2.45, POT);
      box(x, y, -uy, ux, 1.03, 0.46, top + 1.7, top + 1.88, STONE);
      for (const s of [-0.66, -0.22, 0.22, 0.66]) box(x - uy * s, y + ux * s, -uy, ux, 0.12, 0.12, top + 1.88, top + 2.45, POT);
    }
  });
  cap(roofed, top, LEAD);
  return finish();
}
