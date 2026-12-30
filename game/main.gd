extends Node3D
# World setup: materials, lighting, trees, lamps, signs. The car, traffic and HUD live in their own scripts.
var data: Dictionary
var routes := {}          # "south"/"north" -> PackedVector3Array, one point every `step` metres
var lifts := {}
var step := 4.0
var models: Node
var car: Node3D
var fx: Node3D
var mats := {}

func _ready() -> void:
	data = JSON.parse_string(FileAccess.get_file_as_string("res://assets/world.json"))
	step = data.step
	for k in ["south", "north"]:
		var p := PackedVector3Array(); var l := PackedFloat32Array()
		for a in data[k]: p.append(Vector3(a[0], a[1], a[2])); l.append(a[3])
		routes[k] = p; lifts[k] = l
	models = load("res://assets/models.glb").instantiate()
	_materials(); _sky(); _world(); _trees(); _props(); _wires(); _parked()
	car = preload("res://car.gd").new(); car.main = self; add_child(car)
	var t := preload("res://traffic.gd").new(); t.main = self; add_child(t); car.traffic = t
	fx = preload("res://fx.gd").new(); fx.main = self; fx.car = car; add_child(fx)
	var h := preload("res://hud.gd").new(); h.main = self; h.car = car; add_child(h)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--drive-test"): _drive_test(["south", "north"] if not "=" in a else [a.get_slice("=", 1)])

func _drive_test(ways: Array) -> void:   # godot --headless --fixed-fps 60 --path game -- --drive-test[=south|north[:0-0.5]]
	for w in ways:   # optionally a share of the way, e.g. south:0-0.5
		var k: String = w.get_slice(":", 0); var part: PackedStringArray = (w.get_slice(":", 1) if ":" in w else "0-1").split("-"); var m0: float = data.marks[k][0]; var span: float = data.marks[k][1] - m0; var n := m0 + span * float(part[1])
		car.started = true; car.finished = false; car.hits = 0; car.place(k, m0 + span * float(part[0])); car.auto = true
		var off := 0.0; var air := 0; var stuck := 0; var f := 0; var worst := 0.0; var mark := -99.0; var last := [k, 0.0, 0.0]; var lasty: float = car.global_position.y; var jolt := 0.0
		while f < 60 * 900:
			await get_tree().physics_frame; f += 1
			if f % 6 == 0:
				last = car.nearest()
				if last[0] == k: worst = maxf(worst, last[2])
				else: off += .1
			if not car.grounded: air += 1
			if car.speed < 1: stuck += 1
			jolt = maxf(jolt, absf(car.global_position.y - lasty)); lasty = car.global_position.y
			if f % 1800 == 0:   # no progress in 30 s: say where and what is in the way
				if absf(last[1] - mark) < 20: print("STUCK %s at %.0f m (station %.1f), lane %d, speed %.1f, nearest traffic %s" % [k, last[1], (last[1] - data.marks.south[0]) / 50 + 1, car.lane, car.speed, car.traffic.v.filter(func(r): return r.b.global_position.distance_to(car.global_position) < 25).map(func(r): return [r.k, int(r.s), snappedf(r.off, .1), r.len, snappedf(r.v, .1)])]); break
				mark = last[1]
			if last[0] == k and last[1] > n: break
		print("TEST %s: reached %.0f of %.0f m in %.0f s, bumps %d, max off-centre %.1f m, wrong side %.1f s, airborne %.1f s, stopped %.1f s, max y step %.3f m" % [k, last[1], n, f / 60.0, car.hits, worst, off, air / 60.0, stuck / 60.0, jolt])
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

func car_paint(c: Color) -> StandardMaterial3D:
	var m := mat(c, .34, "", false, .15); m.clearcoat_enabled = true; m.clearcoat = 1.0; m.clearcoat_roughness = .04; return m

func _materials() -> void:
	mats = {
		"ground": shd("ground", {"grass": tex("grass"), "grass_n": tex("grass_n"), "dirt": tex("dirt"), "dirt_n": tex("dirt_n")}),
		"road": shd("road", {"alb": tex("road"), "nrm": tex("road_n"), "orm": tex("road_orm"), "gain": .74}),
		"side": shd("road", {"alb": tex("side"), "nrm": tex("side_n"), "orm": tex("side_orm"), "wet": 0.0, "gain": .80}),
		"lane": shd("road", {"alb": tex("lane"), "nrm": tex("lane_n"), "orm": tex("lane_orm"), "wet": 0.0, "gain": .85}),
		"rail": mat(Color(.6, .6, .6), 1, "rail"), "kerb": pbr("kerb", {"grime": .35}), "jersey": pbr("jersey", {"grime": .35}),
		"wall": pbr("concrete", {"world_uv": true, "scale": .30, "grime": .8}), "path": pbr("dirt", {"world_uv": true, "scale": .22, "grime": .3, "bump_k": .7}), "steel": mat(Color.WHITE, .5, "", true, .25),
		"panel": pbr("panel", {"grime": .25}), "glassw": pbr("glassw", {"grime": .25}), "brick": pbr("brick", {"grime": .6}), "adwall": mat(Color(.95, .95, .95), .8, "adwall"),
		"fence": cutm("fence", {"cut_far": .32}), "net": cutm("net", {"thin": .5}), "net2": cutm("net", {"tint": Color(.80, .84, .86), "thin": .2}), "slow": cutm("slow", {"cut_far": .4}), "slow1": cutm("slow1", {"cut_far": .4}), "bars": cutm("bars"), "hatch": cutm("hatch"), "gore": cutm("gore"),
		"concrete": pbr("concrete", {"world_uv": true, "scale": .28, "grime": .9}), "slab": pbr("concrete", {"world_uv": true, "scale": .22, "grime": .6}),
		"tin": pbr("tin", {"grime": .7, "bump_k": 1.2}), "plain": mat(Color.WHITE, .5, "", true),
		"house": pbr("house", {"grime": .35, "bump_k": 1.3}), "flats": pbr("flats", {"grime": .35, "bump_k": 1.3}), "shop": pbr("shop", {"grime": .4, "bump_k": 1.2}),
		"paint": car_paint(Color(.80, .81, .82)), "glass": mat(Color(.025, .03, .035), .04, "", false, .0), "dark": mat(Color(.025, .025, .027), .75),
		"lamp": mat(Color(.93, .93, .9), .1), "tail": mat(Color(.42, .012, .01), .12), "chrome": mat(Color(.75, .75, .76), .16, "", false, 1),
		"plate": mat(Color(.88, .88, .84), .5), "tyre": mat(Color(.028, .028, .028), .88), "rim": mat(Color(.62, .63, .65), .25, "", false, .9),
		"autogreen": car_paint(Color(.02, .22, .08)), "autotop": mat(Color(.80, .52, .03), .75), "truckwood": mat(Color(.52, .20, .05), .8),
		"tarp": mat(Color(.09, .16, .27), .85), "stripe": mat(Color(.85, .85, .82), .5), "concrete2": mat(Color(.5, .49, .46)),
		"leaf": leafy("leaf", {"sway": .05}), "palm": leafy("palm", {"sway": .09}), "banana": leafy("banana", {"sway": .10, "through": Color(.7, .85, .15)}), "tuft": leafy("tuft", {"sway": .5, "cut": .35}),
		"shirt": mat(Color(.25, .30, .42), .85), "trouser": mat(Color(.07, .08, .11), .85), "skin": mat(Color(.36, .22, .14), .6), "helmet": mat(Color(.03, .03, .035), .25), "yellow": mat(Color(.85, .55, .04), .5), "roofw": mat(Color(.72, .72, .70), .7), "tankw": mat(Color(.80, .80, .78), .3, "", false, .1), "sack": mat(Color(.62, .55, .42), .9),
		"lamphead": mat(Color(.30, .31, .32), .5), "polec": mat(Color(.40, .38, .35), .9), "insul": mat(Color(.35, .16, .10), .3), "stick": mat(Color(.40, .28, .16), .9), "steelp": mat(Color(.48, .49, .49), .5, "", false, .3), "dgreen": mat(Color(.03, .16, .08), .6),
		"ftan": mat(Color(.23, .14, .075), .6), "fbrown": mat(Color(.10, .055, .035), .6), "fdark": mat(Color(.018, .023, .018), .6),
		"bark": mat(Color(.8, .8, .8), .95, "bark"), "bananastem": mat(Color(.25, .29, .12), .9), "pole": mat(Color(.46, .48, .49), .45, "", false, .7),
	}
	mats.glass.metallic_specular = .9; mats.bark.normal_enabled = true; mats.bark.normal_texture = tex("bark_n"); mats.steel.cull_mode = BaseMaterial3D.CULL_DISABLED; mats.adwall.cull_mode = BaseMaterial3D.CULL_DISABLED
	for n in ["ad0", "ad1", "ad2", "ad3", "ad4", "ad5", "sign_nh", "sign_airport", "sign_ahead", "sign_garchuk", "sign_jalukbari", "sign_stop"]: mats[n] = mat(Color(.92, .92, .92), .55, n)
	for n in ["sign_80", "sign_40"]: mats[n] = cutm(n)
	mats.lamp.emission_enabled = true; mats.lamp.emission = Color(.5, .48, .42); mats.tail.emission_enabled = true; mats.tail.emission = Color(.35, .01, .01)

func skin(n: Node, over := {}) -> void:
	for c in n.find_children("*", "MeshInstance3D", true, false) + ([n] if n is MeshInstance3D else []):
		for i in c.mesh.get_surface_count():
			var m = c.mesh.surface_get_material(i)
			if m == null: continue
			var k: String = m.resource_name
			if over.has(k): c.set_surface_override_material(i, over[k])
			elif mats.has(k): c.set_surface_override_material(i, mats[k])

const SUN := Vector3(-.0350, .7431, .6682)   # towards the sun: azimuth 183, elevation 48, as in tools/sky.py
var env: Environment; var sun: DirectionalLight3D

func _sky() -> void:
	var sm := ShaderMaterial.new(); sm.shader = load("res://shaders/sky.gdshader"); sm.set_shader_parameter("pano", tex("sky")); sm.set_shader_parameter("sun_dir", SUN); sm.set_shader_parameter("gain", .80)
	var e := Environment.new(); env = e; e.background_mode = Environment.BG_SKY; e.sky = Sky.new(); e.sky.sky_material = sm; e.sky.radiance_size = Sky.RADIANCE_SIZE_256
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; e.ambient_light_color = Color(.86, .88, .92); e.ambient_light_sky_contribution = .5; e.ambient_light_energy = 1.6; e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC; e.tonemap_exposure = 1.0; e.tonemap_white = 6.0
	e.ssao_enabled = true; e.ssao_radius = 1.1; e.ssao_intensity = 1.1; e.glow_enabled = true; e.glow_intensity = .35; e.glow_bloom = .02; e.glow_hdr_threshold = 1.1
	e.adjustment_enabled = true; e.adjustment_contrast = 1.04; e.adjustment_saturation = 1.04
	var w := WorldEnvironment.new(); w.environment = e; add_child(w)
	sun = DirectionalLight3D.new(); sun.light_color = Color(1, .95, .86); sun.light_energy = 1.35; sun.light_specular = .6; add_child(sun); sun.look_at_from_position(Vector3.ZERO, -SUN)
	sun.shadow_enabled = true; sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS; sun.directional_shadow_max_distance = 170; sun.directional_shadow_blend_splits = true
	sun.directional_shadow_split_1 = .07; sun.directional_shadow_split_2 = .2; sun.directional_shadow_split_3 = .48; sun.directional_shadow_fade_start = .8
	sun.shadow_normal_bias = 1.6; sun.shadow_bias = .06; sun.shadow_blur = 2.4; sun.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY

func _world() -> void:
	var w: Node = load("res://assets/world.glb").instantiate(); add_child(w); skin(w)
	for c in w.find_children("*", "CollisionShape3D", true, false):
		if c.shape is ConcavePolygonShape3D: c.shape.backface_collision = true
	for m in w.find_children("*", "MeshInstance3D", true, false):
		var n := String(m.name)
		if n.begins_with("bld"): m.visibility_range_end = 1300
		elif n.begins_with("side"): m.visibility_range_end = 1000
		elif n.begins_with("kb") or n.begins_with("fc") or n.begins_with("dk"): m.visibility_range_end = 900
		if n.begins_with("dk"): m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if n.begins_with("hw") or n.begins_with("rp") or n.begins_with("sv") or n.begins_with("vg") or n.begins_with("dk") or n.begins_with("side") or n.begins_with("terrain"): m.layers = 2   # not drawn in the reflection
		if n.begins_with("far") or n.begins_with("terrain"): m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func multi(mesh: Mesh, xf: Array, vis: float, from := 0.0) -> MultiMeshInstance3D:
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = mesh; mm.instance_count = xf.size()
	for i in xf.size(): mm.set_instance_transform(i, xf[i])
	var o := MultiMeshInstance3D.new(); o.multimesh = mm; o.visibility_range_end = vis; o.visibility_range_begin = from; add_child(o); return o

func mesh_of(n: String) -> Mesh:
	var m: Mesh = models.get_node(n).mesh.duplicate()
	for i in m.get_surface_count():
		var k: String = m.surface_get_material(i).resource_name
		if mats.has(k): m.surface_set_material(i, mats[k])
	return m

func _trees() -> void:
	var g := {}
	for t in data.trees:
		var k := "%d_%d_%d" % [int(t[4]), floori(t[0] / 130.0), floori(t[2] / 130.0)]
		if not g.has(k): g[k] = []
		g[k].append(Transform3D(Basis(Vector3.UP, fmod(t[0] * 7.3, TAU)).scaled(Vector3.ONE * t[3]), Vector3(t[0], t[1], t[2])))
	var ms := []; var fr := []
	for i in 5: ms.append(mesh_of("tree%d" % i)); fr.append(mesh_of("tree%dfar" % i))
	for k in g:
		var i := int(k.split("_")[0]); multi(ms[i], g[k], 210)
		multi(fr[i], g[k], 500 if i == 2 else 1300, 210).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	g = {}
	for t in data.tufts:
		var k := "%d_%d" % [floori(t[0] / 60.0), floori(t[2] / 60.0)]
		if not g.has(k): g[k] = []
		var h := fmod(absf(t[0] * 13.7 + t[2] * 5.1), 1.0)
		g[k].append(Transform3D(Basis(Vector3.UP, h * TAU).scaled(Vector3(.7 + h * .6, .35 + h * .55, .7 + h * .6)), Vector3(t[0], t[1], t[2])))
	var tm := mesh_of("tuft")
	for k in g: var o := multi(tm, g[k], 110); o.layers = 2; o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func car_lanes() -> Array: return preload("res://car.gd").LANES

func dir_at(k: String, i: int) -> Vector3:
	var p: PackedVector3Array = routes[k]; i = clampi(i, 0, p.size() - 1)
	return (p[mini(i + 1, p.size() - 1)] - p[maxi(i - 1, 0)]).normalized()

func at(k: String, s: float, off := 0.0) -> Vector3:   # off > 0 is to the right of travel
	var p: PackedVector3Array = routes[k]; var f := clampf(s / step, 0, p.size() - 1.001); var i := int(f)
	return p[i].lerp(p[i + 1], f - i) + dir_at(k, i).cross(Vector3.UP).normalized() * off

const VIS := {"lamp": 1100, "lamp1": 1100, "lamp1s": 700, "mast": 2200, "pole": 650, "guard": 330, "sprig": 160, "shrub": 200, "stub": 160, "wpost": 200, "dpost": 330, "fpost_tan": 260, "fpost_brown": 260, "fpost_dark": 260}

func _props() -> void:   # lamps, posts, tree guards: one MultiMesh per kind and 260 m cell
	for n in data.props:
		if n == "park": continue
		var g := {}
		for a in data.props[n]:
			var k := "%d_%d" % [floori(a[0] / 260.0), floori(a[2] / 260.0)]
			if not g.has(k): g[k] = []
			g[k].append(Transform3D(Basis(Vector3.UP, a[3]).scaled(Vector3.ONE * a[4]), Vector3(a[0], a[1], a[2])))
		for part in ([n, "sprig"] if n == "guard" else [n]):
			var m := mesh_of(part)
			for k in g:
				var o := multi(m, g[k] if part == n else g[k].filter(func(t): return fmod(absf(t.origin.x * 7.7), 1.0) < .7), VIS[part])
				if part in ["stub", "wpost", "sprig", "shrub"]: o.layers = 2
				if part in ["stub", "sprig"]: o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func _wires() -> void:   # sagging cables from pole to pole
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/wire.gdshader")
	for side in data.poles:
		var p: Array = data.poles[side]
		for c in range(0, p.size() - 1, 6):
			var v := PackedVector3Array()
			for i in range(c, mini(c + 6, p.size() - 1)):
				if p[i] == null or p[i + 1] == null: continue
				var a := Vector3(p[i][0], p[i][1], p[i][2]); var b := Vector3(p[i + 1][0], p[i + 1][1], p[i + 1][2]); var r := ((b - a) * Vector3(1, 0, 1)).normalized().cross(Vector3.UP)
				for w in [[-.87, 9.3, .55], [0., 9.3, .5], [.87, 9.3, .6], [-.69, 8.5, .7], [.69, 8.5, .8], [.1, 7.4, 1.2]]:
					var o: Vector3 = r * w[0] + Vector3.UP * w[1]; var q := a + o
					for k in range(1, 8):
						var t := k / 7.0; var n: Vector3 = a.lerp(b, t) + o - Vector3.UP * w[2] * 4 * t * (1 - t); v.append(q); v.append(n); q = n
			if v.is_empty(): continue
			var ar := []; ar.resize(Mesh.ARRAY_MAX); ar[Mesh.ARRAY_VERTEX] = v; var me := ArrayMesh.new(); me.add_surface_from_arrays(Mesh.PRIMITIVE_LINES, ar); me.surface_set_material(0, m)
			var o := MeshInstance3D.new(); o.mesh = me; o.visibility_range_end = 420; o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; o.layers = 2; add_child(o)

func baked(n: String) -> ArrayMesh:   # a whole vehicle as one mesh, one surface per material; paint takes the instance colour
	var by := {}; var root: Node3D = models.get_node(n); var inv := root.transform.affine_inverse()
	for c in root.find_children("*", "MeshInstance3D", true, false):
		var x: Transform3D = c.transform; var q: Node = c.get_parent()
		while q != root: x = q.transform * x; q = q.get_parent()
		for i in c.mesh.get_surface_count():
			var k: String = c.mesh.surface_get_material(i).resource_name
			if not by.has(k): by[k] = SurfaceTool.new()
			by[k].append_from(c.mesh, i, x)
	var out := ArrayMesh.new(); var pt := car_paint(Color.WHITE); pt.vertex_color_use_as_albedo = true
	for k in by: by[k].set_material(pt if k == "paint" else mats.get(k)); out = by[k].commit(out)
	return out

func _parked() -> void:
	var kinds := ["hatch", "bike", "sedan", "van", "auto", "erick", "pickup", "truck"]; var size := {"hatch": Vector3(1.75, 1.5, 3.9), "bike": Vector3(.7, 1.1, 1.9), "sedan": Vector3(1.8, 1.5, 4.4), "van": Vector3(1.75, 2.1, 5.0), "auto": Vector3(1.35, 1.8, 2.6), "erick": Vector3(1.05, 1.8, 2.7), "pickup": Vector3(1.7, 1.9, 4.6), "truck": Vector3(2.5, 3.0, 8.6)}
	var g := {}; var body := StaticBody3D.new(); body.collision_layer = 4; body.collision_mask = 0; add_child(body)
	for a in data.props.get("park", []):
		var k := "%d_%d_%d" % [int(a[4]), floori(a[0] / 400.0), floori(a[2] / 400.0)]; var x := Transform3D(Basis(Vector3.UP, a[3]), Vector3(a[0], a[1], a[2]))
		if not g.has(k): g[k] = []
		g[k].append(x); var c := CollisionShape3D.new(); c.shape = BoxShape3D.new(); c.shape.size = size[kinds[int(a[4])]]; c.transform = x; c.position.y += c.shape.size.y / 2; body.add_child(c)
	var ms := {}
	for k in g:
		var n: String = kinds[int(k.split("_")[0])]
		if not ms.has(n): ms[n] = baked(n)
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = true; mm.mesh = ms[n]; mm.instance_count = g[k].size()
		for i in g[k].size(): mm.set_instance_transform(i, g[k][i]); mm.set_instance_color(i, PAINT[int(absf(g[k][i].origin.x * 3.7)) % PAINT.size()].srgb_to_linear())
		var o := MultiMeshInstance3D.new(); o.multimesh = mm; o.visibility_range_end = 380; add_child(o)
const PAINT := [Color(.93, .93, .92), Color(.90, .90, .90), Color(.72, .74, .76), Color(.92, .92, .90), Color(.12, .13, .15), Color(.16, .30, .58), Color(.55, .07, .08), Color(.40, .42, .44)]

func fx_exhaust(on: Node3D, at_: Vector3) -> void:
	var p := puff(Color(.16, .15, .14, .32), 10, 1.5, .35, 1.9); p.position = at_; p.direction = Vector3(0, .5, 1); p.initial_velocity_min = .5; p.initial_velocity_max = 1.4; p.gravity = Vector3(0, .5, 0); p.visibility_range_end = 110; on.add_child(p); p.emitting = true

func puff(c: Color, n: int, life: float, s0: float, s1: float) -> CPUParticles3D:   # soft, camera-facing smoke or dust
	var p := CPUParticles3D.new(); p.amount = n; p.lifetime = life; p.local_coords = false; p.emitting = false; p.spread = 35; p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var q := QuadMesh.new(); var m := ShaderMaterial.new(); m.shader = load("res://shaders/puff.gdshader")
	q.material = m; p.mesh = q; p.color = c; var cv := Curve.new(); cv.max_value = s1; cv.add_point(Vector2(0, s0)); cv.add_point(Vector2(1, s1)); p.scale_amount_curve = cv
	var f := Gradient.new(); f.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1, 1, 1, 1), Color(1, 1, 1, 0)]); f.offsets = PackedFloat32Array([0, .15, 1]); p.color_ramp = f; return p
