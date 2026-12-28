import type { Controls } from '#physics';

/** Lo que se pide al volante desde el teclado, el mando o los dedos. Todo se junta en unos solos mandos. */
export class DriverInput {
  /** Volante táctil: de −1, a la derecha, a 1; `null` si nadie lo toca. */
  touchWheel: number | null = null;
  touchThrottle = 0;
  touchBrake = 0;
  reverse = false;
  parked = true;
  /** Volante, de −1 a 1: vuelve solo al centro al soltarlo, más rápido cuanto más rápido se va. */
  wheel = 0;
  throttle = 0;
  brake = 0;
  readonly #keys = new Set<string>();
  readonly #pads = new Set<number>();
  onbutton: (action: 'puertas' | 'marcha' | 'izquierda' | 'derecha' | 'bocina' | 'accion' | 'camara' | 'pausa') => void = () => undefined;

  constructor() {
    addEventListener('keydown', (e) => !(e.target instanceof HTMLInputElement) && this.#keys.add(e.code));
    addEventListener('keyup', (e) => this.#keys.delete(e.code));
    addEventListener('blur', () => this.release());
  }

  release(): void {
    this.#keys.clear();
    this.touchWheel = null;
    this.touchThrottle = this.touchBrake = 0;
  }

  #pad(): { steer: number; throttle: number; brake: number } | null {
    const pad = navigator.getGamepads?.().find((p) => p?.connected && p.mapping === 'standard');
    if (!pad) return null;
    const actions = { 0: 'puertas', 1: 'accion', 2: 'marcha', 3: 'camara', 4: 'izquierda', 5: 'derecha', 9: 'pausa', 10: 'bocina' } as const;
    for (const [i, action] of Object.entries(actions)) {
      const on = pad.buttons[Number(i)]?.pressed ?? false;
      if (on && !this.#pads.has(Number(i))) this.onbutton(action);
      if (on) this.#pads.add(Number(i));
      else this.#pads.delete(Number(i));
    }
    const x = pad.axes[0] ?? 0;
    const dead = Math.abs(x) < 0.08 ? 0 : (x - Math.sign(x) * 0.08) / 0.92;
    return { steer: -Math.sign(dead) * Math.abs(dead) ** 1.5, throttle: pad.buttons[7]?.value ?? 0, brake: pad.buttons[6]?.value ?? 0 };
  }

  update(dt: number, speed: number): Controls {
    const on = (...codes: string[]): number => (codes.some((c) => this.#keys.has(c)) ? 1 : 0);
    const keys = on('KeyA', 'ArrowLeft') - on('KeyD', 'ArrowRight');
    const pad = this.#pad();
    const fast = Math.min(1, Math.abs(speed) / 14);
    if (this.touchWheel !== null) this.wheel += (this.touchWheel - this.wheel) * Math.min(1, dt * 18);
    else if (pad && Math.abs(pad.steer) > 0.01) this.wheel += (pad.steer * (1 - 0.55 * fast) - this.wheel) * Math.min(1, dt * 6);
    else if (keys) this.wheel += keys * dt * (0.95 - 0.55 * fast) * (this.wheel * keys < 0 ? 2 : 1);
    else {
      const back = dt * (0.12 + 1.1 * Math.min(1, Math.abs(speed) / 6)); // parado, el volante se queda donde está
      this.wheel -= Math.sign(this.wheel) * Math.min(Math.abs(this.wheel), back);
    }
    const most = 1 - 0.45 * fast * (keys ? 1 : 0);
    this.wheel = Math.max(-most, Math.min(most, this.wheel));
    // el teclado no tiene recorrido: los pedales entran poco a poco
    const pedal = (now: number, want: number, rise: number): number => now + Math.max(-dt * 5, Math.min(dt * rise, want - now));
    this.throttle = pedal(this.throttle, Math.max(on('KeyW', 'ArrowUp'), pad?.throttle ?? 0, this.touchThrottle), 2.4);
    this.brake = pedal(this.brake, Math.max(on('Space'), on('KeyS', 'ArrowDown') * 0.55, pad?.brake ?? 0, this.touchBrake), 2.2);
    if (this.throttle > 0.05 && this.brake < 0.05) this.parked = false; // se suelta solo al acelerar
    else if (speed === 0 && this.brake > 0.05) this.parked = true; // y se queda retenido al pararse, también en cuesta
    return { steer: this.wheel, throttle: this.throttle, brake: this.brake, reverse: this.reverse, parked: this.parked };
  }
}
