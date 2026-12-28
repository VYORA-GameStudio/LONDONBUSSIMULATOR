# Autobús del jugador

New Routemaster modelado por script. Fases A a C de [`02-autobus.md`](../preproduction/02-autobus.md); **exterior aprobado por el usuario el 25-12-2026**. El interior detallado (fases D y E) es del 27-12-2026 y está **pendiente de tu aprobación**.

- Fuente editable: `assets-src/buses/player/new_routemaster.blend`.
- Para el juego: `assets-src/buses/player/exterior.glb` y `assets-src/buses/lod1/exterior.glb`.
- Reconstruir todo: `blender -b --factory-startup -P pipeline/blender/bus/build.py`. **Sobrescribe el `.blend`**: los cambios a mano deben guardarse con otro nombre o llevarse al script.
- Solo el interior: `pipeline/blender/bus/build_interior.sh <blender>`, que escribe `interior.blend` e `interior.glb`.

| | Triángulos | Máximo | MB | Máximo |
|---|---|---|---|---|
| Exterior | 74.305 | 80.000 | 3,53 | 8 |
| Interior y puesto de conducción | 99.454 | 100.000 | 1,12 | 8 |
| LOD1 | 24.130 | 25.000 | 1,19 | 3 |

## Cotas

Oficiales: contrato de TfL con Wrightbus, citado en `02-autobus.md`. Modelo: medido en el GLB por `node pipeline/validate/bus.ts`. `npm test` falla si alguna se desvía más de 20 mm.

| Cota | Oficial (mm) | Modelo (mm) | Error (mm) |
|---|---|---|---|
| largo | 11232 | 11233,7 | 1,7 |
| ancho | 2520 | 2520 | 0 |
| ancho con espejos | 2970 | 2970 | 0 |
| alto | 4420 | 4420 | 0 |
| distancia entre ejes | 6000 | 6000 | 0 |
| voladizo delantero | 2611 | 2611 | 0 |
| voladizo trasero | 2621 | 2622,7 | 1,7 |
| escalón puerta 1 | 315 | 315 | 0 |
| escalón puerta 2 | 315 | 315 | 0 |
| escalón puerta 3 | 335 | 335 | 0 |

El largo y el ancho se miden en carrocería y cristales; quedan fuera los espejos, los marcos de luces y el tubo de defensa contra ramas. El espejo de la acera sobresale unos 0,23 m por delante del morro, según las fotos. La altura es la de la tapa clara del techo.

La planta de la carrocería, los neumáticos (315/60 R22,5 y 275/70 R22,5) y los ejes salen de cotas oficiales. Los ángulos de ataque y salida (7°) y la altura interior no se comprueban de forma automática.

### Estimadas

No hay plano público con estas medidas. Se obtuvieron ajustando la cámara de siete fotografías a las cotas oficiales; el error medio del ajuste es de 2 a 3 cm.

| Elemento | Valor | Confianza |
|---|---|---|
| Líneas de ventanas, bajo / alto (z) | 1,32–2,36 / 3,26–3,93 m | ±3 cm |
| Puertas 1, 2 y 3, posición a lo largo | 6,66–7,91 / 3,33–4,59 / desde −1,09 m | ±3 cm |
| Banda acristalada diagonal, luneta y línea negra frontal | ver `layout.py` | ±4 cm |
| Curvatura de esquinas y techo | ver `surface.py` | ±5 cm |
| Faros y pilotos | Ø 0,30 / 0,11 m | ±2 cm |
| Espejos, limpiaparabrisas y defensa de ramas | ver `fittings.py` | ±5 cm |
| Dibujo del neumático, llanta y bajos | a ojo | sin medir |
| Recorrido de las puertas | tabla siguiente | sin medir |

**Discrepancia de altura.** Las fotos dan un techo unos 8 cm más alto que los 4.420 mm oficiales. Se respeta la cota oficial: por encima de 0,9 m las alturas están comprimidas un 2 %. No sé si se debe a la perspectiva de las fotos o a cómo mide TfL.

## Piezas móviles

Ejes de Three.js: +Y arriba, morro hacia −Z, acera en −X. Origen en el suelo, bajo el eje trasero.

| Nodo | Movimiento al abrir | Recorrido |
|---|---|---|
| `door_front_a` | Gira hacia dentro, `rotation.y` de 0 a +90° | Hoja de 0,64 m |
| `door_front_b` | Gira hacia dentro, `rotation.y` de 0 a −90° | Hoja de 0,60 m |
| `door_middle_a` | Sale 0,09 m hacia −X y desliza hacia −Z | 0,60 m |
| `door_middle_b` | Sale 0,09 m hacia −X y desliza hacia +Z | 0,60 m |
| `door_rear_a` | Gira hacia dentro, `rotation.y` de 0 a +90° | Hoja de 0,81 m |
| `door_rear_b` (curva) | Gira hacia dentro, `rotation.y` de 0 a −70° | Hoja de 0,71 m |

En las fotos se ve que la puerta central se abre por fuera y que la delantera queda recogida dentro. Los ángulos y distancias son estimados; el abatimiento de la trasera es una suposición. Los desplazamientos se suman a la posición inicial del nodo.

- Ruedas: `wheel_FL`, `wheel_FR`, `wheel_RL`, `wheel_RR`, con el origen en su centro; avanzar es `rotation.x` negativo. La dirección gira `steer_FL` y `steer_FR` (`rotation.y`), padres de las delanteras.
- Limpiaparabrisas: `wiper_L` y `wiper_R`, con el origen en el eje del brazo. Espejos: `mirror_L` y `mirror_R`.
- Rótulos `blind_front`, `blind_side` y `blind_rear`: UV de 0 a 1, listos para cambiar la textura.
- Luces, cada una con su material: `light_head`, `light_drl`, `light_ind_L`, `light_ind_R`, `light_tail`, `light_brake`, `light_fog`, `light_reverse`, `light_side` y `light_saloon`. Se encienden con `emissive`.

## Qué falta y qué difiere del real

- Sin logotipos, publicidad, operador ni pegatinas de aviso, a propósito. El destino es el terminal de cada sentido según las paradas de TfL, «Grosvenor Road» o «Royal Free Hospital»; el texto exacto del rótulo real no está comprobado, y la matrícula, «LBS 024», ficticia. El rótulo usa Inter (SIL OFL), no la letra de TfL.
- El freno y la posición comparten piloto en el real; aquí `light_brake` es solo la tercera luz y para frenar hay que subir también `light_tail`.
- Las cámaras exteriores y las tapas de servicio están simplificadas. No se ha modelado la variante con la puerta trasera cerrada de fábrica.
- El interior sencillo que va dentro de `exterior.glb` se ve solo desde más de 16 m.
- Probado en Three.js con WebGL por software. Falta verlo en el PC del usuario y con WebGPU.

- El posible registro del diseño exterior sigue sin comprobar (ver `02-autobus.md`). Es una decisión del usuario antes de publicar.

## Interior

Se carga aparte, cuando estás a menos de 32 m de un autobús, y lo comparten los dos.

| Parte | Según las fotos | Estimado |
|---|---|---|
| Asientos | 62 plazas por parejas, respaldo gris, baranda oscura con codo dorado y barra que sube al techo en filas alternas | Reparto exacto del piso bajo y medidas |
| Revestimientos | Paneles granates bajo las ventanas, techo crema con ranuras, junquillo granate, focos redondos y rejillas | Altura de las juntas y número de focos |
| Escaleras | Peldaños ranurados marrones con canto blanco y amarillo, pasamanos dorados, antepecho granate | Son rectas: en el real, los primeros peldaños giran |
| Lectores y pulsadores | Cápsula granate con pantalla y disco amarillo; pulsador rojo en la barra | Sitio exacto |
| Puesto de conducción | — | **Todo.** Commons limitó las consultas y no he podido ver ninguna foto de la cabina: volante, relojes, pantallas, teclas, butaca y mampara son una composición verosímil, no una copia |

- **La tela es un dibujo propio** (abanicos rojos y grises). La del autobús real tiene derechos de autor, así que se parecen en el color, no en el dibujo.
- El volante, los pedales, el cuadro y la pantalla del equipo de a bordo funcionan. Sin marcas.
- La luz del día que entra por los cristales se calcula en Blender y se guarda en los vértices.
- Los rótulos y las pantallas de próxima parada cambian con la línea elegida.

## Conducción

La física está en `packages/physics`, sin Three.js y con pasos fijos: el resultado no depende de los fotogramas por segundo.

| Parte | De dónde sale |
|---|---|
| Medidas, batalla, círculo de giro de 21,8 m, masa y potencia | Datos oficiales de la tabla de cotas |
| Aceleración, frenada, suspensión, agarre y vueltas del volante | **Estimados.** No hay fuente pública |
| Choques | Muros, edificios, monumentos, verjas, árboles, farolas, semáforos y bancos. No se entra en el río |

Se ha comprobado con el radio de giro real que las líneas 24, 29 y 139 caben de punta a punta en los dos sentidos.

El conductor parte de un cuerpo CC0 de Blender Studio, con ropa, pelo y esqueleto propios (`pipeline/blender/people/driver.py`). Las manos cambian de agarre al girar mucho. Los retrovisores dibujan de verdad lo que hay detrás.

**Defecto conocido:** Bridge Street tiene hasta 11° de peralte entre el Big Ben y el puente, porque la rejilla de alturas de 10 m mezcla la calle con el patio del Parlamento, que está más bajo. El autobús se inclina ahí más de lo real. Corregirlo exige rehacer el suelo.

## Líneas, avisos y sonido

- Paradas, orden y recorrido de la 24, 29, 139 y 17 salen de la API abierta de TfL (`pipeline/service/lines.py`), con la mención obligatoria en los créditos. La 17 no cruza la zona modelada: solo cambia los rótulos. La 29 y la 139 empiezan en Trafalgar; «Recolocar el autobús», en la pausa, lo lleva allí.
- **Los avisos no son las grabaciones de TfL**, que tienen derechos. Es una voz sintética británica generada una vez con Kokoro-82M (Apache 2.0) y guardada en el repositorio.
- El ambiente se sintetiza al jugar: ciudad, viento, río, fuentes, pájaros y motor. Sigue la hora real de Londres: menos ciudad y pájaros de noche, y el Big Ben da los cuartos y las horas. El cielo siempre está nublado y de día. Volúmenes y mezcla son estimados.

## Fotografías usadas

Solo como guía visual y para medir. Ninguna foto ni recorte está en el repositorio ni en las texturas.

| Título | Autor | Licencia | Uso |
|---|---|---|---|
| ["New Bus for London" on show in Ealing - geograph.org.uk - 2753613](https://commons.wikimedia.org/wiki/File:%22New_Bus_for_London%22_on_show_in_Ealing_-_geograph.org.uk_-_2753613.jpg) | David Hawgood | CC BY-SA 2.0 | consulta |
| [Arriva London bus LT1 (LT61 AHT) 2011 New Bus for London, Ealing, 6 January 2012 (1)](https://commons.wikimedia.org/wiki/File:Arriva_London_bus_LT1_%28LT61_AHT%29_2011_New_Bus_for_London,_Ealing,_6_January_2012_%281%29.jpg) | David Hawgood (original), cropped by User:Ultra7 | CC BY-SA 2.0 | medida |
| [Arriva London bus LT5 (LT12 EHT), 2013 Cobham bus rally, route 462 (2) uncropped](https://commons.wikimedia.org/wiki/File:Arriva_London_bus_LT5_%28LT12_EHT%29,_2013_Cobham_bus_rally,_route_462_%282%29_uncropped.jpg) | David McKay | CC BY 2.0 | medida |
| [Arriva London bus LT7 (LT12 GHT), Showbus 2012 rally (1)](https://commons.wikimedia.org/wiki/File:Arriva_London_bus_LT7_%28LT12_GHT%29,_Showbus_2012_rally_%281%29.jpg) | calflier001 | CC BY-SA 2.0 | medida |
| [Arriva London bus LT7 (LT12 GHT), Showbus 2012 rally (2)](https://commons.wikimedia.org/wiki/File:Arriva_London_bus_LT7_%28LT12_GHT%29,_Showbus_2012_rally_%282%29.jpg) | calflier001 | CC BY-SA 2.0 | medida |
| [Arriva London bus LT7 (LT12 GHT), Showbus 2012 rally (3)](https://commons.wikimedia.org/wiki/File:Arriva_London_bus_LT7_%28LT12_GHT%29,_Showbus_2012_rally_%283%29.jpg) | calflier001 | CC BY-SA 2.0 | consulta |
| [Arriva London LT7 LT12 GHT rear](https://commons.wikimedia.org/wiki/File:Arriva_London_LT7_LT12_GHT_rear.jpg) | Matty | CC BY 2.0 | consulta |
| [Arriva London North bus LT226 (LTZ 1226), High Street, Harpenden, June 2026 01](https://commons.wikimedia.org/wiki/File:Arriva_London_North_bus_LT226_%28LTZ_1226%29,_High_Street,_Harpenden,_June_2026_01.jpg) | No Swan So Fine | CC BY-SA 4.0 | consulta |
| [Arriva London North bus LT226 (LTZ 1226), High Street, Harpenden, June 2026 02](https://commons.wikimedia.org/wiki/File:Arriva_London_North_bus_LT226_%28LTZ_1226%29,_High_Street,_Harpenden,_June_2026_02.jpg) | No Swan So Fine | CC BY-SA 4.0 | consulta |
| [Arriva London North bus LT226 (LTZ 1226), High Street, Harpenden, June 2026 03](https://commons.wikimedia.org/wiki/File:Arriva_London_North_bus_LT226_%28LTZ_1226%29,_High_Street,_Harpenden,_June_2026_03.jpg) | No Swan So Fine | CC BY-SA 4.0 | medida |
| [Boris bus comparison](https://commons.wikimedia.org/wiki/File:Boris_bus_comparison.jpg) | Andrew Davidson at en.wikipedia | CC BY-SA 3.0 | consulta |
| [Boris bus front](https://commons.wikimedia.org/wiki/File:Boris_bus_front.jpg) | Andrew Davidson at en.wikipedia | CC BY-SA 3.0 | medida |
| [Boris bus rear](https://commons.wikimedia.org/wiki/File:Boris_bus_rear.jpg) | Andrew Davidson at en.wikipedia | CC BY-SA 3.0 | medida |
| [Arriva London bus LT1 (LT61 AHT) 2011 New Bus for London, Sutton, 7 January 2012 detail (01)](https://commons.wikimedia.org/wiki/File:Arriva_London_bus_LT1_%28LT61_AHT%29_2011_New_Bus_for_London,_Sutton,_7_January_2012_detail_%2801%29.jpg) | Charlotte Gilhooly | CC BY-SA 2.0 | interior |
| [Arriva London bus LT1 (LT61 AHT) 2011 New Bus for London, Sutton, 7 January 2012 detail (03)](https://commons.wikimedia.org/wiki/File:Arriva_London_bus_LT1_%28LT61_AHT%29_2011_New_Bus_for_London,_Sutton,_7_January_2012_detail_%2803%29.jpg) | Charlotte Gilhooly | CC BY-SA 2.0 | interior |
| [Arriva London bus LT1 (LT61 AHT) 2011 New Bus for London, Sutton, 7 January 2012 detail (05)](https://commons.wikimedia.org/wiki/File:Arriva_London_bus_LT1_%28LT61_AHT%29_2011_New_Bus_for_London,_Sutton,_7_January_2012_detail_%2805%29.jpg) | Charlotte Gilhooly | CC BY-SA 2.0 | interior |
| [Arriva London bus LT1 (LT61 AHT) 2011 New Bus for London, Sutton, 7 January 2012 detail (06)](https://commons.wikimedia.org/wiki/File:Arriva_London_bus_LT1_%28LT61_AHT%29_2011_New_Bus_for_London,_Sutton,_7_January_2012_detail_%2806%29.jpg) | Charlotte Gilhooly | CC BY-SA 2.0 | interior |
| [Arriva London bus LT1 (LT61 AHT) 2011 New Bus for London, Sutton, 7 January 2012 detail (09)](https://commons.wikimedia.org/wiki/File:Arriva_London_bus_LT1_%28LT61_AHT%29_2011_New_Bus_for_London,_Sutton,_7_January_2012_detail_%2809%29.jpg) | Charlotte Gilhooly | CC BY-SA 2.0 | interior |
| [Arriva London LT class bus, route 38, 16 April 2013 (1)](https://commons.wikimedia.org/wiki/File:Arriva_London_LT_class_bus,_route_38,_16_April_2013_%281%29.jpg) | bob walker | CC BY-SA 2.0 | interior |
| [Arriva London LT class bus, route 38, 16 April 2013 (2)](https://commons.wikimedia.org/wiki/File:Arriva_London_LT_class_bus,_route_38,_16_April_2013_%282%29.jpg) | bob walker | CC BY-SA 2.0 | interior |
| [Arriva London LT class bus, route 38, 16 April 2013 (3)](https://commons.wikimedia.org/wiki/File:Arriva_London_LT_class_bus,_route_38,_16_April_2013_%283%29.jpg) | bob walker | CC BY-SA 2.0 | interior |
| [Arriva London LT class bus, route 38, 16 April 2013 (4)](https://commons.wikimedia.org/wiki/File:Arriva_London_LT_class_bus,_route_38,_16_April_2013_%284%29.jpg) | bob walker | CC BY-SA 2.0 | interior |
| [Arriva London LT class bus, route 38, 16 April 2013 (5)](https://commons.wikimedia.org/wiki/File:Arriva_London_LT_class_bus,_route_38,_16_April_2013_%285%29.jpg) | bob walker | CC BY-SA 2.0 | interior |
| [Arriva London LT class bus, route 38, 16 April 2013 (6)](https://commons.wikimedia.org/wiki/File:Arriva_London_LT_class_bus,_route_38,_16_April_2013_%286%29.jpg) | bob walker | CC BY-SA 2.0 | interior |
| [Arriva London bus LT2 (LT61 BHT), route 38, 3 February 2013 (03)](https://commons.wikimedia.org/wiki/File:Arriva_London_bus_LT2_%28LT61_BHT%29,_route_38,_3_February_2013_%2803%29.jpg) | David Anstiss | CC BY-SA 2.0 | interior |
| [Arriva London bus LT2 (LT61 BHT), route 38, 3 February 2013 (04)](https://commons.wikimedia.org/wiki/File:Arriva_London_bus_LT2_%28LT61_BHT%29,_route_38,_3_February_2013_%2804%29.jpg) | David Anstiss | CC BY-SA 2.0 | interior |
| [Arriva London bus LT2 (LT61 BHT), route 38, 3 February 2013 (05)](https://commons.wikimedia.org/wiki/File:Arriva_London_bus_LT2_%28LT61_BHT%29,_route_38,_3_February_2013_%2805%29.jpg) | David Anstiss | CC BY-SA 2.0 | interior |
| [Arriva London LT7 LT12 GHT interior](https://commons.wikimedia.org/wiki/File:Arriva_London_LT7_LT12_GHT_interior.jpg) | Matty | CC BY 2.0 | interior |
| [Arriva London LT7 LT12 GHT interior 2](https://commons.wikimedia.org/wiki/File:Arriva_London_LT7_LT12_GHT_interior_2.jpg) | Matty | CC BY 2.0 | interior |
| [Metroline LT class bus interior, route 24, 22 June 2013 (2)](https://commons.wikimedia.org/wiki/File:Metroline_LT_class_bus_interior,_route_24,_22_June_2013_%282%29.jpg) | Tom Page | CC BY-SA 2.0 | interior |
