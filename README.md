# Full Tank, No Plan

A browser driving game through real places, built with Blender and Godot 4.8 (wasm).
First stretch: National Highway 27 in Guwahati, from the Jalukbari flyover to Garchuk, 7.4 km each way.

- `game/` is the Godot project, `web/` the page around it, `tools/` generates everything in `game/assets/`
- `tools/build.sh <godot>` exports the web build to `build/`
- Test drive: `godot --headless --fixed-fps 60 --path game -- --drive-test`, or one part of it with `--drive-test=south:0-0.5`

## How the world is made
- `tools/nh27.py` describes the road station by station, every 50 m: flyovers, medians, barriers, railings, verges, billboards, gantries, standing water. It was written by looking at street-level photos. No photos are stored here or used as textures, and all signs and hoardings in the game are invented.
- `tools/corridor.json` (made by `tools/corridor.py`) holds the centre line, service roads and landmark buildings
- `tools/world.py` builds the road, ramps, railway bridge, buildings, terrain and planting from those, plus Overture roads and buildings and open elevation tiles
- `tools/models.py` makes vehicles, trees and street furniture; `tools/textures.js` signs and boards; `tools/pbr.py` surfaces (run it after `textures.js`); `tools/sky.py` the hazy HDR sky; `tools/sounds.py` the crash sound

## Look
`game/shaders/` has dusty asphalt with puddles and planar reflections, leaf translucency, and one post pass for motion blur, haze, light shafts and colour grade.
`game/fx.gd` drives them and steps quality down on slower devices (G switches by hand).

Map data © OpenStreetMap contributors, Overture Maps Foundation. Font: Noto Sans Bengali (OFL).
