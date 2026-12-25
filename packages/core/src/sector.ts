/**
 * Contrato `SectorData`: lo publica `pipeline/geo` y lo leen `world`, `roads` y `physics`.
 * Coordenadas de escena: X este, Z sur, alturas en metros ODN.
 */
export const SECTOR_FORMAT = 1;

export type Origin = 'real' | 'estimado' | 'artístico' | 'real+estimado';
export type Point2 = readonly [x: number, z: number];

export interface Lane {
  readonly id: string;
  /** Eje del carril en el sentido de la marcha. */
  readonly points: readonly Point2[];
  readonly width: number;
  /** m/s */
  readonly speedLimit: number;
  readonly kind: 'general' | 'bus';
  readonly left: string | null;
  readonly right: string | null;
  readonly next: readonly string[];
  readonly origin: Origin;
}

export interface SectorData {
  readonly format: typeof SECTOR_FORMAT;
  readonly id: string;
  readonly bounds: readonly [number, number, number, number];
  readonly ground: { readonly x: number; readonly z: number; readonly cell: number; readonly columns: number; readonly rows: number; readonly heights: readonly number[] };
  readonly blocks: readonly { readonly id: string; readonly kerb: readonly Point2[]; readonly outline: readonly Point2[]; readonly origin: Origin }[];
  readonly islands: readonly { readonly outline: readonly Point2[]; readonly fence: boolean; readonly origin: Origin }[];
  readonly axis: readonly Point2[];
  readonly lanes: readonly Lane[];
  readonly crossings: readonly { readonly z: number; readonly x: readonly [number, number]; readonly signals: boolean; readonly origin: Origin }[];
  readonly signals: readonly { readonly at: Point2; readonly faces: 'N' | 'S'; readonly crossing: number; readonly origin: Origin }[];
  readonly barriers: readonly { readonly kind: string; readonly line: readonly Point2[]; readonly origin: Origin }[];
  readonly props: readonly { readonly kind: string; readonly at: Point2; readonly origin: Origin }[];
  readonly greens: readonly { readonly outline: readonly Point2[]; readonly origin: Origin }[];
  /** `turn`: grados sobre la vertical, con el frente mirando al sur en 0. */
  readonly monuments: readonly { readonly id: string; readonly at: Point2; readonly turn: number; readonly origin: Origin }[];
  readonly buildings: readonly { readonly id: string; readonly outline: readonly Point2[]; readonly height: number; readonly origin: Origin; /** Monumento sin modelar todavía. */ readonly pending?: string }[];
  /** Plantas de los edificios que ya son activos: solo sirven para no atravesarlos. */
  readonly solids: readonly (readonly Point2[])[];
  readonly landmarks: readonly { readonly id: string; readonly asset: string; readonly at: Point2; readonly toward: Point2; readonly base: number; readonly origin: Origin }[];
  readonly sources: readonly { readonly name: string; readonly license: string; readonly use: string }[];
  readonly provenance: Readonly<Record<string, Readonly<Record<string, number>>>>;
}

/** Acepta un sector o lanza un error que dice qué le falta. Nunca adivina otro formato. */
export function parseSector(value: unknown): SectorData {
  const data = value as Partial<SectorData> | null;
  if (typeof data !== 'object' || data === null) throw new Error('sector: no es un objeto');
  if (data.format !== SECTOR_FORMAT) throw new Error(`sector: formato ${String(data.format)}, se esperaba ${SECTOR_FORMAT}`);
  for (const key of ['blocks', 'lanes', 'crossings', 'signals', 'greens', 'monuments', 'buildings', 'solids', 'landmarks', 'sources'] as const) {
    if (!Array.isArray(data[key]) || data[key].length === 0) throw new Error(`sector ${data.id}: falta «${key}»`);
  }
  const g = data.ground;
  if (!g || g.heights.length !== g.columns * g.rows || !g.heights.every(Number.isFinite)) throw new Error(`sector ${data.id}: terreno incompleto`);
  const lanes = data.lanes as readonly Lane[];
  const ids = new Set(lanes.map((l) => l.id));
  if (ids.size !== lanes.length) throw new Error(`sector ${data.id}: carriles con el mismo identificador`);
  for (const lane of lanes) {
    if (lane.points.length < 2) throw new Error(`carril ${lane.id}: sin recorrido`);
    for (const other of [lane.left, lane.right, ...lane.next]) {
      if (other !== null && !ids.has(other)) throw new Error(`carril ${lane.id}: conecta con «${other}», que no existe`);
    }
  }
  return data as SectorData;
}

/** Rasante suavizada (interpolación bilineal), sin bombeo ni bordillo. */
export function groundHeight(ground: SectorData['ground'], x: number, z: number): number {
  const u = Math.min(Math.max((x - ground.x) / ground.cell, 0), ground.columns - 1.001);
  const v = Math.min(Math.max((z - ground.z) / ground.cell, 0), ground.rows - 1.001);
  const i = Math.floor(u);
  const j = Math.floor(v);
  const h = (a: number, b: number): number => ground.heights[(j + b) * ground.columns + i + a]!;
  const [s, t] = [u - i, v - j];
  return (h(0, 0) * (1 - s) + h(1, 0) * s) * (1 - t) + (h(0, 1) * (1 - s) + h(1, 1) * s) * t;
}

const KERB = 0.125;

/** Suelo pisable de un sector: calzada con bombeo o acera, igual que la malla de `pipeline/blender/city`. */
export class Terrain {
  readonly #sector: SectorData;
  readonly #edges: readonly (readonly [Point2, Point2])[];

  constructor(sector: SectorData) {
    this.#sector = sector;
    const open = sector.blocks.map((b) => b.kerb);
    const closed = sector.islands.map((i) => [...i.outline, i.outline[0]!]);
    this.#edges = [...open, ...closed].flatMap((line) => line.slice(1).map((p, i) => [line[i]!, p] as const));
  }

  /** Distancia al bordillo más cercano. */
  kerbDistance(x: number, z: number): number {
    let best = Infinity;
    for (const [[ax, az], [bx, bz]] of this.#edges) {
      const [dx, dz] = [bx - ax, bz - az];
      const t = Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1)));
      best = Math.min(best, Math.hypot(ax + dx * t - x, az + dz * t - z));
    }
    return best;
  }

  onPavement(x: number, z: number): boolean {
    return [...this.#sector.blocks, ...this.#sector.islands].some((b) => contains(b.outline, x, z));
  }

  height(x: number, z: number): number {
    const d = Math.min(this.kerbDistance(x, z), 9);
    return groundHeight(this.#sector.ground, x, z) + (this.onPavement(x, z) ? KERB + 0.012 * d : 0.018 * d);
  }
}

export function contains(polygon: readonly Point2[], x: number, z: number): boolean {
  let inside = false;
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const [ax, az] = polygon[i]!;
    const [bx, bz] = polygon[j]!;
    if (az > z !== bz > z && x < ((bx - ax) * (z - az)) / (bz - az) + ax) inside = !inside;
  }
  return inside;
}
