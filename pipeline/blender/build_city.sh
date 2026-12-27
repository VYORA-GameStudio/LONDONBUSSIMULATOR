#!/usr/bin/env bash
# Reconstruye los activos de la muestra desde cero: texturas, .blend, GLB comprimidos.
# Uso: pipeline/blender/build_city.sh <python con numpy y Pillow> <blender> [treasury|tower|east|foreign_office|cabinet_office|defence|banqueting_house|horse_guards|parliament|parliament_towers|westminster_hall|abbey|st_margarets|treasury_south|treasury_west|treasury_towers|treasury_courts|foreign_office_rest|westminster_bridge|downing_street|county_hall|old_war_office|st_thomas|st_thomas_modern|duck_island|blue_bridge|buckingham_palace|buckingham_ranges|victoria_memorial|admiralty|citadel|admiralty_arch|admiralty_house|nelsons_column|trafalgar_square|national_gallery|st_martin|canada_house|south_africa_house|dover_house|charing_cross|whitehall_north|whitehall_south|hotel_metropole|hotel_victoria|whitehall_22|hotel_scotland_yard|liberal_club|whitehall_court|hungerford|embankment_place|station_hotel|eleanor_cross|embankment_station|playhouse|west_strand|london_eye|monuments|statues|parade|facade|street|pieces|all]
set -euo pipefail
cd "$(dirname "$0")/../.."
python=$1 blender=$2 what=${3:-all} city=pipeline/blender/city tmp=data/build/city
mkdir -p "$tmp/tex" assets-src/buildings/treasury assets-src/street assets-src/landmarks
run() { "$blender" -b --factory-startup --python-exit-code 1 -P "$@"; }
if [[ $what == all || $what == treasury ]]; then
  "$python" $city/stone.py "$tmp/tex"
  run $city/build_treasury.py -- "$tmp/tex" "$tmp/treasury"
  for l in 0 1; do node pipeline/blender/pack.ts "$tmp/treasury/lod$l.glb" assets-src/buildings/treasury/lod$l.glb; done
  cp "$tmp/treasury/treasury.blend" assets-src/buildings/treasury/
fi
if [[ $what == all || $what == east ]]; then
  "$python" $city/stone.py "$tmp/tex"
  "$python" $city/brick.py "$tmp/tex"
  run $city/build_east.py -- "$tmp/tex" "$tmp/east"
  mkdir -p assets-src/buildings/east
  # la piedra ya viaja en buildings/treasury
  for l in 0 1; do node pipeline/blender/pack.ts "$tmp/east/lod$l.glb" assets-src/buildings/east/lod$l.glb piedra_lisa,piedra_sillar,piedra_rustica,piedra_vermiculada; done
  cp "$tmp/east/east_north.blend" "$tmp/east/east_south.blend" assets-src/buildings/east/
fi
for block in foreign_office cabinet_office defence banqueting_house horse_guards parliament parliament_towers westminster_hall abbey st_margarets treasury_south treasury_west treasury_towers treasury_courts foreign_office_rest westminster_bridge downing_street county_hall old_war_office st_thomas st_thomas_modern duck_island blue_bridge buckingham_palace buckingham_ranges victoria_memorial admiralty citadel admiralty_arch admiralty_house nelsons_column trafalgar_square national_gallery st_martin canada_house south_africa_house dover_house charing_cross whitehall_north whitehall_south hotel_metropole hotel_victoria whitehall_22 hotel_scotland_yard liberal_club whitehall_court hungerford embankment_place station_hotel eleanor_cross embankment_station playhouse west_strand; do
  if [[ $what == all || $what == "$block" ]]; then
    "$python" $city/stone.py "$tmp/tex"
    [[ $block != downing_street && $block != county_hall && $block != st_thomas && $block != duck_island && $block != admiralty && $block != admiralty_house && $block != whitehall_* && $block != hotel_* && $block != liberal_club && $block != whitehall_court && $block != hungerford && $block != embankment_place && $block != station_hotel && $block != eleanor_cross && $block != embankment_station && $block != playhouse && $block != west_strand ]] || "$python" $city/brick.py "$tmp/tex"
    [[ $block != citadel ]] || "$python" $city/creeper.py "$tmp/tex"
    shared=
    case $block in treasury_*|foreign_office_rest|westminster_bridge|county_hall|old_war_office|st_thomas*|duck_island|blue_bridge|buckingham_*|victoria_memorial) shared=piedra_lisa,piedra_sillar,piedra_rustica,piedra_vermiculada ;; esac  # esas imágenes ya viajan en buildings/treasury
    [[ $block != admiralty* && $block != whitehall_* && $block != hotel_* && $block != liberal_club && $block != whitehall_court && $block != hungerford && $block != embankment_place && $block != station_hotel && $block != eleanor_cross && $block != embankment_station && $block != playhouse && $block != west_strand ]] || shared=piedra_lisa,piedra_sillar,piedra_rustica,ladrillo,pizarra
    [[ $block != citadel ]] || shared=piedra_lisa,piedra_sillar,piedra_rustica,piedra_vermiculada
    case $block in nelsons_column|trafalgar_square|national_gallery|st_martin|canada_house|south_africa_house|charing_cross)
      "$python" $city/ground.py "$tmp/tex"
      shared=piedra_lisa,piedra_sillar,piedra_rustica,losa,granito_claro,piedra_bath ;;
    esac
    if [[ $block == dover_house ]]; then
      for map in brick creeper ground; do "$python" $city/$map.py "$tmp/tex"; done
      shared=piedra_lisa,piedra_sillar,piedra_rustica,losa,ladrillo,pizarra,enredadera
    fi
    run $city/build_west.py -- "$tmp/tex" "$tmp/$block" $block
    mkdir -p "assets-src/buildings/$block"
    for l in 0 1; do node pipeline/blender/pack.ts "$tmp/$block/lod$l.glb" "assets-src/buildings/$block/lod$l.glb" $shared; done
    cp "$tmp/$block/$block.blend" "assets-src/buildings/$block/"
  fi
done
if [[ $what == all || $what == tower ]]; then
  "$python" $city/stone.py "$tmp/tex"
  run $city/build_clocktower.py -- "$tmp/tex" "$tmp/tower"
  node pipeline/blender/pack.ts "$tmp/tower/elizabeth_tower.glb" assets-src/landmarks/elizabeth_tower.glb
  "$python" pipeline/blender/roughness.py assets-src/landmarks/elizabeth_tower.glb
  cp "$tmp/tower/elizabeth_tower.blend" assets-src/landmarks/
fi
if [[ $what == all || $what == london_eye ]]; then
  run $city/build_eye.py -- "$tmp/eye"
  node pipeline/blender/pack.ts "$tmp/eye/london_eye.glb" assets-src/landmarks/london_eye.glb
  cp "$tmp/eye/london_eye.blend" assets-src/landmarks/
fi
for set in monuments statues parade; do
  if [[ $what == all || $what == "$set" ]]; then
    "$python" $city/stone.py "$tmp/tex"
    run $city/build_monuments.py -- assets-src/sectors/parliament-street.json "$tmp/tex" "$tmp/$set" $set
    if [[ $set == monuments ]]; then
      node pipeline/blender/pack.ts "$tmp/$set/monuments.glb" assets-src/landmarks/monuments.glb
      cp "$tmp/$set/monuments.blend" assets-src/landmarks/
    else
      mkdir -p "assets-src/buildings/$set"
      for l in 0 1; do node pipeline/blender/pack.ts "$tmp/$set/lod$l.glb" "assets-src/buildings/$set/lod$l.glb" piedra_lisa; done  # esa imagen ya viaja en otro bloque
      cp "$tmp/$set/$set.blend" "assets-src/buildings/$set/"
    fi
  fi
done
if [[ $what == all || $what == facade ]]; then
  run $city/build_facade.py -- "$tmp/facade"
  mkdir -p assets-src/facades
  for l in rojo londres estuco portland normal rugosidad luz; do cp "$tmp/facade/$l.jpg" assets-src/facades/; done
fi
if [[ $what == all || $what == street ]]; then
  "$python" $city/stone.py "$tmp/tex"
  "$python" $city/ground.py "$tmp/tex"
  run $city/build_street.py -- assets-src/sectors/parliament-street.json "$tmp/tex" "$tmp/street"
  node pipeline/blender/pack.ts "$tmp/street/street.glb" assets-src/street/street.glb
  node pipeline/blender/pack.ts "$tmp/street/park.glb" assets-src/street/park.glb asfalto,losa,granito_claro,cesped,grava,tactil,piedra_lisa  # esas imágenes ya viajan en street.glb
  cp "$tmp/street/street.blend" "$tmp/street/park.blend" assets-src/street/
fi
if [[ $what == all || $what == pieces ]]; then
  "$python" $city/stone.py "$tmp/tex"
  "$python" $city/ground.py "$tmp/tex"
  "$python" $city/brick.py "$tmp/tex"
  run $city/build_pieces.py -- "$tmp/tex" "$tmp/pieces"
  node pipeline/blender/pack.ts "$tmp/pieces/piezas.glb" assets-src/street/piezas.glb piedra_lisa,ladrillo  # la del ladrillo ya viaja con las casas
  cp "$tmp/pieces/piezas.blend" assets-src/street/
fi
# lo que sale de los modelos ya comprimidos: imágenes comunes, versiones lejanas y alturas que tapan
if [[ $what != facade && $what != pieces && $what != tower && $what != london_eye && $what != monuments ]]; then
  node pipeline/blender/materials.ts
  "$python" pipeline/blender/roughness.py assets-src/far/materials.glb assets-src/street/street.glb
fi
if [[ $what != facade && $what != street && $what != tower && $what != london_eye && $what != monuments ]]; then
  node pipeline/blender/far.ts
  node pipeline/geo/occluders.ts
fi
