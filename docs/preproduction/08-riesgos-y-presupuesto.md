# 8. Riesgos y presupuesto

## Riesgos

| Riesgo | Nivel | Respuesta |
|---|---|---|
| No conocemos tu PC | Alto | Ejecutar la auditoría antes de la Etapa 0 |
| Calidad artística del autobús hecho con scripts de Blender | Alto | Aprobación por fases; si falla la fase C, valorar modelo de reserva o ayuda de un modelador |
| Derechos sobre el diseño del autobús, roundel y marca TfL | Alto si se publica | Sin logotipos, operador ficticio, piezas sustituibles y consulta a TfL |
| LiDAR comprobado solo en la zona piloto; no recoge remates finos | Bajo | Medir cada zona nueva; hitos modelados a mano |
| Fachadas sin datos de aspecto | Alto | Familias modulares y revisión manual solo en las rutas |
| Alcance: unos 45 km de recorridos por sentido | Alto | Zona piloto, luego una línea; no ampliar sin cerrar |
| Memoria y tirones al cargar | Medio | Presupuestos, carga anticipada y pruebas de vuelta completa |
| Reglas de tráfico conflictivas | Medio | Escenarios escritos antes que el código |
| Condiciones de OSM al distribuir datos | Medio | Datos separados, créditos visibles, revisión antes de publicar |
| Recorridos y autobuses reales cambian | Medio | Copia con fecha; actualización voluntaria |
| Repositorio público | Medio | No subir modelos sin permiso de redistribución ni datos personales |
| Cambios de Three.js | Bajo | Versión fija y actualización en rama aparte |

## Presupuesto

**Gasto añadido: 0 €. Todo lo elegido tiene uso gratuito.**

| Recurso | Coste | Límite que vigilar |
|---|---|---|
| Blender, Three.js y demás herramientas | 0 € | Ninguno |
| Datos OSM, TfL y LiDAR | 0 € | Límite de peticiones; descargar una vez y guardar copia |
| Texturas CC0 | 0 € | Guardar ficha de licencia |
| GitHub | 0 € | Los activos grandes en LFS tienen [10 GiB de espacio y 10 GiB de tráfico al mes](https://docs.github.com/en/billing/concepts/product-billing/git-lfs); superarlo se factura. **No se usará LFS** |
| Publicación web futura | 0 € | Cloudflare Pages gratis: [20.000 ficheros y 25 MiB por fichero](https://developers.cloudflare.com/pages/platform/limits/); decidir más adelante |

Tu plan de Claude no está incluido: es un gasto que ya tienes. El trabajo sí consume su cuota, y por eso se limita el número de agentes.

Si algún servicio pidiera tarjeta o superara su nivel gratuito, se detiene su uso y se te consulta.
