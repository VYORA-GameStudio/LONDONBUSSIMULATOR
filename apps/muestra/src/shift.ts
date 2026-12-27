import raw from '../../../assets-src/service/lines.json';
import { type Call, type Service, Trip } from '#service';
import type { Audio } from './audio.ts';
import { drawBlinds } from './blinds.ts';
import type { PlayerBus } from './drive.ts';

export const SERVICES = (raw as unknown as { services: readonly Service[] }).services;
export const LINES = [...new Set(SERVICES.map((s) => s.line))].sort((a, b) => Number(a) - Number(b));

/** Turno del conductor: su sesión, su línea y los avisos que tocan. */
export class Shift {
  driver: string | null = null;
  service: Service | null = null;
  trip: Trip | null = null;
  onchange: () => void = () => undefined;
  onsay: (text: string) => void = () => undefined;
  readonly #bus: PlayerBus;
  readonly #audio: Audio;
  #welcomed = false;

  constructor(bus: PlayerBus, audio: Audio) {
    this.#bus = bus;
    this.#audio = audio;
    bus.model.show(drawBlinds(null));
  }

  #door(): [number, number] {
    return this.#bus.body.at(-1.26, 7.75);
  }

  login(driver: string): void {
    this.driver = driver;
    this.onchange();
  }

  /** Empieza una línea. Si no cruza la zona, solo cambian los rótulos. */
  start(service: Service): void {
    this.service = service;
    this.trip = service.path ? new Trip(service, ...this.#door()) : null;
    this.#welcomed = false;
    this.#bus.model.show(drawBlinds(service));
    this.#audio.voice?.hush();
    void this.#audio.voice?.fetch(service.line).catch(() => undefined);
    this.#audio.voice?.say([service.line, `hacia-${service.way}`]);
    this.onchange();
  }

  /** Cierra la sesión: fuera de servicio. */
  stop(): void {
    this.driver = this.service = this.trip = null;
    this.#audio.voice?.hush();
    this.#bus.model.show(drawBlinds(null));
    this.onchange();
  }

  /** Tras recolocar el autobús, la ruta se retoma desde donde esté. */
  again(): void {
    if (this.service?.path) this.trip = new Trip(this.service, ...this.#door());
    this.onchange();
  }

  update(): void {
    const { trip, service } = this;
    if (!trip || !service) return;
    for (const call of trip.update(...this.#door(), this.#bus.open && this.#bus.doors > 0.5)) this.#announce(call, service);
  }

  #announce(call: Call, { line, way }: Service): void {
    const voice = this.#audio.voice;
    if (call.kind === 'siguiente') {
      const last = call.last ? ([['comun', 'final']] as const) : [];
      voice?.say(['comun', 'siguiente'], [line, call.stop], ...last);
    } else if (call.kind === 'llegada') {
      if (!this.#welcomed || !call.last) voice?.say([line, `hacia-${way}`]);
      this.#welcomed = true;
      this.onsay(call.last ? 'Última parada: fin de la línea.' : 'Parada hecha. Cierra las puertas para seguir.');
    } else this.onsay('La línea sigue más allá de lo que hay modelado: hasta aquí llega el recorrido por ahora.');
    this.onchange();
  }
}
