extends Node3D
# World setup: materials, lighting, trees, lamps, signs. The car, traffic and HUD live in their own scripts.
var data: Dictionary
var routes := {}          # "south"/"north" (highway), "east"/"west" (AT Road) -> PackedVector3Array, one point every `step` metres
var dirs := {}; var rights := {}   # per point: the way it goes, and to the right of that
var kerbs := {}; var lifts := {}; var lanes := {}   # deck height above ground; three lane offsets per point
var step := 4.0
var models: Node
var people: Node          # the riders, see tools/people.py
var car: Node3D
var fx: Node3D
var stream: Node3D; var way = preload("res://way.gd").new()   # where one may drive
var herd = preload("res://herd.gd").new()   # trees, parked vehicles, people standing about
var paan: Node3D; var roadside: Node3D; var service: Node3D; var walkers: Node3D; var shove: Node3D; var glass; var bang: Node
var hud
var app := OS.has_feature("android") or "--app" in OS.get_cmdline_user_args()   # on its own on a phone, without a web page around it
var warm: Node3D         # still preparing behind the loading page
var mats := {}; var meshes := {}
const START := -73.2     # Amingaon, just before the flyover
const FINISH := 370.0     # Khanapara; the other way ends past the bridge
const WAYS := ["south", "north", "east", "west"]; const OPP := {"south": "north", "north": "south", "east": "west", "west": "east"}; const MAIN := {"south": "south", "north": "south", "east": "east", "west": "east"}   # the other carriageway; the one whose stations count
const AT_END := 1173.4    # Paltan Bazar, the end of AT Road; its stations start at 1000, those of the ramps at Jalukbari that lead there lie below
var links := {}; var caps := {}   # where one route leads into another; how fast the traffic takes the bends of AT Road
const FAR_END := -74.0    # more than 250 m before the modelled road ends, where cars are turned back

func keep(k: String, v: String) -> void:   # the player's choices, still there next time
	if OS.has_feature("web"): JavaScriptBridge.eval("try{localStorage.setItem('ftnp-%s','%s')}catch(e){}" % [k, v])
	elif app: var f := ConfigFile.new(); f.load("user://choices.cfg"); f.set_value("", k, v); f.save("user://choices.cfg")
func kept(k: String) -> String:
	if OS.has_feature("web"): var v = JavaScriptBridge.eval("(()=>{try{return localStorage.getItem('ftnp-%s')}catch(e){return null}})()" % k); return "" if v == null else str(v)
	if not app: return ""
	var f := ConfigFile.new(); f.load("user://choices.cfg"); return str(f.get_value("", k, ""))

func _ready() -> void:
	if OS.has_feature("web"): ProjectSettings.load_resource_pack("/x.pck")   # assets/more, which the page has loaded as well
	data = JSON.parse_string(FileAccess.get_file_as_string("res://assets/world.json"))
	step = data.step; var f := FileAccess.get_file_as_bytes("res://assets/route.bin").to_float32_array(); var b: PackedByteArray; var o := 0
	for k in WAYS:
		var p := PackedVector3Array(); var l := PackedFloat32Array(); var w := PackedFloat32Array()
		for i in int(data.n[k]): p.append(Vector3(f[o], f[o + 1], f[o + 2])); l.append(f[o + 3]); w.append(f[o + 4]); w.append(f[o + 5]); w.append(f[o + 6]); o += 7
		routes[k] = p; lifts[k] = l; lanes[k] = w; var e := p.size() - 1; var ds := PackedVector3Array(); var rs := PackedVector3Array(); ds.resize(e + 1); rs.resize(e + 1)
		for i in e + 1: var d := (p[mini(i + 1, e)] - p[maxi(i - 1, 0)]).normalized(); ds[i] = d; rs[i] = d.cross(Vector3.UP).normalized()
		dirs[k] = ds; rights[k] = rs
	b = FileAccess.get_file_as_bytes("res://assets/kerbs.bin"); o = 0   # see tools/kerbs.py
	for k in WAYS:
		var w := PackedFloat32Array()
		for i in int(data.n[k]) * 4: var c := b.decode_s16(o); w.append(INF if c == 32767 else c / 100.0); o += 2
		kerbs[k] = w
	data.marks = {"south": [s_of("south", START), s_of("south", FINISH)], "north": [s_of("north", FINISH), s_of("north", FAR_END)], "east": [12.0, s_of("east", AT_END)], "west": [s_of("west", AT_END), routes.west.size() * step - 24]}
	for l in data.links: links[l.a] = l
	for k in ["east", "west"]: caps[k] = bends(k)
	models = load("res://assets/models.glb").instantiate(); var more: Node = load("res://assets/more/more.glb").instantiate()
	for c in more.get_children(): c.owner = null; more.remove_child(c); models.add_child(c)
	more.free(); more = load("res://assets/more/npc.glb").instantiate()   # light copies of the player's vehicles, see tools/npc.py
	for c in more.get_children(): c.owner = null; more.remove_child(c); models.add_child(c)
	more.free(); more = load("res://assets/more/street.glb").instantiate()   # lamps, cycle rickshaws and barriers of AT Road, see tools/street.py
	for c in more.get_children(): c.owner = null; more.remove_child(c); models.add_child(c)
	more.free(); more = load("res://assets/more/light.glb").instantiate()   # the lightest version of parked vehicles and trees, see tools/light.py
	for c in more.get_children(): c.owner = null; more.remove_child(c); models.add_child(c)
	more.free()
	people = load("res://assets/people.glb").instantiate()
	for who in ["riders", "bystanders"]:
		more = load("res://assets/more/%s.glb" % who).instantiate()
		for c in more.get_children(): c.owner = null; more.remove_child(c); people.add_child(c)
		more.free()
	_materials(); _sky(); var w: Node = load("res://assets/base.glb").instantiate(); add_child(w); dress(w)
	car = preload("res://car.gd").new(); car.main = self; add_child(car)
	bang = preload("res://bang.gd").new(); bang.main = self; add_child(bang); shove = preload("res://shove.gd").new(); shove.main = self; add_child(shove); herd.main = self; add_child(herd); stream = preload("res://stream.gd").new(); stream.main = self; stream.car = car; add_child(stream)
	walkers = preload("res://walkers.gd").new(); walkers.main = self
	var t := preload("res://traffic.gd").new(); t.main = self; add_child(t); car.traffic = t; add_child(walkers)
	service = preload("res://service.gd").new(); service.main = self; service.traffic = t; add_child(service)
	roadside = preload("res://roadside.gd").new(); roadside.main = self; add_child(roadside)
	paan = preload("res://paan.gd").new(); paan.main = self; add_child(paan)
	fx = preload("res://fx.gd").new(); fx.main = self; fx.car = car; add_child(fx)
	glass = preload("res://glass.gd").new(); glass.main = self; glass.car = car; add_child(glass)
	var h := preload("res://hud.gd").new(); hud = h; h.main = self; h.car = car; add_child(h)
	if OS.has_feature("probe"): var pr := preload("res://probe.gd").new(); pr.main = self; hud.root.add_child(pr)
	if app: get_tree().quit_on_go_back = false; hud.cover("Getting the road ready…")
	if app or OS.has_feature("web"): warm = preload("res://warm.gd").new(); warm.main = self; add_child(warm); warm.run()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--drive-test"): _drive_test(["south", "north"] if not "=" in a else [a.get_slice("=", 1)])

func bends(k: String) -> PackedFloat32Array:   # m/s per point; they slow down in time, and nobody races through the bazaar
	var d: PackedVector3Array = dirs[k]; var n := d.size(); var w := PackedFloat32Array(); w.resize(n)
	for i in n:
		var a := d[maxi(0, i - 2)]; var b := d[mini(n - 1, i + 2)]; var t := absf(Vector2(a.x, a.z).angle_to(Vector2(b.x, b.z))); var st := sta_of(k, i * step); w[i] = minf(sqrt(3.8 * 4 * step / maxf(t, .01)), 10.5 if st > 1141 or st > 1117.5 and st < 1128.5 or lane(k, i * step, 2) - lane(k, i * step, 0) < 1.6 else 99.0)
	for i in range(n - 2, -1, -1): w[i] = minf(w[i], sqrt(w[i + 1] * w[i + 1] + 2 * 2.0 * step))
	return w
func cap(k: String, s: float) -> float: return caps[k][clampi(int(s / step), 0, caps[k].size() - 1)] if caps.has(k) else 99.0

func s_of(k: String, st: float) -> float:   # distance along a carriageway at a survey station
	var a: Array = data.sta[k]; var up: bool = a[-1] > a[0]; var lo := 0; var hi := a.size() - 1
	while hi - lo > 1:
		var m := (lo + hi) / 2
		if (a[m] < st) == up: lo = m
		else: hi = m
	return (lo + clampf((st - a[lo]) / (a[hi] - a[lo]), 0, 1)) * 10 * step

func sta_of(k: String, s: float) -> float:
	var a: Array = data.sta[k]; var f := clampf(s / step / 10, 0, a.size() - 1.001); return lerpf(a[int(f)], a[int(f) + 1], f - int(f))

func lane(k: String, s: float, i: int) -> float:   # offset of lane 0 (left) to 2 (right) from the middle of the carriageway; narrow parts have two
	var w: PackedFloat32Array = lanes[k]; var f := clampf(s / step, 0, w.size() / 3 - 1.001); var j := int(f) * 3 + i; return lerpf(w[j], w[j + 3], f - int(f))

var testing := false
func kerb(k: String, s: float, right := false) -> Vector2:   # offset of the face of the kerb, and its height; INF where there is none
	var w: PackedFloat32Array = kerbs[k]; var j := clampi(roundi(s / step), 0, w.size() / 4 - 1) * 4 + (2 if right else 0); return Vector2(w[j], w[j + 1])

func _drive_test(ways: Array) -> void:   # godot --headless --fixed-fps 60 --path game -- --drive-test[=south|north|east|west[:0-0.5]], join: off the highway onto AT Road
	testing = true; seed(5)
	for w in ways:   # optionally a share of the way, e.g. south:0-0.5
		var k: String = w.get_slice(":", 0); var onto := k == "join"; if onto: k = "south"
		var part: PackedStringArray = (w.get_slice(":", 1) if ":" in w else "0-1").split("-"); var m0: float = data.marks[k][0]; var span: float = data.marks[k][1] - m0; var n := m0 + span * float(part[1])
		car.started = true; car.finished = false; car.hits = 0; car.place(k, m0 + span * float(part[0])); car.auto = true
		if onto: car.place(k, links.south.s - 400); car.turn_to = "east"; k = "east"; n = s_of(k, 1008)
		var off := 0.0; var air := 0; var stuck := 0; var f := 0; var worst := 0.0; var mark := -99.0; var last := [k, 0.0, 0.0]; var lasty: float = car.global_position.y; var jolt := 0.0; var held := 0; var clash := 0.0; car.traffic.passed = 0; car.traffic.toots = 0; car.traffic.gave = 0; paan.spits = 0; walkers.crossed = 0; walkers.knocked = 0
		while f < 60 * 1500:
			await get_tree().physics_frame
			if car.held: held += 1; continue
			f += 1
			if f % 6 == 0:
				last = car.nearest()
				clash += car.traffic.clash() * .1
				if last[0] == k: worst = maxf(worst, last[2])
				else: off += .1
			if not car.grounded: air += 1
			if car.speed < 1: stuck += 1
			jolt = maxf(jolt, absf(car.global_position.y - lasty)); lasty = car.global_position.y
			if f % 1800 == 0:   # no progress in 30 s: say where and what is in the way
				if absf(last[1] - mark) < 20: print("STUCK %s at %.0f m (station %.1f), lane %d, speed %.1f, nearest traffic %s" % [k, last[1], sta_of(k, last[1]), car.lane, car.speed, car.traffic.v.filter(func(r): return r.b.global_position.distance_to(car.global_position) < 25).map(func(r): return "%s s%.1f off%.1f want%.1f p%.2f v%.1f gap%.1f gv%.1f %s%s" % [r.t, r.s - car.traffic.me.s, r.off, r.want, r.p, r.v, r.gap, r.gv, "" if r.f.is_empty() else "FALLEN ", "park" if r.park > 0 else ""]) + ["me off %.1f want %.1f" % [car.traffic.me.off, car.traffic.me.want]] + walkers.on[k].map(func(o): return "person s%.1f off%.1f want%.1f" % [o.s - car.traffic.me.s, o.off, o.want]) + roadside.still[k].filter(func(r): return absf(r.s - car.traffic.me.s) < 25).map(func(r): return "parked s%.1f off%.1f wide%.1f long%.1f" % [r.s - car.traffic.me.s, r.off, r.wd, r.len])]); break
				mark = last[1]
			if last[0] == k and last[1] > n: break
		print("     made way for the ambulance %d, people across %d, knocked over %d, on the service roads %d" % [car.traffic.gave, walkers.crossed, walkers.knocked, service.v.filter(func(r): return r.live).size()])
		print("     overtaken %d, honks %d, spits %d, standing at the end %d, vehicles inside each other %.1f s" % [car.traffic.passed, car.traffic.toots, paan.spits, car.traffic.v.filter(func(r): return r.v < .3).size(), clash]); print("TEST %s: stations %.0f to %.0f of %.0f in %.0f s, bumps %d, max off-centre %.1f m, wrong side %.1f s, airborne %.1f s, stopped %.1f s, waited %.1f s, max y step %.3f m" % [w, sta_of(k, m0 + span * float(part[0])), sta_of(k, last[1]), sta_of(k, n), f / 60.0, car.hits, worst, off, air / 60.0, stuck / 60.0, held / 60.0, jolt])
	get_tree().quit()

func mat(c: Color, rough := .9, tex := "", vc := false, metal := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c; m.roughness = rough; m.metallic = metal; m.vertex_color_use_as_albedo = vc
	if tex: m.albedo_texture = load("res://assets/%s.png" % tex)
	return m

func tex(n: String) -> Texture2D: return load("res://assets/%s.png" % n)

func shd(file: String, p: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/%s.gdshader" % file); m.set_shader_parameter("noise", tex("noise"))
	for k in p: m.set_shader_parameter(k, p[k])
	return m

func pbr(t: String, p := {}) -> ShaderMaterial:
	var d := {"alb": tex(t), "nrm": tex(t + "_n"), "orm": tex(t + "_orm")}; d.merge(p, true); return shd("surface", d)

func leafy(t: String, p := {}) -> ShaderMaterial:
	var d := {"alb": tex(t)}; d.merge(p, true); return shd("foliage", d)

func cutm(t: String, p := {}) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/cut.gdshader"); m.set_shader_parameter("alb", tex(t))
	for k in p: m.set_shader_parameter(k, p[k])
	return m

func folk(shift: Vector3) -> StandardMaterial3D:   # everybody shares one picture; the shift picks other shirts
	var m := mat(Color.WHITE, .82, "people"); m.normal_enabled = true; m.normal_texture = tex("people_n"); m.uv1_offset = shift; return m

func car_paint(c: Color) -> StandardMaterial3D:
	var m := mat(c, .34, "", false, .15); m.clearcoat_enabled = true; m.clearcoat = 1.0; m.clearcoat_roughness = .04; return m

func _materials() -> void:
	mats = {
		"ground": shd("ground", {"grass": tex("grass"), "grass_n": tex("grass_n"), "dirt": tex("dirt"), "dirt_n": tex("dirt_n")}),
		"road": shd("road", {"alb": tex("road"), "nrm": tex("road_n"), "orm": tex("road_orm"), "gain": .74}),
		"road2": shd("road", {"alb": tex("road2"), "nrm": tex("road_n"), "orm": tex("road_orm"), "gain": .74}), "road3": shd("road", {"alb": tex("road3"), "nrm": tex("road_n"), "orm": tex("road_orm"), "gain": .74}), "roadt": shd("road", {"alb": tex("roadt"), "nrm": tex("road_n"), "orm": tex("road_orm"), "gain": .74}),
		"water": shd("water", {"nrm": tex("dirt_n")}), "lace": cutm("lace", {"cut_far": .30}), "slow60": cutm("slow60", {"cut_far": .4}), "barsw": cutm("barsw"),
		"rustp": mat(Color(.155, .115, .085), .7), "bamb": mat(Color(.50, .37, .18), .8), "stallc": mat(Color(.10, .26, .52), .8), "boatw": mat(Color(.13, .10, .08), .8),
		"side": shd("road", {"alb": tex("side"), "nrm": tex("side_n"), "orm": tex("side_orm"), "wet": 0.0, "gain": .80}),
		"lane": shd("road", {"alb": tex("lane"), "nrm": tex("lane_n"), "orm": tex("lane_orm"), "wet": 0.0, "gain": .85}),
		"rail": mat(Color(.6, .6, .6), 1, "rail"), "kerb": pbr("kerb", {"grime": .35}), "jersey": pbr("jersey", {"grime": .35}),
		"wall": pbr("concrete", {"world_uv": true, "scale": .30, "grime": .8}), "path": pbr("dirt", {"world_uv": true, "scale": .22, "grime": .3, "bump_k": .7}), "dust": pbr("dirt", {"world_uv": true, "scale": .22, "grime": .25, "bump_k": .7, "gain": 1.55}), "steel": mat(Color.WHITE, .5, "", true, .25),
		"panel": pbr("panel", {"grime": .25}), "glassw": pbr("glassw", {"grime": .25}), "brick": pbr("brick", {"grime": .6}), "adwall": mat(Color(.95, .95, .95), .8, "adwall"),
		"fence": cutm("fence", {"cut_far": .32}), "mesh": cutm("mesh", {"cut_far": .13}), "net": cutm("net", {"thin": .5}), "net2": cutm("net", {"tint": Color(.80, .84, .86), "thin": .2}), "slow": cutm("slow", {"cut_far": .4}), "slow1": cutm("slow1", {"cut_far": .4}), "bars": cutm("bars"), "hatch": cutm("hatch"), "gore": cutm("gore"),
		"concrete": pbr("concrete", {"world_uv": true, "scale": .28, "grime": .9}), "slab": pbr("concrete", {"world_uv": true, "scale": .22, "grime": .6}), "wash": pbr("concrete", {"world_uv": true, "scale": .22, "grime": .35, "gain": 1.75}),
		"tin": pbr("tin", {"grime": .7, "bump_k": 1.2}), "plain": mat(Color.WHITE, .5, "", true),
		"house": pbr("house", {"grime": .35, "bump_k": 1.3}), "flats": pbr("flats", {"grime": .35, "bump_k": 1.3}), "office": pbr("office", {"grime": .10}), "carved": pbr("carved", {"grime": .12, "bump_k": 1.2}), "plaster": pbr("plaster", {"world_uv": true, "scale": .25, "grime": .16}), "shop": pbr("shop", {"grime": .4, "bump_k": 1.2}),
		"paint": car_paint(Color(.80, .81, .82)), "glass": mat(Color(.025, .03, .035), .04, "", false, .0), "dark": mat(Color(.025, .025, .027), .75),
		"lamp": mat(Color(.93, .93, .9), .1), "amber": mat(Color(.78, .26, .02), .14), "tail": mat(Color(.42, .012, .01), .12), "chrome": mat(Color(.75, .75, .76), .16, "", false, 1),
		"plate": mat(Color(.88, .88, .84), .5), "tyre": mat(Color(.028, .028, .028), .88), "rim": mat(Color(.62, .63, .65), .25, "", false, .9),
		"autogreen": car_paint(Color(.02, .22, .08)), "gold": mat(Color(.66, .36, .075), .32, "", false, .85), "ambred": mat(Color(.62, .02, .025), .4), "ambblue": mat(Color(.03, .07, .42), .4), "canvas": mat(Color(.020, .020, .022), .8), "veh": mat(Color.WHITE, .4, "more/veh"), "tankskin": mat(Color.WHITE, .3, "more/tankskin"), "frost": mat(Color(.62, .66, .68), .35), "sirenr": mat(Color(.45, .01, .01), .12), "sirenb": mat(Color(.01, .05, .5), .12), "autoblack": car_paint(Color(.012, .012, .014)), "bustext": mat(Color.WHITE, .35, "bustext"), "gsc": mat(Color.WHITE, .4, "gsc"), "busled": mat(Color.WHITE, .3, "busled"), "autotop": mat(Color(.80, .52, .03), .75), "truckwood": mat(Color(.52, .20, .05), .8),
		"tarp": mat(Color(.09, .16, .27), .85), "stripe": mat(Color(.85, .85, .82), .5), "concrete2": mat(Color(.5, .49, .46)),
		"leaf": leafy("leaf", {"sway": .05}), "palm": leafy("palm", {"sway": .09}), "banana": leafy("banana", {"sway": .10, "through": Color(.7, .85, .15)}), "tuft": leafy("tuft", {"sway": .5, "cut": .35}),
		"people": folk(Vector3.ZERO), "people2": folk(Vector3(.5, .5, 0)), "people3": folk(Vector3(.25, .5, 0)), "engine": mat(Color(.30, .30, .31), .42, "", false, .75), "seat": mat(Color(.022, .022, .024), .55), "helmet": mat(Color(.03, .03, .035), .25), "yellow": mat(Color(.85, .55, .04), .5), "roofw": mat(Color(.72, .72, .70), .7), "tankw": mat(Color(.80, .80, .78), .3, "", false, .1), "sack": mat(Color(.62, .55, .42), .9),
		"lamphead": mat(Color(.30, .31, .32), .5), "polec": mat(Color(.40, .38, .35), .9), "insul": mat(Color(.35, .16, .10), .3), "stick": mat(Color(.40, .28, .16), .9), "steelp": mat(Color(.48, .49, .49), .5, "", false, .3), "dgreen": mat(Color(.03, .16, .08), .6),
		"ftan": mat(Color(.23, .14, .075), .6), "fbrown": mat(Color(.10, .055, .035), .6), "fdark": mat(Color(.018, .023, .018), .6),
		"bark": mat(Color(.8, .8, .8), .95, "bark"), "bananastem": mat(Color(.25, .29, .12), .9), "pole": mat(Color(.46, .48, .49), .45, "", false, .7),
	}
	mats.clear = mat(Color(.45, .52, .54, .24), .05); mats.clear.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; mats.clear.cull_mode = BaseMaterial3D.CULL_DISABLED; mats.clear.metallic_specular = .8   # windscreens one can see the driver through
	mats.veh.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA   # lettering
	mats.scrap = shd("scrap", {"alb": tex("litter")}); mats.holes = shd("holes", {"alb": tex("holes"), "asph": tex("side"), "gain": .80}); mats.stain = shd("stain", {"alb": tex("paan")}); mats.spit = mat(Color(.36, .055, .018), .25)
	var ocean := GOGO[0].srgb_to_linear(); var royal := Color(.03, .58, .76).srgb_to_linear()
	mats.merge({"gtrim": car_paint(ocean), "gtrim1": car_paint(royal), "gtrim2": mat(Color(.80, .42, .005), .35), "gtop": mat(royal * Color(.9, .9, .9), .62), "gtop1": mat(royal * Color(.9, .9, .9), .62), "gtop2": mat(Color(.016, .016, .018), .62), "gin": mat(Color(.085, .11, .13), .7), "gblue": mat(Color(.006, .10, .42), .4), "gcap": mat(Color(.44, .43, .38), .42, "", false, .25)})
	mats.glass.metallic_specular = .9; mats.bark.normal_enabled = true; mats.bark.normal_texture = tex("bark_n"); mats.steel.cull_mode = BaseMaterial3D.CULL_DISABLED; mats.adwall.cull_mode = BaseMaterial3D.CULL_DISABLED
	for n in ["more/ads0", "more/ads1", "more/ads2", "more/ads3", "more/legend", "sign_nh", "sign_airport", "sign_ahead", "sign_garchuk", "sign_jalukbari", "sign_stop", "sign_isbt", "sign_khanapara2", "sign_jorabat", "sign_sonapur", "sign_shillong", "sign_garchuk_n", "sign_jaluk_s", "sign_saraighat", "sign_bridge", "sign_basistha", "sign_isbtbig", "sign_isbtin", "sign_chev", "sign_strip"]: mats[n.get_file()] = mat(Color(.92, .92, .92), .55, n)
	for n in ["sign_80", "sign_40", "sign_60", "sign_warn"]: mats[n] = cutm(n)
	for n in ["mural", "pier", "signs2", "fronts"]: mats[n] = mat(Color(.92, .92, .92), .8, "more/" + n)   # AT Road, see tools/textures_at.js
	mats.names2 = cutm("more/names2", {"cut_far": .30}); mats.redp = mat(Color(.62, .03, .025), .5); mats.orangep = mat(Color(.85, .22, .03), .6)
	mats["names"] = cutm("names", {"cut_far": .30}); mats["litter"] = cutm("litter", {"cut_far": .30})
	mats.busled.emission_enabled = true; mats.busled.emission_texture = tex("busled"); mats.busled.emission_energy_multiplier = 1.3; mats.busled.emission = Color.BLACK
	mats.sirenr.emission_enabled = true; mats.sirenr.emission = Color(1, .03, .02); mats.sirenb.emission_enabled = true; mats.sirenb.emission = Color(.05, .22, 1)
	mats.lamp.emission_enabled = true; mats.lamp.emission = Color(.5, .48, .42); mats.tail.emission_enabled = true; mats.tail.emission = Color(.35, .01, .01)
	palette()

func skin(n: Node, over := {}) -> void:
	for c in n.find_children("*", "MeshInstance3D", true, false) + ([n] if n is MeshInstance3D else []):
		for i in c.mesh.get_surface_count():
			var m = c.mesh.surface_get_material(i)
			if m == null: continue
			var k: String = m.resource_name
			if over.has(k): c.set_surface_override_material(i, over[k])
			elif mats.has(k): c.set_surface_override_material(i, mats[k])

const SUN := Vector3(-.0350, .7431, .6682)   # towards the sun: azimuth 183, elevation 48, as in tools/sky.py
var env: Environment; var sun: DirectionalLight3D; var sun2: DirectionalLight3D

func _sky() -> void:
	var sm := ShaderMaterial.new(); sm.shader = load("res://shaders/sky.gdshader"); sm.set_shader_parameter("pano", tex("sky")); sm.set_shader_parameter("sun_dir", SUN); sm.set_shader_parameter("gain", .80)
	var e := Environment.new(); env = e; e.background_mode = Environment.BG_SKY; e.sky = Sky.new(); e.sky.sky_material = sm; e.sky.radiance_size = Sky.RADIANCE_SIZE_256
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; e.ambient_light_color = Color(.86, .88, .92); e.ambient_light_sky_contribution = .5; e.ambient_light_energy = 1.6; e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC; e.tonemap_exposure = 1.0; e.tonemap_white = 6.0
	e.ssao_enabled = true; e.ssao_radius = 1.1; e.ssao_intensity = 1.1; e.glow_enabled = true; e.glow_intensity = .35; e.glow_bloom = .02; e.glow_hdr_threshold = 1.1
	e.adjustment_enabled = true; e.adjustment_contrast = 1.04; e.adjustment_saturation = 1.04
	var w := WorldEnvironment.new(); w.environment = e; add_child(w)
	sun = DirectionalLight3D.new(); sun.light_color = Color(1, .95, .86); sun.light_energy = 1.35; sun.light_specular = .6; add_child(sun); sun.look_at_from_position(Vector3.ZERO, -SUN)
	RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_LOW)
	sun.shadow_enabled = true; sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS; sun.directional_shadow_max_distance = 170; sun.directional_shadow_blend_splits = true
	sun.directional_shadow_split_1 = .10; sun.directional_shadow_fade_start = .8
	sun.shadow_normal_bias = 1.6; sun.shadow_bias = .06; sun.shadow_blur = 2.4; sun.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY; sun.layers = 16
	sun2 = sun.duplicate(); sun2.shadow_enabled = false; sun2.layers = 32; add_child(sun2)   # the same sun without shadows, for the rear-view mirror

func dress(w: Node) -> void:   # materials, collisions, draw distances for a freshly loaded piece of the world
	skin(w)
	for c in w.find_children("*", "CollisionShape3D", true, false):
		if c.shape is ConcavePolygonShape3D: c.shape.backface_collision = true
		if String(c.get_parent().name).left(2) == "xw" or String(c.get_parent().get_parent().name).left(2) == "fc": c.get_parent().collision_layer = 4   # railings stop the body of a car, but its wheels do not climb them
	for m in w.find_children("*", "MeshInstance3D", true, false):
		var n := String(m.name); var a := n.left(2)
		if a == "bl": seen_to(m, 1500 if n.ends_with("f") else 1700)
		elif n.begins_with("side"): m.visibility_range_end = 1000
		elif a in ["kb", "fc", "fq", "dk"]: seen_to(m, 900)
		if a in ["hw", "rp", "sv", "vg", "dk", "si", "te"]: m.layers = 2   # not drawn in the reflection
		if a in ["dk", "fa", "te", "wa"]: m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

const SIGHT := [.66, .85, 1.0]   # how much of the view distance is left on each graphics level
func seen_to(o: GeometryInstance3D, far: float) -> void: o.set_meta("far", far); o.add_to_group("seen"); o.visibility_range_end = far * SIGHT[fx.q if fx else 2]
func sight(q: int) -> void:
	for o in get_tree().get_nodes_in_group("seen"): o.visibility_range_end = o.get_meta("far") * SIGHT[q]

func mesh_of(n: String) -> Mesh:
	if meshes.has(n): return meshes[n]
	var m: Mesh = (models if models.has_node(n) else people).get_node(n).mesh.duplicate()   # plants, poles, things; people standing about
	for i in m.get_surface_count():
		var k: String = m.surface_get_material(i).resource_name
		if mats.has(k): m.surface_set_material(i, mats[k])
	meshes[n] = m; return m

func dir_at(k: String, i: int) -> Vector3:
	var d: PackedVector3Array = dirs[k]; return d[clampi(i, 0, d.size() - 1)]

func at(k: String, s: float, off := 0.0) -> Vector3:   # off > 0 is to the right of travel
	var p: PackedVector3Array = routes[k]; var f := clampf(s / step, 0, p.size() - 1.001); var i := int(f)
	return p[i].lerp(p[i + 1], f - i) + rights[k][i] * off

const VIS := {"tuft": 110, "lamp": 1100, "lamp1": 1100, "lamp1s": 700, "mast": 2200, "pole": 650, "guard": 330, "sprig": 160, "shrub": 200, "stub": 160, "wpost": 200, "dpost": 330, "fpost_tan": 260, "fpost_brown": 260, "fpost_dark": 260, "tstub": 170, "tpostb": 330, "tpostw": 330, "brack": 220, "cpost": 260, "gpost": 330, "mpost": 260, "barric": 330, "bamboo": 260, "stall": 330, "thela0": 170, "thela1": 170, "mat0": 150, "mat1": 150, "chana": 140, "ppl0": 190, "ppl1": 190, "ppl2": 190, "ppl3": 190, "ppl4": 190, "ppl5": 190, "boat": 1300, "lampo1": 420, "lampo2": 420, "rick": 200, "steelb": 260, "waterb": 260, "brolly": 260}
var wire_mat: ShaderMaterial

func wires(to: Node3D, list: Array) -> void:   # sagging cables from pole to pole
	if wire_mat == null: wire_mat = ShaderMaterial.new(); wire_mat.shader = load("res://shaders/wire.gdshader")
	for c in range(0, list.size(), 6):
		var v := PackedVector3Array()
		for p in list.slice(c, c + 6):
			var a := Vector3(p[0], p[1], p[2]); var b := Vector3(p[3], p[4], p[5]); var r := ((b - a) * Vector3(1, 0, 1)).normalized().cross(Vector3.UP)
			for w in [[-.87, 9.3, .55], [0., 9.3, .5], [.87, 9.3, .6], [-.69, 8.5, .7], [.69, 8.5, .8], [.1, 7.4, 1.2]]:
				var o: Vector3 = r * w[0] + Vector3.UP * w[1]; var q := a + o
				for k in range(1, 8):
					var t := k / 7.0; var n: Vector3 = a.lerp(b, t) + o - Vector3.UP * w[2] * 4 * t * (1 - t); v.append(q); v.append(n); q = n
		if v.is_empty(): continue
		var ar := []; ar.resize(Mesh.ARRAY_MAX); ar[Mesh.ARRAY_VERTEX] = v; var me := ArrayMesh.new(); me.add_surface_from_arrays(Mesh.PRIMITIVE_LINES, ar); me.surface_set_material(0, wire_mat)
		var o := MeshInstance3D.new(); o.name = "wires"; o.mesh = me; o.visibility_range_end = 420; o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; o.layers = 2; to.add_child(o)

const LIVE := ["paint", "glass", "clear"]   # keep their own material close by
var pal := {}; var pal_mat: StandardMaterial3D   # plain colours share one material with a tiny picture of them all: one draw call instead of ten
func palette() -> void:
	var a := Image.create(128, 1, false, Image.FORMAT_RGB8); var b := Image.create(128, 1, false, Image.FORMAT_RGB8)
	for k in mats:
		var m = mats[k]
		if not m is StandardMaterial3D or m.albedo_texture or m.transparency or m.vertex_color_use_as_albedo or k in ["sirenr", "sirenb"] or pal.size() > 127: continue
		var c: Color = m.albedo_color; if m.emission_enabled: c = Color(minf(1, c.r + m.emission.r), minf(1, c.g + m.emission.g), minf(1, c.b + m.emission.b))
		a.set_pixel(pal.size(), 0, c); b.set_pixel(pal.size(), 0, Color(1, m.roughness, m.metallic)); pal[k] = (pal.size() + .5) / 128
	pal_mat = mat(Color.WHITE, 1.0); pal_mat.albedo_texture = ImageTexture.create_from_image(a); pal_mat.metallic = 1.0
	pal_mat.roughness_texture = ImageTexture.create_from_image(b); pal_mat.metallic_texture = pal_mat.roughness_texture; pal_mat.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN; pal_mat.metallic_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_BLUE

func baked(n: String) -> ArrayMesh:   # a whole vehicle as one mesh with few surfaces; paint takes the instance colour
	if meshes.has("car " + n): return meshes["car " + n]
	var far := n.ends_with("far") or n.ends_with("mini"); var liv := n[4] if n.left(5) in ["gogo1", "gogo2"] else ""   # the same GoGo with another band and canopy
	var by := {}; var root: Node3D = models.get_node("gogo" + n.substr(5) if liv else n); var inv := root.transform.affine_inverse()
	for c in root.find_children("*", "MeshInstance3D", true, false):
		var x: Transform3D = c.transform; var q: Node = c.get_parent()
		while q != root: x = q.transform * x; q = q.get_parent()
		for i in c.mesh.get_surface_count():
			var k: String = c.mesh.surface_get_material(i).resource_name; var from: Mesh = c.mesh; var s: int = i
			if k in ["gtrim", "gtop"]: k += liv
			if k == "gtrim": k = "paint"
			if pal.has(k) and k != "paint" and (far or not k in LIVE and not mats[k].clearcoat_enabled and not mats[k].emission_enabled):
				var a := c.mesh.surface_get_arrays(i) as Array; var uv := PackedVector2Array(); uv.resize(a[Mesh.ARRAY_VERTEX].size()); uv.fill(Vector2(pal[k], .5)); a[Mesh.ARRAY_TEX_UV] = uv; a[Mesh.ARRAY_TANGENT] = null; a[Mesh.ARRAY_COLOR] = null; a[Mesh.ARRAY_TEX_UV2] = null
				from = ArrayMesh.new(); from.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a); s = 0; k = "pal"
			if not by.has(k): by[k] = SurfaceTool.new()
			by[k].append_from(from, s, x)
	var out := ArrayMesh.new(); var pt := car_paint(Color.WHITE); pt.vertex_color_use_as_albedo = true
	for k in by: by[k].set_material(pt if k == "paint" else pal_mat if k == "pal" else mats.get(k)); out = by[k].commit(out)
	out.set_meta("paint", by.keys().find("paint")); meshes["car " + n] = out; return out

const PARK := [["hatch", Vector3(1.75, 1.5, 3.9)], ["bikep", Vector3(.7, 1.1, 1.9)], ["sedan", Vector3(1.8, 1.5, 4.4)], ["van", Vector3(1.75, 2.1, 5.0)], ["auto", Vector3(1.35, 1.8, 2.6)], ["erick", Vector3(1.05, 1.8, 2.7)], ["pickup", Vector3(1.7, 1.9, 4.6)], ["truck", Vector3(2.5, 3.0, 8.6)], ["bus", Vector3(2.5, 3.1, 10.2)], ["container", Vector3(2.5, 3.9, 8.8)], ["gogo", Vector3(1.37, 1.85, 2.9)], ["cbus", Vector3(2.5, 3.2, 9.2)], ["bauto", Vector3(1.35, 1.8, 2.6)], ["magic", Vector3(1.5, 1.9, 3.8)], ["gogo1", Vector3(1.37, 1.85, 2.9)], ["gogo2", Vector3(1.37, 1.85, 2.9)]]

func parked(to: Node3D, list: Array, still := []) -> void:   # each: x, y, z, yaw, kind, colour
	if list.is_empty(): return
	var i := 0
	var body := StaticBody3D.new(); body.collision_layer = 12; body.collision_mask = 0; to.add_child(body)
	for a in list:
		var k := int(a[4])
		if k == 4: k = [10, 12, 10, 12, 12, 10, 12, 10, 12, 4][absi(int(a[0] * 7.3 + a[2] * 2.1)) % 10]   # the electric GoGo and the black petrol auto, few green CNG ones
		elif (k == 3 or k == 6 or k == 2) and absi(int(a[0] * 5.9 + a[2] * 3.3)) % 3 == 0: k = 13   # many of the vans are Tata Magics
		if k == 10: k = [10, 14, 10, 15, 14, 10, 14][absi(int(a[0] * 4.7 + a[2] * 6.1)) % 7]   # its three liveries
		var x := Transform3D(Basis(Vector3.UP, a[3]) * (Basis(Vector3.BACK, .13) if k == 1 else Basis()), Vector3(a[0], a[1], a[2]));   # bikes lean on the stand
		var z: Vector3 = PARK[k][1]; var c := CollisionShape3D.new(); c.shape = BoxShape3D.new(); c.shape.size = z; c.transform = x; c.position.y += z.y / 2; body.add_child(c)
		var pal_: Array = CITY if k == 11 else BUSES if k == 8 else LORRY if k in [7, 9] else ERICK if k == 5 else [GOGO[0]] if k == 10 else [GOGO[k - 13]] if k > 13 else MAGIC if k == 13 else PAINT
		var t: Color = pal_[int(a[5]) % pal_.size() if a[5] >= 0 else int(absf(a[0] * 3.7 + a[2] * 1.3)) % pal_.size()].srgb_to_linear(); var b := x.basis
		var q: Dictionary = herd.add(to, lot(k), PackedFloat32Array([b.x.x, b.y.x, b.z.x, x.origin.x, b.x.y, b.y.y, b.z.y, x.origin.y, b.x.z, b.y.z, b.z.z, x.origin.z, t.r, t.g, t.b, 1])); shove.note(c, q, PARK[k][0], z, still[i] if still else null); i += 1

func lot(k: int) -> Dictionary: return herd.kind("car " + PARK[k][0], true, looks.bind(k))

func looks(k: int) -> Array:   # every detail close by, a light one further away, the lightest beyond that; for shadows and mirror only the light ones
	var far := baked(PARK[k][0] + "far"); var mini_ := baked(PARK[k][0] + "mini"); var F: int = herd.FRONT; var near := [18.0, 36.0, 55.0]; var mid := [75.0, 95.0, 120.0]
	return [[baked(PARK[k][0]), 0.0, near, F, herd.off], [far, near, mid, F, herd.off], [mini_, mid, 700.0 if k in [7, 8, 9, 11] else [330.0, 420.0, 420.0], F, herd.off],
		[far, 0.0, 45.0, F, herd.only], [mini_, 45.0, [80.0, 120.0, 150.0], F, herd.only], [far, 0.0, 50.0, herd.BACK, herd.off], [mini_, 50.0, [140.0, 170.0, 230.0], herd.BACK, herd.off]]

const CITY := [Color(.24, .72, .32), Color(.84, .25, .11)]   # the green electric city bus, and the orange ones of the same corporation
const BUSES := [Color(.93, .93, .90), Color(.88, .70, .16), Color(.10, .35, .62), Color(.92, .92, .92), Color(.75, .12, .10), Color(.10, .45, .30), Color(.90, .55, .12)]
const LORRY := [Color(.85, .50, .08), Color(.60, .10, .08), Color(.12, .30, .50), Color(.62, .22, .10), Color(.80, .78, .70)]
const ERICK := [Color(.12, .35, .70), Color(.70, .10, .08), Color(.10, .42, .24), Color(.12, .35, .70), Color(.85, .85, .82)]
const MAGIC := [Color(.93, .93, .91), Color(.93, .74, .10), Color(.93, .93, .91)]
const OIL := [Color(.851, .341, .102), Color(.965, .784, 0), Color(.122, .247, .592)]   # IndianOil, Bharat Petroleum, Hindustan Petroleum, in the order of tankskin.png
const GOGO := [Color(.08, .63, .78), Color(.90, .90, .89), Color(.055, .055, .060)]   # Bajaj's ocean blue, white with blue, black with yellow
const PAINT := [Color(.93, .93, .92), Color(.90, .90, .90), Color(.72, .74, .76), Color(.92, .92, .90), Color(.12, .13, .15), Color(.16, .30, .58), Color(.55, .07, .08), Color(.40, .42, .44)]

func fx_exhaust(on: Node3D, at_: Vector3) -> void:
	var p := puff(Color(.16, .15, .14, .32), 10, 1.5, .35, 1.9); p.position = at_; p.direction = Vector3(0, .5, 1); p.initial_velocity_min = .5; p.initial_velocity_max = 1.4; p.gravity = Vector3(0, .5, 0); p.visibility_range_end = 110; on.add_child(p); p.emitting = true

func puff(c: Color, n: int, life: float, s0: float, s1: float) -> CPUParticles3D:   # soft, camera-facing smoke or dust
	var p := CPUParticles3D.new(); p.amount = n; p.lifetime = life; p.local_coords = false; p.emitting = false; p.spread = 35; p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var q := QuadMesh.new(); var m := ShaderMaterial.new(); m.shader = load("res://shaders/puff.gdshader")
	q.material = m; p.mesh = q; p.color = c; var cv := Curve.new(); cv.max_value = s1; cv.add_point(Vector2(0, s0)); cv.add_point(Vector2(1, s1)); p.scale_amount_curve = cv
	var f := Gradient.new(); f.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1, 1, 1, 1), Color(1, 1, 1, 0)]); f.offsets = PackedFloat32Array([0, .15, 1]); p.color_ramp = f; return p
