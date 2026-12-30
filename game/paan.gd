extends Node3D
# Paan stains on roads, kerbs and barriers, and the auto and e-rickshaw drivers who keep adding to them.
var main; var mm: MultiMesh; var drops: MultiMesh; var fly := []; var cells := {}; var free := []; var todo := []; var sound: AudioStreamPlayer; var spits := 0
const OLD := 280         # quads for the stains that were always there; the same ones every time one drives past
const NEW := 60          # and for those made during the drive, oldest replaced first
const CELL := 9.0; const REACH := 90.0; const DROPS := 60
var at_new := 0; var at_drop := 0; var tick := 0

func quads(n: int, m: Mesh, k: String) -> MultiMesh:
	var q := MultiMesh.new(); q.transform_format = MultiMesh.TRANSFORM_3D; q.use_colors = true; q.mesh = m; q.instance_count = n
	for i in n: q.set_instance_transform(i, Transform3D(Basis().scaled(Vector3.ZERO), Vector3(0, -500, 0))); q.set_instance_color(i, Color.WHITE)
	var o := MultiMeshInstance3D.new(); o.multimesh = q; o.material_override = main.mats[k]; o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; o.custom_aabb = AABB(Vector3(-2e5, -2e3, -2e5), Vector3(4e5, 4e3, 4e5)); o.layers = 2; o.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; add_child(o); return q

func _ready() -> void:
	var q := QuadMesh.new(); mm = quads(OLD + NEW, q, "stain"); var s := SphereMesh.new(); s.radius = 1; s.height = 2; s.radial_segments = 6; s.rings = 3; drops = quads(DROPS, s, "spit")
	free = range(OLD); fly.resize(DROPS); sound = AudioStreamPlayer.new(); sound.stream = load("res://assets/spit.wav"); add_child(sound)

func ray(a: Vector3, b: Vector3) -> Dictionary: return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a, b, 1))

func tint(g: RandomNumberGenerator, pic: int) -> Color:   # from this morning to last month
	var c := Color(.74, .33, .18).lerp(Color(.50, .33, .23), g.randf() ** .8); return Color(c.srgb_to_linear() * g.randf_range(1.1, 1.6), (pic + .5) / 8)

func lay(i: int, p: Vector3, n: Vector3, up: Vector3, size: Vector2, c: Color) -> void:   # a stain on a surface; up: where the top of the picture points
	var y := (up - n * up.dot(n)).normalized(); mm.set_instance_transform(i, Transform3D(Basis(y.cross(n) * size.x, y * size.y, n), p + n * .004)); mm.set_instance_color(i, c)

func fill(key: Vector3i) -> bool:   # one stretch of road, always with the same result
	var k: String = ["south", "north"][key.x]; var g := RandomNumberGenerator.new(); g.seed = key.y * 7919 + key.x * 104729 + 17; var ids := []; var s0 := key.y * CELL; var fw: Vector3 = main.dir_at(k, int(s0 / main.step)); var right := fw.cross(Vector3.UP).normalized()
	if not ray(main.at(k, s0) + Vector3.UP, main.at(k, s0) + Vector3.DOWN * 2): return false   # not loaded yet
	var take := func() -> int:
		if free.is_empty(): return -1
		var i: int = free.pop_back(); ids.append(i); return i
	var l: float = main.lane(k, s0, 0); var r: float = main.lane(k, s0, 2); var heaps := g.randf() < .14
	for j in (g.randi_range(3, 6) if heaps else [0, 1, 1, 2, 2, 3][g.randi() % 6]):   # on the road, mostly towards the edges
		var o := g.randf_range(l - 1.6, r + 1.4) if g.randf() < .45 else l - g.randf_range(1.0, 2.6) if g.randf() < .6 else r + g.randf_range(.9, 1.7); var p: Vector3 = main.at(k, s0 + g.randf() * (3.0 if heaps else CELL), o); var h := ray(p + Vector3.UP * .5, p + Vector3.DOWN * .8)
		if h and h.normal.y > .9:
			var i: int = take.call(); var z := g.randf_range(.25, .75)
			if i >= 0: lay(i, h.position, h.normal, fw.rotated(Vector3.UP, g.randf() * TAU), Vector2(z, z * g.randf_range(.8, 1.25)), tint(g, g.randi() % 4))
	for side in [-1.0, 1.0]:   # up against the kerb or the barrier
		if g.randf() > (.60 if side < 0 else .48): continue
		for j in (g.randi_range(3, 5) if g.randf() < .22 else 1):
			var s := s0 + g.randf() * (2.5 if j else CELL); var a: Vector3 = main.at(k, s, l - .8 if side < 0 else r + .6); var h := ray(a + Vector3.UP * .10, a + Vector3.UP * .10 + right * side * 6.0); var kb: Vector2 = main.kerb(k, s, side > 0)
			if not h and kb.x < INF:   # low kerbs have nothing to bump into, but their place is known
				var i: int = take.call(); var w := g.randf_range(.30, .60); var p: Vector3 = main.at(k, s, kb.x)
				if i < 0: break
				if g.randf() < .7: lay(i, p + Vector3.UP * (kb.y - .02) * .5, -right * side, Vector3.UP, Vector2(w, kb.y * 1.05), tint(g, 4 + g.randi() % 4))   # the face
				else: lay(i, p + Vector3.UP * (kb.y + .004) + right * side * .10, Vector3.UP, fw, Vector2(.24, w * .8), tint(g, g.randi() % 4))   # the top
				var t: int = take.call(); w = g.randf_range(.2, .5)
				if t >= 0: lay(t, p - right * side * g.randf_range(.1, .3) + Vector3.UP * .006, Vector3.UP, fw.rotated(Vector3.UP, g.randf() * TAU), Vector2(w, w), tint(g, g.randi() % 4))
				continue
			if not h or absf(h.normal.y) > .5: continue
			var n: Vector3 = h.normal if h.normal.dot(right * side) < 0 else -h.normal
			var i: int = take.call()
			if i < 0: break
			var hi := ray(h.position + n * .5 + Vector3.UP * .42, h.position - n * .30 + Vector3.UP * .42)
			if hi and absf(hi.normal.y) < .6:   # a barrier: it runs down
				var m: Vector3 = hi.normal if hi.normal.dot(n) > 0 else -hi.normal; var z := g.randf_range(.40, .72)
				lay(i, hi.position + Vector3.UP * g.randf_range(-.04, .10), m, Vector3.UP, Vector2(z, z), tint(g, 4 + g.randi() % 4))
			else: lay(i, h.position + Vector3.DOWN * .02, n, Vector3.UP, Vector2(g.randf_range(.30, .55), .20), tint(g, g.randi() % 4))   # a low kerb
			var foot := ray(h.position + n * .16 + Vector3.UP * .3, h.position + n * .16 + Vector3.DOWN * .5)
			if foot and foot.normal.y > .9 and g.randf() < .6:
				var f: int = take.call(); var z := g.randf_range(.18, .36)
				if f >= 0: lay(f, foot.position, foot.normal, fw, Vector2(z, z), tint(g, g.randi() % 4))
	cells[key] = ids; return true

func _physics_process(_dt: float) -> void:
	var c: Node3D = main.car; tick += 1
	if c.held: return
	if tick % 12 == 0:
		var want := {}; todo.clear()
		for x in 2:
			var a: Array = c.along(["south", "north"][x])
			if a[1] > 3600: continue
			for y in range(int((a[0] - REACH) / CELL), int((a[0] + REACH) / CELL) + 1):
				if y >= 0 and y * CELL < main.routes[["south", "north"][x]].size() * main.step - 12: want[Vector3i(x, y, 0)] = true
		for k in cells.keys():
			if not want.has(k):
				for i in cells[k]: mm.set_instance_transform(i, Transform3D(Basis().scaled(Vector3.ZERO), Vector3(0, -500, 0))); free.append(i)
				cells.erase(k)
		for k in want:
			if not cells.has(k): todo.append(k)
	for j in mini(2, todo.size()): fill(todo.pop_back())

func spit(r: Dictionary) -> void:   # out of the open side, over the road
	var b: Transform3D = r.b.global_transform; var d: Dictionary = r.drv; var h: Vector3 = d.sk.global_transform * (d.rest.origin + Vector3(.10 * d.side, .06, -.10)); var out: Vector3 = b.basis.x * d.side; var v0: Vector3 = -b.basis.z * r.v * .92 + out * randf_range(3.0, 4.4) + Vector3.UP * randf_range(.6, 1.3); var y: float = b.origin.y; spits += 1
	for i in 18:
		var big := i == 0; fly[at_drop] = {"p": h, "v": v0 + (Vector3.ZERO if big else Vector3(randf_range(-.7, .7), randf_range(-.6, .6), randf_range(-.7, .7))), "r": .036 if big else randf_range(.008, .021), "y": y, "big": big, "w": 0.0 if big else randf() * .10}; at_drop = (at_drop + 1) % DROPS
	var far := h.distance_to(main.car.cam.global_position)
	if far < 30: sound.volume_db = -10 + main.car.LOUD + linear_to_db(5 / maxf(far, 5)); sound.pitch_scale = randf_range(.9, 1.15); sound.play()

func _process(dt: float) -> void:
	dt = minf(dt, .05)
	for r in main.car.traffic.v:   # the drivers look aside, spit, and look ahead again
		if r.drv == null: continue
		var d: Dictionary = r.drv; d.t += dt; d.next -= dt
		if d.next < 0:
			d.next = randf_range(9, 38)
			if r.b.global_position.distance_squared_to(main.car.global_position) < 4900: d.t = -.55; d.side = 1.0 if randf() < .65 else -1.0
		if d.t < 1.2:
			if d.t >= 0 and not d.has("done"): d.done = true; spit(r)
			var k := smoothstep(-.55, -.1, d.t) * smoothstep(1.1, .35, d.t); d.sk.set_bone_pose_rotation(d.head, Quaternion(Vector3.UP, -d.side * 1.05 * k) * Quaternion(Vector3.BACK, -d.side * .22 * k) * d.rest.basis.get_rotation_quaternion())
		else: d.erase("done")
	for i in DROPS:
		var f = fly[i]
		if f == null: continue
		if f.w > 0: f.w -= dt; continue
		f.v += Vector3.DOWN * 9.8 * dt; f.v -= f.v * .5 * dt; f.p += f.v * dt; var g: float = f.v.length()
		if f.p.y < f.y + .25:
			var h := ray(f.p + Vector3.UP * .4, f.p + Vector3.DOWN * .5)
			if h or f.p.y < f.y - 2:
				if h and f.big:
					var z := randf_range(.35, .62); lay(OLD + at_new, h.position, h.normal, f.v, Vector2(z, z * 1.25), Color(Color(.74, .29, .15).srgb_to_linear() * 1.35, (randi() % 4 + .5) / 8)); at_new = (at_new + 1) % NEW
				fly[i] = null; drops.set_instance_transform(i, Transform3D(Basis().scaled(Vector3.ZERO), Vector3(0, -500, 0))); continue
		var e: Vector3 = f.v / maxf(g, .1); var z: float = maxf(f.r, f.p.distance_to(main.car.cam.global_position) * (.0022 if f.big else .0012))   # never thinner than a pixel or two
		var a := e.cross(Vector3.UP if absf(e.y) < .9 else Vector3.RIGHT).normalized(); drops.set_instance_transform(i, Transform3D(Basis(a * z, e * z * (1 + g * .10), a.cross(e) * z), f.p))
