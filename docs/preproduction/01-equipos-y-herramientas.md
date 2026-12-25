# 1. Auditoría de equipos y herramientas

## Tu PC: pendiente

La Misión 0 se ha ejecutado en un servidor de Claude Code en la nube. **Tu ordenador no estaba conectado, así que no se ha medido ni se ha instalado nada en él.** Ningún dato de esta página describe tu PC.

Para obtenerlo hay un script de solo lectura, `tools/audit/audit-pc.ps1`, para Windows. No recoge usuario, nombre del equipo, IP ni números de serie. Su sintaxis está validada, pero todavía no se ha ejecutado en un Windows real.

1. Descarga `audit-pc.ps1` de esta rama en GitHub, en la carpeta Descargas.
2. Pulsa Inicio, escribe `PowerShell` y ábrelo.
3. Pega: `powershell -ExecutionPolicy Bypass -File "$HOME\Downloads\audit-pc.ps1"`
4. Copia el resultado en el chat. Mejor no lo subas a GitHub: el repositorio es público.

## Servidor de trabajo (medido)

| Componente | Valor |
|---|---|
| CPU | Intel Xeon a 2,1 GHz, 4 núcleos |
| RAM | 15 GiB |
| GPU | Ninguna |
| Disco | 252 GB nominales, unos 60 GB disponibles |
| Sistema | Ubuntu 24.04.5 LTS |

Sirve para programar, procesar datos, usar Blender sin ventana y hacer pruebas funcionales. **No sirve para medir FPS**: sin GPU, el navegador dibuja por CPU.

## Calidad gráfica prevista

Son hipótesis de diseño, no mediciones. Se confirman o corrigen en la Etapa 0 con tu PC.

| | Baja (referencia) | Media | Alta |
|---|---|---|---|
| Equipo tipo | Gráfica integrada, 8 GB RAM | GPU dedicada básica, 4 GB VRAM | 6 GB VRAM o más |
| Objetivo a 1080p | 30 FPS estables, escala de resolución 0,75 | 60 FPS | 60 FPS |
| Llamadas de dibujo | 250 | 500 | 900 |
| Triángulos visibles | 0,8 M | 2 M | 4 M |
| Memoria de GPU | 600 MB | 1,5 GB | 3 GB |
| Sombras | 1 cascada, 1024 | 2 cascadas, 2048 | 3 cascadas, 2048 |
| Radio de edificios con detalle | 150 m | 300 m | 500 m |

Regla: se diseña para la columna «Baja» y se añade calidad hacia arriba, nunca al revés.

## Herramientas comprobadas

| Herramienta | Versión | Licencia | Comprobación hecha |
|---|---|---|---|
| Blender | 5.2.6 LTS | GPL | Ver abajo |
| Three.js | 0.188.0 | MIT | Carga un GLB de Blender en Chromium |
| glTF-Transform | 4.5.1 | MIT | GLB de prueba: 581 → 136 KB con Meshopt |
| Node.js | 22.24 | MIT | En uso |
| Rapier | 0.21.0 | Apache-2.0 | Solo licencia y versión |
| Vite / TypeScript | 8.4.6 / 7.1.2 | MIT / Apache-2.0 | Solo licencia y versión |
| three-mesh-bvh | 0.10.1 | MIT | Solo licencia y versión |

La licencia GPL de Blender afecta al programa, no a los modelos que se crean con él.

## Blender

Se eligió la rama LTS en lugar de la 5.3, más nueva, porque un proyecto largo necesita estabilidad.

- Descargado de `download.blender.org` y verificado con el SHA-256 oficial.
- `tools/blender/install.sh` lo instala desde cero en 26 s, con versión y suma fijadas.
- `tools/blender/smoke_test.py` comprueba por Python: modelado, UV, reducción de polígonos (8.192 → 3.536 caras), retopología por vóxeles, exportación GLB con y sin Draco, reimportación y render.
- `.github/workflows/blender.yml` repite la prueba en GitHub cuando cambian esas herramientas.

La retopología automática vale para props y niveles de detalle. La carrocería del autobús exige topología construida a propósito.

El servidor es temporal: Blender se reinstala con el script en cada sesión nueva. En tu PC no hace falta instalarlo salvo que quieras abrir los `.blend` tú mismo.
