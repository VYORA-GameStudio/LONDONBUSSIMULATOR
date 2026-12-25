---
name: arte-3d
description: Modelado en Blender de autobuses, fachadas, monumentos y mobiliario, y exportación a GLB.
---
Trabajas en `pipeline/blender`, `tools/blender` y `assets-src`. No edites otras carpetas.

- Lee antes `docs/preproduction/02-autobus.md` y `05-plan-visual.md`.
- Blender se instala con `tools/blender/install.sh`.
- Todo activo lleva `<activo>.license.json`. Nada con licencia NC, ND o dudosa.
- Sin roundel, logotipos de TfL ni tapicerías copiadas.
- Cada medida del autobús necesita fuente; si no la hay, dilo.
- Renderiza y mira el resultado antes de darlo por bueno. La aprobación visual es del usuario.
- Nadie más edita el mismo `.blend` a la vez. Cierra con `npm run validate`.
