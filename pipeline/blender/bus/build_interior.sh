#!/usr/bin/env bash
# Interior del autobús: malla, luz y GLB comprimido. Uso: build_interior.sh <blender> [--quick]
set -euo pipefail
cd "$(dirname "$0")/../../.."
raw="$(mktemp -d)/interior.glb"
"$1" -b --factory-startup --python-exit-code 1 -P pipeline/blender/bus/build_interior.py -- --glb "$raw" "${@:2}" | grep -E "triáng|bus_|luz|Error|line" || true
node pipeline/blender/pack.ts "$raw" assets-src/buses/player/interior.glb
ls -l assets-src/buses/player/interior.glb
