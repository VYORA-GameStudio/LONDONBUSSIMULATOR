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

const [STEP, LOWEST] = [0.15, 0.55];

/**
 * Resolución del móvil según los FPS medidos. Geometría, texturas y sombras siguen en calidad media.
 *
 * Baja si no llega a 52 y solo se mantiene ahí si de verdad ayuda: con el ahorro de batería el teléfono limita
 * los FPS y perder nitidez no serviría de nada. Sube con cuatro medidas buenas seguidas, y no repite una subida fallida.
 */
export class ResolutionGovernor {
  scale = 1;
  #ceiling = 1;
  #before = 0;
  #good = 0;
  #raised = false;
  #useless = false;
  #bad = 0;
  #forgiven = 0;

  /** Devuelve `true` si la escala ha cambiado. */
  measure(fps: number): boolean {
    const old = this.scale;
    this.#bad = fps < 52 ? this.#bad + 1 : 0; // un tirón suelto no cuenta: cada cambio de tamaño se nota
    if (this.#before && fps < this.#before * 1.08) {
      this.scale = Math.min(this.#ceiling, this.scale + STEP);
      this.#useless = true;
    } else if (this.#bad > 1 && !this.#useless) {
      if (this.#raised) this.#ceiling = this.scale - STEP;
      this.scale = Math.max(LOWEST, this.scale - STEP);
      this.#raised = false;
      this.#good = 0;
    } else if (fps > 57) {
      if (this.#useless && this.#forgiven++ < 2) this.#useless = false;
      if (++this.#good >= 4 && this.scale < this.#ceiling) {
        this.scale = Math.min(this.#ceiling, this.scale + STEP);
        this.#raised = true;
        this.#good = 0;
      } else if (this.#good >= 4) this.#raised = false;
    } else this.#good = 0;
    this.scale = Math.round(this.scale * 100) / 100;
    this.#before = this.scale < old ? fps : 0;
    return this.scale !== old;
  }
}
