import { MathUtils, type PerspectiveCamera, Vector3 } from 'three';
import type { Terrain } from '#core';

const EYE = 1.65;
/** Hasta dónde se puede volar: fuera de la zona no hay nada que ver y costaría volver. */
const CEILING = 420;

/** `true` si el punto está dentro de un edificio, en el agua o a otra altura que `feet`, lo que se pisa ahora. */
export type Blocked = (x: number, z: number, feet?: number) => boolean;

/** Punto libre más cercano, en anillos de metro y medio. Si no hay ninguno, el mismo punto. */
export function nearestFree(x: number, z: number, blocked: (x: number, z: number) => boolean, reach = 240): [number, number] {
  if (!blocked(x, z)) return [x, z];
  for (let r = 1.5; r < reach; r += 1.5) {
    const n = Math.max(8, Math.ceil(r * 2));
    for (let i = 0; i < n; i++) {
      const [u, v] = [x + r * Math.cos((2 * Math.PI * i) / n), z + r * Math.sin((2 * Math.PI * i) / n)];
      if (!blocked(u, v)) return [u, v];
    }
  }
  return [x, z];
}

/** Cámara a pie (o en vuelo). Ratón, teclado y dedos: uno mira, dos acercan. */
export class Walker {
  yaw = 0;
  pitch = 0;
  flying = false;
  /** Palanca táctil: derecha y adelante, de −1 a 1. */
  stick: readonly [number, number] = [0, 0];
  running = false;
  /** Cuánto gira al arrastrar, según los ajustes. */
  sensitivity = 1;
  /** Sube (1) o baja (−1) en vuelo. */
  rise = 0;
  onrelease: () => void = () => undefined;
  /** Si existe, se queda con lo que gira el dedo o el ratón: sirve para rodear al autobús. */
  steer: ((yaw: number, pitch: number) => void) | null = null;
  readonly #fingers = new Map<number, [number, number]>();
  readonly #keys = new Set<string>();
  readonly #camera: PerspectiveCamera;
  /** Ojos del jugador; la cámara puede ir detrás. */
  readonly eyes = new Vector3();
  readonly #terrain: Terrain;
  readonly #step = new Vector3();
  /** Velocidad suavizada: derecha y adelante, en metros por segundo. */
  readonly #pace = new Vector3();
  /** Altura del suelo que se pisa. */
  #feet = 0;
  readonly #bounds: readonly [number, number, number, number];
  /** Devuelve `true` si el punto está dentro de un edificio. */
  readonly #blocked: Blocked;

  constructor(camera: PerspectiveCamera, canvas: HTMLCanvasElement, terrain: Terrain, blocked: Blocked, bounds: readonly [number, number, number, number]) {
    this.#bounds = bounds;
    this.#camera = camera;
    this.#terrain = terrain;
    this.#blocked = blocked;
    camera.rotation.order = 'YXZ';
    canvas.addEventListener('pointerdown', (e) => {
      this.#fingers.set(e.pointerId, [e.clientX, e.clientY]);
      capture(canvas, e.pointerId);
    });
    canvas.addEventListener('pointermove', (e) => {
      const last = this.#fingers.get(e.pointerId);
      if (!last) return;
      const [dx, dy] = [e.clientX - last[0], e.clientY - last[1]];
      const spread = this.#spread();
      [last[0], last[1]] = [e.clientX, e.clientY];
      if (this.#fingers.size > 1) return this.zoom((spread - this.#spread()) * 6);
      // con el dedo se mira hacia donde se arrastra, como en los juegos de móvil; con el ratón se agarra la escena
      const k = (camera.fov / 60) * (e.pointerType === 'touch' ? -0.0052 : 0.0032) * this.sensitivity;
      if (this.steer) return this.steer(dx * k, dy * k);
      this.yaw += dx * k;
      this.pitch = MathUtils.clamp(this.pitch + dy * k, -1.5, 1.5);
    });
    for (const end of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) canvas.addEventListener(end, (e) => this.#fingers.delete(e.pointerId));
    canvas.addEventListener('wheel', (e) => this.zoom(e.deltaY), { passive: true });
    addEventListener('keydown', (e) => !(e.target instanceof HTMLSelectElement) && this.#keys.add(e.code));
    addEventListener('keyup', (e) => this.#keys.delete(e.code));
    addEventListener('blur', () => this.release());
  }

  /** Suelta teclas, dedos y palanca: al perder el foco no siempre llega el aviso. */
  release(): void {
    this.#keys.clear();
    this.#fingers.clear();
    this.rise = 0;
    this.stick = [0, 0];
    this.onrelease();
  }

  /** Separación entre los dos primeros dedos, en píxeles. */
  #spread(): number {
    const [a, b] = [...this.#fingers.values()];
    return a && b ? Math.hypot(a[0] - b[0], a[1] - b[1]) : 0;
  }

  zoom(delta: number): void {
    this.#camera.fov = MathUtils.clamp(this.#camera.fov + delta * 0.02, 18, 75);
    this.#camera.updateProjectionMatrix();
  }

  /** Altura del suelo que pisa y velocidad, en metros por segundo. */
  get feet(): number {
    return this.#feet;
  }

  get pace(): number {
    return this.#pace.length();
  }

  /** Rumbo en el que anda, en el mundo. */
  get course(): number {
    return this.yaw + Math.atan2(-this.#pace.x, -this.#pace.z);
  }

  get moving(): boolean {
    return this.stick[0] !== 0 || this.stick[1] !== 0 || ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].some((k) => this.#keys.has(k));
  }

  place(x: number, y: number | null, z: number, yaw: number, pitch: number, fov: number): void {
    this.flying = y !== null;
    this.#feet = y === null ? this.#terrain.height(x, z) : y - EYE;
    this.#camera.position.copy(this.eyes.set(x, this.#feet + EYE, z));
    this.#camera.fov = fov;
    this.#camera.updateProjectionMatrix();
    [this.yaw, this.pitch] = [yaw, pitch];
    this.#pace.set(0, 0, 0);
  }

  /** Deja de volar en el punto pisable más cercano: dentro de un edificio o en el río no se podría dar un paso. */
  land(): void {
    this.flying = false;
    const p = this.eyes;
    const from = p.y - EYE; // se baja a lo que haya debajo: una pasarela o la calle
    const below = (x: number, z: number): number => this.#terrain.height(x, z, from);
    const [x0, z0, x1, z1] = this.#bounds;
    [p.x, p.z] = nearestFree(MathUtils.clamp(p.x, x0 + 2, x1 - 2), MathUtils.clamp(p.z, z0 + 2, z1 - 2), (x, z) => this.#blocked(x, z, below(x, z)));
    this.#feet = below(p.x, p.z);
  }

  update(dt: number): void {
    const on = (...codes: string[]): number => (codes.some((c) => this.#keys.has(c)) ? 1 : 0);
    const speed = (this.running || on('ShiftLeft', 'ShiftRight') ? 5 : 1.7) * (this.flying ? 4 : 1);
    this.#camera.rotation.set(this.pitch, this.yaw, 0);
    const forward = on('KeyW', 'ArrowUp') - on('KeyS', 'ArrowDown') + this.stick[1];
    const side = on('KeyD', 'ArrowRight') - on('KeyA', 'ArrowLeft') + this.stick[0];
    const p = this.eyes;
    this.#pace.lerp(this.#step.set(side, 0, -forward).clampLength(0, 1).multiplyScalar(speed), 1 - Math.exp(-dt * 16));
    if (!forward && !side && this.#pace.lengthSq() < 0.003) this.#pace.set(0, 0, 0);
    if (this.#pace.lengthSq() > 0) {
      this.#step.copy(this.#pace).multiplyScalar(dt).applyAxisAngle(this.#camera.up, this.yaw);
      const [x, z] = [p.x + this.#step.x, p.z + this.#step.z];
      if (this.flying || !this.#blocked(x, z, this.#feet)) p.set(x, p.y, z);
      else if (!this.#blocked(x, p.z, this.#feet)) p.x = x;
      else if (!this.#blocked(p.x, z, this.#feet)) p.z = z;
    }
    // en vuelo se puede pasar por debajo de una pasarela; a pie cuenta el suelo que se pisa
    this.#feet = this.#terrain.height(p.x, p.z, this.flying ? p.y - 0.4 : this.#feet);
    const ground = this.#feet + (this.flying ? 0.4 : EYE);
    if (this.flying) p.y = Math.max(ground, p.y + (on('KeyE') - on('KeyQ') + this.rise) * speed * dt);
    if (this.flying) {
      const [x0, z0, x1, z1] = this.#bounds;
      p.set(MathUtils.clamp(p.x, x0 - 60, x1 + 60), Math.min(p.y, CEILING), MathUtils.clamp(p.z, z0 - 60, z1 + 60));
    }
    if (!this.flying) p.y += (ground - p.y) * Math.min(1, dt * 14);
    this.#camera.position.copy(p);
  }
}

/** Captura el dedo sin fallar: si ya se levantó, el navegador lanza un error y el gesto se quedaría a medias. */
export function capture(element: Element, pointer: number): void {
  try {
    element.setPointerCapture(pointer);
  } catch {
    // el dedo ya no está
  }
}
