extends Node3D
# Everything that stands about in large numbers: trees, parked vehicles, people at the stops. One MultiMesh per kind and level of detail serves the whole neighbourhood
# and is filled anew a few times a second with whatever is near enough and in view. So hundreds of parked vehicles cost a few dozen draw calls, and only the nearest ones have all their triangles.
enum {ALL, FRONT, BACK}
const ROUND := .3   # seconds until every kind has had its turn
var main; var kinds := {}; var owners := {}; var turn := 0; var at := Vector3(1e9, 0, 0); var dir := Vector3.ZERO
var off := GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; var only := GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY

func _ready() -> void: process_priority = 50; physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF   # after the car has moved the camera

func kind(n: String, tint: bool, levels: Callable) -> Dictionary:   # levels gives a list of [mesh, from, to, which side, shadow setting]
	if kinds.has(n): return kinds[n]
	var k := {"cells": [], "lv": [], "w": 16 if tint else 12, "end": 0.0, "gone": false, "moving": 0, "again": false}
	for l in levels.call():
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = tint; mm.mesh = l[0]
		var o := MultiMeshInstance3D.new(); o.multimesh = mm; o.layers = 128 if l[3] == BACK else 64; o.cast_shadow = l[4]; o.visible = false; add_child(o)
		k.lv.append({"o": o, "mm": mm, "from": l[1], "to": l[2], "side": l[3], "cap": 0, "buf": null, "seen": l[3] == FRONT and l[4] == off}); k.end = maxf(k.end, l[2])
	kinds[n] = k; return k

func add(own: Node, k: Dictionary, b: PackedFloat32Array) -> Dictionary:   # a few of one kind close together; they go when their owner does
	var w: int = k.w; var lo := Vector3.INF; var hi := -Vector3.INF
	for i in range(0, b.size(), w): var p := Vector3(b[i + 3], b[i + 7], b[i + 11]); lo = lo.min(p); hi = hi.max(p)
	var c := {"at": (lo + hi) / 2, "r": (hi - lo).length() / 2, "b": b, "k": k, "gone": false, "i": null, "z": null}; k.cells.append(c)
	if not owners.has(own): owners[own] = []; own.tree_exiting.connect(drop.bind(own))
	owners[own].append(c); return c

func drop(own: Node) -> void:
	for c in owners.get(own, []): c.gone = true; c.k.gone = true
	owners.erase(own)

func veil(c: Dictionary, i: int, on: bool) -> void:   # the camera no longer sees number i of these, because glass.gd draws it instead; its shadow and the one in the mirror stay
	var h: Dictionary = c.get("hid", {}); c.hid = h; var w: int = c.k.w
	if on: h[i] = true
	else: h.erase(i)
	c.z = null
	if h: c.z = c.b.duplicate(); for j in h: for n in [0, 1, 2, 4, 5, 6, 8, 9, 10]: c.z[j * w + n] = 0.0
	fill(c.k, at, dir)

func hide_one(c: Dictionary) -> void: c.gone = true; c.k.gone = true; fill(c.k, at, dir)

# One that moves (shove.gd): its place in the lists is noted, so that only its own numbers have to be changed instead of filling everything anew in every frame
func watch(c: Dictionary) -> void:
	if c.i == null: c.i = []; c.i.resize(c.k.lv.size()); c.i.fill(-1); c.k.moving += 1; c.k.again = true

func rest(c: Dictionary) -> void:
	if c.i != null: c.i = null; c.k.moving -= 1

func moved(list: Array) -> void:   # cells whose numbers b have changed
	var up := []
	for c in list:
		var k: Dictionary = c.k
		if c.i == null or k.again: fill(k, at, dir); k.again = false; continue
		for i in k.lv.size():
			var j: int = c.i[i]; var q: Dictionary = k.lv[i]
			if j < 0 or q.buf == null or c.z and q.seen: continue
			for n in 12: q.buf[j + n] = c.b[n]
			if not up.any(func(x): return is_same(x, q)): up.append(q)
	for q in up: q.mm.buffer = q.buf

func fill(k: Dictionary, p: Vector3, f: Vector3) -> void:
	if k.gone: k.cells = k.cells.filter(func(c): return not c.gone); k.gone = false
	var lv: Array = k.lv; var out := []; var lo := []; var hi := []; var end: float = k.end
	for l in lv: out.append(PackedFloat32Array()); lo.append(Vector3.INF); hi.append(-Vector3.INF)
	var w: bool = k.moving > 0
	if w: for c in k.cells: if c.i: c.i.fill(-1)
	for c in k.cells:
		var d: Vector3 = c.at - p; var l := d.length()
		if l > end: continue
		var r: float = c.r; var a := f.dot(d)
		for i in lv.size():
			var q: Dictionary = lv[i]
			if l < q.from or l >= q.to or q.side == FRONT and l > 45 + r and a < l * .3 - r or q.side == BACK and a > r - l * .55: continue
			if w and c.i: c.i[i] = out[i].size()
			out[i].append_array(c.z if c.z and q.seen else c.b); var e := Vector3.ONE * r; lo[i] = lo[i].min(c.at - e); hi[i] = hi[i].max(c.at + e)
	for i in lv.size():
		var q: Dictionary = lv[i]; var b: PackedFloat32Array = out[i]; var n: int = b.size() / k.w; q.o.visible = n > 0
		q.buf = null
		if n == 0: continue
		if n > q.cap: q.cap = n + n / 3 + 4; q.mm.instance_count = q.cap
		b.resize(q.cap * k.w); q.mm.buffer = b; q.buf = b if w else null; q.mm.visible_instance_count = n; q.mm.custom_aabb = AABB(lo[i], hi[i] - lo[i]).grow(14)

func _process(dt: float) -> void:
	if kinds.is_empty(): return
	var c: Camera3D = main.car.cam; var p := c.global_position; var f := -c.global_basis.z; f.y = 0; f = f.normalized(); var all := kinds.values()
	var n := clampi(ceili(all.size() * dt / ROUND), 1, all.size())
	if p.distance_squared_to(at) > 2500 or f.dot(dir) < .85: n = all.size(); turn = 0; at = p; dir = f   # somewhere else all of a sudden
	for i in n:
		fill(all[turn % all.size()], p, f); turn += 1
		if turn % all.size() == 0: at = p; dir = f
