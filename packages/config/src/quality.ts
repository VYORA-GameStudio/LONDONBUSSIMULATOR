/**
 * Presupuestos por calidad. HIPÓTESIS de la preproducción: se ajustarán con las mediciones
 * del PC de referencia (docs/etapa-0/).
 */
export interface QualityPreset {
  readonly targetFps: number;
  readonly renderScale: number;
  readonly drawCalls: number;
  readonly triangles: number;
  readonly gpuMemoryMB: number;
  readonly shadowCascades: number;
  readonly shadowMapSize: number;
  readonly buildingDetailRadius: number;
}

export type QualityName = 'low' | 'medium' | 'high';

export const QUALITY: Readonly<Record<QualityName, QualityPreset>> = {
  low: { targetFps: 30, renderScale: 0.75, drawCalls: 250, triangles: 800_000, gpuMemoryMB: 600, shadowCascades: 1, shadowMapSize: 1024, buildingDetailRadius: 150 },
  medium: { targetFps: 60, renderScale: 1, drawCalls: 500, triangles: 2_000_000, gpuMemoryMB: 1500, shadowCascades: 2, shadowMapSize: 2048, buildingDetailRadius: 300 },
  high: { targetFps: 60, renderScale: 1, drawCalls: 900, triangles: 4_000_000, gpuMemoryMB: 3000, shadowCascades: 3, shadowMapSize: 2048, buildingDetailRadius: 500 },
};
