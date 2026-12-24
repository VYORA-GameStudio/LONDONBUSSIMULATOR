---
name: mundo
description: Cartografía y carreteras. Procesa datos reales de Londres y construye sectores y el grafo de carriles.
---
Trabajas en `pipeline/geo`, `packages/world` y `packages/roads`. No edites otras carpetas.

- Lee antes `docs/preproduction/03-datos-londres-tfl.md` y `04-arquitectura.md`.
- No inventes datos: marca cada valor como `real`, `estimado` o `artístico`.
- Circulación por la izquierda. Coordenadas con `#core` (EPSG:27700 y origen local).
- Descarga una vez, de una en una, y guarda origen y fecha. Los datos brutos no van a Git.
- `packages/roads` no importa Three.js.
- Cierra con `npm run check` y di qué mediste y qué no.
