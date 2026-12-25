# Etapa 1A — Estado

**Abierta.** Compila y pasa las pruebas, pero eso no la cierra: falta tu evaluación visual y la medición en tu PC.

## Qué hay

| Elemento | Estado |
|---|---|
| Government Offices Great George Street, fachada a Parliament Street | Modelada en dos niveles de detalle, pendiente de tu aprobación |
| Elizabeth Tower | Modelada, con las agujas en hora de Londres; falta contrastar el ornamento con fotos |
| Calzada, bordillos, aceras, marcas, farolas, semáforos, vallas, bolardos y árboles | Modelados |
| Foreign Office, con el arco de King Charles Street | Modelado en dos niveles, pendiente de tu aprobación |
| Cabinet Office, 23 vanos a Whitehall | Modelada en dos niveles, pendiente de tu aprobación |
| Acera este: números 34 a 54, 85, Richmond Terrace y Richmond House | Diecisiete frentes distintos en dos niveles, pendientes de tu aprobación. Qué es estimado: [referencias.md](referencias.md) |
| Resto de edificios y partes traseras | **Volúmenes grises sin construir**, con planta real. Incluye el Ministerio de Defensa. Se ocultan con un botón |
| Autobús New Routemaster | Exterior propio en dos niveles de detalle, **aprobado por ti el 25-12-2026**. Circula guiado, para en su parada y abre puertas. Interior provisional. Detalle en [autobus.md](autobus.md) |

## Qué es real y qué no

El sector lleva el origen de cada elemento. Reales: plantas, posición del mobiliario y árboles, vallas, isletas y pasos. **Estimados:** anchura y número de carriles, marcas viales, colocación de semáforos y sus tiempos, y parte de las alturas.

No hay logotipos de TfL: las paradas usan una placa neutra.

## Criterios

| N.º | Estado |
|---|---|
| 1, 2 | Pendientes de ti |
| 3 | Cumplido en los frentes de Parliament Street; la composición de cinco piezas es estimada por falta de fotos |
| 4 | **Sin medir.** El servidor no tiene GPU y no permite afirmar nada sobre FPS |
| 5 | Cumplido: error máximo de 1,7 mm en las cotas oficiales comprobadas |
| 6 | La prueba simula diez minutos por sentido: por la izquierda, sin pisar aceras y respetando semáforos. En la muestra, cada rueda queda a menos de 1 cm del asfalto en los instantes probados. Falta el vídeo |
| 7, 9 | Automáticos y en verde |
| 8 | En verde |

## Probado sin GPU

Las 18 vistas se dibujan en WebGL sin errores, con un máximo de 2,3 millones de triángulos y unas 1.100 llamadas. Antes de estos frentes eran 1,9 millones y unas 500: **el coste ha subido y hay que medirlo en tu PC**. Varias se han probado también de noche y en nublado, y las vistas 13 y 15, en WebGPU. El motor sigue sin decidir.

## Antes de publicar

El pub de la esquina de Derby Gate es el Red Lion. Su nombre y su letrero no se han reproducido porque la marca está sin revisar: el rótulo dice «The Omnibus», que es ficticio.

No se sabe si el diseño exterior del New Routemaster está registrado. La muestra no lleva logotipos ni operador, pero conviene comprobarlo antes de darle difusión: es decisión tuya.
