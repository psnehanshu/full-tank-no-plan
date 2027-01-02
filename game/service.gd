extends Node3D
# Slow traffic on the service roads on both sides of the highway: it goes both ways, keeps left, squeezes past what stands about, stops for passengers and turns round where the road ends.
var main; var traffic; var v := []; var rng := RandomNumberGenerator.new(); var tick := 0; var here := 0; var n := 0
var sets := []; var road := "south"   # the same for each road
var line := [PackedVector3Array(), PackedVector3Array()]; var side_ := [PackedVector3Array(), PackedVector3Array()]; var open_ := [PackedByteArray(), PackedByteArray()]   # left and right of the highway when driving to Khanapara, a point every 4 m
const MIX := ["erick", "npc_speed400", "bauto", "scooter", "npc_maruti", "gogo", "bike2", "erick", "npc_alto", "bauto", "npc_ntorq", "van", "gogo", "npc_dmax"]
const STEP := 4.0; const NEAR := 60.0; const REACH := 290.0
const LANE := [1.75, 1.45, 1.35]; const PACE := [[7.0, 10.5], [5.0, 7.5], [6.0, 9.5]]; const PULL := [3.5, 2.0, 2.6]   # by kind of driver

func _ready() -> void:
	rng.seed = 91; var f := FileAccess.get_file_as_bytes("res://assets/service.bin").to_float32_array(); var o := 0   # see the end of tools/world.py
	for m in main.data.service:
		n = int(m); line = [PackedVector3Array(), PackedVector3Array()]; side_ = [PackedVector3Array(), PackedVector3Array()]; open_ = [PackedByteArray(), PackedByteArray()]
		for s in 2:
			for i in n: line[s].append(Vector3(f[o], f[o + 1], f[o + 2])); open_[s].append(int(f[o + 3] > .5)); o += 4
			for i in n: side_[s].append((line[s][mini(i + 1, n - 1)] - line[s][maxi(i - 1, 0)]).normalized().cross(Vector3.UP).normalized())
		sets.append([n, line, side_, open_])
	change("south")
	for i in MIX.size():
		var r: Dictionary = traffic.make(MIX[i], 200 + i); var p: Array = PACE[r.kind]
		r.merge({"k": "", "side": i % 2, "d": 1 if i % 4 < 2 else -1, "vm": rng.randf_range(p[0], p[1]), "lane": LANE[r.kind], "pass": 0.0, "turn": -1.0, "gap": 999.0, "gv": 0.0, "wait": 0.0, "live": false}, true); v.append(r)

func change(r: String) -> void: road = r; var q: Array = sets[0 if r == "south" else 1]; n = q[0]; line = q[1]; side_ = q[2]; open_ = q[3]; here = 0

func point(s: int, a: float, off: float) -> Vector3:
	var f := clampf(a / STEP, 0, n - 1.001); var i := int(f); return line[s][i].lerp(line[s][i + 1], f - i) + side_[s][i].lerp(side_[s][i + 1], f - i) * off

func clear(s: int, a: float, m: float) -> bool:
	if a - m < 0 or a + m > (n - 2) * STEP: return false
	for i in range(int((a - m) / STEP), int((a + m) / STEP) + 1):
		if not open_[s][i]: return false
	return true

func locate() -> void:   # the player's place along the highway
	var g: Vector3 = main.car.global_position; var b := here; var bd := INF
	if line[0][here].distance_squared_to(g) > 90000:
		for i in range(0, n, 12):
			var d: float = line[0][i].distance_squared_to(g)
			if d < bd: bd = d; b = i
	var c := b; bd = INF
	for i in range(maxi(0, c - 12), mini(n, c + 13)):
		var d: float = ((line[0][i] + line[1][i]) / 2).distance_squared_to(g)
		if d < bd: bd = d; b = i
	here = b

func spread(r: Dictionary, near_too: bool) -> void:   # a new start, out of sight if possible
	traffic.get_up(r); r.live = false
	for tr in 8:
		var s := rng.randi() % 2; var a := here * STEP + (rng.randf_range(35, REACH - 20) if near_too else rng.randf_range(205, REACH - 10)) * (1 if rng.randf() < .7 == (main.car.near_route == main.car.road) else -1)
		if not clear(s, a, 26): continue
		if v.any(func(o): return o != r and o.live and o.side == s and absf(o.s - a) < 14): continue
		r.live = true; r.side = s; r.s = a; r.d = 1 if rng.randf() < .5 else -1; r.v = r.vm * .8; r.off = -r.d * r.lane; r.lv = 0.0; r.pass = 0.0; r.turn = -1.0; r.gap = 999.0; r.wait = 0.0; put(r); r.b.reset_physics_interpolation(); break
	r.b.visible = r.live; r.b.collision_layer = 12 if r.live else 0

func put(r: Dictionary) -> void:
	var h: float = r.len * .35; var t: float = clampf(r.turn, 0, 1); var a := point(r.side, r.s - h * r.d, r.off); var b := point(r.side, r.s + h * r.d, r.off + r.lv / maxf(r.v, 3) * r.len * .5); var w := Basis.looking_at(b - a, Vector3.UP)
	r.b.global_transform = Transform3D(w * Basis(Vector3.UP, -PI * smoothstep(0, 1, t)) * Basis(Vector3.BACK, r.lv * r.d * (-.085 if r.kind == 0 else .02)), (a + b) / 2)

func think(r: Dictionary) -> void:   # what is in the way, and is there room to pass it
	var gap := 999.0; var gv := 0.0; var slow = null; var free := true
	for o in v:
		if o == r or not o.live or o.side != r.side: continue
		var d: float = (o.s - r.s) * r.d
		if o.d != r.d or o.turn >= 0:
			if d > -4 and d < 48: free = false
			if o.turn < 0: continue
		if d <= 0 or d > 45: continue
		var g: float = d - (o.len + r.len) / 2; var need: float = (o.wd + r.wd) / 2 + .25
		if absf(o.off - r.off) < need or absf(o.off + r.d * r.lane) < need and not r.pass:
			if g < 26 and o.v < r.vm - 1.2: slow = o
			if absf(o.off - r.off) < need and g < gap: gap = g; gv = o.v if o.d == r.d else 0.0
	var c: Node3D = main.car; var q: Vector3 = r.b.global_transform.affine_inverse() * c.global_position   # the player down here
	if absf(q.y) < 2 and q.z < 0 and q.z > -34 and absf(q.x) < 1.0 + r.wd / 2 + .3:
		var g: float = -q.z - (4.2 + r.len) / 2
		if g < gap: gap = g; gv = maxf(0, c.speed * (-c.global_transform.basis.z).dot(-r.b.global_transform.basis.z))
		if g < 14 and rng.randf() < .04: traffic.toot(r)
	r.gap = gap; r.gv = gv
	if slow and free: r.pass = clampf(slow.off + r.d * ((slow.wd + r.wd) / 2 + .55), -1.9, 1.9)
	elif r.pass:
		if not v.any(func(o): return o != r and o.live and o.side == r.side and o.d == r.d and absf(o.s - r.s) < (o.len + r.len) / 2 + 3 and absf(o.off + r.d * r.lane) < (o.wd + r.wd) / 2 + .2): r.pass = 0.0
	if r.kind == 1 and r.wait <= 0 and rng.randf() < .006: r.wait = rng.randf_range(4, 9)

func _physics_process(dt: float) -> void:
	if main.car.held: return
	tick += 1
	if main.car.road != road and line[0][here].distance_squared_to(main.car.global_position) > 48400:   # out of sight
		change(main.car.road)
		for r in v: traffic.get_up(r); r.live = false; r.b.visible = false; r.b.collision_layer = 0
	if tick % 6 == 1: locate()
	for j in v.size():
		var r: Dictionary = v[j]; var away: float = absf(r.s - here * STEP)
		if not r.live or away > REACH + 15 or away > 130 and r.f.has("car"):
			if (tick + j) % 20 == 0: spread(r, tick < 200)
			continue
		if r.f.has("car"):   # hit by the player: out of control
			var a := point(r.side, r.s, 0); var d: Vector3 = (point(r.side, r.s + STEP, 0) - point(r.side, r.s - STEP, 0)) * r.d; d.y = 0; d = d.normalized(); var to: Vector3 = r.b.global_position - a; r.s += to.dot(d) * r.d; var off := to.dot(d.cross(Vector3.UP)); r.off = off * r.d
			if traffic.skid(r, dt, d, off): traffic.get_up(r); r.turn = -1.0; r.pass = 0.0; r.lv = 0.0; r.gap = 999.0
			continue
		if not r.f.is_empty():
			traffic.slide(r, dt)
			if r.f.t > 25 and away > 60 or away > 110: spread(r, false)
			continue
		if (tick + j) % 8 == 0: think(r)
		r.gap -= (r.v - r.gv) * dt; r.wait -= dt
		if r.turn >= 0:   # round it goes
			r.turn += dt / (2.0 if r.kind < 2 else 3.2); r.v = 2.0; r.s += r.d * cos(PI * r.turn) * 1.6 * dt; r.off = lerpf(-r.d * r.lane, r.d * r.lane, smoothstep(0, 1, r.turn)); r.lv = 0.0
			if r.turn >= 1: r.d = -r.d; r.turn = -1.0; r.off = -r.d * r.lane
			put(r); continue
		var want: float = r.vm; var keep: float = 1.4 + r.v * .35
		if r.gap < 200: want = clampf(r.gv + (sqrt(7.0 * (r.gap - keep)) if r.gap > keep else r.gap - keep), 0, want)
		if r.wait > 0: want = 0.0
		var end := false
		for m in [r.len / 2 + 2.0, r.len / 2 + 9.0, r.len / 2 + 16.0]:
			var i := int((r.s + m * r.d) / STEP)
			if i < 1 or i > n - 2 or not open_[r.side][i]: want = minf(want, 1.2 + (m - r.len / 2 - 2) * .35); end = end or m < r.len / 2 + 3
		if end: r.turn = 0.0; put(r); continue
		r.v = move_toward(r.v, want, (PULL[r.kind] if want > r.v else 8.0) * dt); r.s += r.v * r.d * dt
		var aim: float = r.pass if r.pass else -r.d * (r.lane + (.35 if r.wait > 0 else 0.0)); var most := minf(1.6, .05 + r.v * .16); r.lv = move_toward(r.lv, clampf((aim - r.off) * 1.4, -most, most), 4.0 * dt); r.off += r.lv * dt; put(r)
		if away < NEAR:
			for w in r.w: w.rotate_object_local(Vector3.RIGHT, -r.v * dt / r.wr)

func _process(_dt: float) -> void:
	var k := Engine.get_physics_interpolation_fraction()
	for r in v:
		if r.live and not r.f.is_empty():
			for m in r.f.who:
				if m.age < 14.1 or m.still < 1: m.draw(k)
