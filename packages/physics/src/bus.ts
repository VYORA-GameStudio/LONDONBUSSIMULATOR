import type { Obstacles } from './obstacles.ts';

/** Cotas oficiales del New Routemaster (docs/preproduction/02-autobus.md), en metros desde el eje trasero. */
export const BUS = { wheelbase: 6, front: 8.611, rear: 2.621, half: 1.26, track: 1.06, wheel: 0.475, turningCircle: 21.8, mass: 12_650, power: 138_000 } as const;

/** Mandos: la dirección va de −1, a la derecha, a 1, a la izquierda; los pedales, de 0 a 1. */
export interface Controls {
  readonly steer: number;
  readonly throttle: number;
  readonly brake: number;
  readonly reverse: boolean;
  /** Freno de estacionamiento. */
  readonly parked: boolean;
}

/** Suelo que pisa y sitios donde no puede estar: agua o fuera de la zona. */
export interface Ground {
  height(x: number, z: number): number;
  forbidden(x: number, z: number): boolean;
}

/** Postura del autobús: rumbo 0 hacia −Z; la caja se inclina respecto a las ruedas. */
export interface Pose {
  x: number;
  y: number;
  z: number;
  heading: number;
  /** Pendiente y peralte que marcan las ruedas. */
  pitch: number;
  roll: number;
  /** Cabeceo, balanceo y rebote de la caja sobre la suspensión. */
  nod: number;
  lean: number;
  bounce: number;
}

const G = 9.81;
/** Círculo de giro entre bordillos: el que describe la rueda delantera de fuera. */
const REAR_RADIUS = Math.sqrt((BUS.turningCircle / 2) ** 2 - BUS.wheelbase ** 2) - BUS.track;
/** Giro máximo de las ruedas, medido en el centro del eje. */
export const MAX_STEER = Math.atan(BUS.wheelbase / REAR_RADIUS);
/** Estimados: no hay fuente pública. Aceleración y frenada cómodas para gente de pie, y frenada a fondo. */
const FEEL = { steerRate: 0.62, pull: 1.15, coast: 0.32, brake: 5.2, jerk: 2.4, brakeJerk: 9, grip: 3.6, top: 22, back: 2.6, understeer: 24 } as const;
/** Suspensión: rigidez como frecuencia propia (rad/s), amortiguación y cuánto se inclina por cada m/s². */
const SPRING = { nod: [7.5, 0.42, 0.0062], lean: [5.6, 0.4, 0.0135], bounce: [8.6, 0.4] } as const;
/** Radio de giro al cuadrado de la masa y sitio del centro de gravedad, delante del eje trasero. */
const [SPIN, CENTRE] = [11, 2.9];
/** Puntos del contorno que no pueden caer en el agua. */
const RIM = [-BUS.rear, 0, 3, 6, BUS.front].flatMap((along) => [[-BUS.half, along], [BUS.half, along]] as const);

/** Autobús que se conduce. Avanza en pasos fijos: el resultado no depende de los fotogramas por segundo. */
export class BusBody {
  readonly pose: Pose;
  /** Metros por segundo; negativa, marcha atrás. */
  speed = 0;
  /** Aceleración longitudinal y lateral, en m/s². */
  force = 0;
  side = 0;
  /** Giro de las ruedas delanteras, en radianes. */
  steer = 0;
  /** Ángulo acumulado de las ruedas. */
  spin = 0;
  /** Velocidad del golpe más fuerte y escalón más alto desde la última vez que se preguntó. */
  #hit = 0;
  #bump = 0;
  readonly #rates = { nod: 0, lean: 0, bounce: 0 };
  readonly #wheels: [number, number, number, number];
  readonly #ground: Ground;
  readonly #obstacles: Obstacles;

  constructor(ground: Ground, obstacles: Obstacles, x: number, z: number, heading: number) {
    this.#ground = ground;
    this.#obstacles = obstacles;
    this.pose = { x, y: 0, z, heading, pitch: 0, roll: 0, nod: 0, lean: 0, bounce: 0 };
    this.#wheels = this.#touch();
    this.#level();
  }

  /** Vuelve a colocarlo, parado. */
  place(x: number, z: number, heading: number): void {
    Object.assign(this.pose, { x, z, heading, nod: 0, lean: 0, bounce: 0 });
    Object.assign(this.#rates, { nod: 0, lean: 0, bounce: 0 });
    this.speed = this.force = this.side = this.steer = 0;
    this.#touch().forEach((h, i) => (this.#wheels[i] = h));
    this.#level();
  }

  /** Si cabe ahí, sin tocar nada y con sitio para arrancar. */
  fits(x: number, z: number, heading: number): boolean {
    const old = { ...this.pose };
    Object.assign(this.pose, { x, z, heading });
    this.#collide(1);
    const { hit } = this.jolts();
    const free = hit === 0 && Math.hypot(this.pose.x - x, this.pose.z - z) < 1e-6 && !RIM.some(([right, ahead]) => this.#ground.forbidden(...this.at(right, ahead)));
    Object.assign(this.pose, old);
    return free;
  }

  /** Punto del autobús en el mundo: metros a la derecha y por delante del eje trasero. */
  at(right: number, ahead: number): [number, number] {
    const { x, z, heading } = this.pose;
    const [s, c] = [Math.sin(heading), Math.cos(heading)];
    return [x + right * c - ahead * s, z - right * s - ahead * c];
  }

  /** Golpe (m/s) y escalón (m) más fuertes desde la última llamada. */
  jolts(): { hit: number; bump: number } {
    const out = { hit: this.#hit, bump: this.#bump };
    this.#hit = this.#bump = 0;
    return out;
  }

  step(dt: number, controls: Controls): void {
    const { pose } = this;
    const target = Math.max(-1, Math.min(1, controls.steer)) * MAX_STEER;
    this.steer += Math.max(-FEEL.steerRate * dt, Math.min(FEEL.steerRate * dt, target - this.steer));

    const before = this.speed;
    const v = Math.abs(before);
    const way = controls.reverse ? -1 : 1;
    const limit = controls.reverse ? FEEL.back : FEEL.top;
    const throttle = controls.parked ? 0 : Math.max(0, Math.min(1, controls.throttle)) * Math.max(0, Math.min(1, (limit - before * way) * 1.5));
    const pull = throttle * Math.min(FEEL.pull, (BUS.power * 0.86) / (BUS.mass * Math.max(v, 1)));
    const brake = Math.max(controls.parked ? 1 : 0, Math.min(1, Math.max(0, controls.brake)));
    // resistencias: rodadura, aire, retención eléctrica al soltar el acelerador y freno
    const drag = 0.078 + 3.4e-4 * v * v + (throttle < 0.02 ? FEEL.coast * Math.min(1, v / 3) : 0) + FEEL.brake * brake;
    const slope = -G * Math.sin(pose.pitch);
    const wanted = pull * way + slope;
    if (v < 0.02 && Math.abs(wanted) <= drag) {
      this.speed = 0;
      this.force += Math.max(-12 * dt, Math.min(12 * dt, -this.force));
    } else {
      const aim = wanted - Math.sign(v < 0.02 ? wanted : before) * drag;
      const jerk = (Math.abs(aim) > Math.abs(this.force) && brake < 0.05 ? FEEL.jerk : FEEL.brakeJerk) * dt;
      this.force += Math.max(-jerk, Math.min(jerk, aim - this.force));
      this.speed = before + this.force * dt;
      if (before !== 0 && this.speed * before < 0) this.speed = 0; // el freno para, no empuja hacia atrás
    }

    // la caja sigue a las ruedas; deprisa abre un poco la curva y los neumáticos no dan más de sí
    let yaw = ((this.speed * Math.tan(this.steer)) / BUS.wheelbase) / (1 + (this.speed / FEEL.understeer) ** 2);
    if (Math.abs(yaw * this.speed) > FEEL.grip) yaw = (Math.sign(yaw) * FEEL.grip) / Math.abs(this.speed);
    const middle = pose.heading + (yaw * dt) / 2;
    const [x, z, heading] = [pose.x, pose.z, pose.heading];
    pose.x -= Math.sin(middle) * this.speed * dt;
    pose.z -= Math.cos(middle) * this.speed * dt;
    pose.heading += yaw * dt;
    this.#collide(dt);
    if (RIM.some(([right, ahead]) => this.#ground.forbidden(...this.at(right, ahead)))) {
      Object.assign(pose, { x, z, heading });
      this.#hit = Math.max(this.#hit, Math.abs(this.speed));
      this.speed = this.force = 0;
    }
    this.side = this.speed * yaw;
    this.spin = (this.spin + (this.speed * dt) / BUS.wheel) % (2 * Math.PI);
    this.#ride(dt);
  }

  /** Altura del suelo bajo cada rueda: trasera izquierda y derecha, delantera izquierda y derecha. */
  #touch(): [number, number, number, number] {
    const under = (right: number, ahead: number): number => this.#ground.height(...this.at(right, ahead));
    const { track, wheelbase } = BUS;
    return [under(-track, 0), under(track, 0), under(-track, wheelbase), under(track, wheelbase)];
  }

  #level(): void {
    const [rl, rr, fl, fr] = this.#wheels;
    this.pose.y = (rl + rr) / 2;
    this.pose.pitch = Math.atan2(fl + fr - rl - rr, 2 * BUS.wheelbase);
    this.pose.roll = Math.atan2(rr + fr - rl - fl, 4 * BUS.track);
  }

  #ride(dt: number): void {
    const { pose } = this;
    const [y, pitch, roll] = [pose.y, pose.pitch, pose.roll];
    this.#touch().forEach((h, i) => {
      this.#bump = Math.max(this.#bump, Math.abs(h - this.#wheels[i]!));
      this.#wheels[i]! += (h - this.#wheels[i]!) * Math.min(1, dt * 22); // el neumático sube el bordillo, no salta a él
    });
    this.#level();
    // la caja no sube a la vez que las ruedas: la suspensión la va llevando
    pose.nod -= pose.pitch - pitch;
    pose.lean -= pose.roll - roll;
    pose.bounce -= pose.y - y;
    const rates = this.#rates;
    const spring = (key: 'nod' | 'lean' | 'bounce', rest: number): void => {
      const [w, damping] = SPRING[key];
      rates[key] += ((rest - pose[key]) * w * w - 2 * damping * w * rates[key]) * dt;
      pose[key] += rates[key] * dt;
    };
    spring('nod', this.force * SPRING.nod[2]);
    spring('lean', -this.side * SPRING.lean[2]);
    spring('bounce', 0);
  }

  /** Empuja la caja fuera de muros y postes por el lado más corto. */
  #collide(dt: number): void {
    const { pose } = this;
    const [cx, cz] = this.at(0, 3);
    const { walls, posts } = this.#obstacles.near(cx, cz, 6.2);
    if (!walls.size && !posts.size) return;
    const local = (x: number, z: number): [number, number] => {
      const [s, c] = [Math.sin(pose.heading), Math.cos(pose.heading)];
      const [dx, dz] = [x - pose.x, z - pose.z];
      return [dx * c - dz * s, -dx * s - dz * c];
    };
    /** Tramo dentro de la caja, en sus ejes: hay que sacarlo por el lado más próximo. */
    const push = (r0: number, r1: number, a0: number, a1: number): void => {
      const ways = [BUS.half - r0, r1 + BUS.half, BUS.front - a0, a1 + BUS.rear]; // derecha, izquierda, morro y cola
      const depth = Math.min(...ways);
      const which = ways.indexOf(depth);
      const [s, c] = [Math.sin(pose.heading), Math.cos(pose.heading)];
      if (which > 1) {
        const sign = which === 2 ? -1 : 1;
        [pose.x, pose.z] = [pose.x - s * depth * sign, pose.z - c * depth * sign];
        if (this.speed * sign < 0) {
          this.#hit = Math.max(this.#hit, Math.abs(this.speed));
          this.speed = this.force = 0;
        }
        return;
      }
      const sign = which === 0 ? -1 : 1;
      const lever = (a0 + a1) / 2 - CENTRE;
      const share = SPIN / (SPIN + lever * lever);
      const turn = (-sign * depth * lever) / (SPIN + lever * lever);
      // gira en torno al centro de gravedad, no al eje trasero
      const [gx, gz] = this.at(0, CENTRE);
      pose.heading += turn;
      const [s2, c2] = [Math.sin(pose.heading), Math.cos(pose.heading)];
      pose.x = gx + s2 * CENTRE + c * depth * sign * share;
      pose.z = gz + c2 * CENTRE - s * depth * sign * share;
      if (depth > 0.004) this.#hit = Math.max(this.#hit, Math.min(Math.abs(this.speed), depth / dt));
      this.speed -= Math.sign(this.speed) * Math.min(Math.abs(this.speed), 3.2 * dt); // roce
    };
    for (let round = 0; round < 3; round++) {
      let clear = true;
      for (const [a, b] of walls) {
        const cut = clip(...local(...a), ...local(...b));
        if (!cut) continue;
        clear = false;
        push(Math.min(cut[0], cut[2]), Math.max(cut[0], cut[2]), Math.min(cut[1], cut[3]), Math.max(cut[1], cut[3]));
      }
      for (const { x, z, radius } of posts) {
        const [r, a] = local(x, z);
        if (r < -BUS.half - radius || r > BUS.half + radius || a < -BUS.rear - radius || a > BUS.front + radius) continue;
        clear = false;
        push(r - radius, r + radius, a - radius, a + radius);
      }
      if (clear) return;
    }
  }
}

/** Parte de un tramo que queda dentro de la planta del autobús, o `null`. */
function clip(r0: number, a0: number, r1: number, a1: number): [number, number, number, number] | null {
  let [from, to] = [0, 1];
  const [dr, da] = [r1 - r0, a1 - a0];
  for (const [p, q] of [[-dr, r0 + BUS.half], [dr, BUS.half - r0], [-da, a0 + BUS.rear], [da, BUS.front - a0]] as const) {
    if (p === 0) {
      if (q <= 0) return null;
      continue;
    }
    const t = q / p;
    if (p < 0) from = Math.max(from, t);
    else to = Math.min(to, t);
  }
  return from >= to ? null : [r0 + dr * from, a0 + da * from, r0 + dr * to, a0 + da * to];
}

/** Postura entre dos pasos, para dibujar con suavidad a cualquier frecuencia. */
export function blend(a: Pose, b: Pose, t: number): Pose {
  const out = { ...b };
  for (const key of Object.keys(out) as (keyof Pose)[]) out[key] = a[key] + (b[key] - a[key]) * t;
  return out;
}
