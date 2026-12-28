import type { Point2, SectorData } from '#core';

const SCALE = 0.8;
/** Metros que se ven de lado a lado. */
const SPAN = 260;

/** Plano de la zona alrededor del autobús, con el rumbo hacia arriba y la ruta en rojo. */
export class MiniMap {
  readonly #canvas: HTMLCanvasElement;
  readonly #base: HTMLCanvasElement;
  readonly #origin: Point2;

  constructor(canvas: HTMLCanvasElement, sector: SectorData) {
    this.#canvas = canvas;
    const [x0, z0, x1, z1] = sector.bounds;
    this.#origin = [x0, z0];
    this.#base = Object.assign(document.createElement('canvas'), { width: Math.round((x1 - x0) * SCALE), height: Math.round((z1 - z0) * SCALE) });
    const g = this.#base.getContext('2d')!;
    const area = (lines: readonly (readonly Point2[])[], color: string): void => {
      g.fillStyle = color;
      g.beginPath();
      for (const line of lines) {
        line.forEach(([x, z], i) => g[i ? 'lineTo' : 'moveTo']((x - x0) * SCALE, (z - z0) * SCALE));
        g.closePath();
      }
      g.fill('evenodd');
    };
    area([sector.outline], '#7a808a');
    for (const b of sector.blocks) area([b.outline, ...(b.holes ?? [])], '#23262b');
    for (const q of sector.greens) area([q.outline], '#2c4a36');
    for (const q of sector.water) area([q.outline], '#2b4d68');
    const [[ax, az], [bx, bz]] = sector.bridge;
    area([[[ax, az - 13], [bx, bz - 13], [bx, bz + 13], [ax, az + 13]]], '#7a808a'); // el puente pasa sobre el río
    for (const q of [...sector.solids, ...sector.buildings.map((b) => b.outline)]) area([q], '#353a42');
  }

  draw(x: number, z: number, heading: number, route: readonly Point2[] | null, stops: readonly { readonly at: Point2; readonly next: boolean }[]): void {
    const side = Math.round(this.#canvas.clientWidth * Math.min(devicePixelRatio, 2));
    if (!side) return;
    if (this.#canvas.width !== side) this.#canvas.width = this.#canvas.height = side;
    const g = this.#canvas.getContext('2d')!;
    const k = side / SPAN;
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.fillStyle = '#17191d';
    g.fillRect(0, 0, side, side);
    g.translate(side / 2, side * 0.64);
    g.rotate(heading);
    g.scale(k, k);
    g.translate(-x, -z);
    g.drawImage(this.#base, this.#origin[0], this.#origin[1], this.#base.width / SCALE, this.#base.height / SCALE);
    if (route) {
      g.lineJoin = g.lineCap = 'round';
      g.strokeStyle = '#e5202e';
      g.lineWidth = 6;
      g.beginPath();
      route.forEach(([u, v], i) => g[i ? 'lineTo' : 'moveTo'](u, v));
      g.stroke();
    }
    const [sin, cos] = [Math.sin(heading), Math.cos(heading)];
    for (const { at, next } of stops) {
      let [dx, dz] = [at[0] - x, at[1] - z];
      const [right, up] = [dx * cos - dz * sin, -dx * sin - dz * cos];
      // la que toca se queda en el borde aunque esté lejos: dice hacia dónde ir
      const fit = next ? Math.min(1, (SPAN / 2 - 12) / Math.abs(right), up > 0 ? (SPAN * 0.64 - 12) / up : (SPAN * 0.36 - 12) / -up) : 1;
      [dx, dz] = [dx * fit, dz * fit];
      g.beginPath();
      g.arc(x + dx, z + dz, next ? 10 : 6, 0, 2 * Math.PI);
      g.fillStyle = next ? '#ffb21a' : '#f4f0e6';
      g.fill();
      g.lineWidth = 3;
      g.strokeStyle = '#0d0e10';
      g.stroke();
    }
    g.translate(x, z);
    g.rotate(-heading);
    g.fillStyle = '#ffffff';
    g.beginPath();
    for (const [i, [u, v]] of ([[0, -13], [8, 9], [0, 4], [-8, 9]] as const).entries()) g[i ? 'lineTo' : 'moveTo'](u, v);
    g.closePath();
    g.fill();
  }
}
