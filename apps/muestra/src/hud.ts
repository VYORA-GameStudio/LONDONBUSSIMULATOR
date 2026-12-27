import type { Dash, Game, Offer, Place } from './game.ts';
import type { MiniMap } from './map.ts';
import { capture } from './walker.ts';

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
/** Giro del volante táctil que lleva las ruedas a tope. */
const FULL = (135 * Math.PI) / 180;
const VIEWS: Readonly<Record<Place, string>> = { calle: 'Vista', conductor: 'Puesto', fuera: 'Fuera', arriba: 'Arriba', abajo: 'Abajo' };

/** Curva del volante táctil: fino en el centro, entero en los extremos. */
export const wheelCurve = (angle: number): number => Math.sign(angle) * Math.min(1, Math.abs(angle) / FULL) ** 1.35;
/** Recorrido de un pedal según dónde se pisa, de 0 (abajo) a 1 (arriba). */
export const pedalCurve = (height: number): number => 0.3 + 0.7 * Math.max(0, Math.min(1, (height - 0.15) / 0.65));

/** Mandos y datos de conducción sobre la imagen. Solo escribe en la página lo que cambia. */
export class Hud {
  readonly #game: Game;
  readonly #map: MiniMap;
  readonly #shown = new Map<string, string>();
  #turn = 0;
  #place: Place = 'calle';

  constructor(game: Game, tactile: boolean) {
    this.#game = game;
    this.#map = game.map($<HTMLCanvasElement>('plano'));
    this.#press('puertas', () => game.doors());
    this.#press('marcha', () => game.gear());
    this.#press('izquierda', () => game.signal('izquierda'));
    this.#press('derecha', () => game.signal('derecha'));
    this.#press('accion', () => game.act());
    this.#press('cam', () => game.look());
    this.#press('run', () => $('run').setAttribute('aria-pressed', String(game.run())));
    if (tactile) {
      this.#wheel();
      this.#pedal('freno', (v) => (game.input.touchBrake = v));
      this.#pedal('acelerador', (v) => (game.input.touchThrottle = v));
      // sin dedos en la pantalla no puede quedar nada pulsado
      for (const end of ['touchend', 'touchcancel'] as const) document.addEventListener(end, (e) => e.touches.length === 0 && game.input.release());
    }
    const follow = (): void => {
      requestAnimationFrame(follow);
      if (!tactile || this.#place === 'calle') return;
      const { wheel } = game.input;
      const angle = -(Math.sign(wheel) * Math.abs(wheel) ** (1 / 1.35) * FULL);
      if (Math.abs(angle - this.#turn) < 0.002) return;
      this.#turn = angle;
      $('aro').style.transform = `rotate(${angle}rad)`;
    };
    follow();
  }

  /** Al posar el dedo, no al hacer clic: con otro dedo en la pantalla, el móvil no envía el clic. */
  #press(id: string, act: () => void): void {
    $(id).onpointerdown = (e) => (e.preventDefault(), act());
    $(id).onclick = (e) => e.detail === 0 && act(); // teclado y lectores de pantalla
  }

  #wheel(): void {
    const { input } = this.#game;
    const zone = $('volante');
    let id = -1;
    let last = 0;
    let angle = 0;
    let centre = [0, 0] as [number, number];
    const at = (e: PointerEvent): number => Math.atan2(e.clientY - centre[1], e.clientX - centre[0]);
    zone.addEventListener('pointerdown', (e) => {
      if (id !== -1) return;
      const box = zone.getBoundingClientRect();
      centre = [box.x + box.width / 2, box.y + box.height / 2];
      if (Math.hypot(e.clientX - centre[0], e.clientY - centre[1]) < box.width * 0.17) { // el centro es el claxon
        this.#game.horn(true);
        capture(zone, e.pointerId);
        for (const end of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) zone.addEventListener(end, () => this.#game.horn(false), { once: true });
        return;
      }
      id = e.pointerId;
      capture(zone, id);
      last = at(e);
      angle = -Math.sign(input.wheel) * Math.abs(input.wheel) ** (1 / 1.35) * FULL;
    });
    zone.addEventListener('pointermove', (e) => {
      if (e.pointerId !== id) return;
      const now = at(e);
      angle = Math.max(-FULL, Math.min(FULL, angle + Math.atan2(Math.sin(now - last), Math.cos(now - last))));
      last = now;
      input.touchWheel = -wheelCurve(angle);
    });
    for (const end of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) zone.addEventListener(end, (e) => e.pointerId === id && ((id = -1), (input.touchWheel = null)));
  }

  #pedal(name: string, set: (value: number) => void): void {
    const pedal = $(name);
    let id = -1;
    const move = (e: PointerEvent): void => {
      const box = pedal.getBoundingClientRect();
      const value = pedalCurve((box.bottom - e.clientY) / box.height);
      set(value);
      pedal.style.setProperty('--piso', String(value));
    };
    pedal.addEventListener('pointerdown', (e) => {
      if (id !== -1) return;
      id = e.pointerId;
      capture(pedal, id);
      pedal.classList.add('pisado');
      move(e);
    });
    pedal.addEventListener('pointermove', (e) => e.pointerId === id && move(e));
    for (const end of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) pedal.addEventListener(end, (e) => {
      if (e.pointerId !== id) return;
      id = -1;
      set(0);
      pedal.classList.remove('pisado');
    });
  }

  #write(id: string, text: string): void {
    if (this.#shown.get(id) === text) return;
    this.#shown.set(id, text);
    $(id).textContent = text;
  }

  #flag(id: string, on: boolean, name = 'aria-pressed'): void {
    const key = `${id} ${name}`;
    if (this.#shown.get(key) === String(on)) return;
    this.#shown.set(key, String(on));
    $(id).setAttribute(name, String(on));
  }

  place(place: Place): void {
    this.#place = place;
    document.body.classList.toggle('al-volante', place !== 'calle');
    document.body.classList.toggle('en-puesto', place === 'conductor');
    this.#write('cam-texto', VIEWS[place]);
  }

  offer(offer: Offer, moving: boolean): void {
    const text = offer === 'subir' ? 'Subir a conducir' : offer === 'salir' ? (moving ? 'Detén el autobús para salir' : 'Salir del autobús') : '';
    if (text) this.#write('accion-texto', text);
    this.#flag('accion', !text, 'aria-hidden');
  }

  dash(d: Dash): void {
    if (this.#place === 'calle') return;
    this.#write('velocidad', String(Math.round(d.mph)));
    this.#write('marcha-letra', d.gear);
    this.#write('puertas-texto', d.doors ? 'Cerrar' : 'Abrir');
    this.#flag('puertas', d.doors);
    this.#flag('izquierda', d.left);
    this.#flag('derecha', d.right);
    const { x, z, heading } = this.#game.where();
    const { trip } = this.#game.shift;
    this.#map.draw(x, z, heading, trip?.points ?? null, trip?.stops.map((s) => ({ at: s.at, next: s === trip.stop })) ?? []);
  }
}
