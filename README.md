# Full Tank, No Plan

**Play it: https://psnehanshu.github.io/full-tank-no-plan/**

A browser driving game through real places, built with Blender and Godot 4.8 (wasm).
So far: National Highway 27 in Guwahati, 22 km each way, from Amingaon over the Saraighat bridge across the Brahmaputra and past Jalukbari, Garchuk, ISBT, Lokhra and Basistha to Khanapara. At Jalukbari a second road turns off, signposted to the left: Assam Trunk Road, 9 km each way, through Adabari, over the Nilachal flyover at Maligaon, past the Kamakhya gate and the river at Bharalumukh, over the rainbow bridge and the narrow flyover with its steel truss at Athgaon to Paltan Bazar. You start beside the Amingaon flyover: that one is one-way, so you drive over it on the way back. Pick one of six cars or the motorcycle on the start screen; your choice is remembered. The first tap or key also opens full screen.

- `game/` is the Godot project, `web/` the page around it, `tools/` generates everything in `game/assets/`
- `tools/build.sh <godot>` exports the web build to `build/`: the game itself plus nine map packs (`w0.pck` to `w8.pck`) that download while you drive
- `tools/deploy.sh` puts that build on the `gh-pages` branch for GitHub Pages
- Test drive: `godot --headless --fixed-fps 60 --path game -- --drive-test`, or one part of it with `--drive-test=south:0-0.5` (`south`, `north`, and `east`, `west` on AT Road; `join` tries the turn-off); `--car=dmax` picks the car

## How the world is made
- `tools/nh27.py` describes the road station by station, every 50 m: flyovers, medians, barriers, railings, verges, billboards, gantries, standing water. It was written by looking at street-level photos. No photos are stored here or used as textures, and apart from place names and the smart city panel on the buses, the signs and hoardings in the game are invented.
- `tools/corridor.json` (made by `tools/corridor.py`) holds the centre line, service roads and landmark buildings
- `tools/world.py` builds the road, ramps, railway, river, buildings, terrain and planting from those, plus Overture roads and buildings and open elevation tiles. It writes one set of files per 400 m of road (`game/assets/sec/`) and one for the river and far hills (`base.glb`)
- `tools/landmarks.py` builds the places that need more than the general rules: both Saraighat bridges, the Jalukbari interchange, ISBT and Khanapara
- `tools/amingaon.py` builds Amingaon with its flyover, stalls, lake and park; `tools/approach.py` the approaches of the old Saraighat bridge and the road down to Jalukbari
- `tools/places.py` adds the places people look for: Rongmon (the rhino mascot, sculpted by `tools/rhino.py`, needs `scikit-image`) with the National Games Village, the hospitals along the road, Royal Global University and the BJP state office; their name boards are listed in `tools/names.json`
- `tools/temple.py` is the Purva Tirupati Balaji temple beside ISBT (closed to cars), `tools/hubs.py` the veterinary playground and the mini ISBT at Khanapara plus the bays at Khanapara and Jalukbari where buses wait for passengers
- `tools/junctions.py` lays out every road junction from the map, also the ones below the flyovers, and fills the space under the flyovers with parked vehicles, dust, rubbish (`tools/litter.py`) and street vendors (`tools/hawkers.py`)
- `tools/keepclear.py` keeps every road mouth, side road, slip road and crossing free of parked vehicles, stalls and people
- `tools/jalukbari.py` lays out the Jalukbari interchange (flyover, ramps, loops, the roads below) from a survey of points every 25 m (`tools/jalukbari.json`); `tools/jaluk_scene.py` furnishes it with the painted walls, the memorial, ponds, the railway underpass, shops, parked trucks, mud and rubbish, using the helpers in `tools/jaluk_kit.py`
- AT Road is a second run of the same builder (`ROAD=at python tools/world.py prep …`), with stations from 1000 on. `tools/corridor_at.py` makes its centre line and carriageways from the survey points (`corridor_at.json`), `tools/seam.py` fits it to the slip roads at Jalukbari, `tools/atroad.py` describes it station by station like `nh27.py`, `tools/at_ground.py` shapes the ground, and `tools/at_scene.py` builds the flyovers, railway bridges, the rainbow bridge, footbridges, markets and the railway station with the parts in `tools/street.py`. `tools/fronts.py` lines the streets with houses that have shops, balconies and signs (`tools/textures_fronts.js`, all names invented); `tools/textures_at.js` draws the murals, painted piers and direction signs
- `tools/join.py` puts the two roads together: one list of sections, the links between the carriageways (`world.json`), the routes of the traffic
- `tools/way.py` works out where the tarmac is, as small distance tiles; `game/way.gd` reads them and `game/car.gd` keeps the player within 10 ft of the road with them; dividers without a wall or railing can be crossed
- `tools/fetch_map.py` and `tools/fetch_terrain.sh` download the open map data
- `game/herd.gd` draws everything that stands about in large numbers (trees, parked vehicles, bystanders): one group per kind and level of detail, refilled a few times a second with what is near and in view
- `tools/cut.py` cuts big road sections into several small files, so that they load without a hitch; `tools/far_people.py` makes the lighter people for further away
- `game/glass.gd` makes whatever stands between the camera and your vehicle see-through, all of it: a bus with its passengers, a tree, a railing, a wall. `tools/solids.py` works out beforehand which boxes can be in the way (`game/assets/sec/s*v.bin`); run it again for sections that `tools/world.py` or `tools/cut.py` have changed
- `game/warm.gd` draws one of everything behind the loading page, so the browser builds all shaders before the drive instead of freezing during it. Settings that would change shaders (fog, shadow splits and filter) stay the same on every quality level for the same reason
- `game/stream.gd` loads the road ahead and drops what is behind; `tools/pack.gd` makes the map packs
- `tools/people.py` seats the riders with their helmets, the drivers and the passengers, starting from Microsoft Rocketbox avatars; `tools/twowheel.py` models their motorbike and scooter; `game/tumble.gd` makes them fall off when bumped
- `tools/indigo.py` and `tools/cars.py` model the cars one can choose from curves and outlines measured on photos of the real ones: Tata Indigo, Tata Tiago, Maruti 800, Alto K10, Isuzu D-Max V-Cross and Mahindra XUV 3XO. The measurements of the last five are in `tools/cars/`, `tools/carbody.py` turns them into a mesh; how each one drives is in the list at the top of `game/car.gd`
- `tools/meteor.py` models the motorcycle, a Royal Enfield Meteor 350, measured in photos the same way; its rider comes from `tools/people.py`. `game/rider.gd` makes it lean, turns its handlebar, keeps the rider's hands on the grips, puts a foot down at a standstill and after a crash, and walks the motorcycle backwards, as it has no reverse gear
- `tools/speed400.py` and `tools/ntorq.py` do the same for the Triumph Speed 400 and the TVS Ntorq 125; `tools/skin.py` lays body panels with patches of other colours over curved surfaces
- The Bajaj GoGo can be driven as well: three wheels, no gears, an electric motor that whirrs (`tools/sounds.py whine`) and green number plates
- `tools/npc.py` makes light copies of all the vehicles you can choose, so that they also drive around in the traffic; run it after `tools/models.py`
- `tools/light.py` makes the lightest version of parked vehicles and trees for the distance (run it after `tools/models.py`), and `tools/thin.py` simplifies the distant ground (run it after `tools/world.py` has written a new `base.glb`)
- `tools/vans.py` models the Mrityunjay 108 ambulance, the Tata Magic, the oil tankers and the container lorry on bodies shaped by `tools/loaf.py`; their lettering is drawn by `tools/textures.js` at the places listed in `tools/veh.json`, with the state emblem from `tools/assam_emblem.svg`
- `tools/ads.js` lays out the twenty invented ads on the hoardings (three sheets, `ads0-2.png`; their places are in `tools/ads.json`), with pictures rendered by `tools/ads3d.py` in Blender: tea, momos, a sunk car, the game's own vehicles. No real brands. Fonts: the npm packages `@fontsource/` baloo-da-2, galada, atma, anton, lilita-one, bangers and pacifico. Every board's place and ad is in the list `BILL` in `tools/nh27.py`
- `game/assets/more/` holds these later vehicles, their riders, the ads and the picture of the "Legend" hoardings (`tools/zubeen.jpg`, CC BY-SA 4.0, see `web/credits.html`). The web build loads them as a file of its own, `x.pck`, because no file may be larger than 32 MB
- `tools/citybus.py` models the green electric city bus with the Guwahati Smart City panel redrawn on its side
- `tools/threewheel.py` models the black petrol auto, the few green CNG ones, the electric Bajaj GoGo (from its published size, the details are a guess) and the e-rickshaw, with seats inside
- `game/traffic.gd` is the chaos: everyone looks for the best gap, squeezes through, overtakes you and honks (`tools/horns.py` makes the horns and the siren). Every minute or two an ambulance comes through and most of them move over a bit. A car or three-wheeler that gets hit loses control, veers aside, may take the next one along, and drives on after a couple of seconds, while buses and lorries hold their line; the player keeps at least half the speed unless it was head-on. How badly someone is thrown off course follows from the momentum of whoever hit them: everybody has a real weight (`MASS` here, `mass` in `car.gd`)
- `game/shove.gd` moves parked vehicles that get hit: they slide a bit, turn, push the next one along, and bikes fall over. It costs nothing until something is hit
- `game/bang.gd` picks the sound of a crash: the momentum that changes hands decides between a tap, a dent, a crunch and a smash, and how loud and deep it is; two-wheelers, walls, people and the river have their own. `tools/crashes.py` mixes the files from CC0 recordings
- `tools/screams.py` prepares the screams of bikers and pedestrians whom the player hits; `game/bang.gd` picks one that fits the man or woman
- `tools/android.sh` builds the same game as an Android app (64-bit phones, Android 7 or newer); `android/` holds its icon. In `game/main.gd`, `app` is true there: own loading screen, choices kept in a file, back button
- `game/service.gd` keeps slow two-way traffic going on the service roads, `game/walkers.gd` sends people across the highway: they wait for a gap, stop at the median, hurry when something comes, and can be knocked over
- `game/paan.gd` lays paan stains on roads, kerbs and barriers (`tools/paan.py` paints them) and lets the auto and e-rickshaw drivers add new ones
- `game/mirror.gd` is the rear-view mirror, a second small camera without shadows
- `game/roadside.gd` parks vehicles along the left edge, slightly haphazardly and more of them near junctions; `tools/kerbs.py` measures where the kerbs are, so they stay on the road (run it after building the world)
- `tools/models.py` makes the other vehicles, trees and street furniture; `tools/textures.js` signs and boards; `tools/pbr.py` surfaces (run it after `textures.js`); `tools/sky.py` the hazy HDR sky; `tools/sounds.py` the crash sound and the padding of the engine loop

## Look
`game/shaders/` has dusty asphalt with puddles and planar reflections, leaf translucency, and one post pass for motion blur, haze, light shafts and colour grade.
`game/fx.gd` drives them and steps quality down on slower devices (G switches by hand).

The game shows these on `credits.html` (`web/credits.html`), linked from the start screen. Map data © OpenStreetMap contributors, Overture Maps Foundation. Font: Noto Sans Bengali (OFL). People: Microsoft Rocketbox Avatar Library (MIT, see `game/assets/people-LICENSE.txt`).
