extends Node3D
# Vehicles follow the two carriageways, keep left, and are recycled around the player. Two-wheelers fall over when the player hits them.
var main; var v := []; var rng := RandomNumberGenerator.new(); var tick := 0
const KIND := {"auto": [10.5, 2.6, 1.35, 1.8], "erick": [7.5, 2.7, 1.1, 1.8], "truck": [12.5, 8.6, 2.5, 3.0], "tanker": [12.0, 8.8, 2.5, 3.4], "container": [12.5, 8.8, 2.5, 3.9], "bus": [12.5, 10.2, 2.5, 3.1], "sedan": [18.0, 4.4, 1.8, 1.5], "hatch": [17.0, 3.9, 1.75, 1.5],
	"van": [16.0, 5.1, 1.8, 2.1], "pickup": [15.0, 4.7, 1.75, 1.9], "bike": [15.0, 2.0, .8, 1.7], "bike2": [13.5, 2.0, .8, 1.7], "scooter": [12.5, 1.9, .8, 1.7]}
const MIX := ["bike", "hatch", "auto", "sedan", "bike2", "truck", "hatch", "scooter", "van", "bike", "sedan", "bus", "erick", "hatch", "bike", "pickup", "sedan", "container", "bike2", "hatch", "auto", "scooter", "sedan", "tanker"]
const Tumble := preload("res://tumble.gd")
const WHO := {"bike": ["bike_m014", "bike_m017", "bike_m012", "bike_m019"], "scooter": ["scoot_m012", "scoot_f008", "scoot_m014"], "pill": ["pill_f005", "pill_m017", "pill_f008"]}   # in people.glb
const HELM := [Color(.03, .03, .035), Color(.03, .03, .035), Color(.45, .05, .05), Color(.62, .63, .65), Color(.10, .20, .45)]

func _ready() -> void:
	rng.seed = 27
	for i in 40:
		var k: String = MIX[(i * 7) % MIX.size()]; var q: Array = KIND[k]
		var b := AnimatableBody3D.new(); b.sync_to_physics = false; b.collision_layer = 4; b.collision_mask = 0
		var c := CollisionShape3D.new(); c.shape = BoxShape3D.new(); c.shape.size = Vector3(q[2], q[3], q[1]); c.position.y = q[3] / 2 + .1; b.add_child(c)
		var m: Node3D = main.models.get_node("bike" if k == "bike2" else k).duplicate(); m.transform = Transform3D(); b.add_child(m)
		var two: bool = k in ["bike", "bike2", "scooter"]; var col: Color = main.PAINT[rng.randi() % main.PAINT.size()]
		if k == "bus": col = [Color(.10, .35, .62), Color(.75, .12, .1), Color(.1, .45, .3)][rng.randi() % 3]
		if k == "truck": col = [Color(.85, .5, .08), Color(.6, .1, .08), Color(.12, .3, .5)][rng.randi() % 3]
		if k == "container": col = [Color(.62, .22, .10), Color(.15, .32, .50), Color(.55, .12, .10)][rng.randi() % 3]
		if k == "tanker": col = Color(.80, .42, .10)
		if k == "erick": col = [Color(.12, .35, .70), Color(.90, .90, .90)][rng.randi() % 2]
		if two: col = [Color(.04, .04, .05), Color(.45, .04, .05), Color(.08, .14, .35), Color(.25, .26, .28), Color(.70, .71, .72), Color(.05, .20, .24)][rng.randi() % 6]
		var ov := {"paint": main.car_paint(col.srgb_to_linear())}
		if k == "auto" and rng.randf() < .4: ov.autogreen = main.car_paint(Color(.012, .012, .014)); ov.autotop = main.mats.dark
		main.skin(m, ov); add_child(b)
		if k in ["truck", "bus", "tanker", "container"]: main.fx_exhaust(b, Vector3(.9, .6, 4.4 if k == "truck" else 5.2))
		var slow: bool = k in ["auto", "erick", "truck", "bus", "tanker", "container"]; var ln := 0 if two or (slow and rng.randf() < .75) else 1 if slow or rng.randf() < .6 else 2
		var r := {"b": b, "k": "south" if i % 2 == 0 else "north", "s": 0.0, "v": 0.0, "vm": q[0] * rng.randf_range(.85, 1.15), "jit": rng.randf_range(-1.2, .4) if two else 0.0, "off": 0.0, "fwd": 0.0, "ln": ln, "len": q[1], "wd": q[2], "stop": 0.0, "gap": 999.0, "gv": 0.0, "w": m.find_children("*_w*", "MeshInstance3D", true, false), "rd": seat(b, k) if two else [], "f": {}}
		b.set_meta("veh", r); v.append(r)
	for i in v.size():
		v[i].s = main.car.along(v[i].k)[0] + (90.0 + i * 24) * (1 if v[i].k == "south" else -1); v[i].v = v[i].vm
		put(v[i]); v[i].b.reset_physics_interpolation()

func seat(b: Node3D, k: String) -> Array:   # who rides
	var l := []
	for w in ["scooter"] if k == "scooter" else ["bike", "pill"] if k == "bike2" else ["bike"]:
		var n: String = WHO[w][l_at.get(w, 0) % WHO[w].size()]; l_at[w] = l_at.get(w, 0) + 1
		var p: Node3D = main.people.get_node(n).duplicate(); p.transform = Transform3D(); b.add_child(p); l.append(p); var ov := {"helmet": main.mat(HELM[rng.randi() % HELM.size()].srgb_to_linear(), .22)}
		if n.ends_with("m014") and l_at[w] / WHO[w].size() % 2: ov.people = main.mats.people2
		if n.ends_with("m012") and l_at[w] / WHO[w].size() % 2: ov.people = main.mats.people3
		main.skin(p, ov)
	return l
var l_at := {}

func put(r: Dictionary) -> void:
	r.off = main.lane(r.k, r.s, r.ln) + r.jit; r.fwd = main.lane(r.k, r.s + 35, r.ln) + r.jit   # now, and where the lane will be a little further on
	var i := int(r.s / main.step); var a: Vector3 = main.at(r.k, r.s - r.len * .35, r.off); var b: Vector3 = main.at(r.k, r.s + r.len * .35, r.off)
	if a.distance_squared_to(b) < .5: b = a + main.dir_at(r.k, i)
	r.b.global_transform = Transform3D(Basis.looking_at(b - a, Vector3.UP), (a + b) / 2)

func clear_near(p: Vector3) -> void:
	for r in v:
		if r.b.global_position.distance_to(p) < 30: get_up(r); r.s = fposmod(r.s + 300, main.routes[r.k].size() * main.step - 20); put(r); r.b.reset_physics_interpolation()

func bump(b: Node, t: float, cv: Vector3) -> void:   # the player ran into it at speed cv
	var r: Dictionary = b.get_meta("veh")
	if r.rd.is_empty(): r.stop = t; r.v *= .3
	elif r.f.is_empty(): fall(r, cv)

func fall(r: Dictionary, cv: Vector3) -> void:
	var b: Node3D = r.b; var c: Node3D = main.car; var x := b.global_transform; var bv: Vector3 = -x.basis.z * r.v; var dt := 1.0 / Engine.physics_ticks_per_second
	var push := (cv - bv).limit_length(15); var away := signf((c.global_transform.affine_inverse() * x.origin).x); away = 1.0 if away == 0 else away; var out: Vector3 = c.global_transform.basis.x * away
	var hard := clampf(push.length() / 8, 0, 1); b.collision_layer = 0
	r.f = {"v": bv + push * .80 + out * (.5 + 1.6 * hard), "yaw": atan2(x.basis.z.x, x.basis.z.z), "spin": randf_range(.4, 1.6) * hard * (1 if randf() < .5 else -1), "tilt": .08, "tv": 1.0 + 1.6 * hard, "side": 1.0 if out.dot(x.basis.x) < 0 else -1.0, "t": 0.0, "who": []}
	for p in r.rd:
		var m := Tumble.new(); m.start(p, self, bv + push * .72 + out * (.3 + 1.3 * hard) + Vector3.UP * (.4 + 2.2 * hard), bv + push * .30 + out * (1.0 + 1.2 * hard) + Vector3.UP * (.2 + 1.2 * hard), away, dt); r.f.who.append(m)

func trip() -> void:   # for tests
	var n = null; var c: Node3D = main.car
	for r in v:
		if r.rd and r.f.is_empty() and (n == null or r.b.global_position.distance_to(c.global_position) < n.b.global_position.distance_to(c.global_position)): n = r
	if n: n.k = c.near_route; n.s = c.along(n.k)[0] + 9.0; put(n); fall(n, -n.b.global_transform.basis.z * (n.v + 6))

func get_up(r: Dictionary) -> void:
	if r.f.is_empty(): return
	for m in r.f.who: m.back()
	r.f = {}; r.b.collision_layer = 4

func slide(r: Dictionary, dt: float) -> void:   # a fallen two-wheeler and its people
	var f: Dictionary = r.f; var b: Node3D = r.b; var c: Node3D = main.car; f.t += dt
	var cv: Vector3 = Vector3(-sin(c.yaw), 0, -cos(c.yaw)) * c.speed
	for m in f.who:
		if m.age < 14 or m.node.global_position.distance_to(c.global_position) < 6: m.step(dt, c, cv)
	f.tv += 9.0 * dt; f.tilt += f.tv * dt
	if f.tilt > 1.24: f.tilt = 1.24; f.tv *= -.22
	var v: Vector3 = f.v; v = v.move_toward(Vector3.ZERO, (6.5 if f.tilt > 1.0 else 1.5) * dt); f.spin = move_toward(f.spin, 0, 1.1 * dt); f.yaw += f.spin * dt * minf(1, v.length())
	var p := b.global_position; var l: Vector3 = c.global_transform.affine_inverse() * p
	if absf(l.x) < 1.25 and absf(l.z) < 2.6 and f.t > .1:   # pushed along or aside by the car
		var a := signf(l.x) if l.x != 0 else 1.0; v = v.lerp(cv * 1.02 + c.global_transform.basis.x * a * 2.0, .5); p += c.global_transform.basis.x * a * dt * 1.5
	var sp := c.get_world_3d().direct_space_state; var to := p + v * dt
	if v.length() > .05:
		var h := sp.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3.UP * .4, to + Vector3.UP * .4 + v.normalized() * .7, 1))
		if h and absf(h.normal.y) < .6: v = v.bounce(Vector3(h.normal.x, 0, h.normal.z).normalized()) * .3; to = p
	f.v = v; var g := sp.intersect_ray(PhysicsRayQueryParameters3D.create(to + Vector3.UP * .9, to + Vector3.DOWN * 5, 1)); var n: Vector3 = g.normal if g else Vector3.UP
	if g: to.y = g.position.y
	var fw := Vector3(-sin(f.yaw), 0, -cos(f.yaw)); b.global_transform = Transform3D(Basis.looking_at(fw - n * fw.dot(n), n) * Basis(Vector3.BACK, f.tilt * f.side), to + n * .035 * f.tilt)
	var d: Vector3 = main.dir_at(r.k, int(r.s / main.step)); r.v = maxf(0, v.dot(d)); r.s += v.dot(d) * dt

func _process(_dt: float) -> void:
	var k := Engine.get_physics_interpolation_fraction()
	for r in v:
		if not r.f.is_empty():
			for m in r.f.who:
				if m.age < 14.1 or m.still < 1: m.draw(k)

func near(o: Dictionary, a: float) -> float: return a if o.f.is_empty() else a + 1.2   # a fallen one blocks more of the road

func clear_beside(k: String, s: float, off: float) -> bool:
	for r in v:
		if r.k == k and absf(r.off - off) < 1.5 and r.s > s - 16 - r.v and r.s < s + 9 + r.len / 2: return false
	return true

func gap_ahead(k: String, s: float, off: float, fwd := 1e9) -> float:
	var g := 999.0
	for r in v:
		if r.k == k and (absf(r.off - off) < near(r, 2.3) or absf(r.fwd - fwd) < 2.0) and r.s > s: g = minf(g, r.s - s - r.len / 2)
	return g

func _physics_process(dt: float) -> void:
	var c: Node3D = main.car
	if c.held: return
	var ps := {"south": c.along("south")[0], "north": c.along("north")[0]}; tick += 1
	for j in v.size():
		var r: Dictionary = v[j]; var n: float = main.routes[r.k].size() * main.step
		if not r.f.is_empty():
			slide(r, dt)
			if absf(r.s - ps[r.k]) < 90: continue
			get_up(r); r.s = -1e6
		var gap: float = r.gap - (r.v - r.gv) * dt; r.gap = gap
		if (tick + j) % 4 == 0:   # look for the vehicle ahead in turns, coast on the last reading in between
			gap = 999.0; r.gv = 0.0
			for o in v:
				if o.k == r.k and o.s > r.s and o.s < r.s + 90 and minf(absf(o.off - r.off), absf(o.fwd - r.fwd)) < near(o, 1.9):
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
			if not jump and (r.s > n - 8 or r.s < 0): r.s = 12.0 if ps[r.k] > n / 2 else n - 400.0; r.v = 0.0; jump = true
		put(r)
		if jump: r.b.reset_physics_interpolation()
