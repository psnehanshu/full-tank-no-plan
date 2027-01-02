extends Node3D
# Keeps the 400 m sections around the player in memory: a little work per frame, road first, and drops the ones left behind.
var main; var car
const PER_PACK := 10; const PER_TOWN := 8; const TOWN := 59     # sections per download, along the highway and along AT Road, which starts with section TOWN; see tools/pack.gd
var live := {}           # section -> {"node", "todo": [Callable], "solid": bool}
var want := []           # sections to keep, most urgent first
var packs := {}; var web := OS.has_feature("web"); var tick := 0; var here := 0; var waiting := false; var span := [4, 3]   # sections kept ahead and behind
var slow := ""; var prof := false        # debug: ?prof in the address prints slow loading steps

var spot := PlaneMesh.new()             # the quad below every pothole, 1 m x 1 m

func _ready() -> void:
	spot.size = Vector2.ONE; process_priority = -5; prof = "--prof" in OS.get_cmdline_user_args() or web and bool(JavaScriptBridge.eval("location.search=='?prof'")); aim(car.global_position); mount()

static func pack_of(k: int) -> int: return k / PER_PACK if k < TOWN else 6 + (k - TOWN) / PER_TOWN
func have(k: int) -> bool: return not web or packs.has(pack_of(k))

func mount() -> void:   # the page downloads the parts and drops them into the file system
	if not web or packs.size() > pack_of(main.data.sections - 1): return
	var next := pack_of(here)
	for k in want:
		if not have(k): next = pack_of(k); break
	JavaScriptBridge.eval("window.want=%d" % next)
	for i in JSON.parse_string(str(JavaScriptBridge.eval("JSON.stringify(window.packs||[])"))):
		if not packs.has(int(i)):
			var t := Time.get_ticks_usec(); packs[int(i)] = ProjectSettings.load_resource_pack("/w%d.pck" % i, false)
			if prof: print("JOB pack ", i, " ", (Time.get_ticks_usec() - t) / 1000.0)

func section(p: Vector3) -> int:
	var b := 0; var bd := INF
	for i in main.data.cen.size():
		var c: Array = main.data.cen[i]; var d := Vector2(c[0] - p.x, c[1] - p.z).length_squared()
		if d < bd: bd = d; b = i
	return b

func aim(p: Vector3) -> void:
	here = section(p); want = [here]; var d := 1 if car.near_route == car.road else -1; var lo := 0 if here < TOWN else TOWN; var n: int = TOWN if here < TOWN else main.data.sections
	for i in range(1, maxi(span[0], span[1]) + 1):
		if i <= span[0] and here + d * i >= lo and here + d * i < n: want.append(here + d * i)
		if i <= span[1] and here - d * i >= lo and here - d * i < n: want.append(here - d * i)
		if i == 3:   # close to where the roads meet: the other one as well
			for k in range(maxi(0, main.data.at - 2), main.data.at + 3) if here >= TOWN else range(TOWN, TOWN + 3): if gap(here, k) <= 3: want.append(k)

func gap(a: int, b: int) -> int:   # how many sections apart, going by road
	if (a < TOWN) == (b < TOWN): return absi(a - b)
	return absi(mini(a, b) - main.data.at) + 1 + maxi(a, b) - TOWN

func solid(p: Vector3) -> bool:   # is there ground to drive on here and just around?
	for q in [Vector3.ZERO, Vector3(45, 0, 0), Vector3(-45, 0, 0), Vector3(0, 0, 45), Vector3(0, 0, -45)]:
		var k := section(p + q)
		if not live.has(k) or not live[k].solid: return false
	return true

func left() -> int:   # jobs still open, for the loading note
	var n := 0
	for k in want: n += live[k].todo.size() if live.has(k) else 9
	return n

func _process(dt: float) -> void:
	tick += 1
	if tick % 10 == 1:
		aim(car.global_position); mount()
		for k in live.keys():
			if not k in want and gap(k, here) > maxi(span[0], span[1]): main.way.close(live[k].get("way", [])); live[k].node.queue_free(); live.erase(k); break
	for k in want:
		if not live.has(k) and have(k): open(k)
	var t0 := Time.get_ticks_usec(); var budget := maxf(3500, dt * 150000) if car.started and not waiting else 30000.0   # a slow device takes bigger steps
	for k in want:
		if not live.has(k): continue
		var e: Dictionary = live[k]
		while not e.todo.is_empty():
			var job: Callable = e.todo.pop_front(); var t1 := Time.get_ticks_usec(); job.call()
			if Time.get_ticks_usec() - t1 > 20000: slow = "%s of section %d, %d ms" % [job.get_method(), k, (Time.get_ticks_usec() - t1) / 1000]
			if prof: print("JOB ", k, " ", job.get_method(), " ", job.get_bound_arguments().slice(1), " ", (Time.get_ticks_usec() - t1) / 1000.0)
			if Time.get_ticks_usec() - t0 > budget: return

func open(k: int) -> void:
	var n := Node3D.new(); n.name = "sec%d" % k; add_child(n); var e := {"node": n, "todo": [], "solid": false, "mm": []}; live[k] = e
	e.todo = steps(k, "c") + steps(k, "a") + [func edges(): e.way = main.way.open(k), func(): e.solid = true, props.bind(k), holes.bind(k), litter.bind(k)] + steps(k, "b")

func steps(k: int, w: String) -> Array:   # one kind of file in small bites: read, build, dress, hand over. Big ones come in several parts, see tools/cut.py
	var l := []; var i := 0
	while true:
		var f := "res://assets/sec/s%02d%s%s.glb" % [k, w, str(i) if i else ""]; var o := {}; i += 1
		if not ResourceLoader.exists(f): return l
		l.append_array([func read(): o.r = load(f), func build(): o.n = o.r.instantiate(), func dress(): main.dress(o.n), func hand(): live[k].node.add_child(o.n)])
	return l

func props(k: int) -> void:
	var f := "res://assets/sec/s%02d" % k; var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(f + ".json")); var b := FileAccess.get_file_as_bytes(f + ".bin").to_float32_array(); var e: Dictionary = live[k]; var jobs := []
	e.mm.resize(j.mm.size()); for i in j.mm.size(): jobs.append(func plants(): e.mm[i] = group(e.node, j.mm[i], b))
	jobs.append(func wires(): main.wires(e.node, j.wires))
	for i in range(0, j.park.size(), 30): jobs.append(func parked(): main.parked(e.node, j.park.slice(i, i + 30)))
	e.todo.append_array(jobs)

func holes(k: int) -> void:   # potholes, cracks and repair patches, see tools/potholes.py
	strew(k, unpack("res://assets/sec/s%02dh.bin" % k), spot, "holes", true)

func litter(k: int) -> void:   # scraps along the edges of the roads and small dumps, from the same tool
	var b := unpack("res://assets/sec/s%02dt.bin" % k)
	if b.size() > 1: var n := 1 + int(b[0]) * 16; strew(k, b.slice(1, n), spot, "scrap", true); strew(k, b.slice(n), handful(), "plain", false)

func unpack(f: String) -> PackedFloat32Array:
	var b := FileAccess.get_file_as_bytes(f); return b.slice(4).decompress(b.decode_u32(0), FileAccess.COMPRESSION_DEFLATE).to_float32_array() if b.size() > 4 else PackedFloat32Array()

func strew(k: int, b: PackedFloat32Array, m: Mesh, mat: String, tint: bool) -> void:
	if b.is_empty(): return
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = tint; mm.mesh = m; mm.instance_count = b.size() / (16 if tint else 12); mm.buffer = b
	var o := MultiMeshInstance3D.new(); o.multimesh = mm; o.material_override = main.mats[mat]; o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; o.layers = 2; o.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; live[k].node.add_child(o)

var grab: ArrayMesh
func handful() -> ArrayMesh:   # bags, wrappers, bottles and paper within an arm's length: one small mesh, used for all of them
	if grab: return grab
	var g := RandomNumberGenerator.new(); g.seed = 5; var s := SurfaceTool.new(); s.begin(Mesh.PRIMITIVE_TRIANGLES)
	var cols := [Color(.90, .90, .88), Color(.90, .90, .88), Color(.62, .74, .86), Color(.70, .68, .64), Color(.12, .12, .13), Color(.45, .34, .24), Color(.35, .52, .36), Color(.80, .72, .52), Color(.25, .38, .66), Color(.78, .20, .18), Color(.93, .80, .30)]
	for i in 26:
		var bag := i < 4; var a := g.randf() * TAU; var r := g.randf() ** .7 * .62; var c := Vector3(cos(a) * r, .015, sin(a) * r); var t := g.randf() * TAU; var l := g.randf_range(.07, .13) if bag else g.randf_range(.025, .08); var e := Vector3(cos(t), 0, sin(t)) * l; var f := Vector3(-e.z, 0, e.x) * g.randf_range(.5, .9)
		s.set_color(cols[mini(int(g.randf() ** 1.5 * 11), 10)] * g.randf_range(.6, 1.0)); var q := [c - e - f, c + e - f, c + e + f, c - e + f]
		if bag:
			var top := c + Vector3.UP * l * g.randf_range(.8, 1.3)
			for n in 4: for v in [q[n], q[(n + 1) % 4], top]: s.add_vertex(v)
		else:
			q[1].y += g.randf() * .6 * l; q[2].y += g.randf() * .6 * l
			for n in [0, 1, 2, 0, 2, 3]: s.add_vertex(q[n])
	s.generate_normals(); grab = s.commit(); return grab

func group(n: Node3D, m: Array, b: PackedFloat32Array) -> Variant:   # m: name, first float, count, floats per instance.  Returns what glass.gd needs to find a single one again
	var nm: String = m[0]; var buf := b.slice(int(m[1]), int(m[1] + m[2] * m[3])); posts(n, nm, buf, int(m[3]))
	var H = main.herd
	if nm.begins_with("tree"): return H.add(n, H.kind(nm, false, wood.bind(nm)), buf)
	if nm.begins_with("ppl"):   # they can be run into, see walkers.gd
		var k: Dictionary = H.kind(nm, false, func(): var hi: Mesh = main.mesh_of(nm); var lo: Mesh = main.mesh_of(nm + "far"); return [[hi, 0.0, [22.0, 30.0, 35.0], H.FRONT, H.off], [lo, [22.0, 30.0, 35.0], [140.0, 190.0, 190.0], H.FRONT, H.off], [lo, 0.0, 70.0, H.FRONT, H.only], [lo, 0.0, 120.0, H.BACK, H.off]])
		var who := []; var mid := Vector3.ZERO
		for i in range(0, buf.size(), 12): who.append(H.add(n, k, buf.slice(i, i + 12))); mid += who[-1].at / (buf.size() / 12)
		var q := {"who": who, "mid": mid, "woman": int(nm.substr(3)) > 3}; main.walkers.crowd.append(q); n.tree_exiting.connect(func(): main.walkers.crowd.erase(q)); return who
	var o := multi(n, nm, buf, int(m[2]), main.VIS.get(nm, 300))
	if nm in ["stub", "wpost", "sprig", "shrub", "tuft"]: o.layers = 2
	if nm in ["stub", "sprig", "tuft", "tstub"]: o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return [o, buf, int(m[3]), {}]

func wood(nm: String) -> Array:   # the looks of a tree, see herd.gd.  tree5 is bare: many thin branches, so it gets simpler earlier.  tree2 is small
	var H = main.herd; var hi: Mesh = main.mesh_of(nm); var lo: Mesh = main.mesh_of(nm + "far"); var bare := nm == "tree5"; var small := nm == "tree2"; var near := [60.0, 90.0, 120.0] if bare else [110.0, 160.0, 210.0]; var mid := [330.0, 420.0, 450.0]
	var l := [[hi, 0.0, near, H.FRONT, H.off], [lo, near, mid if small else INF, H.FRONT, H.off], [lo if bare else hi, 0.0, [80.0, 120.0, 150.0], H.FRONT, H.only], [lo, 0.0, [140.0, 170.0, 230.0], H.BACK, H.off]]
	if not small: l.append([main.mesh_of(nm + "mini"), mid, [1100.0, 1300.0, 1300.0], H.FRONT, H.off, true])
	return l

const POST := {"lamp": .16, "lamp1": .14, "lamp1s": .12, "mast": .2, "pole": .14, "tree": .2, "palm": .17, "post": .1, "lampo1": .12, "lampo2": .14, "steelb": .5, "waterb": .5}
func posts(n: Node3D, nm: String, b: PackedFloat32Array, w: int) -> void:   # lamps, poles and trunks beside the road that a car can run into
	var r: float = 0.0
	for q in POST: if nm == q or q in ["tree", "palm"] and nm.begins_with(q): r = POST[q]
	if r == 0: return
	var body: StaticBody3D
	for i in range(0, b.size(), w):   # rows of the transform: the last number of each is the place
		var p := Vector3(b[i + 3], b[i + 7], b[i + 11]); var d: float = main.way.at(p + Vector3.UP * .3)
		if d > -.15 or d < -6: continue
		if not body: body = StaticBody3D.new(); body.collision_layer = 4; body.collision_mask = 0; n.add_child(body)
		var c := CollisionShape3D.new(); c.shape = CylinderShape3D.new(); c.shape.radius = r * clampf(Vector3(b[i], b[i + 4], b[i + 8]).length(), .6, 1.4); c.shape.height = 3.0; c.position = p + Vector3.UP * 1.5; body.add_child(c)

func multi(n: Node3D, nm: String, buf: PackedFloat32Array, c: int, vis: float, from := 0.0) -> MultiMeshInstance3D:
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = main.mesh_of(nm); mm.instance_count = c; mm.buffer = buf
	var o := MultiMeshInstance3D.new(); o.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF   # they never move, and otherwise their places are read back from the graphics chip, which makes the game wait for it
	o.multimesh = mm; main.seen_to(o, vis); o.visibility_range_begin = from; n.add_child(o); return o
