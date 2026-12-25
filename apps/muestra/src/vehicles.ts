import type { Object3D } from 'three';
import { Path, type Phase, type SectorData, type Terrain } from '#core';

const WHEELBASE = 6;
const REAR = 2.621;
const FRONT = 8.611;
const HALF_TRACK = 1.06;
/** 315/60 R22,5: medida oficial del neumático delantero. */
const WHEEL_RADIUS = 0.475;
const ACCELERATION = 0.95;
const BRAKING = 1.15;

/** Ciclo sencillo de los semáforos; las fases reales no son públicas. */
export type Light = 'verde' | 'ámbar' | 'rojo' | 'rojo y ámbar';

export function lightAt(crossing: number, time: number, phase?: Phase): Light {
  const clock = time + crossing * 11;
  const t = clock % 44;
  // la calle lateral sale en un ciclo sí y otro no; en el otro, todo rojo y cruzan los peatones
  const side = Math.floor(clock / 44) % 2 === 0;
  if (phase === 'side') return !side || t < 31 || t >= 41 ? 'rojo' : t < 33 ? 'rojo y ámbar' : t < 38 ? 'verde' : 'ámbar';
  if (phase === 'walk-side') return t < 24 ? 'verde' : 'rojo';
  if (phase) return t >= 32 && t < 38 && (phase === 'walk' || !side) ? 'verde' : 'rojo';
  if (t < 27) return 'verde';
  if (t < 30) return 'ámbar';
  return t < 42 ? 'rojo' : 'rojo y ámbar';
}

interface Stop {
  readonly at: number;
  /** Paso con semáforo, o -1 si es una parada. */
  readonly crossing: number;
}

/** Autobús GUIADO por el carril: sin física ni conducción. Respeta semáforos y para en su parada. */
export class GuidedBus {
  readonly object: Object3D;
  speed = 6;
  /** De 0, cerradas, a 1, abiertas. */
  doors = 0;
  /** Giro de las ruedas y de la dirección, en radianes. */
  spin = 0;
  steer = 0;
  braking = false;
  #distance: number;
  #waited = 0;
  #served = -1;
  readonly #path: Path;
  readonly #stops: readonly Stop[];
  readonly #limit: number;
  readonly #terrain: Terrain;
  constructor(object: Object3D, sector: SectorData, terrain: Terrain, laneId: string, busStop: readonly [number, number], start: number) {
    const lane = sector.lanes.find((l) => l.id === laneId);
    if (!lane) throw new Error(`no existe el carril ${laneId}`);
    this.object = object;
    this.#terrain = terrain;
    this.#limit = lane.speedLimit * 0.92;
    this.#path = new Path(lane.points);
    this.#distance = start;
    const north = laneId.startsWith('N');
    const stops: Stop[] = [{ at: this.#path.crossingZ(busStop[1])!, crossing: -1 }];
    sector.crossings.forEach((c, i) => {
      const x = this.#path.at(this.#path.crossingZ(c.z) ?? -1)[0];
      const at = this.#path.crossingZ(c.stops ? c.stops[north ? 'N' : 'S'] + (north ? 1 : -1) : c.z + (north ? 4.1 : -4.1));
      if (at !== null && x > c.x[0] && x < c.x[1]) stops.push({ at, crossing: i });
    });
    this.#stops = stops;
  }

  /** Distancia hasta la próxima detención obligatoria, medida desde el morro. */
  #gap(time: number): { gap: number; stop: Stop | null } {
    let best: { gap: number; stop: Stop | null } = { gap: Infinity, stop: null };
    this.#stops.forEach((stop, i) => {
      const gap = stop.at - (this.#distance + FRONT);
      if (gap < -1.2 || gap > best.gap) return;
      if (stop.crossing < 0 ? this.#served === i : lightAt(stop.crossing, time) === 'verde') return;
      // en ámbar solo frena si aún puede hacerlo con suavidad
      if (stop.crossing >= 0 && (this.speed * this.speed) / (2 * BRAKING * 1.35) > gap + 0.4) return;
      best = { gap, stop };
    });
    return best;
  }

  update(dt: number, time: number): void {
    const before = this.speed;
    const { gap, stop } = this.#gap(time);
    const [x0, z0] = this.#path.at(this.#distance);
    const [x1, z1] = this.#path.at(this.#distance + WHEELBASE);
    const [x2, z2] = this.#path.at(this.#distance + WHEELBASE + 4);
    const heading = Math.atan2(x0 - x1, z0 - z1);
    const bend = wrap(Math.atan2(x1 - x2, z1 - z2) - heading);
    const curve = Math.max(3.2, this.#limit * (1 - Math.min(0.6, Math.abs(bend) * 2.2)));
    const target = Math.min(curve, Math.sqrt(Math.max(0, 2 * BRAKING * (gap - 0.25))));
    this.speed = Math.max(0, this.speed + Math.max(-BRAKING * 1.6 * dt, Math.min(ACCELERATION * dt, target - this.speed)));
    if (stop && gap < 0.7 && this.speed < 0.15) this.speed = 0;
    const boarding = stop?.crossing === -1 && this.speed === 0;
    this.#waited = boarding ? this.#waited + dt : 0;
    if (this.#waited > 11) this.#served = this.#stops.indexOf(stop!);
    this.doors += ((boarding && this.#waited > 0.8 && this.#waited < 8.5 ? 1 : 0) - this.doors) * Math.min(1, dt * 2.2);
    this.#distance += this.speed * dt;
    if (this.#distance > this.#path.length - FRONT) {
      this.#distance = REAR;
      this.#served = -1;
    }
    // las cuatro ruedas apoyan en la calzada: cabeceo por la pendiente y balanceo por el bombeo
    const [px, pz] = [Math.cos(heading) * HALF_TRACK, -Math.sin(heading) * HALF_TRACK];
    const height = (x: number, z: number, side: number): number => this.#terrain.height(x + px * side, z + pz * side);
    const [rl, rr, fl, fr] = [height(x0, z0, -1), height(x0, z0, 1), height(x1, z1, -1), height(x1, z1, 1)];
    this.object.position.set(x0, (rl + rr) / 2, z0);
    this.object.rotation.set(Math.atan2(fl + fr - rl - rr, 2 * WHEELBASE), heading, Math.atan2(rr + fr - rl - fl, 4 * HALF_TRACK), 'YXZ');
    this.spin = (this.spin + (this.speed * dt) / WHEEL_RADIUS) % (2 * Math.PI);
    this.steer = Math.max(-0.6, Math.min(0.6, bend * 1.6));
    this.braking = this.speed === 0 || this.speed < before - 0.25 * dt;
  }
}

const wrap = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a));
