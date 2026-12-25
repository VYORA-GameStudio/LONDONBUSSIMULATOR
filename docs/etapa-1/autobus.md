# Autobús del jugador: exterior

New Routemaster modelado por script. Fases A a C de [`02-autobus.md`](../preproduction/02-autobus.md); **exterior aprobado por el usuario el 25-12-2026**. El interior es provisional (colección `interior_provisional`).

- Fuente editable: `assets-src/buses/player/new_routemaster.blend`.
- Para el juego: `assets-src/buses/player/exterior.glb` y `assets-src/buses/lod1/exterior.glb`.
- Reconstruir todo: `blender -b --factory-startup -P pipeline/blender/bus/build.py`. **Sobrescribe el `.blend`**: los cambios a mano deben guardarse con otro nombre o llevarse al script.

| | Triángulos | Máximo | MB | Máximo |
|---|---|---|---|---|
| Exterior | 74.305 | 80.000 | 3,53 | 8 |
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
- Interior, asientos, escaleras y puesto de conducción: volumen creíble, sin medir. Se rehacen en las fases D y E.
- Probado en Three.js con WebGL por software. Falta verlo en el PC del usuario y con WebGPU.

- El posible registro del diseño exterior sigue sin comprobar (ver `02-autobus.md`). Es una decisión del usuario antes de publicar.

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
