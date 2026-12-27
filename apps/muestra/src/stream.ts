import type { Object3D, Vector3 } from 'three';
import { planStream } from '#core';
import type { Batches } from './batches.ts';
import { REACH, type Source } from './levels.ts';

/** Lo que se dibuja de un grupo de edificios contiguos en una de sus dos versiones detalladas. */
interface Part {
  readonly urls: readonly string[];
  readonly level: 0 | 1;
  /** De la cámara a su pieza más cercana. */
  distance: number;
  /** Piezas por su nombre, `bloque/pieza`. */
  readonly sources: ReadonlyMap<string, Source>;
  state: 'fuera' | 'de camino' | 'montando' | 'dentro';
  nodes: ReadonlyMap<string, Object3D>;
  fails: number;
  /** Momento desde el que se puede volver a intentar, en ms. */
  retry: number;
}

/** Margen con el que se piden, en metros: a paso de autobús, unos diez segundos. */
const AHEAD = 70;
const AT_ONCE = 3;

/** Descarga los edificios detallados al acercarse y los suelta al alejarse. Mientras llegan se ve su versión lejana. */
export class Stream {
  readonly #batches: Batches;
  readonly #parts: Part[] = [];
  /** Descarga un archivo y devuelve sus piezas en su sitio. */
  readonly #open: (url: string) => Promise<ReadonlyMap<string, Object3D>>;
  /** Da a una pieza sus materiales. */
  readonly #dress: (node: Object3D) => void;
  #detail = 80;
  #job: { part: Part; steps: Generator<void, void> } | null = null;
  readonly #arrived: Part[] = [];

  constructor(batches: Batches, open: (url: string) => Promise<ReadonlyMap<string, Object3D>>, dress: (node: Object3D) => void) {
    this.#batches = batches;
    this.#open = open;
    this.#dress = dress;
  }

  add(urls: readonly string[], level: 0 | 1, sources: ReadonlyMap<string, Source>): void {
    this.#parts.push({ urls, level, distance: Infinity, sources, state: 'fuera', nodes: new Map(), fails: 0, retry: 0 });
  }

  #use = (part: Part): number => (REACH[part.level] * this.#detail) / 80;

  /** Pide lo que se acerca y suelta lo que queda atrás. Devuelve las piezas que ya no hay que dibujar, para quitarlas después. */
  look(eye: Vector3, detail: number, ahead: boolean = true): Object3D[] {
    const now = performance.now();
    this.#detail = detail;
    for (const p of this.#parts) p.distance = Math.min(...[...p.sources.values()].map((s) => s.box.distanceToPoint(eye)));
    const { load, drop } = planStream(this.#parts.map((p) => ({ distance: p.distance, use: this.#use(p), ahead: ahead ? AHEAD : 0, held: p.state !== 'fuera' })));
    const gone: Object3D[] = [];
    for (const part of drop.map((i) => this.#parts[i]!)) {
      if (part.state !== 'dentro') continue; // lo que está de camino se descarta al llegar
      for (const s of part.sources.values()) s.versions[part.level] = null;
      gone.push(...part.nodes.values());
      Object.assign(part, { state: 'fuera', nodes: new Map() });
    }
    let free = AT_ONCE - this.#parts.filter((p) => p.state === 'de camino').length;
    for (const part of load.map((i) => this.#parts[i]!)) if (free > 0 && part.retry <= now) free--, void this.#fetch(part);
    return gone;
  }

  async #fetch(part: Part): Promise<void> {
    part.state = 'de camino';
    try {
      const nodes = new Map((await Promise.all(part.urls.map(this.#open))).flatMap((m) => [...m]));
      const strange = [...nodes.keys()].find((name) => !part.sources.has(name));
      if (strange) throw new Error(`${strange} no tiene versión lejana`);
      part.nodes = nodes;
      part.fails = 0;
      part.state = 'montando';
      this.#arrived.push(part);
    } catch (error) {
      // sin cobertura se sigue jugando con la versión lejana, y se reintenta cada vez más tarde
      console.warn('no ha llegado un edificio', error);
      part.state = 'fuera';
      part.retry = performance.now() + Math.min(30_000, 1000 * 2 ** part.fails++);
    }
  }

  *#mounting(nodes: readonly Object3D[]): Generator<void, void> {
    for (const node of nodes) {
      this.#dress(node);
      yield;
    }
    yield* this.#batches.adding(nodes);
  }

  /** Monta lo descargado durante unos milisegundos como mucho. Devuelve si hay piezas nuevas que dibujar. */
  build(budget: number): boolean {
    const end = performance.now() + budget;
    let fresh = false;
    while (this.#job || this.#arrived.length) {
      if (!this.#job) {
        const part = this.#arrived.shift()!;
        if (part.distance > this.#use(part) + AHEAD * 2) {
          Object.assign(part, { state: 'fuera', nodes: new Map() }); // ya se ha ido de aquí
          continue;
        }
        this.#job = { part, steps: this.#mounting([...part.nodes.values()]) };
      } else if (this.#job.steps.next().done) {
        const { part } = this.#job;
        for (const [name, node] of part.nodes) part.sources.get(name)!.versions[part.level] = node;
        part.state = 'dentro';
        this.#job = null;
        fresh = true;
      }
      if (performance.now() >= end) break;
    }
    return fresh;
  }

  /** Cuántas descargas faltan: las que ya deberían verse o, con `ahead`, también las que se piden por adelantado. */
  missing(ahead = false): number {
    return this.#parts.filter((p) => p.state !== 'dentro' && p.distance < this.#use(p) + (ahead ? AHEAD : 0)).length;
  }

  /** Si alguna de las que faltan ha fallado: no hay que quedarse esperándola. */
  get failing(): boolean {
    return this.#parts.some((p) => p.fails > 2 && p.state !== 'dentro');
  }
}
