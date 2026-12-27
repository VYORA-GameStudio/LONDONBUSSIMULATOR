import { Path, type Point2 } from '#core';

/** Una línea en un sentido, tal como la escribe `pipeline/service/lines.py` con datos abiertos de TfL. */
export interface Service {
  readonly line: string;
  readonly way: 'outbound' | 'inbound';
  /** Destino del rótulo. */
  readonly to: string;
  readonly stops: readonly { readonly id: string; readonly name: string; readonly letter?: string; readonly at: Point2; /** Metros desde la cabecera. */ readonly along: number; /** Está en la zona modelada. */ readonly zone?: boolean }[];
  /** Trazado dentro de la zona modelada; sin él, la línea no pasa por ella. */
  readonly path: { readonly from: number; readonly points: readonly Point2[] } | null;
}

export type Call = { readonly kind: 'siguiente' | 'llegada'; readonly stop: string; readonly last: boolean } | { readonly kind: 'fin' };

/** Desde qué distancia al trazado se considera que el autobús va por su ruta. */
const ON_ROUTE = 45;
/** Dónde tiene que quedar la puerta delantera para que valga la parada. */
const REACH = 22;
/** A partir de aquí la parada se da por pasada. */
const MISSED = 45;
/** El aviso de la siguiente llega a esta distancia, o al arrancar de la anterior. */
const CALL_AT = 230;

/** Servicio en marcha: por dónde va, qué parada toca y qué hay que anunciar. */
export class Trip {
  readonly service: Service;
  /** Paradas dentro de la zona, en orden. */
  readonly stops: Service['stops'];
  /** Índice en `stops` de la que toca; al acabar, el número de paradas. */
  next = 0;
  /** Metros recorridos sobre el trazado, desde la cabecera de la línea. */
  along = 0;
  onRoute = false;
  served = 0;
  readonly #path: Path;
  readonly #from: number;
  #called = -1;
  #open = false;

  constructor(service: Service, x: number, z: number) {
    if (!service.path) throw new Error(`la línea ${service.line} no pasa por la zona`);
    this.service = service;
    this.#path = new Path(service.path.points);
    this.#from = service.path.from;
    this.stops = service.stops.filter((s) => s.zone);
    this.along = this.#nearest(x, z, 0, this.#path.length).along;
    this.next = this.#after(this.along - REACH);
  }

  /** Posición sobre el trazado más próxima al punto, entre dos distancias. */
  #nearest(x: number, z: number, from: number, to: number): { along: number; gap: number } {
    let best = { along: from, gap: Infinity };
    for (let s = Math.max(0, from); s <= Math.min(this.#path.length, to); s += 4) {
      const [px, pz] = this.#path.at(s);
      const gap = Math.hypot(px - x, pz - z);
      if (gap < best.gap) best = { along: s, gap };
    }
    return { along: best.along + this.#from, gap: best.gap };
  }

  #after(along: number): number {
    const i = this.stops.findIndex((s) => s.along > along);
    return i < 0 ? this.stops.length : i;
  }

  get stop(): Service['stops'][number] | null {
    return this.stops[this.next] ?? null;
  }

  /** Si la parada que toca es la última de la línea, y no solo la última de la zona. */
  get terminus(): boolean {
    return this.stop !== null && this.stop === this.service.stops.at(-1);
  }

  /** Metros por la ruta hasta la parada. */
  get distance(): number {
    return this.stop ? Math.max(0, this.stop.along - this.along) : 0;
  }

  /** `x` y `z`, los de la puerta delantera. Devuelve lo que hay que anunciar en este momento. */
  update(x: number, z: number, doors: boolean): Call[] {
    const calls: Call[] = [];
    const here = this.along - this.#from;
    let found = this.#nearest(x, z, here - 40, here + 160);
    if (found.gap > ON_ROUTE) found = this.#nearest(x, z, 0, this.#path.length); // se ha desviado: se busca la ruta entera
    this.onRoute = found.gap <= ON_ROUTE;
    if (this.onRoute) this.along = found.along;
    const { stop } = this;
    if (!stop) return calls;
    const near = Math.hypot(stop.at[0] - x, stop.at[1] - z) < REACH;
    if (doors && near && !this.#open) {
      this.#open = true;
      calls.push({ kind: 'llegada', stop: stop.name, last: this.terminus });
    }
    if (this.#open) {
      if (doors) return calls;
      this.#open = false;
      this.served++;
      this.#advance(calls, true);
    } else if (this.onRoute && this.along > stop.along + MISSED) this.#advance(calls, false);
    else if (this.onRoute && this.#called < this.next && this.distance < CALL_AT) this.#call(calls);
    return calls;
  }

  #advance(calls: Call[], served: boolean): void {
    this.next = served ? this.next + 1 : Math.max(this.next + 1, this.#after(this.along - REACH));
    if (!this.stop) calls.push({ kind: 'fin' });
    else if (this.distance < CALL_AT * 2) this.#call(calls);
  }

  #call(calls: Call[]): void {
    this.#called = this.next;
    calls.push({ kind: 'siguiente', stop: this.stop!.name, last: this.terminus });
  }

  /** Primer sitio libre de la ruta antes de la parada que toca, junto al bordillo izquierdo: posición del eje trasero y rumbo. */
  berth(fits: (x: number, z: number, heading: number) => boolean): [number, number, number] | null {
    const goal = Math.min(this.#path.length, (this.stop?.along ?? this.along) - this.#from) - 45;
    for (let s = Math.max(0, goal); s < this.#path.length - 12; s += 4) {
      const [[ax, az], [bx, bz]] = [this.#path.at(s), this.#path.at(s + 7)];
      const heading = Math.atan2(ax - bx, az - bz);
      for (const side of [1.6, 0.8, 0, -1]) {
        const [x, z] = [ax - Math.cos(heading) * side, az + Math.sin(heading) * side];
        if (fits(x, z, heading)) return [x, z, heading];
      }
    }
    return null;
  }

  /** Trazado dentro de la zona, para el plano. */
  get points(): readonly Point2[] {
    return this.service.path!.points;
  }
}
