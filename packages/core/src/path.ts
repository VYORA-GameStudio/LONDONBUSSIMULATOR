import type { Point2 } from './sector.ts';

/** Línea recorrida por distancia (metros desde el inicio). */
export class Path {
  readonly length: number;
  readonly #points: readonly Point2[];
  readonly #distances: readonly number[];

  constructor(points: readonly Point2[]) {
    if (points.length < 2) throw new Error('un recorrido necesita dos puntos');
    this.#points = points;
    const distances = [0];
    for (let i = 1; i < points.length; i++) {
      const [a, b] = [points[i - 1]!, points[i]!];
      distances.push(distances[i - 1]! + Math.hypot(b[0] - a[0], b[1] - a[1]));
    }
    this.#distances = distances;
    this.length = distances[distances.length - 1]!;
  }

  at(distance: number): Point2 {
    const d = Math.min(Math.max(distance, 0), this.length);
    let low = 0;
    let high = this.#distances.length - 1;
    while (high - low > 1) {
      const middle = (low + high) >> 1;
      if (this.#distances[middle]! <= d) low = middle;
      else high = middle;
    }
    const [a, b] = [this.#points[low]!, this.#points[high]!];
    const span = this.#distances[high]! - this.#distances[low]! || 1;
    const t = (d - this.#distances[low]!) / span;
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
  }

  /** Distancia recorrida al cruzar por primera vez una coordenada Z, o `null`. */
  crossingZ(z: number): number | null {
    for (let i = 1; i < this.#points.length; i++) {
      const [a, b] = [this.#points[i - 1]!, this.#points[i]!];
      if (a[1] === b[1] || (a[1] - z) * (b[1] - z) > 0) continue;
      return this.#distances[i - 1]! + (this.#distances[i]! - this.#distances[i - 1]!) * ((z - a[1]) / (b[1] - a[1]));
    }
    return null;
  }
}
