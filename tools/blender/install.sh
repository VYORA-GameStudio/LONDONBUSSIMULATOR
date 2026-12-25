#!/usr/bin/env bash
# Instala Blender LTS oficial (Linux x64) con versión y SHA-256 fijados.
# Uso: tools/blender/install.sh [directorio]   -> imprime la ruta del ejecutable
set -euo pipefail
VERSION=5.2.6
SHA256=cb46b4a3f2cb033e4a1813d024ca5b184bd8738194e5aca8e6d313cd8a4cde4e
DEST=${1:-"$HOME/.cache/lbs-blender"}
NAME=blender-$VERSION-linux-x64
BIN=$DEST/$NAME/blender
if [[ ! -x $BIN ]]; then
  mkdir -p "$DEST"
  TMP=$(mktemp -d "$DEST/dl.XXXXXX")
  trap 'rm -rf "$TMP"' EXIT
  curl -fsSL --retry 3 -o "$TMP/b.tar.xz" "https://download.blender.org/release/Blender${VERSION%.*}/$NAME.tar.xz"
  echo "$SHA256  $TMP/b.tar.xz" | sha256sum -c - >&2
  tar -xf "$TMP/b.tar.xz" -C "$TMP"
  mv "$TMP/$NAME" "$DEST/"
fi
"$BIN" --version | head -1 >&2
echo "$BIN"
