import type { Phase } from '#core';

/** Ciclo sencillo de los semáforos; las fases reales no son públicas. */
export type Light = 'verde' | 'ámbar' | 'rojo' | 'rojo y ámbar';

export function lightAt(crossing: number, time: number, phase?: Phase): Light {
  const clock = time + crossing * 11;
  const t = clock % 44;
  // la calle lateral sale en un ciclo sí y otro no; en el otro, todo rojo y cruzan los peatones
  const side = Math.floor(clock / 44) % 2 === 0;
  if (phase === 'side') return !side || t < 31 || t >= 41 ? 'rojo' : t < 33 ? 'rojo y ámbar' : t < 38 ? 'verde' : 'ámbar';
  if (phase === 'walk-side') return t < 24 ? 'verde' : 'rojo';
  if (phase) return t >= 32 && t < 38 && (phase === 'walk' || !side) ? 'verde' : 'rojo';
  if (t < 27) return 'verde';
  if (t < 30) return 'ámbar';
  return t < 42 ? 'rojo' : 'rojo y ámbar';
}
