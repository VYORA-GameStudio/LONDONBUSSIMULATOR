# 2. Investigación del autobús

Consulta: 24-12-2026. Los datos de Sketchfab (licencia, caras, materiales) proceden de su API oficial. **No se ha descargado ni integrado ningún modelo**: el aspecto se juzgó por la imagen de la ficha y no se ha inspeccionado la malla por dentro.

## Conclusión

**Ningún modelo gratuito encontrado alcanza el nivel.** Se propone crear el autobús en Blender, con el **New Routemaster** como referencia.

## Candidatos

| Modelo | Autor | Licencia | Caras | Valoración |
|---|---|---|---|---|
| [London bus](https://sketchfab.com/3d-models/8249312947ab4973b92ecd90894782b3) | MegaScale3D. | CC BY | 147.738 | Único New Routemaster gratuito. Etiquetado «ia», un solo material, rótulo y faros deformados, cristales pintados. **Descartado** |
| [Wright Gemini 2, Dublín](https://sketchfab.com/3d-models/fef3a71354d045d3b6df3ac3a79cc7bd) | SamhailB17 | Free Standard | 363.970 | Exterior limpio y dos puertas. Cristales negros, sin interior a la vista, librea irlandesa. Mejor opción de reserva |
| [Enviro400, Dublín](https://sketchfab.com/3d-models/562ea0f42e4b4e0e8ed5a6518fffda93) | SamhailB17 | Free Standard | 504.576 | Similar; modelo de 2008 |
| [Routemaster Double Decker](https://sketchfab.com/3d-models/f2856d65c34043d9bd838f4f61eda442) | niev | CC BY | 5.173.258 | Clásico bonito, no moderno; malla inviable sin rehacerla |
| [AEC Regent III](https://sketchfab.com/3d-models/b5748f1728cd48d09b7eed65cfbca4da) | ReneKoh | CC BY | 509.339 | Buen acabado, pero de mediados del siglo XX |
| [London Bus AEC look-alike](https://sketchfab.com/3d-models/2e32927de49e42fe913ec01c097fb257) | robinmikart | CC BY | 95.161 | Buen acabado, pero de los años 30 |
| [ADL Enviro400 (WIP)](https://sketchfab.com/3d-models/536bee3ae26940e4a13a13ba33095326) | davethefan | CC BY | 12.996 | Inacabado, sin texturas |
| [AEC Routemaster](https://sketchfab.com/3d-models/5bac3aaffd6c491081714d64afcfb372) | atanveer | CC BY-SA | 117.734 | Escaneo con geometría rota |
| [Double decker bus](https://sketchfab.com/3d-models/d32e488631a64f19917e7e2898a12c60) | vacall | CC BY-ND | 171.276 | La licencia prohíbe modificarlo |
| [Wright Eclipse Gemini](https://sketchfab.com/3d-models/59c9ffc0d5034a6ea4d81073f1c8ba70) | vj32621 | CC BY declarada | 7.646 | El título indica que procede de otro juego comercial: licencia no fiable. **Prohibido** |
| [London Bus – New Routemaster](https://sketchfab.com/3d-models/london-bus-new-routemaster-e89ea96c802b4a2d91553e3e3d2dc7c3) | sebipaps | De pago | 1.033.689 | Incumple el presupuesto cero |
| [Routemaster London](https://sketchfab.com/3d-models/routemaster-london-double-decker-bus-ce12c27d02314749a95bb5b3dc7e7451) | SQUIR3D | De pago, Editorial | 1.461.314 | Coste y licencia incompatibles |

Otras bibliotecas:

- **OpenGameArt:** la búsqueda no dio ningún autobús londinense. Solo se localizó [3D Bus](https://opengameart.org/content/3d-bus) (CC0), genérico.
- **Segunda búsqueda (24-12-2026):** solo aparecieron New Routemaster y Enviro400 de pago, uno de ellos con licencia editorial, y un [Routemaster clásico](https://blendswap.com/blend/8977) anunciado como CC BY en BlendSwap cuyo autor lo publica como no comercial en Sketchfab. Ninguno cambia la conclusión.
- **CGTrader y Free3D:** bloquean la lectura automática y no se ha eludido el bloqueo. Aparecen dos pistas **sin verificar**: [London buses lowpoly](https://www.cgtrader.com/free-3d-models/vehicle/bus/london-buses-lowpoly-model) y [Routemaster](https://free3d.com/3d-model/routemaster-london-double-decker-bus-3154.html).

**Aviso sobre «Free Standard»:** la API la resume como uso mundial, comercial o no, y en obras derivadas, «con restricciones básicas». No se pudo leer el texto completo. Hasta leerlo, esos modelos no pueden subirse a este repositorio público.

## Por qué el New Routemaster

- Es el autobús londinense moderno más reconocible: frontal asimétrico, cristal que sigue las escaleras, tres puertas y dos escaleras.
- Es el vehículo real de la línea 24. El 24-12-2026, los 20 vehículos en servicio que mostraba la API de TfL en las líneas 24 (13) y 17 (7) llevaban matrícula LTZ, la serie reservada a este modelo.
- Hay medidas oficiales de fabricación publicadas por TfL.

| Dato | Valor |
|---|---|
| Largo × ancho × alto | 11.232 × 2.520 × 4.420 mm (2.970 mm de ancho con espejos) [1, 2] |
| Distancia entre ejes | **6.000 mm** [1, 3] |
| Voladizo delantero / trasero | **2.611 / 2.621 mm** [1, 3] |
| Círculo de giro | **21,8 m** [3], sin indicar si es entre paredes o bordillos |
| Escalón, puertas 1 y 2 / 3 | 315 / 335 mm; arrodillado, 270 / 335 mm [1] |
| Altura libre interior | Abajo 2.070 mm, arriba 1.810 mm [1] |
| Neumáticos | Delante 315/60 R22,5; detrás 275/70 R22,5 [1] |
| Peso en vacío | 12.000 kg [1, 2]; Wikipedia da 12,65 t |
| Capacidad | 87: abajo 22 sentados, arriba 40 y 25 de pie, más 1 silla de ruedas [1]; Wikipedia da 80 |
| Propulsión | Híbrido en serie [1]; motor de 4,5 l y 138 kW, batería de 18 kWh (Wikipedia) |

Fuentes, consultadas el 24-12-2026:
1. [Contrato de TfL con Wrightbus](https://content.tfl.gov.uk/new-bus-for-london-design-supply-and-maintenance-contract.pdf), especificación de fabricación, revisión D (15-3-2013), página 258 del PDF.
2. [Especificación de renovación, TfL](https://foi.tfl.gov.uk/FOI-1423-2223/New%20Routemaster%20Technical%20Specification%20FOI.pdf).
3. [Guía de paradas accesibles de TfL, 2017](https://content.tfl.gov.uk/bus-stop-design-guidance.pdf), página 50. Da 2.550 mm de ancho; se usan los 2.520 mm de las otras dos.

**Siguen sin fuente:** reparto de peso por eje, ángulo de giro de las ruedas, relación de dirección y cotas de carrocería como pilares y ventanas. Lo último se deducirá de fotografías y se marcará `estimado`. Los documentos se citan; no se copian en el repositorio.

Las otras líneas usan otros autobuses. Según Wikipedia, la 29 usa Volvo B5LH con carrocería Wright y la 139 Enviro400H MMC y Volvo B5LH. Una web de aficionados anuncia BYD BD11 eléctricos para la 29 desde el 9-1-2027. Hasta tener un segundo modelo, las cuatro líneas usarían el New Routemaster, con aviso de que es una licencia del juego.

## Derechos: decisión necesaria

- TfL [solicitó en 2010 el registro del diseño exterior](https://tigris.tfl.gov.uk/info-for/media/press-releases/2010/may/mayor-unveils-iconic-final-design-for-londons-new-bus). Un registro británico puede durar hasta 25 años. **No se ha comprobado si sigue vigente.**
- El [roundel exige permiso](https://tfl.gov.uk/info-for/business-and-advertisers/logo-requests), y TfL gestiona licencias comerciales de marca.
- La ley excluye los actos privados y no comerciales. Un juego publicado, aunque sea gratis, puede no estar cubierto. Esto no es asesoramiento jurídico.

Propuesta: carrocería fiel en proporciones, **sin roundel, sin logotipos y con operador ficticio**. Las señas más distintivas se modelan como piezas separadas para poder sustituirlas. Antes de publicar, consultar a TfL.

## Plan de creación en Blender

| Fase | Resultado | Se acepta si |
|---|---|---|
| A. Referencias | Ficha de medidas y fotos con autor y licencia | Cada medida tiene fuente; las fotos solo se usan como guía |
| B. Volumen | Bloque a escala | Error máximo de 2 cm en las cotas publicadas; tú apruebas la silueta |
| C. Exterior | Carrocería, cristales, ruedas, luces, tres puertas | Reflejos limpios, sin caras invertidas ni solapes; apruebas 8 vistas |
| D. Cabina | Volante a la derecha, mandos, pantallas, espejos | Mandos animables; visibilidad correcta desde el asiento |
| E. Interior | Dos pisos, dos escaleras, asientos, barras | Se recorre con cámara sin huecos; 62 asientos |
| F. Materiales | Pintura, cristal, goma, tejido propio | Texturas propias o CC0; sin copiar tapicerías de TfL |
| G. Juego | Niveles de detalle, colisión, nombres de piezas | Presupuesto cumplido y validación automática |

| Nivel | Triángulos | Uso |
|---|---|---|
| Exterior LOD0 | 80.000 | Vehículo del jugador |
| Interior y cabina | 100.000 | Solo jugador; se carga por zonas |
| LOD1 / LOD2 / LOD3 | 25.000 / 6.000 / 800 | Tráfico y distancia |

Texturas: hasta 4 juegos de 2048 px en KTX2 para el jugador; 1024 px en calidad baja.

Las piezas móviles llevan nombre y pivote fijos (`door_front_L`, `wheel_FL`, `steering_wheel`…). Un validador rechaza el GLB si falta alguna.
