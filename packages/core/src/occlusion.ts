/** Alturas macizas de los edificios en una rejilla: nada se ve a través de ellas desde ningún lado. Las genera `pipeline/geo/occluders.ts`. */
export interface OccluderData {
  /** Huella de los datos de partida: si cambian los edificios, hay que regenerar. */
  readonly source: string;
  readonly x: number;
  readonly z: number;
  readonly cell: number;
  readonly columns: number;
  readonly rows: number;
  /** Medios metros sobre el cero, por filas y en tiras: [repeticiones, valor, repeticiones, valor…]. */
  readonly runs: readonly number[];
}

export interface Bounds {
  readonly min: { readonly x: number; readonly y: number; readonly z: number };
  readonly max: { readonly x: number; readonly y: number; readonly z: number };
}

const COLUMNS = 1024;
const TURN = 2 * Math.PI;
/** Margen entre lo que tapa y lo tapado: un pórtico es macizo visto en planta, pero deja ver su propia pared, y por una junta se ve lo de detrás. */
const GAP = 14;
/** Distancias a las que se mira cada rayo: de 2 en 2 m cerca y más espaciadas lejos. */
const RINGS: readonly number[] = (() => {
  const out: number[] = [];
  for (let r = 2; r < 1100; r += Math.max(2, r * 0.012)) out.push(r);
  return out;
})();

/** Horizonte alrededor de la cámara: hasta qué altura tapan los edificios en cada dirección y distancia. */
export class Horizon {
  readonly #data: OccluderData;
  readonly #heights: Uint8Array;
  /** Por dirección y anillo, la mayor pendiente encontrada hasta ahí. */
  readonly #slopes = new Float32Array(COLUMNS * RINGS.length);
  #x = NaN;
  #y = NaN;
  #z = NaN;

  constructor(data: OccluderData) {
    this.#data = data;
    this.#heights = new Uint8Array(data.columns * data.rows);
    let at = 0;
    for (let i = 0; i < data.runs.length; i += 2) this.#heights.fill(data.runs[i + 1]!, at, (at += data.runs[i]!));
    if (at !== this.#heights.length) throw new Error('alturas de los edificios incompletas');
  }

  /** Vuelve a mirar alrededor si la cámara se ha movido más de `reach` metros; dice si lo ha hecho. */
  look(x: number, y: number, z: number, reach = 0.2): boolean {
    if (Math.hypot(x - this.#x, y - this.#y, z - this.#z) < reach) return false;
    [this.#x, this.#y, this.#z] = [x, y, z];
    const { x: left, z: top, cell, columns, rows } = this.#data;
    for (let c = 0, k = 0; c < COLUMNS; c++) {
      const angle = ((c + 0.5) / COLUMNS) * TURN;
      const [dx, dz] = [Math.cos(angle) / cell, Math.sin(angle) / cell];
      const [ox, oz] = [(x - left) / cell, (z - top) / cell];
      let slope = -Infinity;
      let inside = true;
      for (let i = 0; i < RINGS.length; i++, k++) {
        const r = RINGS[i]!;
        const [u, v] = [Math.floor(ox + dx * r), Math.floor(oz + dz * r)];
        const height = u < 0 || v < 0 || u >= columns || v >= rows ? 0 : this.#heights[v * columns + u]!;
        inside &&= height / 2 > y; // con la cámara metida en un edificio, ese no tapa
        if (height && !inside) slope = Math.max(slope, (height / 2 - y) / r);
        this.#slopes[k] = slope;
      }
    }
    return true;
  }

  /** Si todo el volumen queda detrás de edificios más altos. Ante la duda, dice que no. */
  hides({ min, max }: Bounds, gap = GAP): boolean {
    const [x0, x1, z0, z1] = [min.x - this.#x, max.x - this.#x, min.z - this.#z, max.z - this.#z];
    const near = Math.hypot(Math.max(x0, 0, -x1), Math.max(z0, 0, -z1));
    if (near < gap + 4) return false;
    let ring = RINGS.length - 1;
    if (near - gap < RINGS[ring]!) {
      let low = 0;
      while (low < ring) {
        const middle = (low + ring + 1) >> 1;
        if (RINGS[middle]! <= near - gap) low = middle;
        else ring = middle - 1;
      }
    }
    const rise = max.y - this.#y;
    const slope = rise / (rise > 0 ? near : Math.hypot(Math.max(-x0, x1), Math.max(-z0, z1)));
    const middle = Math.atan2(z0 + z1, x0 + x1);
    let [left, right] = [0, 0];
    for (const px of [x0, x1]) for (const pz of [z0, z1]) {
      const turn = Math.atan2(pz, px) - middle;
      const side = turn - Math.round(turn / TURN) * TURN;
      [left, right] = [Math.min(left, side), Math.max(right, side)];
    }
    const from = Math.floor(((middle + left) / TURN) * COLUMNS) - 1;
    const to = Math.floor(((middle + right) / TURN) * COLUMNS) + 1;
    for (let c = from; c <= to; c++) if (this.#slopes[(((c % COLUMNS) + COLUMNS) % COLUMNS) * RINGS.length + ring]! < slope) return false;
    return true;
  }
}
