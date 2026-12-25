/** Reloj de paso fijo: la simulación avanza igual a cualquier frecuencia de imagen. */
export interface FixedClockOptions {
  /** Duración de un paso, en segundos. */
  readonly step: number;
  /** Pasos máximos por fotograma; el tiempo sobrante se descarta (evita la espiral de retraso). */
  readonly maxSteps: number;
}

export class FixedClock {
  readonly step: number;
  readonly maxSteps: number;
  #accumulator = 0;
  #ticks = 0;
  #dropped = 0;

  constructor({ step, maxSteps }: FixedClockOptions) {
    if (!(step > 0) || !Number.isInteger(maxSteps) || maxSteps < 1) {
      throw new RangeError('FixedClock: step debe ser > 0 y maxSteps un entero >= 1');
    }
    this.step = step;
    this.maxSteps = maxSteps;
  }

  /** Avanza `elapsed` segundos reales. Devuelve la fracción [0, 1) para interpolar el dibujo. */
  advance(elapsed: number, simulate: (step: number, tick: number) => void): number {
    if (elapsed > 0 && Number.isFinite(elapsed)) this.#accumulator += elapsed;
    // Tolerancia relativa: sumar 1/144 muchas veces no debe perder un paso por redondeo.
    const epsilon = this.step * 1e-9;
    let steps = 0;
    while (this.#accumulator + epsilon >= this.step && steps < this.maxSteps) {
      simulate(this.step, this.#ticks++);
      this.#accumulator = Math.max(0, this.#accumulator - this.step);
      steps++;
    }
    if (this.#accumulator + epsilon >= this.step) {
      const extra = Math.floor((this.#accumulator + epsilon) / this.step) * this.step;
      this.#dropped += extra;
      this.#accumulator = Math.max(0, this.#accumulator - extra);
    }
    return Math.min(this.#accumulator / this.step, 1 - Number.EPSILON);
  }

  get ticks(): number {
    return this.#ticks;
  }

  /** Segundos descartados por no llegar a tiempo. */
  get dropped(): number {
    return this.#dropped;
  }
}
