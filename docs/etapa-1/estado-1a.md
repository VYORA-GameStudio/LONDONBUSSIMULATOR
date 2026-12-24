# Etapa 1A — Estado

**Abierta.** Compila y pasa las pruebas, pero eso no la cierra: falta tu evaluación visual y la medición en tu PC.

## Qué hay

| Elemento | Estado |
|---|---|
| Government Offices Great George Street, fachada a Parliament Street | Modelada en dos niveles de detalle, pendiente de tu aprobación |
| Elizabeth Tower | Modelada, con las agujas en hora de Londres; falta contrastar el ornamento con fotos |
| Calzada, bordillos, aceras, marcas, farolas, semáforos, vallas, bolardos y árboles | Modelados |
| Resto de edificios | **Volúmenes grises sin construir**, con planta real. Se ocultan con un botón |
| Autobús | En construcción |

## Qué es real y qué no

El sector lleva el origen de cada elemento. Reales: plantas, posición del mobiliario y árboles, vallas, isletas y pasos. **Estimados:** anchura y número de carriles, marcas viales, colocación de semáforos y sus tiempos, y parte de las alturas.

No hay logotipos de TfL: las paradas usan una placa neutra.

## Criterios

| N.º | Estado |
|---|---|
| 1, 2 | Pendientes de ti |
| 3 | Cumplido en lo modelado; quedan frentes por construir |
| 4 | **Sin medir.** El servidor no tiene GPU y no permite afirmar nada sobre FPS |
| 5 | Pendiente del autobús |
| 6 | La prueba simula diez minutos por sentido: por la izquierda, sin pisar aceras y respetando semáforos. Falta el vídeo con el autobús |
| 7, 9 | Automáticos y en verde |
| 8 | En verde |

## Probado sin GPU

Las diez vistas se dibujan en WebGL sin errores, con entre 0,6 y 1,8 millones de triángulos y menos de 400 llamadas. La vista 3 da la misma imagen en WebGPU. El motor sigue sin decidir.
