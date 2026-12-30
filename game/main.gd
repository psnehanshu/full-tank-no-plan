extends Node3D
# World setup: materials, lighting, trees, lamps, signs. The car, traffic and HUD live in their own scripts.
var data: Dictionary
var routes := {}          # "south"/"north" -> PackedVector3Array, one point every `step` metres
var lifts := {}
var step := 4.0
var models: Node
var car: Node3D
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

func _materials() -> void:
	mats = {
		"ground": mat(Color.WHITE, 1, "ground", true), "road": mat(Color.WHITE, .85, "road"),
		"side": mat(Color.WHITE, .9, "side"), "lane": mat(Color.WHITE, 1, "lane"), "rail": mat(Color.WHITE, 1, "rail"),
		"kerb": mat(Color.WHITE, .8, "kerb"), "concrete": mat(Color.WHITE, .9, "", true), "roof": mat(Color.WHITE, .8, "", true),
		"house": mat(Color.WHITE, .9, "house", true), "flats": mat(Color.WHITE, .9, "flats", true), "shop": mat(Color.WHITE, .8, "shop"),
		"paint": mat(Color(.86, .87, .88), .3, "", false, .1), "glass": mat(Color(.05, .07, .09), .08, "", false, .5), "dark": mat(Color(.05, .05, .055)),
		"lamp": mat(Color(1, .97, .88), .3), "tail": mat(Color(.65, .03, .03), .3), "chrome": mat(Color(.7, .7, .7), .3, "", false, .6),
		"tyre": mat(Color(.035, .035, .035)), "rim": mat(Color(.62, .63, .65), .35, "", false, .5),
		"autogreen": mat(Color(.05, .36, .16), .5), "autotop": mat(Color(.93, .72, .08), .7), "truckwood": mat(Color(.78, .36, .10), .8),
		"tarp": mat(Color(.17, .27, .42)), "stripe": mat(Color(.95, .95, .92), .6), "leaf": mat(Color(.17, .34, .10), 1), "bark": mat(Color(.36, .29, .22), 1),
		"palm": mat(Color(.24, .42, .13), .8), "banana": mat(Color(.36, .55, .16), .7), "bananastem": mat(Color(.45, .5, .28), 1), "pole": mat(Color(.55, .57, .58), .5, "", false, .3),
	}
	for k in ["concrete", "roof", "palm", "banana", "kerb"]: mats[k].cull_mode = BaseMaterial3D.CULL_DISABLED
	for k in ["lamp", "tail"]: mats[k].emission_enabled = true; mats[k].emission = mats[k].albedo_color * .5

func skin(n: Node, paint: Material = null) -> void:
	for c in n.find_children("*", "MeshInstance3D", true, false) + ([n] if n is MeshInstance3D else []):
		for i in c.mesh.get_surface_count():
			var m = c.mesh.surface_get_material(i)
			if m == null: continue
			var k: String = m.resource_name
			if k == "paint" and paint: c.set_surface_override_material(i, paint)
			elif mats.has(k): c.set_surface_override_material(i, mats[k])

func _sky() -> void:
	var sm := ProceduralSkyMaterial.new()
	sm.sky_top_color = Color(.27, .47, .74); sm.sky_horizon_color = Color(.80, .82, .80); sm.ground_horizon_color = Color(.74, .75, .71)
	sm.ground_bottom_color = Color(.4, .42, .36); sm.sky_curve = .12
	var e := Environment.new(); e.background_mode = Environment.BG_SKY; e.sky = Sky.new(); e.sky.sky_material = sm
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(.70, .77, .88); e.ambient_light_energy = .62
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC; e.tonemap_white = 1.6
	e.fog_enabled = true; e.fog_light_color = Color(.76, .79, .80); e.fog_density = .0002; e.fog_sky_affect = .0
	var w := WorldEnvironment.new(); w.environment = e; add_child(w)
	var s := DirectionalLight3D.new(); s.rotation_degrees = Vector3(-42, -128, 0); s.light_color = Color(1, .93, .80); s.light_energy = 1.35
	s.shadow_enabled = true; s.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS; s.directional_shadow_max_distance = 130
	s.shadow_normal_bias = 3.0; s.shadow_bias = .12; s.shadow_blur = 1.4; add_child(s)

func _world() -> void:
	var w: Node = load("res://assets/world.glb").instantiate(); add_child(w); skin(w)
	for c in w.find_children("*", "CollisionShape3D", true, false):
		if c.shape is ConcavePolygonShape3D: c.shape.backface_collision = true
	for m in w.find_children("*", "MeshInstance3D", true, false):
		var n := String(m.name)
		if n.begins_with("bld"): m.visibility_range_end = 1300
		elif n.begins_with("side"): m.visibility_range_end = 1000
		elif n.begins_with("kerb"): m.visibility_range_end = 600
		if n.begins_with("far") or n.begins_with("terrain"): m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func multi(mesh: Mesh, xf: Array, vis: float) -> void:
	if xf.is_empty(): return
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = mesh; mm.instance_count = xf.size()
	for i in xf.size(): mm.set_instance_transform(i, xf[i])
	var o := MultiMeshInstance3D.new(); o.multimesh = mm; o.visibility_range_end = vis; add_child(o)

func mesh_of(n: String) -> Mesh:
	var m: Mesh = models.get_node(n).mesh.duplicate()
	for i in m.get_surface_count():
		var k: String = m.surface_get_material(i).resource_name
		if mats.has(k): m.surface_set_material(i, mats[k])
	return m

func _trees() -> void:
	var g := {}
	for t in data.trees:
		var k := "%d_%d_%d" % [int(t[4]), floori(t[0] / 400.0), floori(t[2] / 400.0)]
		if not g.has(k): g[k] = []
		g[k].append(Transform3D(Basis(Vector3.UP, fmod(t[0] * 7.3, TAU)).scaled(Vector3.ONE * t[3]), Vector3(t[0], t[1], t[2])))
	var ms := [mesh_of("tree0"), mesh_of("tree1"), mesh_of("tree2")]
	for k in g: multi(ms[int(k.split("_")[0])], g[k], 1100)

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
		var sm := mat(Color.WHITE, .6, a[2]); sm.emission_enabled = true; sm.emission_texture = sm.albedo_texture; sm.emission_energy_multiplier = .35
		s.material_override = sm; r.add_child(s)
