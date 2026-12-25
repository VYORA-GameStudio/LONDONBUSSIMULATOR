# Revisión independiente de la Etapa 0

24-12-2026, sobre la versión `32bb6f6`. La hizo un agente que no había escrito el código, en una copia limpia y con el encargo de refutar la documentación. No es una auditoría humana ni externa.

**Conclusión:** la Etapa 0 demostraba herramientas que arrancan y datos que existen. No demostraba alturas correctas edificio a edificio, una descarga robusta ni rendimiento. **Nada de lo hecho hasta ahora es simulador en funcionamiento.**

## Hallazgos y resolución

| N.º | Hallazgo | Resolución |
|---|---|---|
| B1 | El 97,3 % de alturas medía que hubiera dato, no que fuera correcto: moviendo las plantas seguía saliendo un 85 % | **Corregido.** Tres estados con control negativo. El dato bueno es 82,7 % |
| B2 | Los monumentos validan el máximo, no la altura que se usará | **Documentado.** Falta una referencia independiente para edificios corrientes |
| B3 | La arquitectura pedía relaciones entre módulos que las reglas prohibían | **Corregido en el diseño** con contratos en `core`, que se programan al empezar la Etapa 1 |
| I1 | Era falso que el descargador reintentase 404 y 502 | **Corregido** y probado con servidor simulado |
| I2 | Aceptaba ZIP truncados y podía dejar ficheros a medias | **Corregido**: comprobación completa, escritura atómica y huella SHA-256 |
| I3 | Podía terminar bien aunque faltasen teselas | **Corregido**: calcula las que tocan y falla si falta alguna |
| I4 | No constaba la fecha de los vuelos | **Corregido**: de 12-2017 a 03-2021, en el manifiesto |
| I5 | Cifras publicadas sin script que las regenere | **Parcial**: paradas e inventario de la zona ya tienen script. El resto se marca como medición puntual |
| I6 | El control de TfL podía aceptar un horario especial | **Corregido**: festivos oficiales, tres tipos de día y descarga completa o nada |
| I7 | El validador se esquivaba con facilidad | **Corregido**: análisis sintáctico y lista blanca; las evasiones son ahora pruebas |
| I8 | El medidor trataba distinto a cada motor y solo probaba uno en la prueba larga | **Corregido** en la versión 3. **Las versiones 1 y 2 no valen** |
| I9 | Un documento daba WebGL por elegido | **Corregido**: decisión pendiente |
| I10 | Los scripts geográficos solo servían para una zona | **Corregido** con `--zona` |
| M1 | CI no ejecutaba nada de Python | **Corregido** |
| M2 | Dependencias transitivas de Python y Playwright sin fijar | **Corregido** |
| M3 | «OSM no es fiable» era más de lo que prueban los datos | **Matizado** |
| M5 | Los artefactos de GitHub caducan: no sirven para distribuir mundos | **Abierto**: se decide en la Etapa 1 |
| M6 | El repositorio público no tiene licencia | **Abierto**: decisión del usuario. Sin ella, nadie tiene permiso para reutilizarlo |

**Comprobado después:** la rama `main` no está protegida en GitHub. Los controles se ejecutan y avisan, pero no impiden integrar un cambio que falle. Activarlo es un ajuste del propietario.

## Lo que la revisión confirmó

- Instalación limpia, tipos y pruebas pasan; las dependencias de Python se instalan en un entorno nuevo.
- Los ocho ZIP están íntegros y los datos brutos no están en Git.
- Las cifras de altura y el CSV de paradas se reproducen.

## Lo que sigue sin comprobar

- Rendimiento en una GPU real, y WebGPU en pantalla.
- `audit-pc.ps1` en un Windows real.
- El validador detecta descuidos, no ataques: alguien decidido aún podría engañarlo.
