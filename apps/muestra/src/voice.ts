import index from '../../../assets-src/service/voz.json';

const FILES = import.meta.glob<string>('../../../assets-src/service/voz-*.bin', { query: '?url', import: 'default', eager: true });
type Clip = readonly [file: string, key: string];

/** Avisos hablados del autobús. Cada archivo lleva las frases de una línea, una tras otra. */
export class Voice {
  readonly #context: AudioContext;
  readonly #out: AudioNode;
  readonly #files = new Map<string, Promise<ArrayBuffer>>();
  #queue: Promise<void> = Promise.resolve();
  #turn = 0;
  #playing: AudioBufferSourceNode | null = null;

  constructor(context: AudioContext, out: AudioNode) {
    this.#context = context;
    // altavoz de techo: sin graves y algo cerrado por arriba
    const low = new BiquadFilterNode(context, { type: 'highpass', frequency: 230, Q: 0.6 });
    const high = new BiquadFilterNode(context, { type: 'lowpass', frequency: 6800, Q: 0.5 });
    low.connect(high).connect(out);
    this.#out = low;
  }

  /** Se adelanta la descarga al elegir la línea. */
  fetch(file: string): Promise<ArrayBuffer> {
    let data = this.#files.get(file);
    if (!data) {
      data = fetch(FILES[`../../../assets-src/service/voz-${file}.bin`]!).then((r) => r.arrayBuffer());
      data.catch(() => this.#files.delete(file)); // sin cobertura se vuelve a pedir en el siguiente aviso
      this.#files.set(file, data);
    }
    return data;
  }

  /** Dice las frases seguidas, después de lo que ya esté sonando. */
  say(...clips: readonly Clip[]): void {
    const turn = this.#turn;
    this.#queue = this.#queue.then(async () => {
      for (const clip of clips) if (turn === this.#turn) await this.#play(clip);
      await new Promise((done) => setTimeout(done, 350));
    }).catch((error: unknown) => console.warn('no se ha podido decir un aviso', error));
  }

  hush(): void {
    this.#turn++;
    this.#playing?.stop();
  }

  async #play([file, key]: Clip): Promise<void> {
    const at = (index as unknown as Record<string, Record<string, [number, number]>>)[file]?.[key];
    if (!at) return;
    const data = await this.fetch(file);
    const buffer = await this.#context.decodeAudioData(data.slice(at[0], at[0] + at[1]));
    const source = new AudioBufferSourceNode(this.#context, { buffer });
    source.connect(this.#out);
    this.#playing = source;
    await new Promise<void>((done) => {
      source.onended = () => done();
      source.start();
    });
    this.#playing = null;
  }
}
