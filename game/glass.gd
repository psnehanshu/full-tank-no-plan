extends Node3D
# Whatever comes between the camera and the player's vehicle turns to glass, every part of it: a bus close behind with everyone on board, a tree, a wall, a railing with its posts, a sign board.
# A slim box from the camera to the vehicle asks the physics a few times a second what it meets. What it can meet on layer 8 are the vehicles and, for everything that stands still, the boxes from tools/solids.py.
# The thing itself is taken out of the camera's view and drawn once more, faintly (shaders/glass*.gdshader). Its shadow stays. Nothing happens, and nothing is drawn, while the view is free.
class Pane:   # one thing that is see-through now
	var who: Node; var see := .85; var idle := 0.0; var twins := []; var free := Callable(); var rows := []; var reach := {}; var cell = null; var pos := Vector3.ZERO   # twins: what is drawn instead, rows: its boxes, if it is part of the road's meshes, and reach: which meshes, and which of their surfaces
const SEE := .23; const HOLD := .30; const MANY := 16; const HEAD := 6; const EVERY := 3
const KEEP := ["te", "vg", "kb", "dk", "si", "lt", "wa"]   # meshes that are never in the way: ground, kerbs, markings.  As in tools/solids.py
const FLAT := ["road", "road2", "road3", "roadt", "side", "lane", "dust", "ground", "path", "water", "kerb", "litter", "bars", "barsw", "hatch", "gore", "slow", "slow1", "slow60"]
var main; var car; var panes := {}; var tick := 0; var box := BoxShape3D.new(); var query := PhysicsShapeQueryParameters3D.new()
var secs := {}; var bodies := {}; var jobs := []   # section -> its list; physics body -> [section, group of each of its boxes]
var mats := {}; var holes := {}; var used := {}; var none: ShaderMaterial; var boxed := {}; var shaders := {}   # see-through versions, versions with a hole, those in use, and which surfaces of which meshes have a hole now
var stale := false; var on := true; var met := 0; var probe := 0   # for tests

func _ready() -> void: process_priority = 60; query.shape = box; query.collision_mask = 8; physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF

# ---------- what stands beside the road
func list(k: int) -> void:   # boxes of a section, eighty to a body, one body per step
	var f := "res://assets/sec/s%02dv.bin" % k; var e := {"rows": PackedFloat32Array(), "first": null, "bod": [], "rid": [], "parts": null, "k": k, "n": 0, "mid": Vector3.ZERO}; secs[k] = e
	if not FileAccess.file_exists(f): return
	var b := FileAccess.get_file_as_bytes(f); var r := b.slice(4).decompress(b.decode_u32(0), FileAccess.COMPRESSION_DEFLATE).to_float32_array(); var n := int(r[0]); var o := HEAD + n * 10; e.rows = r; e.n = n; e.mid = Vector3(r[3], r[4], r[5])
	e.first = r.slice(o, o + int(r[1])); o += int(r[1])
	o += int(r[2]); e.mask = r.slice(o); e.words = e.mask.size() / maxi(1, int(r[1])); o -= int(r[2])
	jobs.append(func(): if secs.has(k) and e.parts == null: surfaces(e))
	for i in range(0, int(r[2]), 80): jobs.append(stand.bind(e, r.slice(o + i, o + mini(i + 80, int(r[2])))))

func stand(e: Dictionary, l: PackedFloat32Array) -> void:
	if not secs.has(e.k) or not is_same(secs[e.k], e): return
	var S := PhysicsServer3D; var b := S.body_create(); S.body_set_mode(b, PhysicsServer3D.BODY_MODE_STATIC); S.body_set_collision_layer(b, 8); S.body_set_collision_mask(b, 0); var r: PackedFloat32Array = e.rows; var of := PackedInt32Array()
	var n: int = e.n
	for i in l:
		var o: int = HEAD + int(i); var s := S.box_shape_create(); S.shape_set_data(s, Vector3(r[o + n * 7], r[o + n * 8], r[o + n * 9])); S.body_add_shape(b, s, Transform3D(Basis(Vector3.UP, -r[o + n * 6]), e.mid + Vector3(r[o + n * 3], r[o + n * 4], r[o + n * 5]))); e.rid.append(s); of.append(int(r[o]))
	e.bod.append(b); bodies[b] = [e.k, of]; S.body_set_space(b, get_world_3d().space)

func drop(k: int) -> void:
	for p in panes.keys(): if p is Vector2i and p.x == k: let_go(p)
	var e: Dictionary = secs[k]; secs.erase(k)
	for b in e.bod: bodies.erase(b); PhysicsServer3D.free_rid(b)   # the bodies first: then the shapes belong to nobody and go quickly
	for i in range(0, e.rid.size(), 200): jobs.append(func(): for s in e.rid.slice(i, i + 200): PhysicsServer3D.free_rid(s))

func _exit_tree() -> void:
	for k in secs.keys(): drop(k)
	for j in jobs: j.call()

func around() -> void:   # only the section we are in and its neighbours
	var h: int = main.stream.here
	for k in secs.keys(): if absi(k - h) > 2 or not main.stream.live.has(k): drop(k); return
	for d in [0, 1, -1]: if not secs.has(h + d) and main.stream.live.has(h + d) and main.stream.live[h + d].todo.is_empty(): list(h + d); return

# ---------- who is in the way
func _physics_process(_dt: float) -> void:
	tick += 1
	if not jobs.is_empty(): (jobs.pop_front() as Callable).call()
	elif tick % 10 == 0: around()
	if probe > 0: every()
	if tick % EVERY or car.cam_mode == 2 or not on: return
	var a: Vector3 = car.cam.global_position; var b: Vector3 = car.global_position + Vector3.UP * .55; var d := b - a; var l := d.length()
	if l < 1 or l > 30: return
	box.size = Vector3(1.15, .8, l + .3); query.transform = Transform3D(Basis.looking_at(d, Vector3.UP), (a + b) / 2 - d / l * .15); query.exclude = [car.get_rid()]
	for h in get_world_3d().direct_space_state.intersect_shape(query, 24):
		if bodies.has(h.rid): var q: Array = bodies[h.rid]; meet(Vector2i(q[0], q[1][h.shape])); continue
		var o = h.collider
		if o == null: continue
		if o.has_meta("veh"): meet(o)
		else:
			var s = o.shape_owner_get_owner(o.shape_find_owner(h.shape))
			if s and s.has_meta("parked"): meet(s)
	for m in main.walkers.v:
		if m.n.visible and m.n.global_position.distance_squared_to(a) < 64:
			var p: Vector3 = m.n.global_position + Vector3.UP * .9
			if Geometry3D.get_closest_point_to_segment(p, a, b).distance_to(p) < .85: meet(m.n)

func every() -> void:   # tests: one thing after the other turns to glass, whether it is in the way or not
	var k: int = main.stream.here; var all: Array = car.traffic.v + main.service.v
	for i in 3:
		probe -= 1
		if secs.has(k) and secs[k].parts != null and probe < secs[k].first.size(): meet(Vector2i(k, maxi(0, probe)))
		if probe % 9 == 0: var b: Node3D = all[(probe / 9) % all.size()].b; if b.visible: meet(b)

func meet(x) -> void:   # x: section and group, or a node
	var key = x if x is Vector2i else x.get_instance_id()
	if panes.has(key): panes[key].idle = 0.0; return
	var p := Pane.new(); var ok := false
	if x is Vector2i: ok = scenery(x, p)
	elif x is CollisionShape3D: p.who = x; ok = parked(x, p)
	else: p.who = x; ok = whole(x, p)
	if ok: panes[key] = p; met += 1; shade(p)

func let_go(key) -> void:
	var p: Pane = panes[key]; panes.erase(key)
	if p.free.is_valid(): p.free.call()
	if not p.rows.is_empty(): stale = true

# ---------- vehicles and people with nodes of their own: a twin of every part hangs on it, so wheels, riders and heads move along
func whole(o: Node3D, p: Pane) -> bool:
	var l := []
	for m in o.find_children("*", "MeshInstance3D", true, false) + ([o] if o is MeshInstance3D else []):
		if m.has_meta("twin") or m.visibility_range_begin > 0 or m.mesh == null: continue
		var t: MeshInstance3D = m.get_node_or_null("twin")
		if t == null:
			t = MeshInstance3D.new(); t.name = "twin"; t.set_meta("twin", 1); t.mesh = m.mesh; t.layers = 4; t.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; m.add_child(t)
			if m.skin: t.skin = m.skin; t.skeleton = t.get_path_to(m.get_node(m.skeleton))
			if m.custom_aabb.has_volume(): t.custom_aabb = m.custom_aabb
			for i in m.mesh.get_surface_count(): t.set_surface_override_material(i, glass(m.get_active_material(i)))
		t.visible = true; m.layers = 128; p.twins.append(t); l.append(m)   # 128: only the mirror still sees it
	p.free = func():
		for m in l:
			if is_instance_valid(m): m.layers = 1; m.get_node("twin").visible = false
	return not l.is_empty()

func parked(s: CollisionShape3D, p: Pane) -> bool:
	var q = s.get_meta("parked"); var c: Dictionary = q.cell if q is Object else q[0]
	if c.gone: return false
	p.cell = c; single(p, c, 0); return true

func single(p: Pane, c: Dictionary, i: int) -> void:   # number i of the many in a cell of herd.gd
	var o: int = i * c.k.w; var t := one(c.k.lv[0].mm.mesh, turned(c.b, o)); p.twins.append(t); main.herd.veil(c, i, true)
	if c.k.w > 12: t.set_instance_shader_parameter("hue", Vector4(c.b[o + 12], c.b[o + 13], c.b[o + 14], 1))
	var last := p.free
	p.free = func():
		if last.is_valid(): last.call()
		t.queue_free()
		if not c.gone: main.herd.veil(c, i, false)

func turned(b: PackedFloat32Array, o: int) -> Transform3D: return Transform3D(Vector3(b[o], b[o + 4], b[o + 8]), Vector3(b[o + 1], b[o + 5], b[o + 9]), Vector3(b[o + 2], b[o + 6], b[o + 10]), Vector3(b[o + 3], b[o + 7], b[o + 11]))

func one(m: Mesh, x: Transform3D) -> MeshInstance3D:
	var t := MeshInstance3D.new(); t.mesh = m; t.layers = 4; t.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; t.transform = x; var pt: int = m.get_meta("paint", -1)
	for i in m.get_surface_count(): t.set_surface_override_material(i, glass(m.surface_get_material(i), i == pt))
	add_child(t); return t

# ---------- what stands still: boxes cut out of the section's meshes, and single posts, lamps, trees, people
func scenery(key: Vector2i, p: Pane) -> bool:
	var e: Dictionary = secs[key.x]; var r: PackedFloat32Array = e.rows; var i := int(e.first[key.y]); var L: Dictionary = main.stream.live.get(key.x, {}); var ok := false
	if L.is_empty() or L.mm.is_empty() or not L.todo.is_empty(): return false
	while i < e.n and int(r[HEAD + i]) == key.y:
		var o := HEAD + i; var c: int = e.n; var m := int(r[o + c]); var n := int(r[o + c * 2]); i += 1
		if m < 0: p.rows.append([e.mid + Vector3(r[o + c * 3], r[o + c * 4], r[o + c * 5]), cos(r[o + c * 6]), sin(r[o + c * 6]), Vector3(r[o + c * 7], r[o + c * 8], r[o + c * 9]) + Vector3.ONE * .05]); p.pos = p.rows[0][0]; ok = true; continue
		var q = L.mm[m]
		if q is Dictionary: single(p, q, n); ok = true
		elif q is Array and q.size() == 4 and q[0] is MultiMeshInstance3D: post(p, q, n); ok = true
		elif q is Array and n < q.size() and not q[n].gone: single(p, q[n], 0); ok = true
	if not p.rows.is_empty():
		stale = true
		if e.parts == null: surfaces(e)
		for w in e.words:
			var b := int(e.mask[key.y * e.words + w]); var q: int = w * 20
			while b:
				if b & 1 and q < e.parts.size(): var x: Array = e.parts[q]; p.reach[x[0]] = p.reach.get(x[0], 0) | 1 << x[1]
				b >>= 1; q += 1
	return ok

func surfaces(e: Dictionary) -> void:   # those of a section that can be in the way, numbered as in tools/solids.py
	e.parts = []; var l := []
	if main.stream.live.has(e.k):
		for m in main.stream.live[e.k].node.find_children("*", "MeshInstance3D", true, false):
			var n := String(m.name)
			if not n.left(2) in KEEP and n[0] != "@" and not m.has_meta("twin"): l.append([n, m])   # @: the wires
	l.sort_custom(func(a, b): return a[0] < b[0])
	for q in l:
		for i in q[1].mesh.get_surface_count(): var s: Material = q[1].mesh.surface_get_material(i); if s and s.resource_name != "" and not s.resource_name in FLAT: e.parts.append([q[1], i])
	if (e.parts.size() + 19) / 20 != e.words: push_error("glass: section %d has %d surfaces, %d words" % [e.k, e.parts.size(), e.words]); e.words = 0

func post(p: Pane, q: Array, n: int) -> void:   # q: the MultiMesh of a section, its numbers, how many each, and which ones are out of view
	p.twins.append(one(q[0].multimesh.mesh, turned(q[1], n * q[2]))); var t: Node = p.twins[-1]; q[3][n] = true; refill(q); var last := p.free
	p.free = func():
		if last.is_valid(): last.call()
		t.queue_free()
		if is_instance_valid(q[0]): q[3].erase(n); refill(q)

func refill(q: Array) -> void:
	var b: PackedFloat32Array = q[1]
	if q[3]: b = b.duplicate(); for n in q[3]: for j in [0, 1, 2, 4, 5, 6, 8, 9, 10]: b[n * q[2] + j] = 0.0
	q[0].multimesh.buffer = b

func cut() -> void:   # the surfaces that reach into one of the boxes get a hole there, and a twin that draws only what is in the boxes
	var need := {}; stale = false; used = {}
	for p in panes.values(): for m in p.reach: if is_instance_valid(m): need[m] = need.get(m, 0) | p.reach[m]
	for m in boxed.keys():
		if is_instance_valid(m) and need.get(m, 0) == boxed[m]: continue
		if is_instance_valid(m) and need.has(m): need[m] |= boxed[m]; continue   # one more surface of the same mesh; none less until it is left alone
		boxed.erase(m)
		if not is_instance_valid(m): continue
		for i in m.mesh.get_surface_count(): m.set_surface_override_material(i, m.get_meta("was")[i])
		m.get_node("twin").queue_free(); m.get_node("twin").name = "gone"
	for m in need:
		var t: MeshInstance3D; var has: int = boxed.get(m, 0); var n: int = m.mesh.get_surface_count()
		if has: t = m.get_node("twin")
		else:
			t = MeshInstance3D.new(); t.name = "twin"; t.set_meta("twin", 1); t.mesh = m.mesh; t.layers = 4; t.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			m.set_meta("was", range(n).map(func(i): return m.get_surface_override_material(i))); for i in n: t.set_surface_override_material(i, blank())
		for i in n:
			if not need[m] >> i & 1: continue
			if not has >> i & 1:
				var a: Material = m.get_meta("was")[i]
				if a == null: a = m.mesh.surface_get_material(i)
				m.set_surface_override_material(i, holed(a)); t.set_surface_override_material(i, glass(a, false, true))
			for a in [m.get_surface_override_material(i), t.get_surface_override_material(i), t.get_surface_override_material(i).next_pass]: used[a] = true
		if not has: m.add_child(t)
		boxed[m] = need[m]
	tell()

func tell() -> void:   # where the boxes are, and how solid what is in them still looks
	var a := PackedVector4Array(); var b := PackedVector4Array(); var c := PackedVector4Array(); var l := []
	for key in panes: if not panes[key].rows.is_empty(): l.append(panes[key])
	if l.size() > 3: var eye: Vector3 = car.cam.global_position; l.sort_custom(func(x, y): return x.pos.distance_squared_to(eye) < y.pos.distance_squared_to(eye))
	for p in l:
		for q in p.rows:
			if a.size() < MANY: a.append(Vector4(q[0].x, q[0].y, q[0].z, p.see)); b.append(Vector4(q[1], q[2], 0, q[3].y)); c.append(Vector4(q[3].x, q[3].z, 0, 0))
	var n := a.size(); a.resize(MANY); b.resize(MANY); c.resize(MANY)
	for m in used: m.set_shader_parameter("many", n); m.set_shader_parameter("box_a", a); m.set_shader_parameter("box_b", b); m.set_shader_parameter("box_c", c)

func shade(p: Pane) -> void: for t in p.twins: if is_instance_valid(t): t.set_instance_shader_parameter("see", p.see)

func _process(dt: float) -> void:
	if stale: cut()
	if panes.is_empty(): return
	var boxes := false
	for key in panes.keys():
		var p: Pane = panes[key]; p.idle += dt; var was := p.see
		if not key is Vector2i and not is_instance_valid(p.who) or p.cell and p.cell.gone: let_go(key); continue
		p.see = move_toward(p.see, SEE, dt * 5) if p.idle < HOLD else move_toward(p.see, 1, dt * 3)
		if p.see >= 1: let_go(key); continue
		if p.cell and p.cell.i != null: p.twins[0].transform = turned(p.cell.b, 0)   # a parked one that was hit
		if p.see != was:
			shade(p)
			if not p.rows.is_empty(): boxes = true
	if boxes: tell()

# ---------- materials
func look(m: Material) -> Dictionary:   # what the simple shaders need to know of a material
	var d := {}
	if m is BaseMaterial3D:
		d = {"tint": m.albedo_color, "vcol": 1.0 if m.vertex_color_use_as_albedo else 0.0, "shift": Vector2(m.uv1_offset.x, m.uv1_offset.y), "size": Vector2(m.uv1_scale.x, m.uv1_scale.y), "cut": .4 if m.transparency else 0.0, "rough": m.roughness, "metal": m.metallic}
		if m.albedo_texture: d.alb = m.albedo_texture
		if m.emission_enabled: d.tint = Color(minf(1, d.tint.r + m.emission.r), minf(1, d.tint.g + m.emission.g), minf(1, d.tint.b + m.emission.b), d.tint.a)
	elif m is ShaderMaterial:
		var s: String = m.shader.resource_path.get_file().get_basename(); var g := func(n: String, o): var v = m.get_shader_parameter(n); return o if v == null else v
		d = {"alb": m.get_shader_parameter("alb"), "vcol": 1.0, "cut": 0.0}
		if s == "surface": d.world_uv = g.call("world_uv", false); d.scale = g.call("scale", 1.0); d.gain = g.call("gain", 1.0); d.vcol = g.call("tint_k", 1.0)
		else: d.cut = g.call("cut", .45)
		if s == "cut": d.tint = g.call("tint", Color.WHITE)
	return d

func glass(m: Material, own := false, box_ := false) -> Material:   # own: takes the colour of the one it stands for
	if m == null: return blank()
	var k := [m.get_instance_id(), own, box_]
	if mats.has(k): return mats[k]
	var a := ShaderMaterial.new(); a.shader = shader("glass0"); a.render_priority = 100; var b := ShaderMaterial.new(); b.shader = shader("glass"); b.render_priority = 101; a.next_pass = b; var d := look(m)   # after everything else, so that it veils even smoke and window panes
	for x in [a, b]:
		for n in d: if not n in ["rough", "metal"]: x.set_shader_parameter(n, d[n])
		x.set_shader_parameter("boxed", box_)
	b.set_shader_parameter("sun", main.SUN); b.set_shader_parameter("own", 1.0 if own else 0.0); mats[k] = a; return a

func blank() -> ShaderMaterial:
	if none == null: none = ShaderMaterial.new(); none.shader = shader("none")
	return none

func holed(m: Material) -> Material:   # looks the same, but leaves out what is in the boxes
	var k := m.get_instance_id()
	if holes.has(k): return holes[k]
	var n := ShaderMaterial.new()
	if m is ShaderMaterial:
		n.shader = shader(m.shader.resource_path.get_file().get_basename(), true)
		for u in m.shader.get_shader_uniform_list(): n.set_shader_parameter(u.name, m.get_shader_parameter(u.name))
	else:
		n.shader = shader("plain", true); var d := look(m)
		for u in ["alb", "tint", "vcol", "rough", "metal"]: if d.has(u): n.set_shader_parameter(u, d[u])
	holes[k] = n; return n

func shader(n: String, hole := false) -> Shader:
	var k := n + ("+" if hole else "")
	if not shaders.has(k):
		var s: Shader = load("res://shaders/%s.gdshader" % n)
		if hole: var c := s.code; s = Shader.new(); s.code = c.replace("void fragment() {", "#include \"res://shaders/hole.gdshaderinc\"\nvoid fragment() {\n\tif (many > 0 && !IN_SHADOW_PASS && box_at((INV_VIEW_MATRIX * vec4(VERTEX, 1.)).xyz) >= 0.) discard;\n").replace("#include \"common", "#include \"res://shaders/common")
		shaders[k] = s
	return shaders[k]

func samples() -> Array: return [blank(), glass(main.mats.plain), glass(main.mats.plain, false, true), holed(main.mats.wall), holed(main.mats.fence), holed(main.mats.plain)]   # for warm.gd
