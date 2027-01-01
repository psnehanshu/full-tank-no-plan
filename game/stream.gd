extends Node3D
# Keeps the 400 m sections around the player in memory: a little work per frame, road first, and drops the ones left behind.
var main; var car
const PER_PACK := 10     # sections per download, see tools/pack.gd
var live := {}           # section -> {"node", "todo": [Callable], "solid": bool}
var want := []           # sections to keep, most urgent first
var packs := {}; var web := OS.has_feature("web"); var tick := 0; var here := 0; var waiting := false; var span := [4, 3]   # sections kept ahead and behind
var prof := false        # debug: ?prof in the address prints slow loading steps

func _ready() -> void:
	process_priority = -5; prof = "--prof" in OS.get_cmdline_user_args() or web and bool(JavaScriptBridge.eval("location.search=='?prof'")); aim(car.global_position); mount()

func pack_of(k: int) -> int: return k / PER_PACK
func have(k: int) -> bool: return not web or packs.has(pack_of(k))

func mount() -> void:   # the page downloads the parts and drops them into the file system
	if not web or packs.size() * PER_PACK >= main.data.sections: return
	JavaScriptBridge.eval("window.want=%d" % pack_of(here))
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
	here = section(p); want = [here]; var d := 1 if car.near_route == "south" else -1; var n: int = main.data.sections
	for i in range(1, maxi(span[0], span[1]) + 1):
		if i <= span[0] and here + d * i >= 0 and here + d * i < n: want.append(here + d * i)
		if i <= span[1] and here - d * i >= 0 and here - d * i < n: want.append(here - d * i)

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
			if not k in want and absi(k - here) > maxi(span[0], span[1]): main.way.close(live[k].get("way", [])); live[k].node.queue_free(); live.erase(k); break
	for k in want:
		if not live.has(k) and have(k): open(k)
	var t0 := Time.get_ticks_usec(); var budget := maxf(3500, dt * 150000) if car.started and not waiting else 30000.0   # a slow device takes bigger steps
	for k in want:
		if not live.has(k): continue
		var e: Dictionary = live[k]
		while not e.todo.is_empty():
			var job: Callable = e.todo.pop_front(); var t1 := Time.get_ticks_usec(); job.call()
			if prof: print("JOB ", k, " ", job.get_method(), " ", job.get_bound_arguments().slice(1), " ", (Time.get_ticks_usec() - t1) / 1000.0)
			if Time.get_ticks_usec() - t0 > budget: return

func open(k: int) -> void:
	var n := Node3D.new(); n.name = "sec%d" % k; add_child(n); var e := {"node": n, "todo": [], "solid": false}; live[k] = e
	e.todo = steps(k, "c") + steps(k, "a") + [func edges(): e.way = main.way.open(k), func(): e.solid = true, props.bind(k)] + steps(k, "b")

func steps(k: int, w: String) -> Array:   # one file in small bites: read, build, dress, hand over
	var f := "res://assets/sec/s%02d%s.glb" % [k, w]; var o := {}
	if not ResourceLoader.exists(f): return []
	return [func read(): o.r = load(f), func build(): o.n = o.r.instantiate(), func dress(): main.dress(o.n), func hand(): live[k].node.add_child(o.n)]

func props(k: int) -> void:
	var f := "res://assets/sec/s%02d" % k; var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(f + ".json")); var b := FileAccess.get_file_as_bytes(f + ".bin").to_float32_array(); var e: Dictionary = live[k]; var jobs := []
	for m in j.mm: jobs.append(func plants(): group(e.node, m, b))
	jobs.append(func wires(): main.wires(e.node, j.wires)); jobs.append(func parked(): main.parked(e.node, j.park)); e.todo.append_array(jobs)

func group(n: Node3D, m: Array, b: PackedFloat32Array) -> void:   # m: name, first float, count, floats per instance
	var nm: String = m[0]; var buf := b.slice(int(m[1]), int(m[1] + m[2] * m[3])); posts(n, nm, buf, int(m[3]))
	if nm.begins_with("tree"):
		multi(n, nm, buf, int(m[2]), 210).layers = 64; var f := multi(n, nm + "far", buf, int(m[2]), 500 if nm == "tree2" else 1300, 210); f.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var r := MultiMeshInstance3D.new(); r.multimesh = f.multimesh; r.layers = 128; r.visibility_range_end = 240; r.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; n.add_child(r)   # the rear-view mirror makes do with the simple ones
		return
	var o := multi(n, nm, buf, int(m[2]), main.VIS.get(nm, 300))
	if nm.begins_with("ppl"):   # they can be run into, see walkers.gd
		var at := PackedVector3Array(); var mid := Vector3.ZERO
		for i in o.multimesh.instance_count: at.append(o.multimesh.get_instance_transform(i).origin); mid += at[i] / o.multimesh.instance_count
		var q := {"mm": o.multimesh, "at": at, "mid": mid}; main.walkers.crowd.append(q); n.tree_exiting.connect(func(): main.walkers.crowd.erase(q))
	if nm in ["stub", "wpost", "sprig", "shrub", "tuft"]: o.layers = 2
	if nm in ["stub", "sprig", "tuft", "tstub"]: o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

const POST := {"lamp": .16, "lamp1": .14, "lamp1s": .12, "mast": .2, "pole": .14, "tree": .2, "palm": .17, "post": .1}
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
	var o := MultiMeshInstance3D.new(); o.multimesh = mm; o.visibility_range_end = vis; o.visibility_range_begin = from; n.add_child(o); return o
