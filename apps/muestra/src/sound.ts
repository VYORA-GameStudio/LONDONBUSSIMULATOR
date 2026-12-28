import type { PlayerBus } from './drive.ts';

type Context = AudioContext;

/** Ruido repetible: blanco o marrón, que es más grave. */
export function noise(context: Context, seconds: number, brown = false): AudioBuffer {
  const buffer = context.createBuffer(1, Math.round(seconds * context.sampleRate), context.sampleRate);
  const data = buffer.getChannelData(0);
  let last = 0;
  for (let i = 0; i < data.length; i++) {
    const white = Math.random() * 2 - 1;
    last = (last + 0.02 * white) / 1.02;
    data[i] = brown ? last * 3.5 : white;
  }
  // los extremos se funden: al repetirse no se oye el corte
  const seam = Math.round(0.05 * context.sampleRate);
  for (let i = 0; i < seam; i++) data[i] = data[i]! * (i / seam) + data[data.length - seam + i]! * (1 - i / seam);
  return buffer;
}

/** Fuente continua con su filtro y su volumen. */
export function drone(context: Context, buffer: AudioBuffer, type: BiquadFilterType, frequency: number, q: number, to: AudioNode): { filter: BiquadFilterNode; gain: GainNode } {
  const source = new AudioBufferSourceNode(context, { buffer, loop: true, loopEnd: buffer.duration - 0.05 });
  const filter = new BiquadFilterNode(context, { type, frequency, Q: q });
  const gain = new GainNode(context, { gain: 0 });
  source.connect(filter).connect(gain).connect(to);
  source.start(0, Math.random());
  return { filter, gain };
}

/** Lleva un valor hacia otro sin chasquidos. */
export const glide = (param: AudioParam, value: number, context: Context, time = 0.08): void => void param.setTargetAtTime(value, context.currentTime, time);

/** Sonido del autobús, calculado en el momento: motor eléctrico, rodadura, aire, puertas, intermitente y claxon. Ninguno es una grabación. */
export class BusSound {
  readonly #context: Context;
  /** Todo lo que suena fuera de la cabina llega apagado cuando se está dentro. */
  readonly #shell: BiquadFilterNode;
  readonly #out: GainNode;
  readonly #white: AudioBuffer;
  readonly #whine: readonly OscillatorNode[];
  readonly #whineGain: GainNode;
  readonly #hum: OscillatorNode;
  readonly #humGain: GainNode;
  readonly #tyre: ReturnType<typeof drone>;
  readonly #wind: ReturnType<typeof drone>;
  #horn: { gain: GainNode; stop: () => void } | null = null;
  #parked = true;
  #braking = 0;
  #open = false;
  #tock = false;

  constructor(context: Context, out: AudioNode) {
    this.#context = context;
    this.#out = new GainNode(context, { gain: 1 });
    this.#out.connect(out);
    this.#shell = new BiquadFilterNode(context, { type: 'lowpass', frequency: 9000, Q: 0.3 });
    this.#shell.connect(this.#out);
    this.#white = noise(context, 2);
    const brown = noise(context, 4, true);
    // el inversor canta con las vueltas del motor; el zumbido grave es el de los auxiliares
    this.#whineGain = new GainNode(context, { gain: 0 });
    const soft = new BiquadFilterNode(context, { type: 'lowpass', frequency: 1500, Q: 0.4 });
    this.#whineGain.connect(soft).connect(this.#shell);
    this.#whine = ([['triangle', 0], ['sine', 7], ['triangle', -5]] as const).map(([type, detune]) => {
      const o = new OscillatorNode(context, { type, frequency: 60, detune });
      o.connect(this.#whineGain);
      o.start();
      return o;
    });
    this.#hum = new OscillatorNode(context, { type: 'sawtooth', frequency: 46 });
    this.#humGain = new GainNode(context, { gain: 0 });
    this.#hum.connect(new BiquadFilterNode(context, { type: 'lowpass', frequency: 150, Q: 0.8 })).connect(this.#humGain).connect(this.#shell);
    this.#hum.start();
    this.#tyre = drone(context, brown, 'lowpass', 300, 0.3, this.#shell);
    this.#wind = drone(context, this.#white, 'bandpass', 700, 0.4, this.#shell);
  }

  /** `near`: de 0, lejos, a 1, encima o dentro. */
  update(bus: PlayerBus, near: number, inside: boolean): void {
    const c = this.#context;
    const v = Math.abs(bus.speed);
    const power = bus.input.throttle * (bus.open ? 0 : 1);
    const regen = bus.body.force * Math.sign(bus.speed || 1) < -0.3 ? 0.5 : 0;
    glide(this.#out.gain, near, c, 0.2);
    glide(this.#shell.frequency, inside ? 2600 : 9000, c, 0.2);
    this.#whine.forEach((o, i) => glide(o.frequency, [54 + v * 26, 108 + v * 52, 162 + v * 78.6][i]!, c));
    glide(this.#whineGain.gain, Math.min(1, v / 1.2) * (0.012 + 0.05 * Math.max(power, regen)), c);
    glide(this.#hum.frequency, 44 + 5 * power + v * 0.5, c, 0.3);
    glide(this.#humGain.gain, 0.055 + 0.05 * power, c, 0.2);
    glide(this.#tyre.filter.frequency, 160 + v * 42, c);
    glide(this.#tyre.gain.gain, Math.min(0.6, (v / 14) * 0.5), c);
    glide(this.#wind.gain.gain, Math.min(0.05, (v / 22) ** 2 * 0.09), c);

    const { parked } = bus.input;
    if (parked !== this.#parked) this.hiss(parked ? 0.42 : 0.3, parked ? 0.3 : 0.2, parked ? 2400 : 3400);
    this.#parked = parked;
    if (this.#braking > 0.25 && bus.input.brake < 0.05) this.hiss(0.16, 0.1 + 0.12 * this.#braking, 3000); // el aire sale al soltar el pedal
    this.#braking = bus.input.brake < 0.05 ? 0 : Math.max(this.#braking, bus.input.brake);
    if (bus.open !== this.#open) this.#doors(bus.open);
    this.#open = bus.open;
    if (bus.tick) this.#tick();
    if (bus.bump > 0.03 && v > 0.3) this.thump(Math.min(0.55, bus.bump * 3 + v * 0.02), 62);
    if (bus.hit > 0.4) this.#crash(Math.min(1, bus.hit / 6));
  }

  #burst(seconds: number, volume: number, type: BiquadFilterType, frequency: number, q: number, attack = 0.01, at = 0): void {
    const c = this.#context;
    const source = new AudioBufferSourceNode(c, { buffer: this.#white, loop: true });
    const gain = new GainNode(c, { gain: 0 });
    const t = c.currentTime + at;
    gain.gain.setValueAtTime(0, t);
    gain.gain.linearRampToValueAtTime(volume, t + attack);
    gain.gain.exponentialRampToValueAtTime(0.0004, t + seconds);
    source.connect(new BiquadFilterNode(c, { type, frequency, Q: q })).connect(gain).connect(this.#shell);
    source.start(t, Math.random());
    source.stop(t + seconds);
  }

  hiss(seconds: number, volume: number, frequency: number): void {
    this.#burst(seconds, volume, 'highpass', frequency, 0.5, 0.012);
  }

  thump(volume: number, pitch: number, at = 0): void {
    const c = this.#context;
    const t = c.currentTime + at;
    const o = new OscillatorNode(c, { type: 'sine', frequency: pitch });
    o.frequency.setValueAtTime(pitch * 1.5, t);
    o.frequency.exponentialRampToValueAtTime(pitch * 0.6, t + 0.16);
    const gain = new GainNode(c, { gain: 0 });
    gain.gain.setValueAtTime(0, t);
    gain.gain.linearRampToValueAtTime(volume, t + 0.008);
    gain.gain.exponentialRampToValueAtTime(0.0005, t + 0.24);
    o.connect(gain).connect(this.#out);
    o.start(t);
    o.stop(t + 0.26);
  }

  #beep(frequency: number, at: number, seconds: number, volume: number): void {
    const c = this.#context;
    const t = c.currentTime + at;
    const o = new OscillatorNode(c, { type: 'sine', frequency });
    const gain = new GainNode(c, { gain: 0 });
    gain.gain.setValueAtTime(0, t);
    gain.gain.linearRampToValueAtTime(volume, t + 0.006);
    gain.gain.setValueAtTime(volume, t + seconds - 0.02);
    gain.gain.linearRampToValueAtTime(0, t + seconds);
    o.connect(gain).connect(this.#shell);
    o.start(t);
    o.stop(t + seconds);
  }

  #doors(open: boolean): void {
    if (!open) for (let i = 0; i < 4; i++) this.#beep(1180, i * 0.24, 0.12, 0.05);
    this.#burst(1.1, 0.12, 'bandpass', open ? 2100 : 1700, 0.7, 0.05, open ? 0 : 0.25);
    this.thump(0.3, 74, open ? 1.35 : 1.55);
  }

  #tick(): void {
    this.#tock = !this.#tock;
    this.#burst(0.035, 0.22, 'bandpass', this.#tock ? 2300 : 1750, 6, 0.001);
  }

  #crash(strength: number): void {
    this.thump(0.8 * strength, 58);
    this.#burst(0.5, 0.5 * strength, 'lowpass', 1300, 0.5, 0.004);
    this.#burst(0.22, 0.22 * strength, 'bandpass', 3100, 2, 0.002, 0.03);
  }

  /** Claxon de dos notas; suena mientras se mantiene. */
  horn(on: boolean): void {
    const c = this.#context;
    if (!on) {
      this.#horn?.stop();
      this.#horn = null;
      return;
    }
    if (this.#horn) return;
    const gain = new GainNode(c, { gain: 0 });
    glide(gain.gain, 0.2, c, 0.015);
    const tone = new BiquadFilterNode(c, { type: 'lowpass', frequency: 1900, Q: 1.2 });
    tone.connect(gain).connect(this.#out);
    const pair = [311, 392].map((frequency) => {
      const o = new OscillatorNode(c, { type: 'sawtooth', frequency });
      o.connect(tone);
      o.start();
      return o;
    });
    this.#horn = { gain, stop: () => (glide(gain.gain, 0, c, 0.03), pair.forEach((o) => o.stop(c.currentTime + 0.3))) };
  }
}
