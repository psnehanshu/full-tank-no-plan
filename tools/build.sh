#!/bin/bash
# usage: build.sh <godot binary>   -> exports the wasm build and applies the page shell
mkdir -p "$(dirname "$0")/../build"; cd "$(dirname "$0")/../game" && "$1" --headless --path . --import >${TMPDIR:-/tmp}/gd-build.log 2>&1; "$1" --headless --path . --export-release Web ../build/index.html >>${TMPDIR:-/tmp}/gd-build.log 2>&1
grep -E 'SCRIPT ERROR|Parse Error|res://.*\.gd:' ${TMPDIR:-/tmp}/gd-build.log
cd ../build && rm -f index.png index.icon.png index.apple-touch-icon.png
sed "s/__PCK__/$(stat -c%s index.pck)/;s/__WASM__/$(stat -c%s index.wasm)/" ../web/index.html > index.html; ls -la index.pck index.wasm
