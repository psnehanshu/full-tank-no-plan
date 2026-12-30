extends Node3D
# Vehicles follow the two carriageways, keep left, and are recycled around the player.
var main; var v := []; var rng := RandomNumberGenerator.new(); var tick := 0
const KIND := {"auto": [10.5, 2.6, 1.35, 1.8], "erick": [7.5, 2.7, 1.1, 1.8], "truck": [12.5, 8.6, 2.5, 3.0], "tanker": [12.0, 8.8, 2.5, 3.4], "container": [12.5, 8.8, 2.5, 3.9], "bus": [12.5, 10.2, 2.5, 3.1], "sedan": [18.0, 4.4, 1.8, 1.5], "hatch": [17.0, 3.9, 1.75, 1.5],
	"van": [16.0, 5.1, 1.8, 2.1], "pickup": [15.0, 4.7, 1.75, 1.9], "bike": [15.0, 2.0, .8, 1.7], "bike2": [13.5, 2.0, .8, 1.7], "scooter": [12.5, 1.9, .8, 1.7]}
const MIX := ["bike", "hatch", "auto", "sedan", "bike2", "truck", "hatch", "scooter", "van", "bike", "sedan", "bus", "erick", "hatch", "bike", "pickup", "sedan", "container", "bike2", "hatch", "auto", "scooter", "sedan", "tanker"]
const SHIRT := [Color(.25, .32, .48), Color(.55, .12, .14), Color(.75, .74, .70), Color(.12, .14, .16), Color(.55, .42, .20), Color(.16, .36, .28), Color(.42, .30, .50)]
const HELM := [Color(.03, .03, .035), Color(.03, .03, .035), Color(.45, .05, .05), Color(.62, .63, .65), Color(.10, .20, .45)]

func _ready() -> void:
	rng.seed = 27
	for i in 40:
		var k: String = MIX[(i * 7) % MIX.size()]; var q: Array = KIND[k]
		var b := AnimatableBody3D.new(); b.sync_to_physics = false; b.collision_layer = 4; b.collision_mask = 0
		var c := CollisionShape3D.new(); c.shape = BoxShape3D.new(); c.shape.size = Vector3(q[2], q[3], q[1]); c.position.y = q[3] / 2 + .1; b.add_child(c)
		var m: Node3D = main.models.get_node(k).duplicate(); m.transform = Transform3D(); b.add_child(m)
		var two: bool = k in ["bike", "bike2", "scooter"]; var col: Color = main.PAINT[rng.randi() % main.PAINT.size()]
		if k == "bus": col = [Color(.10, .35, .62), Color(.75, .12, .1), Color(.1, .45, .3)][rng.randi() % 3]
		if k == "truck": col = [Color(.85, .5, .08), Color(.6, .1, .08), Color(.12, .3, .5)][rng.randi() % 3]
		if k == "container": col = [Color(.62, .22, .10), Color(.15, .32, .50), Color(.55, .12, .10)][rng.randi() % 3]
		if k == "tanker": col = Color(.80, .42, .10)
		if k == "erick": col = [Color(.12, .35, .70), Color(.90, .90, .90)][rng.randi() % 2]
		if two: col = [Color(.04, .04, .05), Color(.45, .04, .05), Color(.08, .14, .35), Color(.25, .26, .28)][rng.randi() % 4]
		var ov := {"paint": main.car_paint(col.srgb_to_linear())}
		if two: ov.shirt = main.mat(SHIRT[rng.randi() % SHIRT.size()].srgb_to_linear(), .85); ov.helmet = main.mat(HELM[rng.randi() % HELM.size()].srgb_to_linear(), .25)
		if k == "auto" and rng.randf() < .4: ov.autogreen = main.car_paint(Color(.012, .012, .014)); ov.autotop = main.mats.dark
		main.skin(m, ov); add_child(b)
		if k in ["truck", "bus", "tanker", "container"]: main.fx_exhaust(b, Vector3(.9, .6, 4.4 if k == "truck" else 5.2))
		var slow: bool = k in ["auto", "erick", "truck", "bus", "tanker", "container"]; var ln := 0 if two or (slow and rng.randf() < .75) else 1 if slow or rng.randf() < .6 else 2
		var r := {"b": b, "k": "south" if i % 2 == 0 else "north", "s": 0.0, "v": 0.0, "vm": q[0] * rng.randf_range(.85, 1.15), "jit": rng.randf_range(-1.2, .4) if two else 0.0, "off": 0.0, "fwd": 0.0, "ln": ln, "len": q[1], "wd": q[2], "stop": 0.0, "gap": 999.0, "gv": 0.0, "w": m.find_children("*_w*", "MeshInstance3D", true, false)}
		b.set_meta("veh", r); v.append(r)
	for i in v.size():
		v[i].s = main.car.along(v[i].k)[0] + (90.0 + i * 24) * (1 if v[i].k == "south" else -1); v[i].v = v[i].vm
		put(v[i]); v[i].b.reset_physics_interpolation()

func put(r: Dictionary) -> void:
	r.off = main.lane(r.k, r.s, r.ln) + r.jit; r.fwd = main.lane(r.k, r.s + 35, r.ln) + r.jit   # now, and where the lane will be a little further on
	var i := int(r.s / main.step); var a: Vector3 = main.at(r.k, r.s - r.len * .35, r.off); var b: Vector3 = main.at(r.k, r.s + r.len * .35, r.off)
	if a.distance_squared_to(b) < .5: b = a + main.dir_at(r.k, i)
	r.b.global_transform = Transform3D(Basis.looking_at(b - a, Vector3.UP), (a + b) / 2)

func clear_near(p: Vector3) -> void:
	for r in v:
		if r.b.global_position.distance_to(p) < 30: r.s = fposmod(r.s + 300, main.routes[r.k].size() * main.step - 20); put(r); r.b.reset_physics_interpolation()

func bump(b: Node, t: float) -> void: b.get_meta("veh").stop = t; b.get_meta("veh").v *= .3

func clear_beside(k: String, s: float, off: float) -> bool:
	for r in v:
		if r.k == k and absf(r.off - off) < 1.5 and r.s > s - 16 - r.v and r.s < s + 9 + r.len / 2: return false
	return true

func gap_ahead(k: String, s: float, off: float, fwd := 1e9) -> float:
	var g := 999.0
	for r in v:
		if r.k == k and (absf(r.off - off) < 2.3 or absf(r.fwd - fwd) < 2.0) and r.s > s: g = minf(g, r.s - s - r.len / 2)
	return g

func _physics_process(dt: float) -> void:
	var c: Node3D = main.car
	if c.held: return
	var ps := {"south": c.along("south")[0], "north": c.along("north")[0]}; tick += 1
	for j in v.size():
		var r: Dictionary = v[j]; var n: float = main.routes[r.k].size() * main.step; var gap: float = r.gap - (r.v - r.gv) * dt; r.gap = gap
		if (tick + j) % 4 == 0:   # look for the vehicle ahead in turns, coast on the last reading in between
			gap = 999.0; r.gv = 0.0
			for o in v:
				if o.k == r.k and o.s > r.s and o.s < r.s + 90 and minf(absf(o.off - r.off), absf(o.fwd - r.fwd)) < 1.9:
					var g: float = o.s - r.s - (o.len + r.len) / 2
					if absf(o.off - r.off) >= 1.9: g = maxf(g, 3 + o.v * .7)   # lanes about to merge: fall back behind, do not stop dead
					if g < gap: gap = g; r.gv = o.v
			r.gap = gap
		var rel: Vector3 = r.b.global_transform.basis.inverse() * (c.global_position - r.b.global_position)
		if rel.z < 0 and absf(rel.x) < .95 + r.wd / 2 and absf(rel.y) < 3: gap = minf(gap, -rel.z - r.len / 2 - 2)
		r.stop = maxf(0, r.stop - dt)
		var want: float = 0.0 if r.stop > 0 else minf(r.vm, maxf(0, gap - 3) * .8)
		r.v = move_toward(r.v, want, (3.0 if want > r.v else 9.0) * dt); r.s += r.v * dt
		for w in r.w: w.rotate_object_local(Vector3.RIGHT, -r.v * dt / (.30 if r.len < 3 else .4))
		var d: float = r.s - ps[r.k]; var jump := false
		if r.s > n - 8 or absf(d) > 560:
			for tr in 8:
				var t: float = ps[r.k] + (1 if rng.randf() < .7 else -1) * rng.randf_range(300, 540)
				if t < 10 or t > n - 60: continue
				var ok := true
				for o in v:
					if o != r and o.k == r.k and absf(o.s - t) < 20: ok = false
				if ok: r.s = t; r.v = r.vm; jump = true; break
			if not jump and r.s > n - 8: r.s = 12.0; r.v = 0.0; jump = true
		put(r)
		if jump: r.b.reset_physics_interpolation()
