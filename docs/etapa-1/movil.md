# Móvil

El juego es para PC y móvil. Reglas tuyas del 25-12-2026: en el móvil **solo calidad media** y **a pantalla completa en horizontal**.

## Qué hace

- La interfaz se escribe primero para el móvil; el PC la adapta con la clase `raton`.
- Un aparato es móvil si se maneja con el dedo y no admite ratón. Un portátil táctil sigue siendo un PC. `#movil=1` o `#movil=0` lo fuerza para probar.
- La calidad queda fija en media aunque el enlace pida otra, y el motor es WebGL.
- Entrada con «Jugar a pantalla completa». En vertical pide girar el móvil y deja de dibujar.
- Palanca para andar, arrastrar para mirar, pellizco para acercar, y botones de correr, volar, subir, bajar, seguir al autobús, cambiar de vista y menú.
- Se puede instalar desde el navegador («Añadir a pantalla de inicio»).

## Rendimiento

Si el móvil baja de 52 FPS, reduce solo la **resolución** (hasta el 55 %) y la recupera al superar 57 de forma estable. Si bajarla no ayuda, por ejemplo en ahorro de batería, la devuelve a su sitio. Las sombras se refrescan en uno de cada dos fotogramas. Modelos, texturas y distancia de detalle son los de calidad media.

**Probado por ti en un iPhone 18 Pro Max (25-12-2026):** gráficos bien, algún pantallazo negro y algo de fluidez por ganar. Cambios hechos a raíz de eso:

- **Pantallazos negros.** El lienzo se vaciaba al cambiar la resolución después de dibujar. Ahora cambia justo antes. La prueba automática pasó de 5 fotogramas negros en 13 cambios a ninguno en 10. Falta confirmarlo en tu teléfono.
- **Fluidez.** Los edificios se dibujan en un lote por material: las vistas más cargadas bajan de unas 1.550 llamadas a unas 260. El JavaScript por fotograma bajó de unos 10 ms a 3,5 ms en el servidor. No hay medida de FPS: el servidor no tiene GPU.

**Segundo aviso tuyo (25-12-2026): la pantalla y la palanca fallan.** Causas encontradas en el código y corregidas:

| Qué pasaba | Ahora |
|---|---|
| Los botones no respondían con la palanca pulsada: el iPhone no envía la pulsación de un segundo dedo | Responden al tocar, no al soltar |
| Siguiendo al autobús, la palanca y la mirada se peleaban con la cámara | El dedo gira alrededor del autobús; mover la palanca deja de seguirlo y te baja a pie |
| Al dejar de volar podías caer dentro de un edificio y quedarte bloqueado | Caes en el punto libre más cercano |
| Un dedo perdido dejaba la palanca o la mirada enganchadas | Se sueltan al no quedar dedos en la pantalla |
| Gestos del navegador (zoom, desplazamiento) movían la página | Bloqueados durante el juego |
| Al girar el móvil, el lienzo podía quedarse con el tamaño antiguo | Se ajusta cuando cambia de verdad |
| La resolución subía y bajaba sin parar | Necesita dos medidas malas seguidas y deja de insistir |

Además, arrastrar a la derecha mira ahora a la derecha; antes iba al revés. La palanca acompaña al pulgar si se sale de su círculo. **No se ha podido probar en un iPhone real**, solo en dos móviles emulados.

Siguen siendo hasta 2,67 millones de triángulos, por encima de los 2 previstos para calidad media: en teléfonos modestos puede no ir fluida.

## Límites conocidos

- En iPhone, según la versión, el navegador puede no permitir la pantalla completa ni el bloqueo del giro. La alternativa es instalarlo en la pantalla de inicio.
- Aún no se conduce: ni en PC ni en móvil. Los mandos táctiles de conducción llegarán con la física del autobús.

## Pruebas

`npm run demo:web` y `npm run demo:smoke:movil` recorren todo lo anterior con toques en un móvil emulado (`--movil "iPhone SE (3rd gen)"` para otro modelo). No sustituyen a un teléfono real.
