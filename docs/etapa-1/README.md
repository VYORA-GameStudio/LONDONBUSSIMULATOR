# Etapa 1 — Diseño: Westminster–Trafalgar Square

**Propuesta pendiente de aprobación. No se ha construido nada.**

## Objetivo

Demostrar que se puede alcanzar una calidad visual muy alta en una zona pequeña antes de ampliar el mapa. Se divide en dos, con aprobación entre ambas:

| | 1A — Muestra de calidad | 1B — Zona continua |
|---|---|---|
| Dónde | Parliament Street, unos 300 m, con la Elizabeth Tower al fondo | De Parliament Square a Trafalgar Square, unos 1,2 km |
| Para qué | Fijar el listón visual y medir el coste real | Aplicar ese listón sin huecos |
| Se pasa si | Apruebas las vistas y cumple FPS en tu PC | Se cumplen todos los criterios |

**Si la 1A no convence, no se amplía:** se corrige o se replantea.

### Por qué Parliament Street

- Solo la rodean 11 edificios de 30 m² o más: 9 con altura fiable, 1 dudosa y 1 sin dato.
- La recorre la línea 24 en ambos sentidos y tiene dos paradas reales, A y F, de «Westminster Stn / Parliament Square».
- Reúne lo que hay que demostrar: piedra de Portland, un pub, semáforos, pasos, isletas y un hito.
- El extremo norte de Whitehall tiene 28 edificios: casi el triple de trabajo para la misma demostración.

## Qué datos hay y qué falta

Zona piloto completa, con `fetch_overture.py` y `building_heights.py`; el bordillo por calle y el recuento de la muestra son mediciones puntuales:

| Elemento | Hay | Falta |
|---|---|---|
| Edificios | 545 plantas y 1.370 partes, 1.190 con altura | Aspecto de fachadas |
| Bordillos | 8,3 km dibujados | En Parliament Street, el 50 % de un lado y el 18 % del otro; la línea central parte la calle y rebaja la cifra |
| Calzada | Ejes, sentidos y velocidad | Solo 8 de 238 tramos con anchura; número de carriles |
| Señales | 116 semáforos, 195 pasos, 40 paradas | Carteles, marcas viales y fases de semáforo |
| Mobiliario | 201 bolardos, 83 farolas, 11 buzones | Modelos y orientación |
| Árboles | 634 del inventario municipal de Westminster, con altura | Comprobar especie y copa |

Cada elemento llevará su origen: `real`, `estimado` o `artístico`. Las marcas viales sin fuente serán `estimado`, siguiendo la norma británica, y así constará.

## Qué se verá en la muestra

- **Edificios:** GOGGS, Foreign Office, Cabinet Office y el resto de frentes, con ventanas, cornisas y puertas en relieve. The Red Lion llevará rótulo ficticio hasta revisar su marca.
- **Elizabeth Tower** como hito propio: relojes, piedra tallada y tejado.
- **Calle:** calzada con bombeo y desgaste, bordillo con altura real, aceras de losa, sumideros, isletas y barandillas.
- **Señalización británica:** semáforos, balizas, líneas amarillas y rojas, zigzag, carril bus y paradas.
- **Luz:** cielo nublado, sol bajo y noche con calle mojada. Oclusión horneada en Blender.
- **Circulación por la izquierda:** el autobús y varios coches genéricos siguen carriles reales y paran en los semáforos. Es un movimiento guiado, **sin física ni conducción**, y se presentará como tal.
- **Cámara:** paseo libre a pie y diez vistas fijas.

Quedan fuera: conducción, pasajeros, tráfico con decisiones, sonido y otros barrios.

## Cómo se produce: Blender dentro del proceso

```
datos reales ─ pipeline/geo ──► sectores (vía, plantas, alturas)
                                      │
referencias con ficha ─► Blender ─► GLB ─► optimización ─► validación ─► Three.js
   (.blend y scripts en assets-src)    (Meshopt, KTX2)   (licencia, peso, piezas)
```

1. Cada familia tiene su `.blend` o script en `assets-src`, con ficha de licencia.
2. Blender 5.2.6 sin ventana exporta el GLB con el mismo resultado en local y en GitHub.
3. Las fachadas se montan con piezas de Blender sobre planta y altura reales, no con cajas y fotos.
4. Cada activo genera una imagen de control para revisarlo sin abrir el juego.
5. El validador rechaza lo que no tenga licencia, pese demasiado o pierda piezas.

### Materiales y fuentes de arte

| Necesidad | Fuente | Estado |
|---|---|---|
| Asfalto, ladrillo, granito, adoquín, pizarra | Poly Haven, CC0 | Hay candidatos en su catálogo; falta juzgar su calidad |
| **Piedra de Portland** | Propia, en Blender | No hay ninguna en Poly Haven. Es el material más importante de Whitehall |
| Señales | [Imágenes oficiales de gov.uk](https://www.gov.uk/guidance/traffic-sign-images) | Uso libre y gratuito: reproducción fiel y mención «Crown copyright» |
| Letra de las señales | Alternativa con licencia abierta | Falta elegirla y verificarla |
| Fotos de referencia | Wikimedia Commons | Saturado durante la consulta: **falta comprobar que haya bastantes**. Son guía, no textura |
| Árboles | [Inventario de Londres](https://data.london.gov.uk/dataset/local-authority-maintained-trees), OGL v3 | Descargado y contado |

## Primer autobús

**Decisión propuesta: modelo propio del New Routemaster, sin logotipos.** Una segunda búsqueda no encontró ninguno gratuito que sirva: los de New Routemaster y los Enviro400 hallados son de pago, con licencia editorial o sin licencia verificable. Detalle y candidatos en [02-autobus.md](../preproduction/02-autobus.md).

Las medidas que bloqueaban el modelado ya están, en documentos oficiales de TfL: distancia entre ejes, voladizos, altura de escalón, neumáticos y círculo de giro.

En la 1A se hacen las fases A a C: referencias, volumen y exterior. Cabina, interior y conducción siguen en la Etapa 2.

## Arquitectura antes de construir

Primera tarea de la etapa: programar y probar los contratos de [04-arquitectura.md](../preproduction/04-arquitectura.md#contratos-en-core). Además:

- **Ningún sombreador propio ni posprocesado** hasta elegir motor: los de WebGL y WebGPU no son intercambiables. Se usan materiales estándar y luz horneada, que funcionan en ambos.
- Un sector solo se carga si trae versión, vía y colisión.
- El grafo de carriles sale de los datos y se corrige con un fichero de ajustes revisable, no a mano en el resultado.

## Criterios de aceptación

### 1A — Muestra de calidad

| N.º | Criterio | Quién lo comprueba |
|---|---|---|
| 1 | Diez vistas fijas en nublado, sol y noche mojada, aprobadas una a una | **Tú** |
| 2 | En al menos 8 de 10 vistas sin la Elizabeth Tower, alguien ajeno al proyecto reconoce Londres | **Tú**, enseñándolas a otra persona |
| 3 | Ninguna ventana plana a menos de 40 m, ni fachada repetida junto a otra igual | Revisión visual |
| 4 | FPS objetivo de la calidad elegida, con el 1 % peor por encima de 25, durante 10 minutos | **Tu PC** |
| 5 | Autobús dentro de 2 cm en las cotas oficiales de largo, ancho, alto y ejes | Automático |
| 6 | Todos los vehículos circulan por la izquierda y ninguno pisa la acera en 10 minutos | Automático y vídeo |
| 7 | Sin huecos en el suelo ni escalones de más de 2 cm fuera de bordillos | Automático |
| 8 | Todos los activos con ficha, dentro de presupuesto y reconstruibles desde Blender | GitHub |
| 9 | Cada dato marcado `real`, `estimado` o `artístico`, con recuento publicado | Automático |

### 1B — Zona continua

| N.º | Criterio | Quién lo comprueba |
|---|---|---|
| 10 | Los nueve anteriores en todo el recorrido, en ambos sentidos | Todos |
| 11 | Todos los carriles conectados; la 24 recorre la zona de ida y vuelta sin saltos | Automático |
| 12 | Altura fiable o revisada a mano en el 100 % de los edificios con frente al recorrido | Automático y revisión |
| 13 | Fachadas a menos de 1 m del borde medido por LiDAR en 20 puntos | Automático |
| 14 | Hitos terminados: Elizabeth Tower, Horse Guards, Nelson's Column, National Gallery y St Martin | **Tú** |
| 15 | Cargar sectores sin parones de más de 100 ms y con memoria estable tras diez vueltas | **Tu PC** |

**Dos cambios respecto al roadmap aprobado:**
- *Alturas:* «LiDAR en el 95 % de los edificios» no probaba nada. Pasa a ser altura fiable o revisada en todos los que dan al recorrido.
- *Bordillos:* no hay una fuente gratuita independiente para comprobar un error menor de 1 m. Se comprobará la coherencia (anchura, continuidad, que quepa el autobús) sin prometer esa precisión.

## Orden de trabajo de la 1A

1. Contratos de `core` y formato de sector.
2. Vía, aceras y grafo de carriles de los 300 m, en bruto.
3. Piedra de Portland y **un solo edificio terminado**. Primera captura para tu aprobación: si no gusta, se corrige antes de repetir el método.
4. Resto de frentes, Elizabeth Tower y mobiliario.
5. Volumen del autobús (silueta para aprobar) y exterior.
6. Luz, movimiento por la izquierda y diez vistas.
7. Medición en tu PC y decisión sobre la 1B.

Como máximo dos perfiles a la vez, Mundo y Arte 3D, y QA al cierre.

## Riesgos

| Riesgo | Respuesta |
|---|---|
| Que el aspecto se quede en correcto y no en extraordinario | Un edificio terminado antes que once a medias |
| Pocas referencias con licencia de fachadas concretas | Fotos que hagas tú, o familia estilística marcada `artístico` |
| Que tu PC no alcance el presupuesto | Medir antes de fijar el detalle; por eso hace falta el medidor |
| Elegir motor tarde | Solo técnicas válidas en ambos hasta decidir |
| Diseño del autobús protegido | Sin roundel ni logotipos; consultar a TfL antes de publicar |

## Qué hace falta para empezar

1. Tu aprobación de este diseño y de los dos criterios cambiados.
2. El resultado del medidor v3 en tu PC. Los pasos 1 a 3 pueden empezar sin él; el 4 no, porque fija el detalle.
