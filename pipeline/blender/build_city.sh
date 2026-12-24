#!/usr/bin/env bash
# Reconstruye los activos de la muestra desde cero: texturas, .blend, GLB comprimidos.
# Uso: pipeline/blender/build_city.sh <python con numpy y Pillow> <blender> [treasury|tower|street|all]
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
if [[ $what == all || $what == tower ]]; then
  "$python" $city/stone.py "$tmp/tex"
  run $city/build_clocktower.py -- "$tmp/tex" "$tmp/tower"
  node pipeline/blender/pack.ts "$tmp/tower/elizabeth_tower.glb" assets-src/landmarks/elizabeth_tower.glb
  cp "$tmp/tower/elizabeth_tower.blend" assets-src/landmarks/
fi
if [[ $what == all || $what == street ]]; then
  "$python" $city/stone.py "$tmp/tex"
  "$python" $city/ground.py "$tmp/tex"
  run $city/build_street.py -- assets-src/sectors/parliament-street.json "$tmp/tex" "$tmp/street"
  node pipeline/blender/pack.ts "$tmp/street/street.glb" assets-src/street/street.glb
  cp "$tmp/street/street.blend" assets-src/street/
fi
