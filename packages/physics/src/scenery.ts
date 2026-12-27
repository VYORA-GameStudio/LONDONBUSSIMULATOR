import { contains, type SectorData, type Terrain } from '#core';
import type { Ground } from './bus.ts';
import { Obstacles } from './obstacles.ts';

/** Radio de lo que tiene pie. Los semáforos y las paradas del mapa son puntos sobre la calzada: los postes que se ven están en `signals`. */
const POSTS: Readonly<Record<string, number>> = { arbol: 0.28, farola: 0.16, delfin: 0.35, banco: 0.45 };

/** Muros, verjas, edificios y postes de un sector. `boxes`: cajas de los monumentos, [x0, z0, x1, z1]. */
export function obstaclesOf(sector: SectorData, boxes: readonly (readonly [number, number, number, number])[] = []): Obstacles {
  const out = new Obstacles();
  for (const outline of [...sector.solids, ...sector.buildings.map((b) => b.outline)]) out.line(outline, true);
  for (const { line } of sector.barriers) out.line(line);
  for (const { outline, fence } of sector.islands) if (fence) out.line(outline, true);
  for (const { kind, at } of sector.props) if (POSTS[kind]) out.post(at[0], at[1], POSTS[kind]);
  for (const { at } of sector.signals) out.post(at[0], at[1], 0.12);
  for (const [x0, z0, x1, z1] of boxes) out.line([[x0, z0], [x1, z0], [x1, z1], [x0, z1]], true);
  return out;
}

/** Suelo de un sector: el autobús pisa calles y puentes, no pasarelas, y no sale de lo modelado ni entra en el agua. */
export function groundOf(sector: SectorData, terrain: Terrain): Ground {
  const [x0, z0, x1, z1] = sector.bounds;
  return {
    height: (x, z) => terrain.height(x, z, -100), // los tableros quedan siempre por encima: se pasa por debajo
    forbidden: (x, z) => x < x0 + 1 || z < z0 + 1 || x > x1 - 1 || z > z1 - 1 || !contains(sector.outline, x, z) || terrain.onWater(x, z, -100),
  };
}
