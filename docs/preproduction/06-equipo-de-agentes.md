# 6. Organización de agentes

Tus 14 especialidades se mantienen como responsabilidades, pero no como 14 agentes simultáneos. Cada agente nuevo relee el proyecto y consume cuota. Se agrupan en **seis perfiles, con dos trabajando a la vez como norma y tres como máximo**.

| Perfil | Responsabilidades | Carpetas propias |
|---|---|---|
| **Dirección** (sesión principal) | 1 Arquitectura, integración | `packages/core`, `apps/game`, `docs` |
| **Mundo** | 2 Cartografía, 3 Carreteras | `pipeline/geo`, `packages/world`, `packages/roads` |
| **Arte 3D** | 4 Edificios, 5 Blender, 6 Autobuses | `pipeline/blender`, `assets-src` |
| **Simulación** | 7 Física, 8 Tráfico, 9 Peatones, 10 Líneas | `physics`, `vehicles`, `traffic`, `people`, `service` |
| **Presentación** | 11 Luz y clima, 12 Interfaz, 13 Sonido | `render`, `environment`, `ui`, `audio` |
| **QA** | 14 Optimización y pruebas | `pipeline/validate`, pruebas; el resto, solo lectura |

## Qué puede ir en paralelo

| En paralelo | Con coordinación | En serie |
|---|---|---|
| Autobús en Blender y datos geográficos | Carreteras con tráfico: comparten el grafo | Cambios en contratos de `core` |
| Hitos distintos | Física con vehículo: comparten ejes y pivotes | Actualizar Three.js |
| Sonido e interfaz | Clima con física: comparten adherencia | Integrar en `main` |
| Escribir pruebas y revisar licencias | Pasajeros con puertas del autobús | Presupuestos de rendimiento |

## Reglas

1. Un fichero tiene un solo dueño a la vez. Cada agente trabaja en su rama y su copia aislada.
2. Primero se acuerda el contrato entre módulos y después se programa cada lado.
3. Cada encargo indica objetivo, carpetas permitidas, pruebas y condición de cierre.
4. Los `.blend` no se pueden fusionar: nunca los editan dos agentes.
5. QA revisa trabajo ajeno, no el propio.
6. Todo pasa por propuesta de cambio y **tu aprobación**. Sin integración automática.
7. Una tarea que cabe en una sesión no se delega.

Los perfiles se crearán como ficheros de Claude Code al empezar la Etapa 0, si apruebas este reparto.
