# Etapa 0 — Cimientos y mediciones

Actualizado: 24-12-2026. **Estado: abierta.** Falta medir en el PC del usuario y repetir los horarios en enero.

## Criterios

| Criterio | Estado | Evidencia |
|---|---|---|
| Datos del PC y presupuestos ajustados | **Pendiente** | Necesita al usuario |
| 10 minutos de carga en el PC y elección de renderizador | **Pendiente** | Medidor listo y probado sin GPU |
| Rechazo de activo sin licencia, activo pesado y dependencia prohibida | Cumplido | Pruebas en `pipeline/validate/test`, ejecutadas en GitHub, y ensayo local con ficheros malos |
| LiDAR descargado y alturas comprobadas | Cumplido en la zona piloto | Ver abajo |
| Horarios de TfL en semana normal | **Pendiente** | `fetch_tfl.py` se niega a hacerlo entre el 19-12 y el 10-1 |

## Qué hay

- `packages/core`: reloj de paso fijo, aleatorio reproducible y coordenadas. Una prueba exige el mismo resultado a 30, 60 y 144 FPS.
- `packages/config`: presupuestos de calidad, todavía hipotéticos.
- `pipeline/validate`: licencias, presupuestos de modelos y reglas de arquitectura.
- `pipeline/geo`: descarga de LiDAR, edificios y TfL, y cálculo de alturas.
- `apps/bench`: medidor gráfico en un solo HTML.
- `.github/workflows/ci.yml`: ejecuta todo lo anterior salvo las descargas.
- `.claude/agents`: cinco perfiles; el sexto, Dirección, es la sesión principal.

Las carpetas del resto de módulos se crearán cuando tengan contenido.

## Medidor gráfico

Dibuja una calle artificial con las llamadas y triángulos de cada presupuesto, en WebGL y WebGPU, y mide sin el límite del monitor. Se leyeron los píxeles de ambos motores y dibujan la misma escena.

Uso: abrir el HTML en Chrome o Edge, pulsar «1. Medir», después «2. Prueba de 10 minutos» y copiar el resultado. GitHub guarda el HTML en cada ejecución de CI, como artefacto `medidor-grafico`.

Límites conocidos:
- La escena es más simple que el juego: un resultado justo significa que el juego no cabrá.
- Los tiempos obtenidos en este servidor, sin GPU, no dicen nada del rendimiento real y no se usan.
- En Chromium sin GPU, WebGPU dibuja en memoria pero falla al mostrar en pantalla, incluso sin Three.js. La prueba larga con WebGPU solo puede comprobarse en el PC; si falla, el medidor avisa y la repite con WebGL.
- La versión 1 contaba fotogramas enviados y no terminados en la prueba larga de WebGPU. **Sus resultados no valen**; usar la versión 2.
- El navegador no revela la VRAM y puede redondear la RAM. Para eso está `tools/audit/audit-pc.ps1`.

## Alturas con LiDAR

El servicio WCS sigue limitado, pero la descarga oficial por teselas funciona, con errores 404 y 502 pasajeros que el script reintenta. Las ocho teselas (536 MB) quedan fuera de Git.

| Medida en Trafalgar–Parliament Square | Resultado |
|---|---|
| Terreno y superficie sin dato | 0 % |
| Edificios de 30 m² o más con altura | 355 de 365 (**97,3 %**) |
| Los mismos, con altura o plantas en OSM | 215 de 365 |

**Comprobación con alturas publicadas**

| Monumento | LiDAR (máximo) | Publicado |
|---|---|---|
| Victoria Tower | 97,9 m | 98,5 m |
| Elizabeth Tower | 90,6 m | 96 m |
| St Martin-in-the-Fields | 53,4 m | 59 m |
| Nelson's Column | 14,1 m | 51,6 m |

Conclusiones:
- En torres anchas el dato es bueno. En remates finos se queda corto, y la columna de Nelson no aparece. Los hitos se modelan a mano con medidas publicadas.
- **Las alturas de OSM/Overture no son fiables aquí**: el tejado LiDAR queda 6 m por encima de mediana (41 edificios comparables), con casos de 20 m frente a 40. Tendrá prioridad el LiDAR.
- La altura de cada edificio es el percentil 90 de sus celdas: representa el tejado, no la cornisa. Falta separar ambas para dibujar bien las fachadas.
- El rectángulo piloto deja fuera la mitad sur del Palacio de Westminster, con Victoria Tower. Se ampliará al empezar la Etapa 1 para que el edificio esté completo.
- Comprobado solo en la zona piloto, no en las cuatro líneas.
