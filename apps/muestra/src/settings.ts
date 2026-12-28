import { type QualityName, allowedQuality } from '#config';

export interface Settings {
  readonly quality: QualityName;
  /** Cuánto gira la vista al arrastrar: 1 es lo normal. */
  readonly look: number;
  readonly stats: boolean;
  /** Volumen de todo y, aparte, el de los avisos hablados: de 0 a 1. */
  readonly sound: number;
  readonly speech: number;
}

const KEY = 'lbs-ajustes';

/** Lee los ajustes guardados sin fiarse de lo que haya: lo raro vuelve a su valor normal. */
export function parseSettings(text: string | null, mobile: boolean): Settings {
  let saved: Record<string, unknown> = {};
  try {
    const value: unknown = JSON.parse(text ?? '{}');
    if (value && typeof value === 'object') saved = value as Record<string, unknown>;
  } catch {
    // ajustes estropeados: se empieza de cero
  }
  const level = (key: string, usual: number): number => (typeof saved[key] === 'number' && saved[key] >= 0 && saved[key] <= 1 ? saved[key] : usual);
  const look = Number(saved['look']);
  return {
    quality: allowedQuality(mobile, typeof saved['quality'] === 'string' ? saved['quality'] : null),
    look: look >= 0.4 && look <= 2 ? look : 1,
    stats: saved['stats'] === true,
    sound: level('sound', 0.8),
    speech: level('speech', 1),
  };
}

export function loadSettings(mobile: boolean): Settings {
  try {
    return parseSettings(localStorage.getItem(KEY), mobile);
  } catch {
    return parseSettings(null, mobile); // navegación privada o almacenamiento bloqueado
  }
}

export function saveSettings(settings: Settings): void {
  try {
    localStorage.setItem(KEY, JSON.stringify(settings));
  } catch {
    // sin sitio donde guardar: valen hasta cerrar la página
  }
}
