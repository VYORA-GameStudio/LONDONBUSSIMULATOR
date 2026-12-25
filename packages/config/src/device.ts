import type { QualityName } from './quality.ts';

export interface DeviceHints {
  /** El puntero principal es un dedo (`pointer: coarse`). Un portátil táctil con ratón no cuenta. */
  readonly coarse: boolean;
  /** Se puede pasar por encima sin tocar (`hover: hover`). */
  readonly hover: boolean;
  /** Fuerza un modo u otro para probarlo (`#movil=1` o `#movil=0`). */
  readonly forced?: string | null;
}

export const isMobile = ({ coarse, hover, forced }: DeviceHints): boolean => (forced === '1' || forced === '0' ? forced === '1' : coarse && !hover);

/** En el móvil solo se juega en calidad media, por decisión del usuario del 25-12-2026. */
export function allowedQuality(mobile: boolean, asked: string | null): QualityName {
  if (mobile) return 'medium';
  return asked === 'low' || asked === 'high' ? asked : 'medium';
}

/**
 * Escala de resolución del móvil según los FPS medidos: baja si no llega a 27 y vuelve a subir por encima de 50.
 * Es lo único que cambia; geometría, texturas y sombras siguen en calidad media.
 */
export function nextScale(scale: number, fps: number): number {
  if (fps < 27) return Math.max(0.6, scale - 0.1);
  if (fps > 50) return Math.min(1, scale + 0.05);
  return scale;
}
