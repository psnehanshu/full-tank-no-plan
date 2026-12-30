extends Node3D
# Vehicles follow the two carriageways, keep left, and are recycled around the player.
var main; var v := []; var rng := RandomNumberGenerator.new()
const KIND := {"auto": [10.0, 2.6, 1.35, 1.8], "truck": [12.5, 8.6, 2.5, 3.0], "bus": [12.5, 10.2, 2.5, 3.1], "sedan": [18.0, 4.4, 1.8, 1.5], "hatch": [17.0, 3.9, 1.75, 1.5]}
const COL := [Color(.92, .92, .92), Color(.7, .72, .74), Color(.12, .13, .15), Color(.15, .25, .5), Color(.45, .06, .07), Color(.55, .5, .42)]

func _ready() -> void:
	rng.seed = 27
	var kinds := ["auto", "hatch", "truck", "sedan", "auto", "bus", "hatch", "sedan", "truck", "hatch", "auto", "sedan"]
	for i in 26:
		var k: String = kinds[i % kinds.size()]; var q: Array = KIND[k]
		var b := AnimatableBody3D.new(); b.sync_to_physics = false; b.collision_layer = 4; b.collision_mask = 0
		var c := CollisionShape3D.new(); c.shape = BoxShape3D.new(); c.shape.size = Vector3(q[2], q[3], q[1]); c.position.y = q[3] / 2 + .1; b.add_child(c)
		var m: Node3D = main.models.get_node(k).duplicate(); m.transform = Transform3D(); b.add_child(m)
		var col: Color = COL[rng.randi() % COL.size()]
		if k == "bus": col = [Color(.10, .35, .62), Color(.75, .12, .1), Color(.1, .45, .3)][rng.randi() % 3]
		if k == "truck": col = [Color(.85, .5, .08), Color(.6, .1, .08), Color(.12, .3, .5)][rng.randi() % 3]
		main.skin(m, main.car_paint(col.srgb_to_linear().lerp(col, .5))); add_child(b)
		if k == "truck" or k == "bus": main.fx_exhaust(b, Vector3(.9, .6, 4.4 if k == "truck" else 5.2))
		var slow: bool = k in ["auto", "truck", "bus"]
		var r := {"b": b, "k": "south" if i % 2 == 0 else "north", "s": 0.0, "v": 0.0, "vm": q[0] * rng.randf_range(.85, 1.15), "off": -2.1 if slow or rng.randf() < .3 else 2.1, "len": q[1], "stop": 0.0, "w": m.find_children("*_w*", "MeshInstance3D", true, false)}
		b.set_meta("veh", r); v.append(r)
	for i in v.size():
		v[i].s = 160.0 + i * 38; v[i].v = v[i].vm
		if v[i].k == "north": v[i].s = main.routes.north.size() * main.step - v[i].s
		put(v[i]); v[i].b.reset_physics_interpolation()

func put(r: Dictionary) -> void:
	var i := int(r.s / main.step); var a: Vector3 = main.at(r.k, r.s - r.len * .35, r.off); var b: Vector3 = main.at(r.k, r.s + r.len * .35, r.off)
	if a.distance_squared_to(b) < .5: b = a + main.dir_at(r.k, i)
	r.b.global_transform = Transform3D(Basis.looking_at(b - a, Vector3.UP), (a + b) / 2)

func along(k: String, p: Vector3) -> float:
	var q: PackedVector3Array = main.routes[k]; var bd := INF; var s := 0.0
	for i in range(0, q.size(), 3):
		var d := q[i].distance_squared_to(p)
		if d < bd: bd = d; s = i * main.step
	return s

func clear_near(p: Vector3) -> void:
	for r in v:
		if r.b.global_position.distance_to(p) < 30: r.s = fposmod(r.s + 300, main.routes[r.k].size() * main.step - 20); put(r); r.b.reset_physics_interpolation()

func bump(b: Node, t: float) -> void: b.get_meta("veh").stop = t; b.get_meta("veh").v *= .3

func clear_beside(k: String, s: float, off: float) -> bool:
	for r in v:
		if r.k == k and absf(r.off - off) < 1.5 and r.s > s - 16 - r.v and r.s < s + 9 + r.len / 2: return false
	return true

func gap_ahead(k: String, s: float, off: float) -> float:
	var g := 999.0
	for r in v:
		if r.k == k and absf(r.off - off) < 2.3 and r.s > s: g = minf(g, r.s - s - r.len / 2)
	return g

func _physics_process(dt: float) -> void:
	var c: Node3D = main.car
	var ps := {"south": along("south", c.global_position), "north": along("north", c.global_position)}
	for r in v:
		var n: float = main.routes[r.k].size() * main.step; var gap := 999.0
		for o in v:
			if o != r and o.k == r.k and o.off == r.off and o.s > r.s: gap = minf(gap, o.s - r.s - (o.len + r.len) / 2)
		var rel: Vector3 = r.b.global_transform.basis.inverse() * (c.global_position - r.b.global_position)
		if rel.z < 0 and absf(rel.x) < 1.9 and absf(rel.y) < 3: gap = minf(gap, -rel.z - r.len / 2 - 2)
		r.stop = maxf(0, r.stop - dt)
		var want: float = 0.0 if r.stop > 0 else minf(r.vm, maxf(0, gap - 3) * .8)
		r.v = move_toward(r.v, want, (3.0 if want > r.v else 9.0) * dt); r.s += r.v * dt
		for w in r.w: w.rotate_object_local(Vector3.RIGHT, -r.v * dt / .4)
		var d: float = r.s - ps[r.k]; var jump := false
		if r.s > n - 8 or absf(d) > 560:
			for tr in 6:
				var t: float = ps[r.k] + (1 if rng.randf() < .7 else -1) * rng.randf_range(300, 540)
				if t < 10 or t > n - 30: continue
				var ok := true
				for o in v:
					if o != r and o.k == r.k and absf(o.s - t) < 18: ok = false
				if ok: r.s = t; r.v = r.vm; jump = true; break
			if not jump and r.s > n - 8: r.s = 12.0; r.v = 0.0; jump = true
		put(r)
		if jump: r.b.reset_physics_interpolation()
