extends Node3D
# People who want to get across the highway: they wait at the edge in ones, twos and threes, look for a gap, lift a hand, hurry, stop halfway at the median and go on. The traffic brakes and steers round them. Whoever is hit tumbles, sits up and is fine.
var main; var v := []; var groups := []; var on := {"south": [], "north": []}   # on: who stands on which carriageway, as the traffic sees it
var rng := RandomNumberGenerator.new(); var tick := 0; var crossed := 0; var knocked := 0; var crowd := []   # crowd: the ones who only stand about, see stream.gd
const Tumble := preload("res://tumble.gd")
const WHO := ["m014", "f005", "m012", "m017", "f008", "m019", "f005", "m014", "m012", "m017", "m019", "f008", "f008"]; const PARTY := [1, 2, 3, 1, 2, 1, 2, 1]
const WALK := 1.35; const RUN := 3.3; const PACE := .5   # m between two samples of the way across

func _ready() -> void:
	rng.seed = 41; process_priority = 1; var i := 0
	for g in PARTY.size():
		var l := {"on": false, "state": "", "wait": 0.0, "k": "", "s": 0.0}; groups.append(l); l.who = []
		for j in PARTY[g]:
			var c: String = WHO[i % WHO.size()]; var n: Node3D = main.people.get_node("walk_" + c).duplicate(); var ov := {}; add_child(n)
			if c == "m014" and i > 5: ov.people = main.mats.people2
			if c == "m012" and i > 5: ov.people = main.mats.people3
			main.skin(n, ov); n.visible = false; n.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
			for m in n.find_children("*", "MeshInstance3D", true, false): m.visibility_range_end = 260; m.custom_aabb = AABB(Vector3(-1.2, -.3, -1.2), Vector3(2.4, 2.6, 2.4))
			var sk: Skeleton3D = n.find_children("*", "Skeleton3D", true, false)[0]; var r := {}
			for b in sk.get_bone_count(): r[sk.get_bone_name(b)] = [b, sk.get_bone_global_rest(b)]
			var w := {"n": n, "c": c, "sk": sk, "r": r, "g": l, "j": j, "u": 0.0, "v": 0.0, "go": 0.0, "y": 0.0, "vy": 0.0, "ph": rng.randf() * TAU, "face": 0.0, "hand": 0.0, "look": 0.0, "up": 0.0, "lk": 0.0, "fall": null, "side": 0.0, "lag": 0.0, "a": 0.0, "at": Vector3.ZERO, "old": Vector3.ZERO,
				"o": {"k": "", "s": 0.0, "off": 0.0, "want": 0.0, "fwd": 0.0, "v": 0.0, "len": .7, "wd": .7, "f": {}, "ped": true}}
			l.who.append(w); v.append(w); i += 1

func survey(k: String, s: float) -> Dictionary:   # the way across from this place, empty if nobody could walk there
	var o: String = "north" if k == "south" else "south"
	if main.lifts[k][clampi(int(s / main.step), 0, main.lifts[k].size() - 1)] > .8: return {}
	var kb: Vector2 = main.kerb(k, s); var a0: float = main.lane(k, s, 0) - 2.7
	if kb.x < INF: a0 = minf(a0, kb.x - .35)
	var p: Vector3 = main.at(k, s, a0); var dir: Vector3 = main.rights[k][clampi(int(s / main.step), 0, main.rights[k].size() - 1)]; var q: PackedVector3Array = main.routes[o]; var bi := -1; var bd := 3600.0
	var c0: int = int(q.size() * (1 - s / (main.routes[k].size() * main.step)))
	for i in range(maxi(0, c0 - 260), mini(q.size(), c0 + 260), 2):
		var d := q[i].distance_squared_to(p)
		if d < bd: bd = d; bi = i
	if bi < 0: return {}
	var os: float = bi * main.step; os += (p + dir * 14 - q[bi]).dot(main.dir_at(o, bi)); var r2: Vector3 = main.rights[o][bi]
	var e1: float = main.lane(k, s, 2) + 1.9 - a0; var base: Vector3 = main.at(o, os); var u0: float = (base - p).dot(dir)   # where the other carriageway's middle lies along the way
	var b0: float = u0 - main.lane(o, os, 2) - 1.9; var b1: float = u0 - main.lane(o, os, 0) + 1.9
	if b0 < e1 - .5 or b0 > e1 + 16 or b1 < b0 + 4: return {}
	var h := PackedFloat32Array(); var sp := get_world_3d().direct_space_state; var last := INF; var n := int((b1 + 1.2) / PACE) + 2; var tall := 0.0
	for i in n:
		var x := p + dir * i * PACE; var t := sp.intersect_ray(PhysicsRayQueryParameters3D.create(x + Vector3.UP * 2.3, x + Vector3.DOWN * 2.2, 1))
		if not t: return {}
		if last < INF and absf(t.position.y - last) > .95: return {}
		last = t.position.y; h.append(last); tall = maxf(tall, last)
	return {"k": k, "o": o, "s": s, "os": os, "p": p, "dir": dir, "r2": r2.dot(dir), "a0": a0, "e1": e1, "b0": b0, "b1": b1, "u0": u0, "h": h, "mid": (e1 + b0) / 2, "end": (n - 1) * PACE - .6}

func start(g: Dictionary) -> void:   # a new party somewhere ahead
	var c: Node3D = main.car; var k: String = c.near_route; var s: float = c.along(k)[0] + rng.randf_range(125, 330) * (1 if rng.randf() < .93 else -1); var n: float = main.routes[k].size() * main.step
	if s < 60 or s > n - 300: return
	for o in groups:
		if o.on and o.k == k and absf(o.s - s) < 38: return
	var w := survey(k, s)
	if w.is_empty(): return
	g.merge(w, true); g.on = true; g.state = "edge"; g.wait = rng.randf_range(0, 5); g.k = k; g.s = s; g.age = 0.0
	for m in g.who: m.u = rng.randf_range(-.1, .15) - .15 * m.j; m.side = (m.j - (g.who.size() - 1) / 2.0) * .75 + rng.randf_range(-.15, .15); m.v = 0.0; m.go = 0.0; m.stage = 0; m.lag = m.j * rng.randf_range(.15, .5); m.y = height(g, 0); m.vy = 0.0; m.face = 0.0; m.hand = 0.0; m.fall = null; m.a = 0.0; m.n.visible = true; m.done = 0.0; m.at = place(m); m.old = m.at

func height(g: Dictionary, u: float) -> float:
	var f := clampf(u / PACE, 0, g.h.size() - 1.001); var i := int(f); return maxf(g.h[i], g.h[i + 1]) if absf(g.h[i] - g.h[i + 1]) > .12 else lerpf(g.h[i], g.h[i + 1], f - i)

func place(m: Dictionary) -> Vector3: var g: Dictionary = m.g; var x: Vector3 = g.p + g.dir * m.u + g.dir.cross(Vector3.UP) * m.side; x.y = m.y; return x

func risk(m: Dictionary, sp: float, slack: float) -> float:   # crossing on at this speed: 0 when nothing comes near, otherwise how soon it would hit
	var g: Dictionary = m.g; var worst := 0.0; var half := 0 if m.u < g.mid - .1 else 1; var k: String = g.k if half == 0 else g.o; var s: float = g.s if half == 0 else g.os; var tr = main.car.traffic
	for r in tr.v + [tr.me]:
		if r.k != k: continue
		var d: float = s - r.s
		if d < -r.len / 2 - .5 or d > 150: continue
		var at_: float = (r.off - g.a0) if half == 0 else g.u0 + r.off * g.r2; var fut: float = (r.want - g.a0) if half == 0 else g.u0 + r.want * g.r2
		var lo: float = minf(at_, fut) - r.wd / 2 - .45 - m.u; var hi: float = maxf(at_, fut) + r.wd / 2 + .45 - m.u
		var t0 := 0.0; var t1 := 99.0
		if absf(sp) < .05:
			if lo > 0 or hi < 0: continue
		else:
			t0 = minf(lo / sp, hi / sp); t1 = maxf(lo / sp, hi / sp)
			if t1 < 0: continue
			t0 = maxf(t0, 0)
		var speed: float = maxf(r.v, .3) if r.v > .7 or r == tr.me else .04; var ta: float = (d - r.len / 2 - .5) / speed; var tb: float = (d + r.len / 2 + .5) / speed
		if ta < t1 + slack and tb > t0 - slack * .5: worst = maxf(worst, 1.0 / maxf(ta, .15))
	return worst

func step(m: Dictionary, dt: float) -> void:   # one person for one tick
	var g: Dictionary = m.g; var c: Node3D = main.car; var stop: float = g.mid if m.stage == 0 else g.end
	if (tick + m.j * 2) % 5 == 0:
		var close: bool = c.near_route in [g.k, g.o] and absf(c.along(g.k)[0] - g.s) < 90; var loud: bool = c.honk_left > 0 and close
		if m.stage == 0 and m.u < .4 or m.stage == 1 and m.u < g.mid + .3:   # at the edge or at the median: is this the moment?
			m.go = 0.0; m.wt = m.get("wt", 0.0) + dt * 5
			var eager: bool = g.wait <= 0 and m.wt > m.lag + .5
			if m.stage == 0 and g.k == c.near_route: var away: float = g.s - c.along(g.k)[0]; eager = eager and (away < 40 + c.speed * 5.5 or away > 230 or c.speed < 3)   # so that the player gets to see it
			if eager and not loud and risk(m, WALK, maxf(.12, 1.1 - m.wt * .07)) == 0: m.go = WALK; m.wt = 0.0; m.u += .5
		else:   # on the way: walk, run, stand still or step back, whichever is safest
			var best := WALK * (1.25 if loud else 1.0); var r0 := risk(m, best, .25)
			if r0 > 0:
				for o in [RUN, 0.0, -1.7]:
					var q := risk(m, o, .12)
					if q < r0 - .02: r0 = q; best = o
					if q == 0: break
			m.go = best
		var near_ := 0.0; var from := 0.0   # who comes, and from which side
		var half: bool = m.u >= g.mid - .1; var k: String = g.o if half else g.k; var s: float = g.os if half else g.s; var tr = c.traffic
		for r in tr.v + [tr.me]:
			if r.k == k and s - r.s > 0 and s - r.s < 60: near_ = maxf(near_, 1 - (s - r.s) / 60)
		from = 1.0 if not half else -1.0; m.look = from * (.35 + .65 * near_) if m.u < stop - .5 else 0.0; m.hand = from if near_ > .35 and m.u > .6 and m.u < stop - 1 and m.go > -1 else 0.0
	var rough := absf(height(g, m.u + .45) - m.y) > .28 or absf(height(g, m.u) - m.y) > .28; var to: float = m.go * (.5 if rough else 1.0)
	if m.u >= stop - .02 and m.go > 0:
		to = 0.0
		if m.stage == 0: m.stage = 1; m.wt = -rng.randf_range(.2, 1.4); m.u = g.mid
		elif m.done == 0: m.done = .01; crossed += 1
	m.v = move_toward(m.v, to, 6.0 * dt); m.u += m.v * dt
	if m.stage == 1: m.u = maxf(m.u, g.mid)
	else: m.u = clampf(m.u, -.6, g.mid)
	if m.done > 0:   # over there: strolls off along the road
		m.done += dt; m.side += (.9 if m.j % 2 or g.who.size() == 1 else 1.1) * dt * (1 if int(g.s) % 2 else -1); m.a = 1.0
	var hy := maxf(height(g, m.u - .15), height(g, m.u + .25)); m.y = move_toward(m.y, hy, (2.6 if hy > m.y else 3.4) * dt)

func note(m: Dictionary) -> void:   # tell the traffic
	var g: Dictionary = m.g; var o: Dictionary = m.o; var a: float = m.u
	if m.fall or m.done > 0 or a < .7 or absf(a - g.mid) < maxf(.3, (g.b0 - g.e1) / 2 - .2) and m.v < .1 or a > g.b1: return
	var half: bool = a >= g.mid; o.k = g.o if half else g.k; o.s = (g.os if half else g.s) + m.side * (1.0 if half else -1.0); o.off = (a - g.u0) * g.r2 if half else g.a0 + a; o.want = o.off + m.v * .9 * (g.r2 if half else 1.0); o.fwd = o.off; on[o.k].append(o)

func _physics_process(dt: float) -> void:
	var c: Node3D = main.car
	if c.held: return
	tick += 1; on.south = []; on.north = []; var cv: Vector3 = Vector3(-sin(c.yaw), 0, -cos(c.yaw)) * c.speed; var inv := c.global_transform.affine_inverse(); var free := -1
	for i in groups.size():
		var g: Dictionary = groups[i]
		if not g.on:
			if free < 0 and (tick + i) % 7 == 0: free = i
			continue
		g.wait -= dt; g.age += dt; var gone := true; var d: float = g.p.distance_to(c.global_position)
		for m in g.who:
			m.old = m.at
			if m.fall:
				if m.fall.age < 14 or d < 8: m.fall.step(dt, c, cv)
				gone = gone and (m.fall.age > 20 and d > 45 or d > 120); continue
			step(m, dt); m.at = place(m); note(m)
			if d < 60: gone = false
			var l: Vector3 = inv * m.at
			if absf(l.x) < c.half.x + .26 and absf(l.z) < c.half.y + .23 and absf(l.y) < 1.2 and absf(c.speed) > 1.0: knock(m, cv, l)
			elif absf(l.x) < c.half.x + .20 and absf(l.z) < c.half.y + .13 and absf(l.y) < 1.2: m.side += (.06 if l.z < 0 else -.06)   # steps aside from a car that stands there
		if gone and (d > 340 or g.age > 3 and d > 60 and (inv * g.p).z > 45): stop(g)
	if free >= 0: start(groups[free])
	if tick % 2 == 0 and absf(c.speed) > 1.5: bystanders(c, cv, inv)

func stop(g: Dictionary) -> void:
	g.on = false
	for m in g.who:
		if m.fall: m.fall.back(); m.fall = null
		m.n.visible = false; m.erase("wt")

func knock(m: Dictionary, cv: Vector3, l: Vector3) -> void:
	var c: Node3D = main.car; var hard := clampf(cv.length() / 9, .15, 1); var a := signf(l.x) if absf(l.x) > .1 else (1.0 if rng.randf() < .5 else -1.0); var out: Vector3 = c.global_transform.basis.x * a
	draw(m, 1.0, 0.0); var t := Tumble.new(); t.start(m.n, self, cv * .75 + out * (.6 + 1.4 * hard) + Vector3.UP * (.5 + 1.6 * hard), cv * .35 + out * (.8 + hard) + Vector3.UP * (.2 + .8 * hard), a, 1.0 / Engine.physics_ticks_per_second); m.fall = t
	c.hits += 1; knocked += 1; c._crash(2.5 + 9 * hard, 70.0, "soft"); c.speed *= .90; main.bang.cry(m.c.begins_with("f"), hard)

func bystanders(c: Node3D, cv: Vector3, inv: Transform3D) -> void:   # the still figures at stops and stalls fall over too: one of the pool takes the place
	var g: Vector3 = c.global_position
	for q in crowd:
		if q.mid.distance_squared_to(g) > 200000: continue
		for w in q.who:
			if w.gone or absf(w.at.x - g.x) > 3 or absf(w.at.z - g.z) > 3: continue
			var l: Vector3 = inv * w.at
			if absf(l.x) > c.half.x + .25 or absf(l.z) > c.half.y + .23 or absf(l.y) > 1.2: continue
			var who = null; var far := 60.0
			for p in groups:
				if p.who.size() > 1: continue
				var d: float = minf(p.p.distance_to(g), 1e4) if p.on else 1e4
				if d < 60: continue   # still in sight
				if p.who[0].c.begins_with("f") == q.woman and (d > 110 or p.who[0].fall): d += 1e6
				if not p.who[0].fall: d += 1e5   # a man for a man and a woman for a woman, even if they are crossing the road or lying somewhere else
				if d > far: who = p; far = d
			main.herd.hide_one(w); var at: Vector3 = w.at
			if who == null: c.hits += 1; main.bang.cry(q.woman, .5); continue
			stop(who); who.on = true; who.k = c.near_route; who.s = -1e6; who.p = at; who.dir = Vector3.RIGHT; who.age = 0.0; var m: Dictionary = who.who[0]; m.n.visible = true; m.at = at; m.old = at; m.u = 0.0; m.side = 0.0; m.done = 0.0; m.v = 0.0; m.hand = 0.0; m.look = 0.0; m.a = 0.0; m.y = at.y; m.h = 0.0; m.turn = atan2(w.b[2], w.b[10]); knock(m, cv, l); m.erase("turn")

func _process(dt: float) -> void:
	var k := Engine.get_physics_interpolation_fraction(); var eye: Vector3 = main.car.cam.global_position; tick += 0
	for m in v:
		if not m.g.on: continue
		if m.fall:
			if m.fall.age < 14.1 or m.fall.still < 1: m.fall.draw(k)
			continue
		var d: float = m.at.distance_to(eye)
		if d < 260 and (d < 90 or (Engine.get_process_frames() + m.j) % 3 == 0): draw(m, k, dt * (1 if d < 90 else 3))

func draw(m: Dictionary, k: float, dt: float) -> void:   # legs, arms and head from a few swings
	var g: Dictionary = m.g; var at: Vector3 = m.old.lerp(m.at, k); var r: Dictionary = m.r; var sk: Skeleton3D = m.sk; var sp: float = absf(m.v); var walk := sp; var dir: Vector3 = g.dir
	if m.done > 0: walk = 1.0; dir = g.dir.cross(Vector3.UP) * (1 if int(g.s) % 2 else -1)
	var yaw: float = m.turn if m.has("turn") else atan2(-dir.x, -dir.z); m.face = lerp_angle(m.face, yaw, 1 - exp(-7 * dt)) if dt > 0 and m.get("seen", false) else yaw; m.seen = true
	var amp := clampf(walk / 1.2, 0, 1) * lerpf(1, 1.55, clampf((walk - 1.6) / 1.6, 0, 1)); m.am = lerpf(m.get("am", 0.0), amp, 1 - exp(-9 * dt)); amp = m.am
	m.ph = fmod(m.ph + dt * walk * TAU / lerpf(1.42, 2.5, clampf((walk - 1.5) / 1.7, 0, 1)) * (1 if m.v >= 0 else -1), TAU); m.up = lerpf(m.up, m.hand, 1 - exp(-7 * dt)); m.lk = lerpf(m.lk, m.look, 1 - exp(-6 * dt))
	var X := Vector3.RIGHT; var hip: Vector3 = r.pelvis[1].origin; var low := INF; var P := {}
	for s in 2:
		var L: String = ["L", "R"][s]; var q: float = m.ph + PI * s; var th: float = .04 + .43 * sin(q) * amp; var kn: float = .05 + amp * (.10 + .78 * pow(maxf(0, cos(q)), 1.4)); var T := Basis(X, th); var C := Basis(X, th - kn)
		var h: Vector3 = r["th" + L][1].origin; var kp: Vector3 = h + T * (r["ca" + L][1].origin - h); var fp: Vector3 = kp + C * (r["fo" + L][1].origin - r["ca" + L][1].origin); low = minf(low, fp.y - r["fo" + L][1].origin.y); P["th" + L] = [T, h]; P["ca" + L] = [C, kp]
	var lean := -.03 - .13 * clampf(amp - .9, 0, 1) - .0 * hip.y; var B := Basis(X, lean) * Basis(Vector3.UP, -.10 * sin(m.ph) * amp); var c0: Vector3 = r.chest[1].origin; var br := .004 * sin(m.ph + Time.get_ticks_msec() * .0021)
	P.pelvis = [Basis(Vector3.UP, .10 * sin(m.ph) * amp), hip]; P.chest = [B, hip + Basis(X, lean) * (c0 - hip) + Vector3.UP * br]; var hd: Vector3 = P.chest[1] + B * (r.head[1].origin - c0); P.head = [Basis(Vector3.UP, m.lk * .95) * Basis(X, -.05), hd]
	for s in 2:
		var L: String = ["L", "R"][s]; var sg := -1.0 if s == 0 else 1.0; var a: float = -.46 * sin(m.ph + PI * s) * amp; var up := maxf(0, m.up * sg); var bend: float = .16 + .35 * clampf(amp, 0, 1) + .75 * clampf(amp - 1, 0, 1)
		var U := B * Basis(Vector3.BACK, sg * (.04 + 1.25 * up)) * Basis(X, a * (1 - up) + .25 * up); var F := U * Basis(Vector3.BACK, sg * .95 * up) * Basis(X, bend * (1 - up)); var h: Vector3 = P.chest[1] + B * (r["ua" + L][1].origin - c0); P["ua" + L] = [U, h]; P["fa" + L] = [F, h + U * (r["fa" + L][1].origin - r["ua" + L][1].origin)]
	m.n.global_transform = Transform3D(Basis(Vector3.UP, m.face), at - Vector3.UP * low)
	for b in P: sk.set_bone_pose_position(r[b][0], P[b][1]); sk.set_bone_pose_rotation(r[b][0], (P[b][0] * r[b][1].basis).get_rotation_quaternion())
