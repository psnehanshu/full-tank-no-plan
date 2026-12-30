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
	_materials(); _sky(); _world(); _trees(); _lamps(); _signs()
	car = preload("res://car.gd").new(); car.main = self; add_child(car)
	var t := preload("res://traffic.gd").new(); t.main = self; add_child(t); car.traffic = t
	fx = preload("res://fx.gd").new(); fx.main = self; fx.car = car; add_child(fx)
	var h := preload("res://hud.gd").new(); h.main = self; h.car = car; add_child(h)
	if "--drive-test" in OS.get_cmdline_user_args(): _drive_test()

func _drive_test() -> void:   # godot --headless --fixed-fps 60 --path game -- --drive-test
	for k in ["south", "north"]:
		var n: float = routes[k].size() * step
		car.started = true; car.finished = false; car.hits = 0; car.place(k, 60); car.auto = true
		var off := 0.0; var air := 0; var stuck := 0; var f := 0; var worst := 0.0; var last := [k, 60.0, 0.0]; var lasty: float = car.global_position.y; var jolt := 0.0
		while f < 60 * 900:
			await get_tree().physics_frame; f += 1
			if f % 6 == 0:
				last = car.nearest()
				if last[0] == k: worst = maxf(worst, last[2])
				else: off += .1
			if not car.grounded: air += 1
			if car.speed < 1: stuck += 1
			jolt = maxf(jolt, absf(car.global_position.y - lasty)); lasty = car.global_position.y
			if last[0] == k and last[1] > n - 60: break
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

func car_paint(c: Color) -> StandardMaterial3D:
	var m := mat(c, .34, "", false, .15); m.clearcoat_enabled = true; m.clearcoat = 1.0; m.clearcoat_roughness = .04; return m

func _materials() -> void:
	mats = {
		"ground": shd("ground", {"grass": tex("grass"), "grass_n": tex("grass_n"), "dirt": tex("dirt"), "dirt_n": tex("dirt_n")}),
		"road": shd("road", {"alb": tex("road"), "nrm": tex("road_n"), "orm": tex("road_orm")}),
		"side": shd("road", {"alb": tex("side"), "nrm": tex("side_n"), "orm": tex("side_orm"), "wet": .3}),
		"lane": shd("road", {"alb": tex("lane"), "nrm": tex("lane_n"), "orm": tex("lane_orm"), "wet": .25}),
		"rail": mat(Color(.6, .6, .6), 1, "rail"), "kerb": mat(Color(.72, .72, .72), .8, "kerb"),
		"concrete": pbr("concrete", {"world_uv": true, "scale": .28, "grime": .9}), "slab": pbr("concrete", {"world_uv": true, "scale": .22, "grime": 1.0}),
		"tin": pbr("tin", {"grime": .7, "bump_k": 1.2}), "plain": mat(Color.WHITE, .5, "", true),
		"house": pbr("house", {"grime": .6, "bump_k": 1.3}), "flats": pbr("flats", {"grime": .6, "bump_k": 1.3}), "shop": pbr("shop", {"grime": .6, "bump_k": 1.2}),
		"paint": car_paint(Color(.80, .81, .82)), "glass": mat(Color(.025, .03, .035), .04, "", false, .0), "dark": mat(Color(.025, .025, .027), .75),
		"lamp": mat(Color(.93, .93, .9), .1), "tail": mat(Color(.42, .012, .01), .12), "chrome": mat(Color(.75, .75, .76), .16, "", false, 1),
		"plate": mat(Color(.88, .88, .84), .5), "tyre": mat(Color(.028, .028, .028), .88), "rim": mat(Color(.62, .63, .65), .25, "", false, .9),
		"autogreen": car_paint(Color(.02, .22, .08)), "autotop": mat(Color(.80, .52, .03), .75), "truckwood": mat(Color(.52, .20, .05), .8),
		"tarp": mat(Color(.09, .16, .27), .85), "stripe": mat(Color(.85, .85, .82), .5), "concrete2": mat(Color(.5, .49, .46)),
		"leaf": leafy("leaf", {"sway": .05}), "palm": leafy("palm", {"sway": .09}), "banana": leafy("banana", {"sway": .10, "through": Color(.7, .85, .15)}), "tuft": leafy("tuft", {"sway": .5, "cut": .35}),
		"bark": mat(Color(.8, .8, .8), .95, "bark"), "bananastem": mat(Color(.25, .29, .12), .9), "pole": mat(Color(.46, .48, .49), .45, "", false, .7),
	}
	mats.glass.metallic_specular = .9; mats.bark.normal_enabled = true; mats.bark.normal_texture = tex("bark_n"); mats.kerb.cull_mode = BaseMaterial3D.CULL_DISABLED
	mats.lamp.emission_enabled = true; mats.lamp.emission = Color(.5, .48, .42); mats.tail.emission_enabled = true; mats.tail.emission = Color(.35, .01, .01)

func skin(n: Node, paint: Material = null) -> void:
	for c in n.find_children("*", "MeshInstance3D", true, false) + ([n] if n is MeshInstance3D else []):
		for i in c.mesh.get_surface_count():
			var m = c.mesh.surface_get_material(i)
			if m == null: continue
			var k: String = m.resource_name
			if k == "paint" and paint: c.set_surface_override_material(i, paint)
			elif mats.has(k): c.set_surface_override_material(i, mats[k])

const SUN := Vector3(-.4947, .3584, .7917)   # towards the sun: azimuth 212, elevation 21, as in tools/sky.py
var env: Environment; var sun: DirectionalLight3D

func _sky() -> void:
	var sm := ShaderMaterial.new(); sm.shader = load("res://shaders/sky.gdshader"); sm.set_shader_parameter("pano", tex("sky")); sm.set_shader_parameter("sun_dir", SUN); sm.set_shader_parameter("gain", 1.25)
	var e := Environment.new(); env = e; e.background_mode = Environment.BG_SKY; e.sky = Sky.new(); e.sky.sky_material = sm; e.sky.radiance_size = Sky.RADIANCE_SIZE_256
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; e.ambient_light_color = Color(.70, .73, .78); e.ambient_light_sky_contribution = .45; e.ambient_light_energy = 1.55; e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC; e.tonemap_exposure = 1.0; e.tonemap_white = 6.0
	e.ssao_enabled = true; e.ssao_radius = 1.1; e.ssao_intensity = 1.1; e.glow_enabled = true; e.glow_intensity = .35; e.glow_bloom = .02; e.glow_hdr_threshold = 1.1
	e.adjustment_enabled = true; e.adjustment_contrast = 1.04; e.adjustment_saturation = 1.04
	var w := WorldEnvironment.new(); w.environment = e; add_child(w)
	sun = DirectionalLight3D.new(); sun.light_color = Color(1, .84, .64); sun.light_energy = 1.9; sun.light_specular = .6; add_child(sun); sun.look_at_from_position(Vector3.ZERO, -SUN)
	sun.shadow_enabled = true; sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS; sun.directional_shadow_max_distance = 170; sun.directional_shadow_blend_splits = true
	sun.directional_shadow_split_1 = .07; sun.directional_shadow_split_2 = .2; sun.directional_shadow_split_3 = .48; sun.directional_shadow_fade_start = .8
	sun.shadow_normal_bias = 1.6; sun.shadow_bias = .06; sun.shadow_blur = 1.6; sun.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY

func _world() -> void:
	var w: Node = load("res://assets/world.glb").instantiate(); add_child(w); skin(w)
	for c in w.find_children("*", "CollisionShape3D", true, false):
		if c.shape is ConcavePolygonShape3D: c.shape.backface_collision = true
	for m in w.find_children("*", "MeshInstance3D", true, false):
		var n := String(m.name)
		if n.begins_with("bld"): m.visibility_range_end = 1300
		elif n.begins_with("side"): m.visibility_range_end = 1000
		elif n.begins_with("kerb"): m.visibility_range_end = 600
		if n.begins_with("hw") or n.begins_with("side") or n.begins_with("terrain"): m.layers = 2   # not drawn in the reflection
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
	var ms := [mesh_of("tree0"), mesh_of("tree1"), mesh_of("tree2")]; var fr := [mesh_of("tree0far"), mesh_of("tree1far"), mesh_of("tree2far")]
	for k in g:
		var i := int(k.split("_")[0]); multi(ms[i], g[k], 210)
		multi(fr[i], g[k], 1300 if i < 2 else 500, 210).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	g = {}
	for t in data.tufts:
		var k := "%d_%d" % [floori(t[0] / 60.0), floori(t[2] / 60.0)]
		if not g.has(k): g[k] = []
		var h := fmod(absf(t[0] * 13.7 + t[2] * 5.1), 1.0)
		g[k].append(Transform3D(Basis(Vector3.UP, h * TAU).scaled(Vector3(1.1 + h * .7, .6 + h * .75, 1.1 + h * .7)), Vector3(t[0], t[1], t[2])))
	var tm := mesh_of("tuft")
	for k in g: var o := multi(tm, g[k], 110); o.layers = 2; o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func dir_at(k: String, i: int) -> Vector3:
	var p: PackedVector3Array = routes[k]; i = clampi(i, 0, p.size() - 1)
	return (p[mini(i + 1, p.size() - 1)] - p[maxi(i - 1, 0)]).normalized()

func at(k: String, s: float, off := 0.0) -> Vector3:   # off > 0 is to the right of travel
	var p: PackedVector3Array = routes[k]; var f := clampf(s / step, 0, p.size() - 1.001); var i := int(f)
	return p[i].lerp(p[i + 1], f - i) + dir_at(k, i).cross(Vector3.UP).normalized() * off

func _lamps() -> void:
	var g := {}; var p: PackedVector3Array = routes.south
	for i in range(6, p.size() - 6, 9):
		var b := Basis.looking_at(dir_at("south", i) * Vector3(1, 0, 1), Vector3.UP)
		var near := INF
		for q in routes.north: near = minf(near, q.distance_squared_to(p[i]))
		near = sqrt(near)
		if near < 11 or near > 24 or lifts.south[i] > .1: continue
		var k := i / 90
		if not g.has(k): g[k] = []
		g[k].append(Transform3D(b, at("south", i * step, near / 2) - Vector3(0, .3, 0)))
	var m := mesh_of("lamp")
	for k in g: multi(m, g[k], 700)

func _signs() -> void:
	var n: float = routes.south.size() * step; var m: float = routes.north.size() * step
	for a in [["south", 170.0, "sign_nh"], ["south", n * .33, "sign_garchuk"], ["south", n * .68, "sign_garchuk"], ["south", n - 70, "sign_finish"], ["north", m * .3, "sign_jalukbari"], ["north", m * .7, "sign_jalukbari"]]:
		var i := int(a[1] / step); var r := Node3D.new(); add_child(r)
		r.global_transform = Transform3D(Basis.looking_at(dir_at(a[0], i) * Vector3(1, 0, 1), Vector3.UP), at(a[0], a[1]))
		for b in [[Vector3(-5.6, 3.2, 0), Vector3(.3, 7.4, .3)], [Vector3(5.6, 3.2, 0), Vector3(.3, 7.4, .3)], [Vector3(0, 6.9, 0), Vector3(11.5, .35, .35)]]:
			var o := MeshInstance3D.new(); o.mesh = BoxMesh.new(); o.mesh.size = b[1]; o.position = b[0]; o.material_override = mats.pole; r.add_child(o)
		var s := MeshInstance3D.new(); s.mesh = QuadMesh.new(); s.mesh.size = Vector2(7.6, 2.4); s.position = Vector3(0, 7.0, .3)
		var sm := mat(Color.WHITE, .6, a[2]); sm.emission_enabled = true; sm.emission_texture = sm.albedo_texture; sm.emission_energy_multiplier = .12
		s.material_override = sm; r.add_child(s)

func fx_exhaust(on: Node3D, at_: Vector3) -> void:
	var p := puff(Color(.16, .15, .14, .32), 10, 1.5, .35, 1.9); p.position = at_; p.direction = Vector3(0, .5, 1); p.initial_velocity_min = .5; p.initial_velocity_max = 1.4; p.gravity = Vector3(0, .5, 0); p.visibility_range_end = 110; on.add_child(p); p.emitting = true

func puff(c: Color, n: int, life: float, s0: float, s1: float) -> CPUParticles3D:   # soft, camera-facing smoke or dust
	var p := CPUParticles3D.new(); p.amount = n; p.lifetime = life; p.local_coords = false; p.emitting = false; p.spread = 35; p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var q := QuadMesh.new(); var m := ShaderMaterial.new(); m.shader = load("res://shaders/puff.gdshader")
	q.material = m; p.mesh = q; p.color = c; var cv := Curve.new(); cv.max_value = s1; cv.add_point(Vector2(0, s0)); cv.add_point(Vector2(1, s1)); p.scale_amount_curve = cv
	var f := Gradient.new(); f.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1, 1, 1, 1), Color(1, 1, 1, 0)]); f.offsets = PackedFloat32Array([0, .15, 1]); p.color_ramp = f; return p
