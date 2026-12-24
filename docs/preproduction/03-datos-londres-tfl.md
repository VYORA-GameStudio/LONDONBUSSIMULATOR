# 3. Cartografía y datos de TfL

Consulta: 24-12-2026.

## Fuentes

| Necesidad | Fuente | Licencia | Estado |
|---|---|---|---|
| Calles, edificios, bordillos, semáforos | OpenStreetMap, vía [Overture Maps](https://overturemaps.org) 2026-12-16 | ODbL | **Descargado y medido** |
| Paradas, recorridos, horarios | [API de TfL](https://api.tfl.gov.uk) | Basada en OGL 2.0, con condiciones propias | **Descargado**, sin clave ni pago |
| Altura de terreno y edificios | [LiDAR 1 m, Environment Agency](https://environment.data.gov.uk/survey) | Open Government Licence | Servicio localizado; **descarga no conseguida** (límite de peticiones) |
| Texturas | Poly Haven | CC0 | Licencia confirmada en su web |
| Texturas | ambientCG | CC0 | Según fuente secundaria: confirmar |
| Señales de tráfico | Department for Transport | Por confirmar | Verificar antes de usarlas |

Geofabrik y Overpass, los servicios habituales de OSM, cortaron la conexión desde este servidor. Overture aporta los mismos datos base, aunque no todas las etiquetas. Para sentidos de giro y carriles hará falta el extracto original de OSM.

## Líneas reales

| Línea | Sentido ida (outbound) | Ida | Vuelta | Duración máx. | Intervalo 10–15 h |
|---|---|---|---|---|---|
| **24** | Grosvenor Road → Royal Free Hospital | 10,7 km, 35 paradas | 11,2 km, 41 | 62 min | 10,4 min |
| **29** | Lordship Lane (Wood Green) → Trafalgar Square | 11,8 km, 42 paradas | 11,5 km, 41 | 61 min | 5,9 min |
| **139** | Golders Green Station → Waterloo Station | 12,7 km, 43 paradas | 12,5 km, 44 | 64 min | 10,2–10,5 min |
| **17** | Archway Station → London Bridge Station | 9,6 km, 33 paradas | 9,5 km, 35 | 51 min | 10 min (lunes a viernes) |

Las 314 paradas en orden, con código oficial y coordenadas, están en [`data/tfl-paradas-2026-12-24.csv`](data/tfl-paradas-2026-12-24.csv). Los nombres de cabecera varían entre sentidos porque ida y vuelta usan paradas distintas.

> **Estos horarios pueden ser de Navidad.** La consulta se hizo en Nochebuena: las líneas 24, 29 y 139 devolvieron un único horario «Daily» y la 29 figuraba válida solo ese día. Hay que repetir la descarga en una semana laborable normal, a partir de mediados de enero, antes de fijar horarios.

**Calidad del trazado:** muestreado cada 10 m, el recorrido de TfL queda a 1,4–1,9 m de mediana del eje de calle más próximo, y a 4,4 m como mucho en el 95 % de los puntos. La máxima desviación es de 11,6 m. Esto indica que ambas fuentes encajan, pero no prueba que cada punto caiga en la calle correcta: hay que ajustarlo a carriles y revisarlo.

## Qué hay en los datos y qué falta

Zona analizada: rectángulo que cubre las cuatro líneas, con 192.166 edificios.

| | Toda la zona | Trafalgar | Camden | Wood Green |
|---|---|---|---|---|
| Edificios con altura o plantas | 51 % | 56 % | 33 % | 14 % |
| Con material de fachada | 3,8 % | 28,7 % | 13,1 % | 0 % |

Este es el hueco principal: **el mapa da la planta de los edificios, pero no basta para su altura ni su aspecto.** Además:

- Solo el 1,8 % de los tramos circulables tiene anchura declarada. El límite de velocidad figura en el 70 %.
- Hay 19.215 bordillos, 4.732 semáforos, 3.218 paradas, 2.524 farolas y 1.770 buzones, sin cobertura completa garantizada.
- Los monumentos tienen piezas básicas, pero con datos irregulares: el Palacio de Westminster figura con 11 m de altura.

**Solución propuesta para las alturas:** restar el modelo de terreno al de superficie del LiDAR oficial de 1 m y calcular la altura de cada edificio sobre su planta. El servicio respondió y describió ambas capas, pero rechazó las descargas con el error 429, también tras una pausa de cinco minutos. Por tanto, **la cobertura y la precisión en Londres están sin comprobar**; es la primera tarea de la Etapa 0. Si fallara, quedan las plantas de OSM y la estimación por tipo de edificio, marcada como `estimado`.

## Condiciones que hay que cumplir

- **OSM (ODbL):** crédito visible «© OpenStreetMap contributors», previsto en la pantalla de inicio. Si se distribuye una base de datos derivada, puede exigirse compartirla con la misma licencia. Los datos geográficos se guardarán separados del código y del arte.
- **TfL:** crédito «Powered by TfL Open Data» y mención a Ordnance Survey. No presentar el juego como producto oficial ni usar su marca.
- **LiDAR:** «© Environment Agency copyright and/or database right».
- **No usar** Google Maps, Street View ni sus mosaicos 3D como fuente de geometría o texturas.

La [página de condiciones de TfL](https://tfl.gov.uk/corporate/terms-and-conditions/transport-data-service) exige una verificación con navegador, que no se ha eludido. Lo anterior procede del resumen de un buscador. **Alguien debe leerla completa antes de publicar.**

## Uso en el juego

Los datos se descargan una vez, se guardan con fecha y se procesan fuera del juego. El simulador no depende de Internet ni de la API en tiempo real. Cada dato generado indica si es `real`, `estimado` o `artístico`.
