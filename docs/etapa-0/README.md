# Etapa 0 — Cimientos y mediciones

Actualizado: 24-12-2026, tras la [revisión independiente](revision-independiente.md). **Estado: abierta.**

Esto son herramientas, datos y pruebas sintéticas. **Todavía no hay mundo, autobús ni nada jugable.**

## Criterios

| Criterio | Estado | Evidencia |
|---|---|---|
| Datos del PC y presupuestos ajustados | **Pendiente** | Necesita al usuario |
| Prueba larga en el PC y elección de renderizador | **Pendiente** | Medidor v3 listo |
| Rechazo de activo sin licencia, activo pesado y dependencia prohibida | **Parcial** | Las pruebas los rechazan en GitHub, pero `main` no está protegida: el fallo avisa y no bloquea |
| LiDAR descargado y altura comprobada en edificios conocidos | **Parcial** | Descarga completa; solo dos torres contrastadas |
| Horarios de TfL en semana normal | **Pendiente** | No antes del 11 de enero de 2027 |

## Qué hay

- `packages/core`: reloj de paso fijo, aleatorio reproducible y coordenadas. Una prueba exige el mismo resultado con 30, 60 y 144 FPS simulados. Aún no hay física de autobús.
- `packages/config`: presupuestos de calidad, todavía hipotéticos.
- `pipeline/validate`: licencias, presupuestos de modelos y reglas de arquitectura.
- `pipeline/geo`: descarga y comprobación de LiDAR, Overture y TfL; alturas.
- `apps/bench`: medidor gráfico en un solo HTML.
- `.github/workflows/ci.yml`: tipos, pruebas de TypeScript y Python, validación y medidor. No descarga datos ni calcula alturas.
- `.claude/agents`: cinco perfiles; el sexto, Dirección, es la sesión principal.

## Renderizador: decisión pendiente

No se elige WebGL ni WebGPU hasta tener las mediciones del PC. Mientras tanto no se escribirá código que obligue a uno de los dos.

El medidor dibuja una calle artificial con las llamadas y triángulos de cada presupuesto. Compara ambos motores con el mismo método, declara «empate» si la diferencia no supera el 10 % ni la variación entre rondas, y en la prueba larga da diez minutos a cada uno en orden alterno.

Uso: abrir el HTML en Chrome o Edge, pulsar «1. Medir», después «2. Prueba larga» y copiar el resultado. GitHub guarda el HTML como artefacto `medidor-grafico`.

Lo que **no** demuestra:
- El rendimiento del juego. No incluye transparencias, posprocesado, animación, texturas comprimidas, varias cascadas de sombra, carga de sectores ni memoria de GPU. Un resultado justo aquí significa que el juego no cabrá.
- Nada con las cifras de este servidor o de GitHub, que dibujan por CPU.
- WebGPU en pantalla: en Chromium sin GPU falla, incluso sin Three.js. El medidor avisa y continúa con WebGL.

El navegador no revela la VRAM y puede redondear la RAM. Para eso está `tools/audit/audit-pc.ps1`.

## LiDAR

**Reproducible:** `fetch_lidar.py` calcula las teselas que tocan, reintenta errores pasajeros, comprueba cada ZIP y compara el GeoTIFF con el [manifiesto](../../pipeline/geo/manifests/lidar-piloto.json). Termina con error si falta algo. Una tesela descargada dos veces dio un ZIP distinto con el mismo GeoTIFF dentro (igual CRC), por eso la huella es del GeoTIFF.

**El servicio oficial es inestable.** En una prueba real desde un clon limpio, el servidor cortó la misma tesela cuatro veces seguidas. El script informó de 7 de 8 teselas, no guardó nada a medias y terminó con error, como debe. Completar la zona puede exigir varias ejecuciones; lo ya válido no se repite.

**Fecha:** «2022» es la versión del mosaico. Los vuelos son de **diciembre de 2017 a marzo de 2021**. En el centro de la zona se solapan los de 2017-18 y diciembre de 2020, y no consta cuál aporta cada punto. Lo construido o demolido después saldrá mal.

Zona piloto, ampliada 200 m al sur para no partir el Palacio de Westminster:

| Medida | Resultado |
|---|---|
| Teselas válidas | 8 de 8 (536 MB, fuera de Git) |
| Celdas sin dato | 0 % |
| Edificios de 30 m² o más | 439 |
| Altura **fiable**: planta ocupada y volumen coherente | 363 (**82,7 %**) |
| **Dudosa**: revisar a mano | 65 (14,8 %) |
| Sin dato | 11 (2,5 %) |
| Control negativo: fiables al mover las plantas 30 m | 34,4 % |

El 97,3 % publicado antes medía solo que hubiera dato, no que fuera correcto. El control negativo no baja a cero porque en una zona tan densa la planta movida suele caer sobre otro edificio: «fiable» significa coherente, no verificado.

| Monumento | LiDAR (máximo) | Publicado |
|---|---|---|
| Victoria Tower | 97,9 m | 98,5 m |
| Elizabeth Tower | 90,6 m | 96 m |
| St Martin-in-the-Fields | 53,4 m | 59 m |
| Nelson's Column | 14,1 m | 51,6 m |

- Sirve para descartar errores de unidades, cota o posición. No valida cornisas ni cubiertas.
- Los remates finos se pierden: los hitos se modelan con medidas publicadas.
- Donde hay altura en OSM, el tejado LiDAR queda 6 m por encima de mediana (44 edificios). Las definiciones no son iguales y no hay una tercera fuente que arbitre. Se usará el LiDAR por ser una medición homogénea.

## Horarios de TfL: limitación

Los datos descargados son del 24 de diciembre y **no sirven como horario normal**. Las líneas 24, 29 y 139 devolvieron un único horario «Daily», y la 29 era válida solo ese día. Se usan solo recorridos y paradas, que también habrá que comparar con la nueva descarga.

`fetch_tfl.py` está preparado para repetirla:
1. Se niega entre el 18 de diciembre y el 10 de enero, y a menos de siete días de un festivo inglés, según la lista oficial de gov.uk.
2. Exige horario de laborable, sábado y domingo en cada línea y sentido.
3. Si una línea falla, descarta todo. No mezcla fechas.
4. Genera el CSV de paradas para compararlo con el actual.

Primera fecha admisible: **11 de enero de 2027**. Que TfL publique entonces horarios normales no está garantizado; si no, el script lo dirá. Obras y desvíos no se detectan y hay que revisarlos a mano.
