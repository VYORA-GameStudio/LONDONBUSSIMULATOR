import { type SectorData, contains, type Point2 } from '#core';
import { drone, glide, noise } from './sound.ts';

/** Hora de Londres, con decimales. */
export function londonTime(now = new Date()): { hour: number; minute: number; second: number } {
  const parts = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/London', hour: 'numeric', minute: 'numeric', second: 'numeric', hourCycle: 'h23' }).formatToParts(now).map((q) => [q.type, Number(q.value)]));
  return { hour: parts['hour']!, minute: parts['minute']!, second: parts['second']! };
}

const bell = (x: number, a: number, b: number, soft: number): number => 1 / (1 + Math.exp(-(x - a) / soft)) - 1 / (1 + Math.exp(-(x - b) / soft));

/** Cuánto suena cada cosa a cada hora, de 0 a 1: el rumor de la ciudad baja de noche y los pájaros cantan sobre todo al amanecer. Repartos estimados. */
export function mix(hour: number): { city: number; birds: number; night: number } {
  const day = bell(hour, 6.2, 21.5, 0.8);
  const rush = bell(hour, 7.5, 9.5, 0.4) + bell(hour, 16.5, 19, 0.4);
  return { city: Math.min(1, 0.28 + 0.5 * day + 0.22 * rush), birds: Math.min(1, 0.5 * day + 0.6 * bell(hour, 5, 8.5, 0.5)), night: 1 - day };
}

/** Las cinco frases de los cuartos de Westminster, por su orden tradicional (Sol♯4, Fa♯4, Mi4 y Si3). */
const NOTES = { G: 415.3, F: 369.99, E: 329.63, B: 246.94 } as const;
const PHRASES = ['GFEB', 'EGFB', 'EFGE', 'GEFB', 'BFGE'] as const;
/** Qué frases suenan en cada cuarto. */
export const QUARTERS = [[1, 2, 3, 4], [0], [1, 2], [3, 4, 0]] as const;
/** Big Ben da un Mi grave. */
const HOUR_BELL = 164.81;

/** Golpes que tocan en ese minuto: segundos desde que empieza, y nota. */
export function chimes(hour: number, minute: number): { at: number; pitch: number; hour: boolean }[] {
  if (minute % 15) return [];
  const strokes: { at: number; pitch: number; hour: boolean }[] = [];
  let at = 0;
  for (const i of QUARTERS[minute / 15]!) {
    for (const note of PHRASES[i]!) strokes.push({ at, pitch: NOTES[note as keyof typeof NOTES], hour: false }), (at += 1.15);
    at += 1.1;
  }
  if (minute === 0) {
    at += 3;
    for (let i = 0; i < (hour % 12 || 12); i++) strokes.push({ at: at + i * 4.2, pitch: HOUR_BELL, hour: true });
  }
  return strokes;
}

/** Parciales de una campana: proporción, volumen y cuánto dura cada uno. */
const PARTIALS = [[0.5, 0.45, 1], [1, 0.6, 0.72], [1.2, 0.42, 0.55], [1.5, 0.16, 0.4], [2, 0.5, 0.36], [2.55, 0.12, 0.2], [3.02, 0.14, 0.14], [4.1, 0.08, 0.08]] as const;
const reach = (outline: readonly Point2[], x: number, z: number): number => {
  if (contains(outline, x, z)) return 0;
  let best = Infinity;
  outline.forEach((a, i) => {
    const b = outline[(i + 1) % outline.length]!;
    const [dx, dz] = [b[0] - a[0], b[1] - a[1]];
    const t = Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz || 1)));
    best = Math.min(best, Math.hypot(a[0] + t * dx - x, a[1] + t * dz - z));
  });
  return best;
};

/** Ambiente de la calle según la hora de Londres y el sitio: ciudad, viento, pájaros, río, fuentes y las campanas del Big Ben. */
export class Ambience {
  readonly #context: AudioContext;
  readonly #out: GainNode;
  readonly #shell: BiquadFilterNode;
  readonly #bells: GainNode;
  readonly #city: ReturnType<typeof drone>;
  readonly #wind: ReturnType<typeof drone>;
  readonly #river: ReturnType<typeof drone>;
  readonly #fountain: ReturnType<typeof drone>;
  readonly #water: readonly (readonly Point2[])[];
  readonly #greens: readonly (readonly Point2[])[];
  readonly #tower: Point2;
  readonly #square: Point2;
  #next = 0;
  #bird = 0;
  #green = 0;
  #rung = '';

  constructor(context: AudioContext, out: AudioNode, sector: SectorData) {
    this.#context = context;
    this.#out = new GainNode(context, { gain: 1 });
    this.#shell = new BiquadFilterNode(context, { type: 'lowpass', frequency: 12_000, Q: 0.2 });
    this.#shell.connect(this.#out).connect(out);
    this.#bells = new GainNode(context, { gain: 0 });
    this.#bells.connect(this.#shell);
    const [white, brown] = [noise(context, 3), noise(context, 5, true)];
    this.#city = drone(context, brown, 'lowpass', 190, 0.4, this.#shell);
    this.#wind = drone(context, white, 'bandpass', 420, 0.8, this.#shell);
    this.#river = drone(context, brown, 'bandpass', 520, 0.6, this.#shell);
    this.#fountain = drone(context, white, 'bandpass', 1700, 0.35, this.#shell);
    this.#water = sector.water.map((w) => w.outline);
    this.#greens = sector.greens.map((g) => g.outline);
    const at = (id: string): Point2 => sector.landmarks.find((m) => m.id === id)!.at;
    this.#tower = at('elizabeth-tower');
    this.#square = at('trafalgar-square');
  }

  /** `time` en segundos; `inside`: dentro del autobús. */
  update(time: number, x: number, z: number, inside: boolean): void {
    const c = this.#context;
    if (time >= this.#bird) this.#sing(time);
    if (time < this.#next) return;
    this.#next = time + 0.5; // el sitio y la hora cambian despacio
    const { hour, minute, second } = londonTime();
    const level = mix(hour + minute / 60);
    const water = Math.min(...this.#water.map((w) => reach(w, x, z)));
    this.#green = Math.max(0, 1 - Math.min(...this.#greens.map((g) => reach(g, x, z))) / 60) * level.birds;
    const jets = Math.hypot(this.#square[0] - x, this.#square[1] - z);
    glide(this.#shell.frequency, inside ? 1100 : 12_000, c, 0.3);
    glide(this.#out.gain, inside ? 0.55 : 1, c, 0.3);
    glide(this.#city.gain.gain, 0.42 * level.city, c, 1);
    glide(this.#wind.gain.gain, 0.016 + 0.012 * Math.sin(time * 0.21) + 0.008 * Math.sin(time * 0.57) + 0.01 * level.night, c, 1);
    glide(this.#wind.filter.frequency, 400 + 120 * Math.sin(time * 0.33), c, 1);
    glide(this.#river.gain.gain, 0.3 * Math.max(0, 1 - water / 70) ** 2 * (0.7 + 0.3 * Math.sin(time * 0.9)), c, 0.8);
    glide(this.#fountain.gain.gain, 0.09 * Math.max(0, 1 - jets / 95) ** 2, c, 0.8);
    const far = Math.hypot(this.#tower[0] - x, this.#tower[1] - z);
    glide(this.#bells.gain, 0.5 / (1 + (far / 160) ** 1.6), c, 0.4);
    const key = `${hour}:${minute}`;
    if (key === this.#rung || minute % 15) return;
    this.#rung = key;
    // al entrar a mitad del toque, se oye lo que queda
    for (const stroke of chimes(hour, minute)) if (stroke.at >= second) this.#ring(stroke.pitch, stroke.at - second, stroke.hour ? 14 : 6, stroke.hour ? 0.8 : 0.42);
  }

  #ring(pitch: number, delay: number, seconds: number, volume: number): void {
    const c = this.#context;
    const t = c.currentTime + delay;
    for (const [ratio, level, last] of PARTIALS) {
      const o = new OscillatorNode(c, { frequency: pitch * ratio, detune: (Math.random() - 0.5) * 4 });
      const gain = new GainNode(c, { gain: 0 });
      gain.gain.setValueAtTime(0, t);
      gain.gain.linearRampToValueAtTime(volume * level, t + 0.006);
      gain.gain.exponentialRampToValueAtTime(0.0003, t + seconds * last);
      o.connect(gain).connect(this.#bells);
      o.start(t);
      o.stop(t + seconds * last);
    }
  }

  /** Un pájaro cualquiera: unos cuantos silbidos cortos. */
  #sing(time: number): void {
    const c = this.#context;
    this.#bird = time + 0.8 + Math.random() * (this.#green > 0.3 ? 2.6 : 7);
    if (this.#green < 0.04) return;
    const pan = new StereoPannerNode(c, { pan: Math.random() * 1.6 - 0.8 });
    const gain = new GainNode(c, { gain: 0 });
    gain.connect(pan).connect(this.#shell);
    const base = 2300 + Math.random() * 2400;
    const o = new OscillatorNode(c, { frequency: base });
    o.connect(gain);
    let t = c.currentTime + 0.02;
    o.start(t);
    const [notes, volume] = [2 + Math.floor(Math.random() * 6), 0.022 * this.#green * (0.4 + Math.random() * 0.6)];
    for (let i = 0; i < notes; i++) {
      const [length, bend] = [0.05 + Math.random() * 0.1, 0.8 + Math.random() * 0.5];
      o.frequency.setValueAtTime(base * (0.85 + Math.random() * 0.3), t);
      o.frequency.exponentialRampToValueAtTime(base * bend, t + length);
      gain.gain.setValueAtTime(0, t);
      gain.gain.linearRampToValueAtTime(volume, t + 0.012);
      gain.gain.linearRampToValueAtTime(0, t + length);
      t += length + 0.03 + Math.random() * 0.08;
    }
    o.stop(t);
  }
}
