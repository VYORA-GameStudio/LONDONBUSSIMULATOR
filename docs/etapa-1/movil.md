# Móvil

El juego es para PC y móvil. Reglas tuyas del 25-12-2026: en el móvil **solo calidad media** y **a pantalla completa en horizontal**.

## Qué hace

- La interfaz se escribe primero para el móvil; el PC la adapta con la clase `raton`.
- Un aparato es móvil si se maneja con el dedo y no admite ratón. Un portátil táctil sigue siendo un PC. `#movil=1` o `#movil=0` lo fuerza para probar.
- La calidad queda fija en media aunque el enlace pida otra, y el motor es WebGL.
- Recorrido: pantalla inicial, menú, carga y juego. Londres solo se descarga al pulsar «Jugar»; la barra marca lo descargado y lo preparado de verdad.
- En vertical pide girar el móvil y deja de dibujar. En pausa también deja de dibujar, para no gastar batería.
- **A pie** solo hay joystick, correr, cambio de vista y pausa. Se arrastra para mirar y se pellizca para acercar. Junto a la puerta delantera aparece «Subir a conducir».
- **Al volante** solo hay volante, dos pedales, puertas, marcha, intermitentes y mapa, con iconos y sin letreros. Cuanto más arriba se pisa el pedal, más fuerte. El centro del volante es el claxon. No hay velocímetro en pantalla dentro del puesto: lo lleva el salpicadero.
- **La sesión** se inicia tocando la pantalla del salpicadero: se abre a tamaño grande, con número de conductor, línea y sentido.
- **Para salir** hay que parar y mirar a la izquierda, hacia la puerta del puesto: entonces aparece «Salir del autobús».
- Se empieza siempre en el puente de Westminster, con el Big Ben de frente y el cielo nublado.
- Se puede instalar: el menú explica los pasos en iPhone y lo ofrece directamente en Android. El icono es `public/icono.svg`; iPhone no admite SVG en la pantalla de inicio y usa `icono-180.png`, sacado del mismo dibujo.

## Rendimiento

Si el móvil baja de 52 FPS, reduce solo la **resolución** (hasta el 55 %) y la recupera al superar 57 de forma estable. Si bajarla no ayuda, por ejemplo en ahorro de batería, la devuelve a su sitio. Las sombras se refrescan en uno de cada dos fotogramas. Modelos, texturas y distancia de detalle son los de calidad media.

**Probado por ti en un iPhone 18 Pro Max (25-12-2026):** gráficos bien, algún pantallazo negro y algo de fluidez por ganar. Cambios hechos a raíz de eso:

- **Pantallazos negros.** El lienzo se vaciaba al cambiar la resolución después de dibujar. Ahora cambia justo antes. La prueba automática pasó de 5 fotogramas negros en 13 cambios a ninguno en 10. Falta confirmarlo en tu teléfono.
- **Fluidez.** Los edificios se dibujan en un lote por material: las vistas más cargadas bajan de unas 1.550 llamadas a unas 260. El JavaScript por fotograma bajó de unos 10 ms a 3,5 ms en el servidor. No hay medida de FPS: el servidor no tiene GPU.

**Segundo aviso tuyo (25-12-2026): la pantalla y la palanca fallan.** Causas encontradas en el código y corregidas:

| Qué pasaba | Ahora |
|---|---|
| Los botones no respondían con la palanca pulsada: el iPhone no envía la pulsación de un segundo dedo | Responden al tocar, no al soltar |
| Siguiendo al autobús, la palanca y la mirada se peleaban con la cámara | El dedo gira alrededor del autobús; a bordo no hay palanca y se baja con «Bajar» |
| Al dejar de volar podías caer dentro de un edificio y quedarte bloqueado | Caes en el punto libre más cercano |
| Un dedo perdido dejaba la palanca o la mirada enganchadas | Se sueltan al no quedar dedos en la pantalla |
| Gestos del navegador (zoom, desplazamiento) movían la página | Bloqueados durante el juego |
| Al girar el móvil, el lienzo podía quedarse con el tamaño antiguo | Se ajusta cuando cambia de verdad |
| La resolución subía y bajaba sin parar | Necesita dos medidas malas seguidas y deja de insistir |

Además, arrastrar a la derecha mira ahora a la derecha; antes iba al revés. La palanca acompaña al pulgar si se sale de su círculo. **No se ha podido probar en un iPhone real**, solo en dos móviles emulados.

## Escena aligerada (26-12-2026)

Calidad media, en las 210 vistas de la muestra:

| | Antes | Ahora |
|---|---|---|
| Triángulos, vista más cargada | 6,15 millones | 1,73 millones |
| Triángulos, vista típica (mediana) | 2,77 millones | 0,72 millones |
| Llamadas de dibujo, máximo | 454 | 335 |
| Memoria principal que retiene la página | 965 MB | 456 MB |

El presupuesto de calidad media es de 2 millones, y ahora la prueba automática falla si una vista lo supera. **No es una medida de FPS**: el servidor no tiene GPU y falta probarlo en tu teléfono.

Qué ha cambiado, también en el PC:

- **Lo tapado no se dibuja.** Una rejilla de alturas macizas dice qué queda detrás de un edificio más alto. Se ha comparado cada vista, y 240 puntos al azar a pie de calle, dibujándola con y sin este descarte: como mucho cambia en torno a un píxel de cada mil, en rendijas de las fachadas.
- **Dos versiones lejanas** de edificios y árboles, a partir de 150 y de 500 m. Solo pierden lo que a esa distancia mide menos de un píxel.
- **Sombras** solo de lo que puede darlas cerca de ti. Antes contaban todos los árboles y casas de la zona.
- **Suelo y casas en trozos**, para descartar los que no se ven.
- **Memoria.** Los modelos ya no se guardan por duplicado una vez en la gráfica. Los pantallazos negros pueden venir de ahí, aunque no está confirmado.

## Carga por cercanía (26-12-2026)

| | Antes | Ahora |
|---|---|---|
| Descarga al entrar por Parliament Street | 155 MB | 50 MB |
| Descarga al entrar por Buckingham | 155 MB | 29 MB |
| Espera con una línea simulada de 50 Mbps | 29 s | 11 s |
| Geometría en la gráfica | 351 MB | 193 MB |

- La zona entera está siempre en su versión lejana. Las dos versiones detalladas se piden 70 m antes de hacer falta y se sueltan al alejarse; los edificios contiguos van juntos.
- Si falla la conexión se sigue jugando con la versión lejana y se reintenta. Al saltar a una vista lejana, el detalle tarda lo que tarde la descarga: mientras se ve la versión lejana.
- Cada modelo se publica también en gzip, que ocupa la mitad, y las imágenes comunes viajan una sola vez.
- El navegador guarda lo descargado: la segunda visita no lo vuelve a pedir, salvo que el teléfono haya limpiado su caché.

La espera se ha medido en un servidor, no en un teléfono.

Si se cambia un edificio hay que regenerar los materiales comunes, las versiones lejanas y la rejilla; `build_city.sh` lo hace solo y una prueba avisa si se olvida.

## Límites conocidos

- En iPhone, según la versión, el navegador puede no permitir la pantalla completa ni el bloqueo del giro. La alternativa es instalarlo en la pantalla de inicio.
- El sonido solo se puede abrir tras un toque, así que empieza al pulsar «Jugar». El interruptor de silencio del iPhone puede callarlo.

## Pruebas

`npm run demo:web` y `npm run demo:smoke:movil` recorren todo lo anterior con toques en un móvil emulado (`--movil "iPhone SE (3rd gen)"` para otro modelo). No sustituyen a un teléfono real.

## Menos órdenes de dibujo (26-12-2026)

| | Con la carga por cercanía | Ahora |
|---|---|---|
| Máximo en las vistas | 427 | 312 |
| Máximo en 240 puntos al azar | 488 | 379 |

Cada edificio usaba un material por color liso: plomo, hierro, marcos, cristales. Ahora todos comparten uno que lee el color y el brillo de una paleta, sin sombreadores propios. En las 210 vistas anteriores cambian como mucho 25 píxeles de cada 230.400. El límite sigue en 500. Menos órdenes alivian al procesador del teléfono, pero **el efecto en la fluidez está sin medir**.

## Con el puente de Hungerford (27-12-2026)

La versión lejana de los edificios (`lod2.glb`), que se descarga siempre, pasa de 8,9 a 9,2 MB; su tope sube de 9 a 10. Los mástiles, los tirantes y la celosía conservan de lejos más detalle que el resto, porque con la tolerancia general desaparecían. Los máximos no cambian: 312 órdenes en las vistas y 379 en 240 puntos al azar, con 1,74 millones de triángulos.

## Con la estación de Charing Cross (27-12-2026)

Los tres modelos nuevos suman 2,9 MB, pero solo se descargan al acercarse; `lod2.glb`, que se descarga siempre, pasa de 9,2 a 9,4 MB. El máximo en las vistas no cambia: 312 órdenes y 1,74 millones de triángulos.

## Con el Playhouse y la estación de Embankment (27-12-2026)

Los dos modelos suman 2,4 MB y se descargan al acercarse. `lod2.glb` queda en 9,97 millones de bytes (9,5 MB de 1.024 × 1.024), cerca de su tope de 10: la próxima ampliación tendrá que aligerarlo o repartirlo.

## Versión lejana más ligera (27-12-2026)

Los dos archivos lejanos se descargan siempre. Pesaban 10,0 y 2,9 MB y ahora 5,3 y 1,6, ya con el bloque de Nash dentro. En la web viajan comprimidos: antes de añadirlo, de 4,3 a 2,5 MB y de 1,2 a 0,7. Los cambios:

- Las formas se guardan en metros sobre una cuadrícula de 3 cm (6 cm en la del horizonte). Así se reconocen como iguales piezas que antes solo se diferenciaban en la escala: de 449.525 triángulos distintos a 339.605.
- El tono de cada vértice es un número de una paleta, y no tres.
- Los materiales de color liso no llevan coordenadas de textura.

En doce vistas comparadas antes y después cambia como mucho el 0,3 % de los puntos de la imagen. Falta medir en un teléfono real si se nota al cargar.

## Con el menú y el interior del autobús (27-12-2026)

El menú aparece tras descargar 1,9 MB. «Jugar» descarga unos 40 MB más, con la barra a la vista. A bordo, la vista más cargada llega a 380 órdenes y 1,86 millones de triángulos en calidad media, dentro de los topes de 500 y 2 millones. **Falta probarlo en tu teléfono.**

## Con la conducción (27-12-2026)

Avisaste de que a veces se traba. Dos causas encontradas y corregidas:

- **Mirar qué tapa cada edificio** se llevaba casi dos tercios del procesador. En marcha se hace ahora cada 90 cm y repartido en tres fotogramas. El tiempo medio por fotograma, a 43 km/h por Whitehall, baja de 3,6 a 1,9 ms y el peor montaje de un edificio, de unos 50 a 26 ms.
- **Los materiales se preparaban dos veces.** Se pedía un tipo de sombra retirado de Three.js; el motor lo cambiaba al empezar y los volvía a compilar jugando.

Son tiempos de procesador medidos en el servidor, que no tiene GPU. **La fluidez en tu teléfono sigue sin medir.** Los retrovisores se dibujan de uno en uno y solo cuando están a la vista.
