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

Si el móvil no llega a 27 FPS, baja solo la **resolución** (hasta el 60 %) y la recupera por encima de 50. Las sombras se refrescan en uno de cada dos fotogramas. Modelos, texturas y distancia de detalle son los de calidad media.

**Sin medir en ningún teléfono.** La escena usa hasta 2,66 millones de triángulos y unas 1.600 llamadas, por encima de los 2 millones y 500 previstos para calidad media: es posible que en teléfonos modestos no vaya fluida. La descarga ronda los 50 MB.

## Límites conocidos

- En iPhone, según la versión, el navegador puede no permitir la pantalla completa ni el bloqueo del giro. La alternativa es instalarlo en la pantalla de inicio.
- Aún no se conduce: ni en PC ni en móvil. Los mandos táctiles de conducción llegarán con la física del autobús.

## Pruebas

`npm run demo:web` y `npm run demo:smoke:movil` recorren todo lo anterior con toques en un móvil emulado (`--movil "iPhone SE (3rd gen)"` para otro modelo). No sustituyen a un teléfono real.
