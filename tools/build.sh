#!/bin/bash
# usage: build.sh <godot binary>   -> exports the wasm build and applies the page shell
mkdir -p "$(dirname "$0")/../build"; cd "$(dirname "$0")/../game" && "$1" --headless --path . --import >${TMPDIR:-/tmp}/gd-build.log 2>&1; "$1" --headless --path . --export-release Web ../build/index.html >>${TMPDIR:-/tmp}/gd-build.log 2>&1
rm -f ../build/w*.pck ../build/x.pck; "$1" --headless --path . -s ../tools/pack.gd -- "$(cd ../build && pwd)" >>${TMPDIR:-/tmp}/gd-build.log 2>&1   # the road itself, in parts, and the later vehicles
grep -E 'SCRIPT ERROR|Parse Error|res://.*\.gd:' ${TMPDIR:-/tmp}/gd-build.log
cd ../build && rm -f index.png index.icon.png index.apple-touch-icon.png
# landscape on phones: let the engine follow window.sideways (see web/index.html)
sed -i 's/computePosition:function(evt,rect){const canvas=GodotConfig.canvas;/&if(window.sideways)return[evt.clientY*canvas.width\/window.innerHeight,(window.innerWidth-evt.clientX)*canvas.height\/window.innerWidth];/;s/width=Math.floor(window.innerWidth\*scale);height=Math.floor(window.innerHeight\*scale)/width=Math.floor((window.sideways?window.innerHeight:window.innerWidth)*scale);height=Math.floor((window.sideways?window.innerWidth:window.innerHeight)*scale)/' index.js
[ "$(grep -o 'window.sideways' index.js | wc -l)" = 3 ] || { echo "ERROR: the engine script changed, landscape patch did not apply"; exit 1; }
sed "s/__PCK__/$(stat -c%s index.pck)/;s/__WASM__/$(stat -c%s index.wasm)/;s/__X__/$(stat -c%s x.pck)/;s/__PARTS__/$(for i in $(seq 0 $(($(ls w*.pck | wc -l)-1))); do stat -c%s w$i.pck; done | paste -sd,)/" ../web/index.html > index.html; sed -e "/__MIT__/{r ../game/assets/people-LICENSE.txt" -e "d}" ../web/credits.html > credits.html; ls -la index.pck index.wasm x.pck w*.pck
