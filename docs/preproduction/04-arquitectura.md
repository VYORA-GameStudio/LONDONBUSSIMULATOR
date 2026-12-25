# 4. Arquitectura propuesta

## Lecciones de BUS SIMULATOR MALLORCA

Conclusiones de la lectura del repositorio anterior, resumidas porque este es público.

| Qué ocurrió | Regla para Londres |
|---|---|
| Las fases se cerraron sin medir en dispositivos reales | Ninguna etapa se cierra sin prueba en tu PC |
| GitHub solo comprobaba tipos y compilación; las pruebas de conducción se lanzaban a mano | Las pruebas esenciales bloquean la integración |
| Un vehículo quedó con licencia pendiente y otros modelos estaban sueltos en la raíz | Sin ficha de licencia, el activo no entra |
| Casi todas las alturas eran estimadas, con fachadas genéricas dibujadas por código | LiDAR para alturas; piezas y materiales hechos en Blender; hitos a mano |
| Muros invisibles cortaban recorridos válidos porque el límite dependía de sectores cargados | Transitabilidad definida por el grafo vial; cada línea se recorre entera en pruebas |
| La lógica de adelantamiento se añadió y se retiró en correcciones consecutivas | Reglas de tráfico escritas y con escenarios de prueba antes de programar |
| El arranque conectaba todos los sistemas a mano y algunos ficheros eran muy grandes | Módulos con contratos y dependencias controladas |
| Muchos sistemas en paralelo antes de asentar la calidad | Una zona pequeña terminada antes de ampliar |

Se conservan las ideas que funcionaron: paso fijo, carga por sectores en segundo plano, procesado de datos fuera del juego y Blender en GitHub.

## Decisiones técnicas

| Tema | Decisión | Motivo |
|---|---|---|
| Motor | Three.js, versión exacta fijada | Requisito del proyecto |
| Renderizador | **Pendiente**: WebGL 2 o WebGPU, según las mediciones en el PC del usuario | Hay [informes de WebGPURenderer más lento](https://discourse.threejs.org/t/webgpurenderer-2x-slower-cpu-and-5-10x-slower-first-frame-than-webglrenderer-on-many-mesh-scenes-r183-same-on-both-backends/91904) con muchas mallas; se decide midiendo |
| Lenguaje | TypeScript estricto, sin framework 3D adicional | Menos dependencias |
| Coordenadas | British National Grid (EPSG:27700), 1 unidad = 1 m, origen local en Londres | Escala 1:1 con desviación aproximada del 0,02 % y precisión suficiente en GPU |
| Sectores | 256 × 256 m | Unos 391 para un pasillo de 150 m a cada lado de las cuatro líneas |
| Física del autobús | Modelo propio a paso fijo; Rapier para colisiones y consultas | El [controlador de vehículos de Rapier](https://rapier.rs/javascript3d/classes/DynamicRayCastVehicleController.html) es genérico; un autobús pide masa, inercia, retardo y neumáticos propios |
| Formato 3D | GLB + Meshopt + KTX2 | Estándar y gratuito |

## Módulos

```
apps/game/          arranque y composición; sin lógica de juego
packages/
  core/             reloj de paso fijo, eventos, aleatorio con semilla, contratos
  world/            sectores, carga, memoria, terreno, límites
  roads/            grafo de carriles, prioridades, semáforos, consultas
  vehicles/         definición, puertas, luces, sistemas del autobús
  physics/          dinámica y colisiones
  traffic/          vehículos con IA
  people/           peatones, colas, pasajeros
  service/          líneas, horarios, paradas, evaluación
  environment/      hora, sol, clima, estado del suelo
  render/           materiales, sombras, niveles de detalle, presets
  audio/  ui/  config/
pipeline/
  geo/              datos reales -> sectores (Python)
  blender/          .blend y scripts -> GLB
  validate/         licencias, presupuestos, geometría
assets-src/         originales y fichas de licencia
```

Regla de dependencias: la simulación (`roads`, `physics`, `vehicles`, `traffic`, `people`, `service`, `environment`) **no importa Three.js**. Publica estados y `render` los dibuja. Así se prueba sin gráficos y puede moverse a un Worker. GitHub rechaza las importaciones prohibidas.

## Contratos en core

Diseño, aún sin programar. Resuelven relaciones que las reglas prohíben hacer directamente: cada módulo publica o lee un contrato de `core` y `apps/game` los conecta.

| Contrato | Contenido | Publica → lee |
|---|---|---|
| `Participant` | Identificador, tipo, posición, rumbo, velocidad, caja, carril y si es el jugador | `vehicles`, `traffic`, `people` → todos ellos. Permite ceder al peatón y ver el autobús en el grafo |
| `SurfaceState` | Adherencia y agua por tipo de suelo | `environment` → `physics`, `render`, `audio` |
| `Snapshot` | Dos últimos estados y fracción de interpolación | Simulación → `render`, `audio`, `ui` |
| `SectorData` | Versión de formato, origen, vía, colisión, suelo, edificios y fuentes de cada dato | `pipeline/geo` → `world`, `roads`, `physics` |
| `LaneGraph` | Carriles con sentido, anchura, velocidad, tipo, conexiones, cesiones y semáforos | `roads` → `traffic`, `people`, `service` |
| `ResourceOwner` | Quién usa cada recurso, su coste y cuándo liberarlo | `world`, `render` |
| `EventBus` | Avisos con tipo: puerta abierta, colisión, parada alcanzada | Todos |

Reglas comunes:
- **Cota:** metros sobre el nivel del mar británico (ODN), sin restar nada; Y = 0 es ODN 0.
- **Origen:** `ORIGIN` y el tamaño de sector viven en un único fichero de datos que leen TypeScript y Python.
- **Versión:** un sector con formato distinto se rechaza; no se intenta adivinar.
- **Cambios:** un contrato solo lo modifica Dirección, con sus pruebas.

## Flujo por fotograma

1. Leer controles.
2. Simular a 60 Hz fijos, con un máximo de pasos por fotograma. La física del autobús usa subpasos a 120 Hz.
3. Interpolar entre los dos últimos estados.
4. Actualizar cámara, animaciones y sonido.
5. Integrar datos cargados, con un tope de 2 ms por fotograma.
6. Dibujar.

## Sistemas

**Mundo y memoria**
- Cada sector tiene tres niveles: colisión y vía, ciudad cercana, y silueta lejana.
- La carga se anticipa siguiendo la ruta y la velocidad, no solo la distancia.
- La vía y la colisión tienen prioridad: si faltan, se avisa y se frena la simulación, sin muros invisibles.
- Cada recurso tiene dueño y contador de uso. Si se supera el presupuesto, se libera lo más lejano.
- Una prueba da vueltas entre sectores y falla si la memoria no vuelve a su nivel.

**Conducción**
- Masa variable según pasajeros, transferencia de carga, neumáticos con límite de adherencia, frenos con retardo, retención, balanceo por el piso superior y suelo mojado.
- Volante a la derecha y circulación por la izquierda desde el primer día.
- Valores comparados con cifras publicadas, no «a ojo».

**Tráfico**
- Grafo de carriles con reglas británicas: ceda, rotondas, carril bus, cajas amarillas, semáforos y pasos de cebra.
- Tres niveles: completo cerca, simplificado a media distancia y estadístico lejos.
- El autobús del jugador es un participante más del mismo grafo.

**Pasajeros y servicio**
- Pasajeros con origen y destino, cola, subida por la puerta delantera, asiento o de pie y bajada.
- La demanda es una simulación propia y se declarará así: no hay datos verificados por parada.
- El horario se guarda como copia con fecha. La puntuación usa puntualidad, suavidad, seguridad y accesibilidad.

**Ambiente, sonido e interfaz**
- El sol se calcula para la latitud y fecha de Londres. Lluvia, charcos, niebla y noche comparten un único estado, que también lee la física.
- Sonido por capas y espacial, solo con grabaciones propias o CC0.
- Interfaz en HTML sobre el 3D, preparada para español e inglés, con velocidad en mph.
- Calidad automática por medición, con ajuste manual.

## Control de calidad

Cada propuesta de cambio debe superar tipos, pruebas de lógica, reglas de dependencias, licencias, presupuestos de activos, recorrido automático y capturas comparadas. Los FPS se miden aparte, en tu PC.

El repositorio guarda originales y scripts. Los mundos generados no se guardan como miles de binarios en el historial. Los artefactos de GitHub caducan, así que su distribución queda por decidir en la Etapa 1; un `.blend` tampoco puede pasar de 10 MB.
