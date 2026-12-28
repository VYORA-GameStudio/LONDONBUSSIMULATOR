import type { SectorData } from '#core';
import { Ambience } from './ambience.ts';
import type { PlayerBus } from './drive.ts';
import { BusSound, glide } from './sound.ts';
import { Voice } from './voice.ts';

let context: AudioContext | null = null;

/** Hay que llamarlo desde un toque: los navegadores no dejan sonar nada antes. */
export function wake(): void {
  try {
    context ??= new AudioContext({ latencyHint: 'interactive' });
    void context.resume();
  } catch {
    context = null; // sin sonido se juega igual
  }
}

/** Todo lo que suena. Sin permiso o sin tarjeta de sonido, no hace nada. */
export class Audio {
  readonly bus: BusSound | null = null;
  readonly voice: Voice | null = null;
  readonly #ambience: Ambience | null = null;
  readonly #master: GainNode | null = null;
  readonly #speech: GainNode | null = null;
  #volume = 1;

  constructor(sector: SectorData) {
    if (!context) return;
    const limit = new DynamicsCompressorNode(context, { threshold: -14, ratio: 5, attack: 0.004, release: 0.2 });
    this.#master = new GainNode(context, { gain: 0 });
    this.#speech = new GainNode(context, { gain: 1 });
    this.#master.connect(limit).connect(context.destination);
    this.#speech.connect(this.#master);
    this.bus = new BusSound(context, this.#master);
    this.voice = new Voice(context, this.#speech);
    this.#ambience = new Ambience(context, this.#master, sector);
  }

  update(time: number, bus: PlayerBus, x: number, z: number, inside: boolean): void {
    const { position } = bus.root;
    const far = Math.hypot(position.x - x, position.z - z);
    this.bus?.update(bus, inside ? 1 : 1 / (1 + (far / 9) ** 1.7), inside);
    this.#ambience?.update(time, x, z, inside);
  }

  volume(all: number, speech: number): void {
    this.#volume = all;
    if (context && this.#master && this.#speech) glide(this.#master.gain, all, context), glide(this.#speech.gain, speech * 1.15, context);
  }

  pause(): void {
    if (context && this.#master) glide(this.#master.gain, 0, context, 0.05);
    this.bus?.horn(false);
    setTimeout(() => this.#paused && void context?.suspend(), 250);
    this.#paused = true;
  }
  #paused = false;

  resume(): void {
    this.#paused = false;
    void context?.resume();
    if (context && this.#master) glide(this.#master.gain, this.#volume, context, 0.2);
  }
}
