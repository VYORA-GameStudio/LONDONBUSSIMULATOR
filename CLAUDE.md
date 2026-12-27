# LONDON BUS SIMULATOR

Simulador con Three.js y Blender. Plan en `docs/preproduction/`; estado en `docs/etapa-1/estado-1a.md`.

## Reglas
- Coste cero: ni API, ni servicios, ni activos de pago. No usar Git LFS.
- No inventar datos reales. No integrar activos sin ficha `<activo>.license.json`.
- El repositorio es público: ni datos personales ni modelos sin permiso de redistribución.
- Ramas y propuestas de cambio; nunca integración automática. El usuario aprueba.
- PC y móvil. En el móvil, solo calidad media y a pantalla completa en horizontal; la interfaz se diseña primero para él.
- Una etapa no se cierra sin prueba en el PC del usuario.
- Documentación y mensajes en español.

## Comandos
- `npm run check`: tipos, pruebas, validación y compilación del medidor.
- `npm run bench:smoke`: prueba del medidor en Chromium (necesita Playwright).
- `npm run demo:dev` y `npm run demo:smoke`: muestra visual de la Etapa 1A (`apps/muestra`); las vistas de prueba están en `apps/muestra/test/views.ts`.
- `npm run demo:smoke:movil`: prueba táctil en un móvil emulado, tras `npm run demo:web`.
- `pipeline/geo/sector.py`: genera el sector; los ajustes a mano van en `parliament_street.json` y el suelo de alrededor sale de `around.py`.
- `pipeline/blender/build_city.sh <python> <blender> [treasury|tower|east|foreign_office|cabinet_office|defence|banqueting_house|horse_guards|parliament|parliament_towers|westminster_hall|abbey|st_margarets|treasury_south|treasury_west|treasury_towers|treasury_courts|foreign_office_rest|westminster_bridge|downing_street|county_hall|old_war_office|st_thomas|st_thomas_modern|duck_island|blue_bridge|buckingham_palace|buckingham_ranges|victoria_memorial|admiralty|citadel|admiralty_arch|admiralty_house|nelsons_column|trafalgar_square|national_gallery|st_martin|canada_house|south_africa_house|dover_house|charing_cross|whitehall_north|whitehall_south|hotel_metropole|hotel_victoria|whitehall_22|hotel_scotland_yard|liberal_club|whitehall_court|hungerford|embankment_place|station_hotel|eleanor_cross|embankment_station|playhouse|west_strand|london_eye|monuments|statues|parade|facade|street|pieces|all]`: reconstruye los activos de ciudad.
- `node pipeline/blender/materials.ts`, `node pipeline/blender/far.ts` y `node pipeline/geo/occluders.ts`, en ese orden: materiales comunes, versiones lejanas y alturas que tapan; se rehacen si cambia un edificio (`build_city.sh` ya lo hace) y las dos últimas también si cambia el sector.
- `python pipeline/geo/test/test_geo.py`: pruebas de los datos, sin red.
- `python pipeline/service/lines.py`: líneas, paradas y recorridos desde la API abierta de TfL.
- `node pipeline/audio/voice.mjs <carpeta>`: avisos hablados con voz sintética; las instrucciones van en el archivo.
- `<blender> -b -P pipeline/blender/people/driver.py`: conductor con esqueleto; opciones en el archivo.
- `pipeline/blender/bus/build_interior.sh <blender>`: interior del autobús; el exterior sale de `pipeline/blender/bus/build.py`.
- `tools/blender/install.sh`: Blender 5.2.6 LTS verificado.
- `pipeline/geo/`: `pip install -r requirements.txt` y después `fetch_lidar.py`, `fetch_overture.py`, `building_heights.py`, estos dos con `--zona westminster`.

## Arquitectura
Los módulos de `packages/` se importan como `#nombre`. Las dependencias permitidas están en `pipeline/validate/rules.ts`; la simulación no importa Three.js. El renderizador (WebGL o WebGPU) está pendiente de las mediciones del usuario: nada de sombreadores propios hasta entonces.

La sesión principal es Dirección: posee `packages/core`, `packages/config`, `apps/` y `docs/`. Hay cinco perfiles en `.claude/agents/`; como máximo tres a la vez y solo si la tarea lo justifica.
