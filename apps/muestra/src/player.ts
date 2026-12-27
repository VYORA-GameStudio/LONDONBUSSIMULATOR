import { Euler, MathUtils, type PerspectiveCamera, Quaternion, Vector3 } from 'three';
import { BUS } from '#physics';
import { Cab, WHEEL_TURN } from './cab.ts';
import type { PlayerBus } from './drive.ts';
import type { Person } from './person.ts';
import { Walker, nearestFree } from './walker.ts';
import type { World } from './world.ts';

/** Dónde está el jugador: andando o al volante, con cuatro cámaras. */
export type Place = 'calle' | 'conductor' | 'fuera' | 'arriba' | 'abajo';
/** Lo que se puede hacer ahora mismo con el botón de acción. */
export type Offer = 'subir' | 'salir' | 'pantalla' | null;

/** Junto al Big Ben, en Bridge Street: el autobús en el bordillo sur, mirando al oeste. */
export const START = { bus: [339, 341.95, Math.PI / 2], x: 352, z: 346, to: [331, 345.5], pitch: 0.3, fov: 62 } as const;
/** Donde se sienta el conductor, en los ejes del autobús: la butaca del puesto. */
const SEAT = new Vector3(0.62, 0.985, -7.235);
/** Cámaras de los pasajeros. */
const SEATS = { abajo: { eye: [0, 1.95, 0.7], pitch: -0.08 }, arriba: { eye: [-0.55, 3.76, -7.3], pitch: -0.1 } } as const;
const ROUND: readonly Place[] = ['conductor', 'fuera', 'arriba', 'abajo'];
const FOV = { calle: 62, conductor: 74, fuera: 58, arriba: 68, abajo: 68 } as const;
/** Mirada del conductor al frente: algo hacia abajo, para ver el volante y las pantallas. */
const AHEAD = -0.18;
/** Con la cabeza girada así a la izquierda se ve la puerta del puesto. */
const DOOR = { from: 0.95, to: 2.31 } as const;
/** Distancia de la cámara cuando va detrás de quien anda. */
const BEHIND = 3.1;

/** El jugador: su cuerpo, su cámara y lo que tiene a mano. */
export class Player {
  place: Place = 'calle';
  readonly walker: Walker;
  readonly person: Person;
  readonly bus: PlayerBus;
  cab: Cab | null = null;
  /** En primera persona, a pie. */
  close = false;
  /** Hacia dónde mira a bordo, respecto al autobús. */
  gaze: [number, number] = [0, 0];
  /** Punto de vista que piden las pruebas en lugar del asiento. */
  probe: readonly [number, number, number] | null = null;
  onplace: (place: Place) => void = () => undefined;
  readonly #camera: PerspectiveCamera;
  readonly #world: World;
  readonly #eye = new Vector3();
  readonly #spot = new Vector3();
  readonly #turn = new Quaternion();
  readonly #euler = new Euler(0, 0, 0, 'YXZ');
  #facing = 0;
  #behind = BEHIND;
  #jump = true;
  #idle = 0;

  constructor(camera: PerspectiveCamera, canvas: HTMLCanvasElement, world: World, bus: PlayerBus, person: Person, bounds: readonly [number, number, number, number]) {
    this.#camera = camera;
    this.#world = world;
    this.bus = bus;
    this.person = person;
    this.walker = new Walker(camera, canvas, world.terrain, this.blocked, bounds);
  }

  /** A pie tampoco se atraviesa el autobús. */
  blocked = (x: number, z: number, feet?: number): boolean => {
    const [right, ahead] = this.#beside(x, z);
    return (Math.abs(right) < BUS.half + 0.25 && ahead > -BUS.rear - 0.25 && ahead < BUS.front + 0.25) || this.#world.blocked(x, z, feet);
  };

  /** Metros a la derecha y por delante del eje trasero del autobús. */
  #beside(x: number, z: number): [number, number] {
    const { pose } = this.bus.body;
    const [s, c] = [Math.sin(pose.heading), Math.cos(pose.heading)];
    const [dx, dz] = [x - pose.x, z - pose.z];
    return [dx * c - dz * s, -dx * s - dz * c];
  }

  get driving(): boolean {
    return this.place !== 'calle';
  }
  /** Con la cámara dentro del autobús. */
  get inside(): boolean {
    return this.place !== 'calle' && this.place !== 'fuera';
  }

  restart(): void {
    const [x, z, heading] = START.bus;
    this.bus.place(x, z, heading);
    this.bus.open = true;
    this.bus.doors = 1;
    this.#set('calle');
    this.walker.running = this.close = false;
    this.walker.place(START.x, null, START.z, Math.atan2(START.x - START.to[0], START.z - START.to[1]), START.pitch, START.fov);
    this.#facing = this.walker.yaw;
    this.#jump = true;
  }

  #set(place: Place): void {
    this.place = place;
    this.#jump = true;
    const at = place === 'conductor' ? AHEAD : place === 'arriba' || place === 'abajo' ? SEATS[place].pitch : 0;
    this.gaze = [0, at];
    this.#idle = 0;
    this.walker.steer = place === 'calle' ? null : (yaw, pitch) => {
      this.#idle = 0;
      const free = place === 'fuera' ? Infinity : place === 'conductor' ? 2.3 : Math.PI * 4; // el cuello no da la vuelta entera
      this.gaze = [MathUtils.clamp(this.gaze[0] + yaw, -free, free), MathUtils.clamp(this.gaze[1] + pitch, -1.1, 0.9)];
    };
    this.#camera.near = this.inside ? 0.06 : 0.25; // por dentro, el volante queda a un palmo
    this.#camera.fov = FOV[place];
    this.#camera.updateProjectionMatrix();
    this.onplace(place);
  }

  /** Cambia de cámara. */
  look(): void {
    if (this.place === 'calle') this.close = !this.close;
    else this.#set(ROUND[(ROUND.indexOf(this.place) + 1) % ROUND.length]!);
  }

  see(place: Place): void {
    this.#set(place);
  }

  /** Qué se puede hacer: subir junto a la puerta delantera, o salir mirando a la del puesto. */
  offer(): Offer {
    if (this.place === 'calle') {
      const { eyes } = this.walker;
      const [right, ahead] = this.#beside(eyes.x, eyes.z);
      return !this.walker.flying && right < 0 && right > -BUS.half - 2.4 && ahead > 5.6 && ahead < BUS.front + 1.2 ? 'subir' : null;
    }
    if (this.place !== 'conductor') return null;
    if (this.gaze[0] > DOOR.from && this.gaze[0] < DOOR.to) return 'salir';
    return null;
  }

  board(): void {
    this.bus.input.release();
    this.#set('conductor');
  }

  /** Se baja a la acera por la puerta delantera. Solo parado. */
  leave(): boolean {
    if (Math.abs(this.bus.speed) > 0.3) return false;
    this.bus.input.release();
    this.bus.input.parked = true;
    if (!this.bus.open) this.bus.toggleDoors();
    const { heading } = this.bus.body.pose;
    const door = this.bus.body.at(-BUS.half - 0.75, 7.75);
    const [x, z] = nearestFree(...door, (u, v) => this.blocked(u, v));
    this.#set('calle');
    this.walker.place(x, null, z, heading, 0, FOV.calle);
    this.#facing = heading;
    return true;
  }

  /** Recibe el tiempo de fotograma; el autobús ya se ha movido. */
  update(dt: number): void {
    const { person, bus, walker } = this;
    if (this.place === 'calle') return this.#onFoot(dt);
    const { body, root } = bus.model;
    if (person.root.parent !== body) {
      body.add(person.root);
      person.root.position.copy(SEAT);
      person.root.rotation.set(0, Math.PI, 0);
    }
    person.headless(this.place === 'conductor');
    if (this.cab) {
      const { wheel, throttle, brake } = bus.input;
      this.cab.move(wheel, throttle, brake);
      person.drive(dt, this.cab.cockpit, wheel * WHEEL_TURN, throttle, brake, bus.body.side, MathUtils.clamp(this.gaze[0], -1, 1));
    }
    root.updateMatrixWorld(true);
    this.#idle += dt;
    if (this.place === 'fuera') return this.#follow(dt);
    // en marcha y sin tocar nada, la vista vuelve sola al frente
    if (this.place === 'conductor' && this.#idle > 1.6 && Math.abs(bus.speed) > 1.5) {
      const k = 1 - Math.exp(-dt * 3);
      const into = bus.input.wheel * 0.28; // y se adelanta un poco a la curva
      this.gaze = [this.gaze[0] + (into - this.gaze[0]) * k, this.gaze[1] + (AHEAD - this.gaze[1]) * k];
    }
    const eye = this.probe ? this.#eye.set(...this.probe) : this.place === 'conductor' ? person.eyes(this.#eye, ...this.gaze).applyQuaternion(person.root.quaternion).add(person.root.position) : this.#eye.set(...SEATS[this.place as 'abajo'].eye);
    this.#camera.position.copy(body.localToWorld(eye));
    this.#camera.quaternion.copy(body.getWorldQuaternion(this.#turn)).multiply(this.#turn.setFromEuler(this.#euler.set(this.gaze[1], this.gaze[0], 0)));
    [walker.yaw, walker.pitch] = [bus.body.pose.heading, 0];
  }

  #onFoot(dt: number): void {
    const { person, walker, bus } = this;
    const { parent } = bus.root;
    if (parent && person.root.parent !== parent) {
      parent.add(person.root);
      this.#jump = true;
    }
    walker.update(dt);
    const { eyes } = walker;
    const hidden = this.close || walker.flying;
    person.root.visible = !hidden;
    if (hidden) return;
    if (walker.pace > 0.15) {
      const turn = Math.atan2(Math.sin(walker.course - this.#facing), Math.cos(walker.course - this.#facing));
      this.#facing += turn * Math.min(1, dt * 10);
    }
    person.headless(false);
    person.walk(dt, walker.pace);
    person.root.position.set(eyes.x, walker.feet, eyes.z);
    person.root.rotation.set(0, this.#facing + Math.PI, 0);
    // la cámara va detrás, por encima del hombro, y se acerca si hay una pared
    const [s, c] = [Math.sin(walker.yaw), Math.cos(walker.yaw)];
    const flat = Math.cos(walker.pitch);
    const side = 0.42;
    let far = 0.5;
    while (far < BEHIND && !this.blocked(eyes.x + s * far * flat + c * side, eyes.z + c * far * flat - s * side)) far += 0.25;
    this.#behind += (Math.min(far, BEHIND) - this.#behind) * (this.#jump || far < this.#behind ? 1 : Math.min(1, dt * 4));
    this.#jump = false;
    const d = this.#behind;
    this.#camera.position.set(eyes.x + s * d * flat + c * side, 0, eyes.z + c * d * flat - s * side);
    const floor = this.#world.terrain.height(this.#camera.position.x, this.#camera.position.z, walker.feet) + 0.3;
    this.#camera.position.y = Math.max(floor, eyes.y + 0.18 - Math.sin(walker.pitch) * d);
  }

  /** Cámara de fuera: detrás del autobús, y se rodea arrastrando. */
  #follow(dt: number): void {
    const { pose } = this.bus.body;
    if (this.#idle > 2.5 && Math.abs(this.bus.speed) > 1.5) this.gaze = this.gaze.map((v) => v * Math.exp(-dt * 1.4)) as [number, number];
    const { position, rotation } = this.bus.root;
    const heading = rotation.y;
    const [mx, mz] = [position.x - Math.sin(heading) * 3, position.z - Math.cos(heading) * 3];
    const back = heading + this.gaze[0] - (this.bus.input.reverse ? 0 : pose.heading - heading);
    const height = MathUtils.clamp(4.9 - this.gaze[1] * 13, 1.2, 15);
    const want = this.#spot.set(mx + Math.sin(back) * 13.5, position.y + height, mz + Math.cos(back) * 13.5);
    const { position: at } = this.#camera;
    at.lerp(want, this.#jump ? 1 : 1 - Math.exp(-dt * 5));
    this.#jump = false;
    // que no se quede lejos al correr
    const gap = Math.hypot(at.x - mx, at.z - mz);
    if (gap > 16.5) [at.x, at.z] = [mx + ((at.x - mx) * 16.5) / gap, mz + ((at.z - mz) * 16.5) / gap];
    this.#camera.lookAt(mx, position.y + 2.5, mz);
  }
}
