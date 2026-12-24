import { MathUtils, type PerspectiveCamera, Vector3 } from 'three';
import type { Terrain } from '#core';

const EYE = 1.65;

/** Cámara a pie (o en vuelo). Ratón, teclado y un dedo. */
export class Walker {
  yaw = 0;
  pitch = 0;
  flying = false;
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
    canvas.addEventListener('pointerdown', (e) => canvas.setPointerCapture(e.pointerId));
    canvas.addEventListener('pointermove', (e) => {
      if (!canvas.hasPointerCapture(e.pointerId)) return;
      const k = (camera.fov / 60) * 0.0032;
      this.yaw += e.movementX * k;
      this.pitch = MathUtils.clamp(this.pitch + e.movementY * k, -1.5, 1.5);
    });
    canvas.addEventListener('wheel', (e) => this.zoom(e.deltaY), { passive: true });
    addEventListener('keydown', (e) => !(e.target instanceof HTMLSelectElement) && this.#keys.add(e.code));
    addEventListener('keyup', (e) => this.#keys.delete(e.code));
    addEventListener('blur', () => this.#keys.clear());
  }

  zoom(delta: number): void {
    this.#camera.fov = MathUtils.clamp(this.#camera.fov + delta * 0.02, 18, 75);
    this.#camera.updateProjectionMatrix();
  }

  get moving(): boolean {
    return ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].some((k) => this.#keys.has(k));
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
    const speed = (on('ShiftLeft', 'ShiftRight') ? 5 : 1.7) * (this.flying ? 4 : 1) * dt;
    this.#camera.rotation.set(this.pitch, this.yaw, 0);
    const forward = on('KeyW', 'ArrowUp') - on('KeyS', 'ArrowDown');
    const side = on('KeyD', 'ArrowRight') - on('KeyA', 'ArrowLeft');
    const p = this.#camera.position;
    if (forward || side) {
      this.#step.set(side, 0, -forward).normalize().multiplyScalar(speed);
      this.#step.applyAxisAngle(this.#camera.up, this.yaw);
      const [x, z] = [p.x + this.#step.x, p.z + this.#step.z];
      if (this.flying || !this.#blocked(x, z)) p.set(x, p.y, z);
      else if (!this.#blocked(x, p.z)) p.x = x;
      else if (!this.#blocked(p.x, z)) p.z = z;
    }
    const ground = this.#terrain.height(p.x, p.z) + (this.flying ? 0.4 : EYE);
    if (this.flying) p.y = Math.max(ground, p.y + (on('KeyE') - on('KeyQ')) * speed);
    else p.y += (ground - p.y) * Math.min(1, dt * 14);
  }
}
