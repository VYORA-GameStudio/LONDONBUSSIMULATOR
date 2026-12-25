import { MathUtils, type PerspectiveCamera, Vector3 } from 'three';
import type { Terrain } from '#core';

const EYE = 1.65;

/** Cámara a pie (o en vuelo). Ratón, teclado y dedos: uno mira, dos acercan. */
export class Walker {
  yaw = 0;
  pitch = 0;
  flying = false;
  /** Palanca táctil: derecha y adelante, de −1 a 1. */
  stick: readonly [number, number] = [0, 0];
  running = false;
  /** Sube (1) o baja (−1) en vuelo. */
  rise = 0;
  onrelease: () => void = () => undefined;
  readonly #fingers = new Map<number, [number, number]>();
  readonly #keys = new Set<string>();
  readonly #camera: PerspectiveCamera;
  readonly #terrain: Terrain;
  readonly #step = new Vector3();
  /** Devuelve `true` si el punto está dentro de un edificio. */
  readonly #blocked: (x: number, z: number) => boolean;

  constructor(camera: PerspectiveCamera, canvas: HTMLCanvasElement, terrain: Terrain, blocked: (x: number, z: number) => boolean) {
    this.#camera = camera;
    this.#terrain = terrain;
    this.#blocked = blocked;
    camera.rotation.order = 'YXZ';
    canvas.addEventListener('pointerdown', (e) => {
      canvas.setPointerCapture(e.pointerId);
      this.#fingers.set(e.pointerId, [e.clientX, e.clientY]);
    });
    canvas.addEventListener('pointermove', (e) => {
      const last = this.#fingers.get(e.pointerId);
      if (!last) return;
      const [dx, dy] = [e.clientX - last[0], e.clientY - last[1]];
      const spread = this.#spread();
      [last[0], last[1]] = [e.clientX, e.clientY];
      if (this.#fingers.size > 1) return this.zoom((spread - this.#spread()) * 6);
      const k = (camera.fov / 60) * (e.pointerType === 'touch' ? 0.0052 : 0.0032); // en el móvil el recorrido del dedo es corto
      this.yaw += dx * k;
      this.pitch = MathUtils.clamp(this.pitch + dy * k, -1.5, 1.5);
    });
    canvas.addEventListener('lostpointercapture', (e) => this.#fingers.delete(e.pointerId));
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

  get moving(): boolean {
    return this.stick[0] !== 0 || this.stick[1] !== 0 || ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].some((k) => this.#keys.has(k));
  }

  place(x: number, y: number | null, z: number, yaw: number, pitch: number, fov: number): void {
    this.flying = y !== null;
    this.#camera.position.set(x, y ?? this.#terrain.height(x, z) + EYE, z);
    this.#camera.fov = fov;
    this.#camera.updateProjectionMatrix();
    [this.yaw, this.pitch] = [yaw, pitch];
  }

  update(dt: number): void {
    const on = (...codes: string[]): number => (codes.some((c) => this.#keys.has(c)) ? 1 : 0);
    const speed = (this.running || on('ShiftLeft', 'ShiftRight') ? 5 : 1.7) * (this.flying ? 4 : 1) * dt;
    this.#camera.rotation.set(this.pitch, this.yaw, 0);
    const forward = on('KeyW', 'ArrowUp') - on('KeyS', 'ArrowDown') + this.stick[1];
    const side = on('KeyD', 'ArrowRight') - on('KeyA', 'ArrowLeft') + this.stick[0];
    const p = this.#camera.position;
    if (forward || side) {
      this.#step.set(side, 0, -forward).clampLength(0, 1).multiplyScalar(speed);
      this.#step.applyAxisAngle(this.#camera.up, this.yaw);
      const [x, z] = [p.x + this.#step.x, p.z + this.#step.z];
      if (this.flying || !this.#blocked(x, z)) p.set(x, p.y, z);
      else if (!this.#blocked(x, p.z)) p.x = x;
      else if (!this.#blocked(p.x, z)) p.z = z;
    }
    const ground = this.#terrain.height(p.x, p.z) + (this.flying ? 0.4 : EYE);
    if (this.flying) p.y = Math.max(ground, p.y + (on('KeyE') - on('KeyQ') + this.rise) * speed);
    else p.y += (ground - p.y) * Math.min(1, dt * 14);
  }
}
