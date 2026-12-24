/**
 * Coordenadas del mundo. Datos en British National Grid (EPSG:27700); escena en metros
 * alrededor de un origen local, con X = este, Y = arriba, Z = sur (convenio de Three.js).
 */
export const ORIGIN = { easting: 530_000, northing: 180_000 } as const;
export const SECTOR_SIZE = 256;

export interface LocalPoint {
  readonly x: number;
  readonly z: number;
}

export function bngToLocal(easting: number, northing: number): LocalPoint {
  return { x: easting - ORIGIN.easting, z: ORIGIN.northing - northing };
}

export function localToBng(p: LocalPoint): { easting: number; northing: number } {
  return { easting: p.x + ORIGIN.easting, northing: ORIGIN.northing - p.z };
}

export interface SectorId {
  readonly i: number;
  readonly j: number;
}

export function sectorAt(p: LocalPoint): SectorId {
  return { i: Math.floor(p.x / SECTOR_SIZE), j: Math.floor(p.z / SECTOR_SIZE) };
}
