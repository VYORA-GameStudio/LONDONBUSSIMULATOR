/** Algo que se puede descargar, y a qué distancias, en metros. */
export interface Streamed {
  readonly distance: number;
  /** A partir de aquí se usa. */
  readonly use: number;
  /** Margen para pedirlo antes de que haga falta. */
  readonly ahead: number;
  /** Ya está, o está de camino. */
  readonly held: boolean;
}

/** Cuánto más lejos se suelta que se pide: sin ese hueco, andar por el límite lo descargaría una y otra vez. */
const SLACK = 60;

/** Qué pedir, primero lo que más falta hace, y qué soltar. Devuelve posiciones de la lista. */
export function planStream(items: readonly Streamed[]): { load: number[]; drop: number[] } {
  const load: number[] = [];
  const drop: number[] = [];
  items.forEach(({ distance, use, ahead, held }, i) => {
    if (!held && distance < use + ahead) load.push(i);
    if (held && distance > use + ahead + SLACK) drop.push(i);
  });
  // distancia que falta para que se use: negativa si ya se echa de menos
  const missing = (i: number): number => items[i]!.distance - items[i]!.use;
  return { load: load.sort((a, b) => missing(a) - missing(b)), drop };
}
