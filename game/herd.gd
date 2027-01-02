extends Node3D
# Everything that stands about in large numbers: trees, parked vehicles, people at the stops. One MultiMesh per kind and level of detail serves the whole neighbourhood
# and is filled anew a few times a second with whatever is near enough and in view. So hundreds of parked vehicles cost a few dozen draw calls, and only the nearest ones have all their triangles.
# Those of a kind that stand near each other form a group: most groups can be skipped with one look, and trees far away come as a whole group at once.
enum {ALL, FRONT, BACK}
const ROUND := .3; const SWING := .35   # seconds, or how far the view turns, until every kind has had its turn
const SPREAD := 60.0                    # metres from the first one of a group to its last
var main; var kinds := {}; var owners := {}; var turn := 0; var q_ := 2; var ahead := Vector3.ZERO; var at := Vector3(1e9, 0, 0); var dir := Vector3.ZERO
var off := GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; var only := GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY

func _ready() -> void: process_priority = 50; physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF   # after the car has moved the camera

func kind(n: String, tint: bool, levels: Callable) -> Dictionary:   # levels gives a list of [mesh, from, to, which side, shadow setting, whole groups?]. From and to: metres, or one number for each graphics level
	if kinds.has(n): return kinds[n]
	var k := {"groups": [], "lv": [], "w": 16 if tint else 12, "end": 0.0, "near": 0.0, "split": INF, "gone": false, "moving": 0, "again": false, "was": Vector3(1e9, 0, 0), "dir": Vector3.ZERO}   # was, dir: where and how the whole groups were chosen last
	for l in levels.call():
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = tint; mm.mesh = l[0]
		var o := MultiMeshInstance3D.new(); o.multimesh = mm; o.layers = 128 if l[3] == BACK else 64; o.cast_shadow = l[4]; o.visible = false; add_child(o)
		k.lv.append({"o": o, "mm": mm, "span": [l[1], l[2]], "from": 0.0, "to": 0.0, "side": l[3], "cap": 0, "buf": null, "seen": l[3] == FRONT and l[4] == off, "mass": l.size() > 5})
	reach(k); kinds[n] = k; return k

func reach(k: Dictionary) -> void:   # the distances for the graphics level
	k.near = 0.0; k.split = INF
	for l in k.lv:
		l.from = l.span[0][q_] if l.span[0] is Array else l.span[0]; l.to = l.span[1][q_] if l.span[1] is Array else l.span[1]
		if l.mass: k.split = l.from; k.end = l.to
		else: k.near = maxf(k.near, l.to)

func tune(q: int) -> void:
	q_ = q
	for k in kinds: reach(kinds[k]); kinds[k].was.x = 1e9
	at = Vector3(1e9, 0, 0)   # all of them anew

func add(own: Node, k: Dictionary, b: PackedFloat32Array) -> Dictionary:   # a few of one kind close together; they go when their owner does
	var w: int = k.w; var lo := Vector3.INF; var hi := -Vector3.INF
	for i in range(0, b.size(), w): var p := Vector3(b[i + 3], b[i + 7], b[i + 11]); lo = lo.min(p); hi = hi.max(p)
	var c := {"at": (lo + hi) / 2, "r": (hi - lo).length() / 2, "b": b, "k": k, "gone": false, "i": null, "z": null}; var g = null
	for i in range(k.groups.size() - 1, maxi(-1, k.groups.size() - 9), -1):
		if is_same(k.groups[i].own, own) and k.groups[i].at.distance_to(c.at) < SPREAD: g = k.groups[i]; break
	if g == null: g = {"own": own, "at": c.at, "r": 0.0, "cells": [], "b": PackedFloat32Array()}; k.groups.append(g)
	g.cells.append(c); g.r = maxf(g.r, g.at.distance_to(c.at) + c.r)
	if k.split < INF: g.b.append_array(b); k.was.x = 1e9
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
	if k.gone:
		for g in k.groups: g.cells = g.cells.filter(func(c): return not c.gone)
		k.groups = k.groups.filter(func(g): return not g.cells.is_empty()); k.gone = false; k.was.x = 1e9
	var lv: Array = k.lv; var out := []; var lo := []; var hi := []; var end: float = k.end; var near: float = k.near; var split: float = k.split; var fine := []
	for i in lv.size():
		out.append(PackedFloat32Array()); lo.append(Vector3.INF); hi.append(-Vector3.INF)
		if not lv[i].mass: fine.append(i)
	var w: bool = k.moving > 0; var whole: bool = split < INF and (p.distance_squared_to(k.was) > 600 or f.dot(k.dir) < .97)   # the far ones change slowly
	if whole: k.was = p; k.dir = f
	if w: for g in k.groups: for c in g.cells: if c.i: c.i.fill(-1)
	for g in k.groups:
		var gd: Vector3 = g.at - p; var gl := gd.length(); var gr: float = g.r; var ga := f.dot(gd)
		if gl >= split:   # so far away that the whole group looks the same
			if not whole or gl > end or ga < gl * .1 - gr: continue
			for i in lv.size():
				if lv[i].mass: out[i].append_array(g.b); var e := Vector3.ONE * gr; lo[i] = lo[i].min(g.at - e); hi[i] = hi[i].max(g.at + e)
			continue
		if gl - gr - 5 > near: continue
		for c in g.cells:
			var d: Vector3 = c.at - p; var l := d.length()
			if l > near and split == INF: continue
			var r: float = c.r; var a := f.dot(d); var behind := l > 45 + r and a < l * .3 - r; var before := a > r - l * .55
			for i in fine:
				var q: Dictionary = lv[i]
				if l < q.from or l >= q.to or q.side == FRONT and behind or q.side == BACK and before: continue
				if w and c.i: c.i[i] = out[i].size()
				out[i].append_array(c.z if c.z and q.seen else c.b); var e := Vector3.ONE * r; lo[i] = lo[i].min(c.at - e); hi[i] = hi[i].max(c.at + e)
	for i in lv.size():
		var q: Dictionary = lv[i]
		if q.mass and not whole: continue
		var b: PackedFloat32Array = out[i]; var n: int = b.size() / k.w; q.o.visible = n > 0
		q.buf = null
		if n == 0: continue
		if n > q.cap: q.cap = n + n / 3 + 4; q.mm.instance_count = q.cap
		b.resize(q.cap * k.w); q.mm.buffer = b; q.buf = b if w else null; q.mm.visible_instance_count = n; q.mm.custom_aabb = AABB(lo[i], hi[i] - lo[i]).grow(14)

func _process(dt: float) -> void:
	if kinds.is_empty(): return
	var c: Camera3D = main.car.cam; var p := c.global_position; var f := -c.global_basis.z; f.y = 0; f = f.normalized(); var all := kinds.values()
	var n := clampi(ceili(all.size() * (dt / ROUND + f.angle_to(ahead) / SWING)), 1, all.size()); ahead = f   # in a bend a little more in every frame, instead of everything at once
	if p.distance_squared_to(at) > 2500 or f.dot(dir) < .5: n = all.size(); turn = 0; at = p; dir = f   # somewhere else all of a sudden
	for i in n:
		fill(all[turn % all.size()], p, f); turn += 1
		if turn % all.size() == 0: at = p; dir = f
