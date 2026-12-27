/**
 * Contrato `SectorData`: lo publica `pipeline/geo` y lo leen `world`, `roads` y `physics`.
 * Coordenadas de escena: X este, Z sur, alturas en metros ODN.
 */
export const SECTOR_FORMAT = 1;

export type Origin = 'real' | 'estimado' | 'artístico' | 'real+estimado';
/** `side`: salida de la calle lateral; `walk*`: peatones que cruzan la avenida, la lateral o ambas corrientes. */
export type Phase = 'side' | 'walk' | 'walk-side' | 'walk-all';
export type Point2 = readonly [x: number, z: number];

/** Contorno con huecos. */
export interface Area {
  readonly outline: readonly Point2[];
  readonly holes?: readonly (readonly Point2[])[];
}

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
  /** Rectángulo por el que se puede ir. */
  readonly bounds: readonly [number, number, number, number];
  /** Contorno del suelo modelado: puede quedarse dentro de `bounds` o seguir, solo como fondo, más allá. */
  readonly outline: readonly Point2[];
  readonly ground: { readonly x: number; readonly z: number; readonly cell: number; readonly columns: number; readonly rows: number; readonly heights: readonly number[] };
  /** Aceras y todo lo que no es calzada ni agua. */
  readonly blocks: readonly (Area & { readonly id: string; readonly origin: Origin })[];
  readonly islands: readonly { readonly outline: readonly Point2[]; readonly fence: boolean; readonly origin: Origin }[];
  readonly axis: readonly Point2[];
  readonly lanes: readonly Lane[];
  readonly crossings: readonly { readonly z: number; readonly x: readonly [number, number]; readonly signals: boolean; /** Z de la línea de detención de cada sentido, si no está junto al paso. */ readonly stops?: { readonly N: number; readonly S: number }; readonly origin: Origin }[];
  readonly signals: readonly { readonly at: Point2; readonly faces: 'N' | 'S' | 'E' | 'W'; readonly crossing: number; /** Movimiento que regula; sin él, el de la avenida. */ readonly phase?: Phase; readonly origin: Origin }[];
  readonly barriers: readonly { readonly kind: string; readonly line: readonly Point2[]; readonly origin: Origin }[];
  readonly props: readonly { readonly kind: string; readonly at: Point2; /** Grados, como en `monuments`. */ readonly turn?: number; readonly origin: Origin }[];
  readonly greens: readonly (Area & { readonly origin: Origin })[];
  /** Arriates de flores. */
  readonly beds: readonly Area[];
  /** Marcas viales y registros, como líneas en planta. */
  readonly marks: readonly { readonly kind: string; readonly line: readonly Point2[] }[];
  /** Calzada de asfalto rojo. */
  readonly red: readonly Area[];
  readonly gravel: readonly Area[];
  /** Recintos cuyo pavimento va en su propio modelo. */
  readonly courts?: readonly Area[];
  readonly water: readonly (Area & { readonly kind: 'river' | 'lake' | 'basin'; /** Altura de la lámina. */ readonly level: number; /** Agua limpia sobre azulejo. */ readonly clear?: boolean; readonly origin: Origin })[];
  /** Eje del tablero sobre el río, de orilla a orilla. */
  readonly bridge: readonly [Point2, Point2];
  /** Pasos peatonales sobre el lago: alturas repartidas por igual a lo largo del eje. */
  readonly decks: readonly (Area & { readonly axis: readonly [Point2, Point2]; readonly levels: readonly number[]; readonly origin: Origin })[];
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
  for (const key of ['outline', 'decks', 'red', 'blocks', 'lanes', 'crossings', 'signals', 'marks', 'greens', 'beds', 'water', 'monuments', 'buildings', 'solids', 'landmarks', 'sources'] as const) {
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

/** Tamaño de las casillas en que se reparten los bordillos, y alcance de la búsqueda. */
const TILE = 12;
const REACH = 9;
const DECK_HALF = 12.4;
/** Lo más que se sube o se baja de un paso, y el gálibo para pasar por debajo de un tablero. */
export const CLIMB = 1.2;
const HEADROOM = 2.8;

/** Suelo pisable de un sector: calzada con bombeo o acera, igual que la malla de `pipeline/blender/city`. */
export class Terrain {
  readonly #sector: SectorData;
  readonly #pavements: readonly Boxed[];
  readonly #water: readonly Boxed[];
  readonly #decks: readonly (Boxed & { readonly deck: SectorData['decks'][number] })[];
  /** Bordillos que pasan a menos de `REACH` de cada casilla. */
  readonly #edges = new Map<string, (readonly [Point2, Point2])[]>();

  constructor(sector: SectorData) {
    this.#sector = sector;
    this.#pavements = [...sector.blocks, ...sector.islands].map(boxed);
    this.#water = sector.water.map(boxed);
    this.#decks = sector.decks.map((deck) => ({ ...boxed(deck), deck }));
    for (const { area } of this.#pavements) {
      for (const ring of [area.outline, ...(area.holes ?? [])]) {
        ring.forEach((a, i) => {
          const b = ring[(i + 1) % ring.length]!;
          const range = (k: 0 | 1): [number, number] => [Math.floor((Math.min(a[k], b[k]) - REACH) / TILE), Math.floor((Math.max(a[k], b[k]) + REACH) / TILE)];
          const [[x0, x1], [z0, z1]] = [range(0), range(1)];
          for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) {
            const key = `${x},${z}`;
            const list = this.#edges.get(key);
            if (list) list.push([a, b]);
            else this.#edges.set(key, [[a, b]]);
          }
        });
      }
    }
  }

  /** Distancia al bordillo más cercano, hasta 9 m. */
  kerbDistance(x: number, z: number): number {
    let best = REACH;
    for (const [[ax, az], [bx, bz]] of this.#edges.get(`${Math.floor(x / TILE)},${Math.floor(z / TILE)}`) ?? []) {
      const [dx, dz] = [bx - ax, bz - az];
      const t = Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1)));
      best = Math.min(best, Math.hypot(ax + dx * t - x, az + dz * t - z));
    }
    return best;
  }

  onPavement(x: number, z: number): boolean {
    return this.#pavements.some((b) => within(b, x, z));
  }

  /** Sobre el río o el lago, y no sobre un puente. Con `feet`, la altura desde la que se mira, los tableros que quedan por encima no cuentan. */
  onWater(x: number, z: number, feet?: number): boolean {
    if (this.#deck(x, z, feet) !== undefined) return false;
    const [[ax, az], [bx, bz]] = this.#sector.bridge;
    const length = Math.hypot(bx - ax, bz - az);
    const [ux, uz] = [(bx - ax) / length, (bz - az) / length];
    if (Math.abs((x - ax) * uz - (z - az) * ux) < DECK_HALF) return false;
    return this.#water.some((b) => within(b, x, z));
  }

  /** Sobre un tablero tan alto que por debajo se pasa andando. */
  aloft(x: number, z: number, feet: number): boolean {
    const deck = this.#deck(x, z, feet);
    return deck !== undefined && deck - groundHeight(this.#sector.ground, x, z) > HEADROOM;
  }

  /** Un tablero o una escalera a la altura del cuerpo de quien pisa en `feet`: por ahí no se pasa. */
  low(x: number, z: number, feet: number): boolean {
    const deck = this.#deck(x, z);
    return deck !== undefined && deck > feet + CLIMB && deck < feet + HEADROOM;
  }

  /** Altura del paso peatonal que cubre el punto, si lo hay y, dado `feet`, se alcanza desde ahí. */
  #deck(x: number, z: number, feet = Infinity): number | undefined {
    const found = this.#decks.find((d) => within(d, x, z))?.deck;
    if (!found) return undefined;
    const { axis: [[ax, az], [bx, bz]], levels } = found;
    const [dx, dz] = [bx - ax, bz - az];
    const t = Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz))) * (levels.length - 1);
    const i = Math.min(Math.floor(t), Math.max(0, levels.length - 2));
    const level = levels[i]! + (t - i) * ((levels[i + 1] ?? levels[i]!) - levels[i]!);
    return level > feet + CLIMB ? undefined : level;
  }

  /** Con `feet`, bajo un tablero alto se sigue pisando la calle. */
  height(x: number, z: number, feet?: number): number {
    const deck = this.#deck(x, z, feet);
    if (deck !== undefined) return deck;
    const d = this.kerbDistance(x, z);
    return groundHeight(this.#sector.ground, x, z) + (this.onPavement(x, z) ? KERB + 0.012 * d : 0.018 * d);
  }
}

interface Boxed {
  readonly area: Area;
  readonly box: readonly [number, number, number, number];
}

function boxed(area: Area): Boxed {
  const [xs, zs] = [area.outline.map((p) => p[0]), area.outline.map((p) => p[1])];
  return { area, box: [Math.min(...xs), Math.min(...zs), Math.max(...xs), Math.max(...zs)] };
}

function within({ area, box }: Boxed, x: number, z: number): boolean {
  return x >= box[0] && z >= box[1] && x <= box[2] && z <= box[3] && contains(area.outline, x, z) && !area.holes?.some((h) => contains(h, x, z));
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
