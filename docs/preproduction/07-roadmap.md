# 7. Roadmap

Cada etapa termina con pruebas automáticas, una prueba en tu PC y tu visto bueno. «Compila» no es un criterio. No se fijan fechas: dependen de lo que revele la Etapa 0.

## Etapa 0 — Cimientos y mediciones
Estructura del repositorio, controles de calidad, fichas de licencia y comparación WebGL/WebGPU.
- [ ] Datos reales de tu PC registrados y presupuestos ajustados.
- [ ] Escena de carga sintética medida en tu PC durante 10 minutos con cada motor, con decisión de renderizador escrita.
- [ ] GitHub rechaza a propósito un activo sin licencia, uno demasiado pesado y una dependencia prohibida.
- [ ] LiDAR descargado y altura comprobada en edificios de altura conocida.
- [ ] Horarios de TfL descargados de nuevo en semana normal.

## Etapa 1 — Zona piloto: de Trafalgar Square a Parliament Square
> El [diseño detallado](../etapa-1/README.md) divide esta etapa en dos y propone cambiar los criterios de bordillos y alturas. Hasta que se apruebe, rige lo de abajo.

Un rectángulo de unos 600 × 1.200 m. Lo cruzan tres de las cuatro líneas y concentra los hitos más reconocibles, así que es un examen exigente en poco espacio.
- [ ] Errores de posición de bordillos y fachadas menores de 1 m en 20 puntos de control.
- [ ] Todos los carriles conectados; ningún hueco ni escalón mayor de 2 cm fuera de bordillos.
- [ ] Alturas LiDAR en al menos el 95 % de los edificios.
- [ ] Hitos piloto terminados y diez vistas aprobadas por ti.
- [ ] Objetivo de FPS cumplido en tu PC, con el 1 % peor por encima de 25 FPS.

## Etapa 2 — Autobús y conducción
Se empieza en paralelo con la Etapa 1; se cierra después.
- [ ] Modelo aprobado en las fases A–G de [02-autobus.md](02-autobus.md).
- [ ] Aceleración, frenada y radio de giro dentro del 10 % de valores con fuente.
- [ ] Mismo resultado de física a 30, 60 y 144 FPS.
- [ ] Una hora conduciendo sin atravesar suelo, vuelcos falsos ni bloqueos.
- [ ] Tú conduces la zona piloto con teclado y mando, y apruebas la sensación.

## Etapa 3 — Línea 24 completa y jugable
Se propone como primera línea porque usa el New Routemaster y atraviesa Westminster, Soho y Camden.
- [ ] Ida (35 paradas) y vuelta (41) recorridas de principio a fin por conductor automático y por ti.
- [ ] Puertas, subida, bajada, horario y resumen final funcionan en todas las paradas.
- [ ] Vuelta completa sin tirones superiores a 100 ms por carga de sectores.
- [ ] Memoria estable tras tres servicios seguidos.

En esta etapa el tráfico y los pasajeros son básicos.

## Etapa 4 — Ciudad viva
Tráfico con reglas británicas, peatones, pasajeros con destino.
- [ ] Batería de escenarios: rotonda, cebra, carril bus, caja amarilla, autobús parado, frenazo.
- [ ] Dos horas simuladas sin atasco permanente, colisión injustificada ni semáforo saltado.
- [ ] Coste del tráfico dentro del presupuesto en calidad baja.

## Etapa 5 — Ambiente, sonido e interfaz
- [ ] Día completo y todos los climas sin saltos de luz; peor caso (noche con lluvia) medido en tu PC.
- [ ] Todos los sonidos con licencia; mezcla aprobada por ti.
- [ ] Menús, mapa y ajustes utilizables con teclado y mando.

## Etapa 6 — Líneas 139, 29 y 17
Se añaden de una en una y cada una repite los criterios de la Etapa 3. El orden puede cambiar según los autobuses que use entonces cada línea. Se valora un segundo modelo de autobús.

## Etapa 7 — Versión publicable
- [ ] Revisión legal de marcas, diseño y datos.
- [ ] Prueba en al menos tres PC distintos, uno con gráfica integrada.
- [ ] Partida guardada, tutorial, créditos y accesibilidad.
- [ ] Dos semanas sin fallos graves abiertos.
