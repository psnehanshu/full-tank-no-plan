# Full Tank, No Plan

A browser driving game through real places, built with Blender and Godot 4.8 (wasm).
First stretch: National Highway 27 in Guwahati, Jalukbari to Garchuk.

- `tools/` generates the world, models, textures and sky; `tools/build.sh <godot>` exports the web build to `build/`
- `game/` is the Godot project, `web/` the page around it
- Test drive: `godot --headless --fixed-fps 60 --path game -- --drive-test`

## Look
PBR textures (albedo, normal, roughness, occlusion) from procedural noise in `tools/pbr.py`; HDR sky from Blender in `tools/sky.py`.
`game/shaders/` has the wet road with planar reflections, leaf translucency, and one post pass for motion blur, haze, light shafts and colour grade.
`game/fx.gd` drives them and steps quality down on slower devices (G switches by hand).

Map data © OpenStreetMap contributors, Overture Maps Foundation. Font: Noto Sans Bengali (OFL).
