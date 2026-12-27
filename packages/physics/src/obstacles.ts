import type { Point2 } from '#core';

/** Lo que detiene al autobús: tramos de muro o verja y postes. */
export interface Post {
  readonly x: number;
  readonly z: number;
  readonly radius: number;
}
export type Wall = readonly [Point2, Point2];

const TILE = 16;

/** Muros y postes repartidos en casillas, para mirar solo los de alrededor. */
export class Obstacles {
  readonly #walls = new Map<string, Wall[]>();
  readonly #posts = new Map<string, Post[]>();

  #put<T>(map: Map<string, T[]>, value: T, xs: readonly [number, number], zs: readonly [number, number]): void {
    for (let i = Math.floor(xs[0] / TILE); i <= Math.floor(xs[1] / TILE); i++) for (let j = Math.floor(zs[0] / TILE); j <= Math.floor(zs[1] / TILE); j++) {
      const key = `${i},${j}`;
      const list = map.get(key);
      if (list) list.push(value);
      else map.set(key, [value]);
    }
  }

  /** Una línea de muro, valla o verja; cerrada, el contorno de un edificio. */
  line(points: readonly Point2[], closed = false): this {
    const last = closed ? points.length : points.length - 1;
    for (let i = 0; i < last; i++) {
      const [a, b] = [points[i]!, points[(i + 1) % points.length]!];
      this.#put(this.#walls, [a, b], [Math.min(a[0], b[0]), Math.max(a[0], b[0])], [Math.min(a[1], b[1]), Math.max(a[1], b[1])]);
    }
    return this;
  }

  post(x: number, z: number, radius: number): this {
    this.#put(this.#posts, { x, z, radius }, [x - radius, x + radius], [z - radius, z + radius]);
    return this;
  }

  /** Lo que hay en las casillas que toca un círculo. */
  near(x: number, z: number, reach: number): { walls: ReadonlySet<Wall>; posts: ReadonlySet<Post> } {
    const [walls, posts] = [new Set<Wall>(), new Set<Post>()];
    for (let i = Math.floor((x - reach) / TILE); i <= Math.floor((x + reach) / TILE); i++) for (let j = Math.floor((z - reach) / TILE); j <= Math.floor((z + reach) / TILE); j++) {
      this.#walls.get(`${i},${j}`)?.forEach((w) => walls.add(w));
      this.#posts.get(`${i},${j}`)?.forEach((p) => posts.add(p));
    }
    return { walls, posts };
  }
}
