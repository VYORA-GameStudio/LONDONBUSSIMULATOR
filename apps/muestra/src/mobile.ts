import { stickVector } from './stick.ts';
import { type Walker, capture } from './walker.ts';

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
const RADIUS = 56;

/** Palanca y gestos del móvil. */
export class MobileUi {
  readonly #walker: Walker;
  #awake: { release(): Promise<void> } | null = null;

  constructor(walker: Walker) {
    this.#walker = walker;
    this.#stick();
    this.#guard();
    document.addEventListener('visibilitychange', () => !document.hidden && this.#awake && void this.stayAwake());
  }

  /** Que ningún gesto del navegador (deslizar, ampliar, seleccionar, volver atrás desde el borde) se cuele en el juego. */
  #guard(): void {
    const own = (e: Event): boolean => Boolean((e.target as Element).closest?.('canvas, #zone'));
    document.addEventListener('touchstart', (e) => own(e) && e.cancelable && e.preventDefault(), { passive: false });
    // sin dedos en la pantalla no puede quedar nada pulsado, aunque se haya perdido algún aviso
    for (const end of ['touchend', 'touchcancel'] as const) document.addEventListener(end, (e) => e.touches.length === 0 && this.#walker.release());
  }

  #stick(): void {
    const zone = $('zone');
    const base = $('stick');
    const knob = $('knob');
    let id = -1;
    let from = [0, 0] as [number, number];
    let rest = [0, 0] as [number, number]; // centro de la palanca en reposo
    const drop = (): void => {
      id = -1;
      this.#walker.stick = [0, 0];
      base.classList.remove('activa');
      base.style.transform = knob.style.transform = '';
    };
    zone.addEventListener('pointerdown', (e) => {
      if (id !== -1) return;
      id = e.pointerId;
      capture(zone, id);
      // la palanca acude a donde cae el pulgar
      base.style.transform = '';
      const box = base.getBoundingClientRect();
      rest = [box.x + box.width / 2, box.y + box.height / 2];
      from = [e.clientX, e.clientY];
      base.style.transform = `translate(${from[0] - rest[0]}px,${from[1] - rest[1]}px)`;
      base.classList.add('activa');
    });
    zone.addEventListener('pointermove', (e) => {
      if (e.pointerId !== id) return;
      const pull = Math.hypot(e.clientX - from[0], e.clientY - from[1]);
      if (pull > RADIUS * 1.4) { // el centro sigue al pulgar: cambiar de sentido no obliga a volver hasta el principio
        const k = 1 - (RADIUS * 1.4) / pull;
        from = [from[0] + (e.clientX - from[0]) * k, from[1] + (e.clientY - from[1]) * k];
        base.style.transform = `translate(${from[0] - rest[0]}px,${from[1] - rest[1]}px)`;
      }
      const [x, y] = stickVector(e.clientX - from[0], e.clientY - from[1], RADIUS);
      this.#walker.stick = [x, -y];
      knob.style.transform = `translate(${x * RADIUS * 0.7}px,${y * RADIUS * 0.7}px)`;
    });
    for (const end of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) zone.addEventListener(end, (e) => e.pointerId === id && drop());
    this.#walker.onrelease = drop;
  }

  /** Que no se apague la pantalla mientras se juega. */
  async stayAwake(): Promise<void> {
    await this.#awake?.release().catch(() => undefined);
    this.#awake = (await navigator.wakeLock?.request('screen').catch(() => null)) ?? null;
  }
}
