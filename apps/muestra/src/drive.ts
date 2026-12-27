import { FixedClock } from '#core';
import { BusBody, type Ground, type Obstacles, type Pose, blend } from '#physics';
import type { Group } from 'three';
import type { BusLook, BusModel } from './bus.ts';
import { DriverInput } from './controls.ts';

const STEP = 1 / 60;

/** El autobús del jugador: física, puertas, intermitentes y marcha. */
export class PlayerBus implements BusLook {
  readonly body: BusBody;
  readonly input = new DriverInput();
  readonly model: BusModel;
  doors = 0;
  /** Si se han pedido abiertas. */
  open = false;
  signal: 'izquierda' | 'derecha' | null = null;
  braking = true;
  /** Cambio de estado de los intermitentes, golpe y escalón de este fotograma, para el sonido. */
  tick = false;
  /** Pisa el acelerador con las puertas abiertas. */
  held = false;
  hit = 0;
  bump = 0;
  readonly #clock = new FixedClock({ step: STEP, maxSteps: 8 });
  #before: Pose;
  #blink = 0;
  #turned = false;
  #driven = false;

  constructor(model: BusModel, ground: Ground, obstacles: Obstacles, x: number, z: number, heading: number) {
    this.model = model;
    this.body = new BusBody(ground, obstacles, x, z, heading);
    this.#before = { ...this.body.pose };
    this.#pose(this.body.pose);
  }

  get spin(): number {
    return this.body.spin;
  }
  get steer(): number {
    return this.body.steer;
  }
  get reverse(): boolean {
    return this.input.reverse && this.#driven;
  }
  get left(): boolean {
    return this.signal === 'izquierda' && this.#blink < 0.36;
  }
  get right(): boolean {
    return this.signal === 'derecha' && this.#blink < 0.36;
  }
  get speed(): number {
    return this.body.speed;
  }
  get root(): Group {
    return this.model.root;
  }

  place(x: number, z: number, heading: number): void {
    this.body.place(x, z, heading);
    this.#before = { ...this.body.pose };
    this.open = false;
    this.input.parked = true;
    this.input.reverse = false;
    this.input.wheel = 0;
    this.signal = null;
    this.#pose(this.body.pose);
  }

  /** Abre o cierra: solo parado. Devuelve si ha podido. */
  toggleDoors(): boolean {
    if (!this.open && Math.abs(this.speed) > 0.3) return false;
    this.open = !this.open;
    if (this.open) this.input.parked = true;
    return true;
  }

  /** Adelante o atrás: solo parado. */
  toggleGear(): boolean {
    if (Math.abs(this.speed) > 0.4) return false;
    this.input.reverse = !this.input.reverse;
    return true;
  }

  toggleSignal(side: 'izquierda' | 'derecha'): void {
    this.signal = this.signal === side ? null : side;
    this.#blink = 0;
    this.#turned = false;
  }

  /** `driven`: hay alguien al volante; si no, se queda frenado. */
  update(dt: number, driven: boolean): void {
    this.#driven = driven;
    const wanted = driven ? this.input.update(dt, this.speed) : { steer: this.input.wheel, throttle: 0, brake: 0.6, reverse: false, parked: Math.abs(this.speed) < 0.3 };
    const controls = this.open || this.doors > 0.04 ? { ...wanted, throttle: 0, brake: Math.max(wanted.brake, 0.4), parked: true } : wanted; // con las puertas abiertas no arranca
    this.tick = false;
    this.held = this.open && wanted.throttle > 0.3;
    const t = this.#clock.advance(dt, () => {
      this.#before = { ...this.body.pose };
      this.body.step(STEP, controls);
      this.doors += Math.max(-STEP * 0.62, Math.min(STEP * 0.62, (this.open ? 1 : 0) - this.doors));
    });
    ({ hit: this.hit, bump: this.bump } = this.body.jolts());
    this.#pose(blend(this.#before, this.body.pose, t));
    this.braking = controls.brake > 0.04 || controls.parked;
    if (!this.signal) return;
    const lit = this.#blink < 0.36;
    this.#blink = (this.#blink + dt) % 0.72;
    this.tick = lit !== this.#blink < 0.36;
    // la palanca vuelve sola al enderezar después del giro
    const side = this.signal === 'izquierda' ? 1 : -1;
    if (this.input.wheel * side > 0.3) this.#turned = true;
    if (this.#turned && this.input.wheel * side < 0.06 && Math.abs(this.speed) > 1) this.signal = null;
  }

  #pose(p: Pose): void {
    const { root, body } = this.model;
    root.position.set(p.x, p.y, p.z);
    root.rotation.set(p.pitch, p.heading, p.roll, 'YXZ');
    body.position.y = p.bounce;
    body.rotation.set(p.nod, 0, p.lean, 'YXZ');
  }
}
