extends Node3D
# Vehicles follow the two carriageways and are recycled around the player. Lanes are a suggestion: everyone looks for the best gap, squeezes through, overtakes and honks. Two-wheelers fall over when the player hits them, cars and three-wheelers go out of control and veer aside, buses and lorries only get a shove.
var main; var v := []; var rng := RandomNumberGenerator.new(); var tick := 0
# speed m/s, length, width, height, kind of driver
const KIND := {"auto": [12.0, 2.6, 1.35, 1.8, 1], "bauto": [12.0, 2.6, 1.35, 1.8, 1], "cbus": [14.0, 9.2, 2.5, 3.2, 3], "amb": [24.0, 5.3, 1.9, 2.4, 2], "gogo": [12.5, 2.9, 1.37, 1.85, 1], "erick": [7.5, 2.8, 1.1, 1.8, 1], "truck": [12.5, 8.6, 2.5, 3.0, 3], "tanker": [12.0, 8.8, 2.5, 3.4, 3], "container": [12.5, 8.8, 2.5, 3.9, 3], "bus": [14.5, 10.2, 2.5, 3.1, 3], "sedan": [18.5, 4.4, 1.8, 1.5, 2], "hatch": [17.5, 3.9, 1.75, 1.5, 2],
	"magic": [14.5, 3.8, 1.5, 1.9, 2], "van": [16.5, 5.1, 1.8, 2.1, 2], "pickup": [15.5, 4.7, 1.75, 1.9, 2], "bike": [17.0, 2.0, .8, 1.7, 0], "bike2": [15.0, 2.0, .8, 1.7, 0], "scooter": [14.0, 1.9, .8, 1.7, 0],
	"npc_indigo": [18.5, 4.2, 1.65, 1.55, 2], "npc_tiago": [17.5, 3.8, 1.68, 1.53, 2], "npc_maruti": [15.5, 3.4, 1.45, 1.42, 2], "npc_alto": [17.0, 3.6, 1.5, 1.52, 2], "npc_dmax": [17.5, 5.3, 1.88, 1.85, 2], "npc_xuv": [19.5, 4.05, 1.83, 1.66, 2], "npc_meteor": [17.0, 2.15, .85, 1.75, 0], "npc_speed400": [20.0, 2.1, .83, 1.75, 0], "npc_ntorq": [15.0, 1.9, .8, 1.75, 0]}   # npc_: what the player can choose, see tools/npc.py
const MASS := {"auto": 550.0, "bauto": 550.0, "gogo": 650.0, "erick": 480.0, "hatch": 950.0, "sedan": 1200.0, "magic": 1050.0, "van": 1600.0, "pickup": 1700.0, "amb": 2600.0, "truck": 14000.0, "tanker": 16000.0, "container": 16000.0, "bus": 11000.0, "cbus": 12500.0, "bike": 250.0, "bike2": 250.0, "scooter": 210.0, "npc_indigo": 1130.0, "npc_tiago": 1000.0, "npc_maruti": 650.0, "npc_alto": 740.0, "npc_dmax": 1950.0, "npc_xuv": 1200.0, "npc_meteor": 290.0, "npc_speed400": 280.0, "npc_ntorq": 215.0, "bikep": 140.0, "gogo1": 450.0, "gogo2": 450.0}   # kg, with the people in it; the last three are parked
const MIX := ["bike", "gogo", "npc_tiago", "bike2", "magic", "erick", "npc_indigo", "bauto", "npc_ntorq", "bauto", "truck", "npc_meteor", "gogo", "npc_xuv", "cbus", "npc_maruti", "npc_speed400", "gogo", "van", "erick", "magic", "scooter", "npc_alto", "gogo", "container", "bike", "sedan", "bauto", "bike2", "auto", "npc_dmax", "magic", "gogo", "cbus", "bus", "bauto", "tanker", "hatch", "bike", "tanker"]
const OWN := {"npc_indigo": [Color(.80, .81, .82), Color(.46, .47, .48), Color(.17, .014, .02)], "npc_tiago": [Color(.80, .81, .82), Color(.42, .02, .018), Color(.10, .11, .12)], "npc_maruti": [Color(.78, .78, .74), Color(.42, .018, .022), Color(.02, .06, .20)], "npc_alto": [Color(.020, .19, .43), Color(.80, .81, .82), Color(.40, .02, .02)],
	"npc_dmax": [Color(.030, .031, .034), Color(.80, .81, .82), Color(.28, .012, .014)], "npc_xuv": [Color(.80, .81, .82), Color(.34, .016, .02), Color(.55, .34, .03)], "npc_meteor": [Color(.026, .090, .215), Color(.016, .016, .018), Color(.33, .012, .015)], "npc_speed400": [Color(.50, .006, .012), Color(.018, .065, .20), Color(.02, .02, .022)], "npc_ntorq": [Color(.52, .010, .014), Color(.02, .07, .30), Color(.16, .17, .18)]}   # colours they are sold in
# how each kind drives: 0 two-wheelers, 1 three-wheelers, 2 cars, 3 heavy.  sideways m/s, space wanted on each side, how far past the left and the right lane, steps when looking for a gap, headway in seconds, acceleration
const WAY := [[2.6, .14, .9, 1.0, .6, .09, 4.5], [1.7, .20, .4, .6, .8, .18, 2.6], [1.9, .30, .1, .5, 1.1, .22, 3.4], [1.0, .40, 0.0, .2, 1.75, .30, 1.7]]
const TOOT := {"auto": "h_auto", "bauto": "h_auto", "cbus": "h_bus", "gogo": "h_auto", "erick": "h_erick", "truck": "h_truck", "tanker": "h_truck", "container": "h_truck", "bus": "h_bus", "bike": "h_bike", "bike2": "h_bike", "scooter": "h_bike", "npc_meteor": "h_bike", "npc_speed400": "h_bike", "npc_ntorq": "h_bike"}
const SEATS := {"auto": [Vector3(0, .36, -.06), [Vector3(-.34, .36, .84), Vector3(.34, .36, .84), Vector3(0, .36, .82)]], "bauto": [Vector3(0, .36, -.06), [Vector3(-.34, .36, .84), Vector3(.34, .36, .84), Vector3(0, .36, .82)]], "gogo": [Vector3(0, .385, -.24), [Vector3(-.37, .37, .90), Vector3(.38, .37, .90), Vector3(0, .37, .88)]],
	"magic": [Vector3(.34, .46, -1.0), [Vector3(-.36, .48, .30), Vector3(.36, .48, .30), Vector3(-.36, .48, 1.25), Vector3(0, .48, .28), Vector3(.36, .48, 1.25), Vector3(-.36, .46, -1.0), Vector3(0, .48, 1.27)]],
	"erick": [Vector3(0, .40, -.44), [Vector3(-.24, .40, 1.04), Vector3(.24, .40, 1.04), Vector3(.22, .40, -.02), Vector3(-.22, .40, -.02)]]}   # driver, passengers; the last two of the e-rickshaw look backwards
const SITS := ["m017", "f005", "m012", "f008", "m019", "m014"]; const DRVS := ["m012", "m014", "m017", "m019"]
const Tumble := preload("res://tumble.gd")
const WHO := {"bike": ["bike_m014", "bike_m017", "bike_m012", "bike_m019"], "scooter": ["scoot_m012", "scoot_f008", "scoot_m014"], "pill": ["pill_f005", "pill_m017", "pill_f008"], "npc_meteor": ["met_m017", "met_m014"], "npc_speed400": ["tri_m012", "tri_m014"], "npc_ntorq": ["nto_f008", "nto_m014"]}   # in people.glb and riders.glb
const HELM := [Color(.03, .03, .035), Color(.03, .03, .035), Color(.45, .05, .05), Color(.62, .63, .65), Color(.10, .20, .45)]
const MANY := 46
const AHEAD := 430.0; const BEHIND := 235.0; const GONE := 90.0   # everybody lives this close to the player; on the other carriageway they leave soon after passing
const NEVER := 1e9; const NEAR := 55.0
var amb := {}; var amb_in := 40.0; var sirens := {}; var gave := 0   # the ambulance that comes past now and then, and how many made way for it
var horns := []; var sounds := {}; var toots := 0; var hush := 12.0; var passed := 0   # passed: how often someone overtook the player
var me := {"b": null, "k": "", "s": 0.0, "off": 0.0, "fwd": 0.0, "want": 0.0, "v": 0.0, "len": 4.2, "wd": 1.66, "f": {}, "me": true}   # the player as the others see it

func _ready() -> void:
	rng.seed = 27; me.b = main.car
	for n in ["h_car", "h_long", "h_bike", "h_auto", "h_truck", "h_erick", "h_bus"]: sounds[n] = halves(load("res://assets/%s.wav" % n))
	sounds.siren = halves(load("res://assets/siren.wav"))
	for w in sounds.siren: w.loop_mode = AudioStreamWAV.LOOP_FORWARD; w.loop_begin = 0; w.loop_end = w.data.size() / 4
	sirens = {"l": AudioStreamPlayer.new(), "r": AudioStreamPlayer.new(), "b": null, "v": 0.0}; add_child(sirens.l); add_child(sirens.r); sirens.l.stream = sounds.siren[0]; sirens.r.stream = sounds.siren[1]
	for i in 8:
		var h := {"l": AudioStreamPlayer.new(), "r": AudioStreamPlayer.new(), "b": null, "v": 0.0}; add_child(h.l); add_child(h.r); horns.append(h)
	for i in MANY: var r := make(MIX[(i * 7) % MIX.size()], i); v.append(r); mood(r)
	amb = make("amb", 99); amb.way = [2.6, .16, .3, .9, .7, .13, 5.5]; amb.hot = true; amb.vm = 24.0; amb.b.visible = false; amb.b.collision_layer = 0; amb.k = ""; sirens.b = amb.b
	fill()

func make(k: String, i: int) -> Dictionary:   # one vehicle with its people
	var q: Array = KIND[k]; var w: Array = WAY[q[4]]
	var b := AnimatableBody3D.new(); b.sync_to_physics = false; b.collision_layer = 12; b.collision_mask = 0   # 8: what can block the view, see glass.gd
	var c := CollisionShape3D.new(); c.shape = BoxShape3D.new(); c.shape.size = Vector3(q[2], q[3], q[1]); c.position.y = q[3] / 2 + .1; b.add_child(c)
	var m: Node3D = main.models.get_node("bike" if k == "bike2" else k).duplicate(); m.transform = Transform3D(); b.add_child(m)
	var two: bool = q[4] == 0; var col: Color = main.PAINT[rng.randi() % main.PAINT.size()]
	if k == "bus": col = [Color(.10, .35, .62), Color(.75, .12, .1), Color(.1, .45, .3)][rng.randi() % 3]
	if k == "cbus": col = main.CITY[0]
	if k == "amb": col = Color(.95, .95, .94)
	if k == "truck": col = [Color(.85, .5, .08), Color(.6, .1, .08), Color(.12, .3, .5)][rng.randi() % 3]
	if k == "container": col = [Color(.62, .22, .10), Color(.15, .32, .50), Color(.55, .12, .10)][rng.randi() % 3]
	var oil: int = [0, 1, 0, 2][i % 4] if k == "tanker" else 0
	if k == "tanker": col = main.OIL[oil].linear_to_srgb()
	if k == "magic": col = main.MAGIC[rng.randi() % main.MAGIC.size()].linear_to_srgb()
	if k == "erick": col = main.ERICK[rng.randi() % 4]
	var livery: int = [0, 1, 0, 2, 1, 0, 1][rng.randi() % 7] if k == "gogo" else 0
	if k == "gogo": col = main.GOGO[livery]
	if two: col = [Color(.04, .04, .05), Color(.45, .04, .05), Color(.08, .14, .35), Color(.25, .26, .28), Color(.70, .71, .72), Color(.05, .20, .24)][rng.randi() % 6]
	if OWN.has(k): col = OWN[k][l_at.get(k + "c", 0) % 3].linear_to_srgb(); l_at[k + "c"] = l_at.get(k + "c", 0) + 1
	var ov := {"paint": main.car_paint(col.srgb_to_linear())}
	if k == "tanker": ov.tankskin = skins(oil)
	if livery: for q2 in ["gtrim", "gtop"]: ov[q2] = main.mats[q2 + str(livery)]
	if k == "cbus": var led: StandardMaterial3D = main.mats.busled.duplicate(); led.uv1_offset.y = (i % 7 + 1) / 8.0; ov.busled = led   # everyone goes somewhere else
	main.skin(m, ov); add_child(b); var far := MeshInstance3D.new(); far.mesh = main.baked("bikefar" if k == "bike2" else k + (str(livery) if livery else "") + "far"); far.visibility_range_begin = NEAR; b.add_child(far)   # one piece with still wheels in the distance: far fewer things to draw
	if far.mesh.get_meta("paint") >= 0: far.set_surface_override_material(far.mesh.get_meta("paint"), ov.paint)
	if k == "tanker":
		for j in far.mesh.get_surface_count(): if far.mesh.surface_get_material(j) == main.mats.tankskin: far.set_surface_override_material(j, ov.tankskin)
	for x in m.find_children("*", "MeshInstance3D", true, false): x.visibility_range_end = NEAR
	if q[4] == 3 and k != "cbus": main.fx_exhaust(b, Vector3(.9, .6, 4.4 if k == "truck" else 5.2))
	var r := {"b": b, "k": main.car.near_route if i % 5 < 3 else main.OPP[main.car.near_route], "t": k, "s": 0.0, "v": 0.0, "vm": q[0] * rng.randf_range(.85, 1.15), "len": q[1], "wd": q[2], "way": w, "kind": q[4],
		"n": i, "l0": 0.0, "lw": 7.0, "l1": 0.0, "lw1": 7.0, "p": 0.0, "tp": 0.0, "hp": 0.0, "lv": 0.0, "off": 0.0, "fwd": 0.0, "want": 0.0, "hot": q[4] in [0, 2] and rng.randf() < .55, "home": 0.0, "nb": [], "fl": -NEVER, "fr": NEVER, "gap": 999.0, "gv": 0.0,
		"out": false, "park": 0.0, "ang": 0.0, "pat": rng.randf_range(1, 4), "hn": 0, "ht": 0.0, "pit": rng.randf_range(.92, 1.09), "behind": false, "give": false, "w": m.find_children("*_w*", "MeshInstance3D", true, false), "wr": .30 if two else .25 if q[4] == 1 else .4, "rd": seat(b, k) if two else [], "drv": crew(b, k) if SEATS.has(k) else null, "f": {}}
	if OWN.has(k): r.wr = r.w[0].position.y
	b.set_meta("veh", r); return r

func skins(i: int) -> StandardMaterial3D:   # the tank in the colours of one of the oil companies
	if not main.mats.has("tankskin%d" % i): var m: StandardMaterial3D = main.mats.tankskin.duplicate(); m.uv1_offset.y = i * .3125; main.mats["tankskin%d" % i] = m
	return main.mats["tankskin%d" % i]

func halves(s: AudioStreamWAV) -> Array:   # the same sound for the left ear only and for the right ear only. With a volume for each, it comes from the right direction
	var out := []; var n := s.data.size() / 2
	for side in 2:
		var d := PackedByteArray(); d.resize(n * 4); var w := s.duplicate() as AudioStreamWAV
		for i in n: d[i * 4 + side * 2] = s.data[i * 2]; d[i * 4 + side * 2 + 1] = s.data[i * 2 + 1]
		w.stereo = true; w.data = d; out.append(w)
	return out

func place_horn(h: Dictionary) -> void:   # how loud in each ear
	var c: Camera3D = main.car.cam; var d: Vector3 = h.b.global_position - c.global_position; var far := maxf(d.length(), .1); var x := c.global_transform.basis.x.dot(d) / far * minf(1, far / 6)
	var g: float = minf(h.v + 5, h.v + 10 + linear_to_db(9.0 / maxf(far, 6.0))); h.l.volume_db = g + linear_to_db(sqrt(.5 - .42 * x)); h.r.volume_db = g + linear_to_db(sqrt(.5 + .42 * x))

func mood(r: Dictionary) -> void:   # where on the road it likes to be, 0 = left lane, 1 = right lane; nobody keeps to the middle of a lane
	match r.kind:
		0: r.hp = rng.randf_range(-.12, .9)
		1: r.hp = rng.randf_range(-.05, .7)
		2: r.hp = rng.randf_range(.3, 1.05)
		3: r.hp = [0.0, .06, .5, .55, 1.0][rng.randi() % 5]
	if r.t == "amb": r.hp = .86
	r.home = rng.randf_range(5, 18)

func seat(b: Node3D, k: String) -> Array:   # who rides
	var l := []
	for w in [k] if k == "scooter" or k.begins_with("npc_") else ["bike", "pill"] if k == "bike2" else ["bike"]:
		var n: String = WHO[w][l_at.get(w, 0) % WHO[w].size()]; l_at[w] = l_at.get(w, 0) + 1
		l.append(person(b, n, Transform3D(), {"helmet": main.mat(HELM[rng.randi() % HELM.size()].srgb_to_linear(), .22)}, l_at[w] / WHO[w].size() % 2))
	return l
var l_at := {}

func person(b: Node3D, n: String, x: Transform3D, ov: Dictionary, other: int, far := 0.0) -> Node3D:   # other: a different shirt
	var p: Node3D = main.people.get_node(n).duplicate(); p.transform = x; b.add_child(p); p.set_meta("woman", "_f" in n)
	if n.ends_with("m014") and other: ov.people = main.mats.people2
	if n.ends_with("m012") and other: ov.people = main.mats.people3
	main.skin(p, ov)
	for m in p.find_children("*", "MeshInstance3D", true, false) + ([p] if p is MeshInstance3D else []): m.visibility_range_end = far
	return p

func crew(b: Node3D, k: String) -> Dictionary:   # the driver of a three-wheeler and who is on board
	var n: String = DRVS[l_at.get("d", 0) % DRVS.size()]; l_at.d = l_at.get("d", 0) + 1; var at: Vector3 = SEATS[k][0]; var d := person(b, "drv_" + n, Transform3D(Basis(), at), {}, l_at.d / DRVS.size() % 2, 170)
	var free: Array = range(SEATS[k][1].size()); var many: int = [0, 1, 2, 2, 3, 3, 4][rng.randi() % 7] + (2 if k == "magic" else 0)
	for j in mini(many, free.size()):
		var i: int = free.pop_at(rng.randi() % free.size()) if k == "erick" else free.pop_front(); var w: String = SITS[l_at.get("p", 0) % SITS.size()]; l_at.p = l_at.get("p", 0) + 1
		person(b, "sit_" + w, Transform3D(Basis(Vector3.UP, (PI if i > 1 and k == "erick" else 0.0) + rng.randf_range(-.12, .12)), SEATS[k][1][i]), {}, l_at.p / SITS.size() % 2, 110)
	var sk: Skeleton3D = d.find_children("*", "Skeleton3D", true, false)[0]; var h := sk.find_bone("head"); return {"sk": sk, "head": h, "rest": sk.get_bone_global_rest(h), "next": rng.randf_range(2, 14), "t": 99.0, "side": 1.0}

func measure(r: Dictionary, k: float) -> void:   # where the lanes run here and 35 m ahead; k: how much of the way to go there at once
	var a: float = main.lane(r.k, r.s, 0); var b: float = main.lane(r.k, r.s + 35, 0)
	r.l0 = lerpf(r.l0, a, k); r.lw = lerpf(r.lw, maxf(1, main.lane(r.k, r.s, 2) - a), k); r.l1 = b; r.lw1 = maxf(1, main.lane(r.k, r.s + 35, 2) - b)

func put(r: Dictionary) -> void:
	r.off = r.l0 + r.lw * r.p; r.fwd = r.l1 + r.lw1 * r.p   # now, and a little further on
	var i := int(r.s / main.step); var turn: float = r.lv / maxf(r.v, 3) * r.len * .35; var a: Vector3 = main.at(r.k, r.s - r.len * .35, r.off - turn); var b: Vector3 = main.at(r.k, r.s + r.len * .35, r.off + turn)
	if a.distance_squared_to(b) < .5: b = a + main.dir_at(r.k, i)
	r.b.global_transform = Transform3D(Basis.looking_at(b - a, Vector3.UP) * Basis(Vector3.BACK, r.lv * (-.085 if r.kind == 0 else .022)), (a + b) / 2)   # two-wheelers lean into it, the rest sways out

func fill() -> void:   # everybody spread out around the player
	look(); var c: Node3D = main.car; var done := []
	for r in v:
		get_up(r)
		if r.k != c.near_route and r.k != main.OPP[c.near_route]: r.k = c.near_route if r.n % 5 < 3 else main.OPP[c.near_route]
		var n: float = main.routes[r.k].size() * main.step; var at: float = c.along(r.k)[0]; var here: bool = r.k == c.near_route
		for tr in 30:
			var d := rng.randf_range(-BEHIND + 30, AHEAD - 20) if here else rng.randf_range(-AHEAD + 20, GONE - 10); r.s = at + d
			if r.s < 12 or r.s > n - 60 or here and absf(d) < 16 + r.len: continue
			if done.all(func(o): return o.k != r.k or absf(o.s - r.s) > 3 + (o.len + r.len) / 2): break
		done.append(r); r.s = clampf(r.s, 12, n - 60); r.v = r.vm * .9; r.p = r.hp; r.tp = r.hp; r.lv = 0.0; r.nb = []; r.gap = 999.0; r.out = false; r.park = 0.0; r.behind = false; r.fl = -NEVER; r.fr = NEVER; measure(r, 1); put(r); r.want = r.off; r.b.reset_physics_interpolation()

func arrive() -> void:   # the player was put down somewhere: nearby they make room, further away everything is new
	var k: String = main.car.near_route; var near_ := v.filter(func(r): return r.k == k and absf(r.s - main.car.along(k)[0]) < 400).size()
	if near_ < v.size() / 3: fill()
	else: clear_near(main.car.global_position)

func clear_near(p: Vector3) -> void:
	look()
	for r in v:
		if r.b.global_position.distance_to(p) < 30: get_up(r); r.s = fposmod(r.s + 200, main.routes[r.k].size() * main.step - 20); r.nb = []; measure(r, 1); put(r); r.b.reset_physics_interpolation()

func toot(r: Dictionary, n := 1, long := false, again := false) -> void:   # n short ones, or a long one; between two honks there is a pause for everybody
	var far: float = r.b.global_position.distance_to(main.car.global_position)
	if far > 90 or not main.car.started or (hush > 0 and not again): return
	if not again: hush = rng.randf_range(14, 32)
	var h = null
	for q in horns:
		if q.b == r.b and q.l.playing: return
		if not q.l.playing: h = q
	if h == null: return
	var k: String = TOOT.get(r.t, "h_long" if long else "h_car"); h.b = r.b; h.v = -26.0 + main.car.LOUD + (2 if r.kind == 3 else 0); toots += 1
	var to: Vector3 = (main.car.global_position - r.b.global_position) / maxf(far, 1); var close_in: float = (-r.b.global_transform.basis.z * r.v).dot(to) + (-main.car.global_transform.basis.z * main.car.speed).dot(-to); var tone: float = r.pit * 343 / (343 - clampf(close_in, -60, 60))   # higher when it comes nearer
	place_horn(h); h.l.stream = sounds[k][0]; h.r.stream = sounds[k][1]
	for p in [h.l, h.r]: p.pitch_scale = tone; p.play()
	r.hn = 0 if k in ["h_bus", "h_truck", "h_long"] else n - 1; r.ht = sounds[k][0].get_length() / r.pit + rng.randf_range(.05, .12)

func bump(b: Node3D, cv: Vector3, go: Vector3, close: float, side: bool, m: float) -> void:   # the player, of mass m, ran into it at speed cv and goes on at speed go; close: how fast they met; side: only brushed its flank
	var r: Dictionary = b.get_meta("veh")
	if main.testing and r.k: print("BUMP into %s: %.1f m ahead, %.1f to the right, its speed %.1f, sideways %.1f, want %.1f, ours %.1f in lane %d, at station %.1f" % [r.t, r.s - me.s, r.off - me.off, r.v, r.lv, r.want - me.off, me.v, main.car.lane, main.sta_of(r.k, r.s)])
	if r.rd.is_empty(): veer(r, m, cv, go, close, side, main.car.global_position)
	elif r.f.is_empty():
		fall(r, cv, m); var j := 0
		for p in r.rd: main.bang.cry(p.get_meta("woman"), clampf(close / 9, .1, 1), j * rng.randf_range(.14, .28)); j += 1

func verge(r: Dictionary) -> Vector2: return Vector2(-2.4, 2.4) if r.k == "" else Vector2(r.l0 - 3.1 + r.wd / 2, r.l0 + r.lw + 2.1 - r.wd / 2)   # how far to the left and right it can get

func kick(m: float, other: float, close: float) -> float: return 1.3 * close * m / (m + other)   # how much speed the other one picks up: momentum, mass times speed, shared between the two

func veer(r: Dictionary, m: float, cv: Vector3, go: Vector3, close: float, side: bool, from: Vector3) -> void:   # hit by something of mass m at from: shoved on, out of control and off to one side, the more the heavier and faster that was
	var x: Transform3D = r.b.global_transform; var d := Vector3(-x.basis.z.x, 0, -x.basis.z.z).normalized(); var right := d.cross(Vector3.UP); var a := right.dot(x.origin - from); var way_: float = r.d if r.k == "" else 1
	var dv := kick(m, MASS[r.t], close); var hard := clampf(dv / 12, .04, 1); var front := cv.dot(d) < -1 and not side
	if r.ang < 90: r.ang = 99.0   # furious
	if r.kind == 3 or dv < .7 and not r.f:   # far too heavy for that, or just a tap: holds its line
		if side: r.lv = clampf(r.lv + .3 * signf(a) * way_, -.5, .5)
		elif front: r.v *= .3
		else: r.v = maxf(r.v, minf(go.dot(d) + .5, r.v + minf(dv, maxf(0, r.gap - 2))))
		return
	var ahead: float = r.v if side else maxf(r.v - dv, -6) if front else maxf(r.v + dv, go.dot(d) + 1)
	if r.f: r.f.v += d * maxf(0, minf(ahead, 32) - r.f.v.dot(d)); r.f.t = minf(r.f.t, .3); r.f.hard = maxf(r.f.hard, hard); return   # once more
	var lim := verge(r); var off: float = r.off * way_; var s := signf(a) if absf(a) > .45 or side else -1.0 if off < (lim.x + lim.y) / 2 else 1.0
	if not side and (lim.y - off if s > 0 else off - lim.x) < 1.0: s = -s   # no room there
	r.park = 0.0; r.f = {"car": true, "v": d * minf(ahead, 32) + right * s * maxf(minf(dv, 2.5) if side else .3, 3.5 * hard), "yaw": atan2(x.basis.z.x, x.basis.z.z), "spin": -s * 1.6 * hard, "side": s, "hard": hard, "up": x.basis.y, "roll": 0.0, "t": 0.0, "who": []}

func skid(r: Dictionary, dt: float, d: Vector3, off: float) -> bool:   # out of control. d: where the road leads, off: how far to the right of its line.  true: the driver has caught it again
	var f: Dictionary = r.f; var b: AnimatableBody3D = r.b; var right := d.cross(Vector3.UP); var lim := verge(r); f.t += dt
	var e := wrapf(f.yaw - atan2(-d.x, -d.z), -PI, PI); var wild: bool = f.t < .35 + 1.15 * f.hard; var aim: float = -f.side * (.03 + .62 * f.hard) if wild else 0.0   # e, aim: turned to the left of the road
	if wild and off < lim.x + .3: aim = minf(aim, -.10)
	elif wild and off > lim.y - .3: aim = maxf(aim, .10)
	f.spin += ((aim - e) * (11.0 if wild else 16.0) - f.spin * (1.8 if wild else 6.5)) * dt; f.yaw += f.spin * dt   # the tail swings, then it settles
	var ahead := move_toward(f.v.dot(d), maxf(4.0, r.vm * lerpf(.9, .4, f.hard)), (2 + 3 * f.hard if wild else 2.5) * dt); var out := lerpf(f.v.dot(right), -sin(e) * maxf(ahead, 0), 1 - exp(-2.6 * dt))
	if off < lim.x and out < 0 or off > lim.y and out > 0: out *= exp(-12 * dt)
	var v := d * ahead + right * out; var p := b.global_position; var space := b.get_world_3d().direct_space_state; var q := PhysicsShapeQueryParameters3D.new(); var box := BoxShape3D.new(); box.size = Vector3(r.wd, .8, r.len)
	q.shape = box; q.transform = Transform3D(Basis(Vector3.UP, f.yaw), p + v * dt + Vector3.UP * .95); q.collision_mask = 1 | 2 | 4; q.exclude = [b.get_rid()]; var h := space.get_rest_info(q)
	if h:   # into a wall, the player or the next one
		var n := Vector3(h.normal.x, 0, h.normal.z); var o = instance_from_id(h.collider_id)
		if n.length() > .5 and o:
			n = n.normalized(); var w: Dictionary = o.get_meta("veh", {}); var c: Node3D = main.car; var ov := Vector3.ZERO
			if o == c: ov = Vector3(-sin(c.yaw), 0, -cos(c.yaw)) * c.speed
			elif w: ov = w.f.v if w.f else -o.global_transform.basis.z * w.v
			if n.dot(p - o.global_position) < 0 and (w or o == c): n = -n
			var into := (ov - v).dot(n)
			if into > 0:
				var was := v; v += n * into * (1.0 if o == c else 1.15)
				if o != c and into > 1.5: main.bang.hit(MASS[r.t], MASS[w.t] if w else INF, into, "bike" if w and w.rd else "car" if w else "wall", p, was.length())
				if w and into > 2.5 and w.f.is_empty():   # and that one loses control too
					if w.rd: fall(w, was, MASS[r.t])
					else: veer(w, MASS[r.t], was, was * .5, into, absf(was.normalized().dot(n)) < .5, p)
				elif not w and o.has_method("shape_find_owner"): main.shove.hit(o.shape_owner_get_owner(o.shape_find_owner(h.shape)), MASS[r.t], -n, into, h.point)
			p += n * .5 * dt
	f.v = v; p += v * dt; var g := space.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3.UP * 1.1, p + Vector3.DOWN * 4, 1)); var k := 1 - exp(-14 * dt)
	if not g or g.position.y < p.y - .45: p -= right * v.dot(right) * dt; f.v = d * v.dot(d)   # the edge of a ramp
	elif g.normal.y > .8: p.y = lerpf(p.y, g.position.y, 1 - exp(-25 * dt)); f.up = f.up.lerp(g.normal, k).normalized()
	f.roll = lerpf(f.roll, clampf(-f.spin * v.length() * .010, -.10, .10), k); var fw := Vector3(-sin(f.yaw), 0, -cos(f.yaw))
	b.global_transform = Transform3D(Basis.looking_at(fw - f.up * fw.dot(f.up), f.up) * Basis(Vector3.BACK, f.roll), p); r.v = maxf(0, v.dot(d))
	for w in r.w: w.rotate_object_local(Vector3.RIGHT, -r.v * dt / (.25 if r.kind == 1 else .4))
	return not wild and absf(e) < .035 and absf(f.spin) < .12 and absf(v.dot(right)) < .5 or f.t > 6

func lurch(r: Dictionary, dt: float) -> bool:   # the same on the highway.  true: still going on
	var d: Vector3 = main.dir_at(r.k, int(r.s / main.step)); d.y = 0; d = d.normalized(); var to: Vector3 = r.b.global_position - main.at(r.k, r.s); r.s += to.dot(d); r.off = to.dot(d.cross(Vector3.UP)); measure(r, .35)
	var done := skid(r, dt, d, r.off); r.want = r.off + r.f.v.dot(d.cross(Vector3.UP)) * .8; r.fwd = r.off
	if not done: return true
	get_up(r); measure(r, 1); r.p = (r.off - r.l0) / r.lw; r.tp = r.p; r.lv = 0.0; r.out = true; r.gap = 999.0; think(r); return false

func fall(r: Dictionary, cv: Vector3, mass := 1100.0) -> void:
	var b: Node3D = r.b; var c: Node3D = main.car; var x := b.global_transform; var bv: Vector3 = -x.basis.z * r.v; var dt := 1.0 / Engine.physics_ticks_per_second
	var push := (cv - bv).limit_length(15) * minf(1.1, kick(mass, MASS[r.t], .94)); var away := signf((c.global_transform.affine_inverse() * x.origin).x); away = 1.0 if away == 0 else away; var out: Vector3 = c.global_transform.basis.x * away
	var hard := clampf(push.length() / 8, 0, 1); b.collision_layer = 0
	r.f = {"v": bv + push * .80 + out * (.5 + 1.6 * hard), "yaw": atan2(x.basis.z.x, x.basis.z.z), "spin": randf_range(.4, 1.6) * hard * (1 if randf() < .5 else -1), "tilt": .08, "tv": 1.0 + 1.6 * hard, "side": 1.0 if out.dot(x.basis.x) < 0 else -1.0, "t": 0.0, "who": [], "at": x.origin, "vy": 0.0, "over": false}
	for p in r.rd:
		var m := Tumble.new(); m.start(p, self, bv + push * .72 + out * (.3 + 1.3 * hard) + Vector3.UP * (.4 + 2.2 * hard), bv + push * .30 + out * (1.0 + 1.2 * hard) + Vector3.UP * (.2 + 1.2 * hard), away, dt); r.f.who.append(m)

func trip() -> void:   # for tests
	var n = null; var c: Node3D = main.car
	for r in v:
		if r.rd and r.f.is_empty() and (n == null or r.b.global_position.distance_to(c.global_position) < n.b.global_position.distance_to(c.global_position)): n = r
	if n: n.k = c.near_route; n.s = c.along(n.k)[0] + 9.0; n.p = clampf((me.off - main.lane(n.k, n.s, 0)) / maxf(1, main.lane(n.k, n.s, 2) - main.lane(n.k, n.s, 0)), 0, 1); n.lv = 0.0; measure(n, 1); put(n); bump(n.b, -n.b.global_transform.basis.z * (n.v + 6), Vector3.ZERO, 6, false, 1100)

func get_up(r: Dictionary) -> void:
	if r.f.is_empty(): return
	for m in r.f.who: m.back()
	if r.f.get("over", false): r.b.visible = true
	r.f = {}; r.b.collision_layer = 12

func slide(r: Dictionary, dt: float) -> void:   # a fallen two-wheeler and its people
	var f: Dictionary = r.f; var b: Node3D = r.b; var c: Node3D = main.car; f.t += dt
	var cv: Vector3 = Vector3(-sin(c.yaw), 0, -cos(c.yaw)) * c.speed
	for m in f.who:
		if m.age < 14 or m.node.global_position.distance_to(c.global_position) < 6:
			if m.step(dt, c, cv): splash(m.p[0], .8)
	if f.over: plunge(r, dt); return
	f.tv += 9.0 * dt; f.tilt += f.tv * dt
	if f.tilt > 1.24: f.tilt = 1.24; f.tv *= -.22
	var v: Vector3 = f.v; v = v.move_toward(Vector3.ZERO, (6.5 if f.tilt > 1.0 else 1.5) * dt); f.spin = move_toward(f.spin, 0, 1.1 * dt); f.yaw += f.spin * dt * minf(1, v.length())
	var p: Vector3 = f.at; var l: Vector3 = c.global_transform.affine_inverse() * p
	if absf(l.x) < c.half.x + .45 and absf(l.z) < c.half.y + .53 and f.t > .1:   # pushed along or aside by the car
		var a := signf(l.x) if l.x != 0 else 1.0; v = v.lerp(cv * 1.02 + c.global_transform.basis.x * a * 2.0, .5); p += c.global_transform.basis.x * a * dt * 1.5
	var d := Vector3.ZERO; var right := Vector3.ZERO
	if r.k != "": d = main.dir_at(r.k, int(r.s / main.step)); right = d.cross(Vector3.UP).normalized()
	var aside := v.dot(right); var to := p + v * dt
	if absf(aside) > 1.2:   # a railing with nothing but the river behind it: over it goes
		var e := p + right * signf(aside) * 1.25; var g := ground(e, 1.4, 60)
		if not g or g.position.y < WATER: f.over = true; f.vy = 4.3; f.v = v + right * (signf(aside) * maxf(0, 2.7 - absf(aside))); r.off = 99.0; r.want = 99.0; r.fwd = 99.0; return
	if v.length() > .05:
		var h := ground(p + Vector3.UP * .4, 0, 0, v * dt + v.normalized() * .7)
		if h and absf(h.normal.y) < .6: v = v.bounce(Vector3(h.normal.x, 0, h.normal.z).normalized()) * .3; to = p
	var g := ground(to, .9, 60)
	for o in [.15, -.15]: if not g or g.position.y < to.y - .5: var g2 := ground(to + right * o, .9, 60); g = g2 if g2 and (not g or g2.position.y > g.position.y) else g   # not through the joint between road and kerb
	var n := Vector3.UP
	if not g or g.position.y < to.y - 2.5 and f.vy == 0: to = p; v = Vector3.ZERO; f.vy = 0.0   # the edge of a flyover: lies against the railing
	elif g.position.y < to.y - .06: f.vy -= 9.8 * dt; to.y = maxf(g.position.y, to.y + f.vy * dt)
	else: to.y = g.position.y; f.vy = 0.0
	if g and g.normal.y > .6: n = g.normal
	f.v = v; f.at = to; lay(r, n, f.tilt * f.side)
	if r.k != "": r.v = maxf(0, v.dot(d)); r.s += v.dot(d) * dt; r.off += v.dot(right) * dt; r.want = r.off; r.fwd = r.off

const WATER := -8.0   # the Brahmaputra
func ground(p: Vector3, up: float, down: float, along := Vector3.ZERO) -> Dictionary: return main.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3.UP * up, p + along + Vector3.DOWN * down, 1))

func lay(r: Dictionary, n: Vector3, tilt: float) -> void:   # n: the slope it lies on
	var fw := Vector3(-sin(r.f.yaw), 0, -cos(r.f.yaw)); r.b.global_transform = Transform3D(Basis.looking_at(fw - n * fw.dot(n), n) * Basis(Vector3.BACK, tilt), r.f.at + n * .035 * minf(absf(tilt), 1.24))

func plunge(r: Dictionary, dt: float) -> void:   # over the railing of the bridge, down into the river
	var f: Dictionary = r.f
	if f.at.y < WATER - 2.5: r.b.visible = false; return
	if f.at.y > WATER:
		f.vy -= 9.8 * dt; f.tilt += 3.2 * dt; f.yaw += f.spin * dt; f.at += (f.v + Vector3.UP * f.vy) * dt
		if f.at.y <= WATER: f.vy = -1.3; f.v *= .1; splash(f.at, 1.0)
	else: f.at += (f.v + Vector3.UP * f.vy) * dt   # goes under
	lay(r, Vector3.UP, f.tilt * f.side)

var spray: CPUParticles3D; var wet := 0
func splash(at: Vector3, big: float) -> void:
	wet += 1; main.bang.splash(at)
	if not spray: spray = main.puff(Color(.93, .96, .97, .75), 26, 1.5, .7, 3.4); spray.one_shot = true; spray.explosiveness = .9; spray.direction = Vector3.UP; spray.spread = 28; spray.initial_velocity_min = 3; spray.initial_velocity_max = 9; add_child(spray)
	spray.global_position = Vector3(at.x, WATER + .2, at.z); spray.scale = Vector3.ONE * big; spray.restart(); spray.emitting = true

func _process(dt_: float) -> void:
	var duck := 0.0; hush -= dt_
	for h in horns:
		if h.b and h.l.playing: place_horn(h); duck = maxf(duck, 2.5 if h.b.global_position.distance_to(main.car.global_position) < 35 else 0.0)
	main.car.duck = duck
	if amb.k != "":   # siren and lights
		place_horn(sirens); var d: Vector3 = main.car.global_position - amb.b.global_position; d /= maxf(d.length(), 1); var close_in: float = (-amb.b.global_transform.basis.z * amb.v).dot(d) + (-main.car.global_transform.basis.z * main.car.speed).dot(-d); var t := Time.get_ticks_msec() * .001
		for p in [sirens.l, sirens.r]: p.pitch_scale = 343 / (343 - clampf(close_in, -60, 60))
		var a := fmod(t * 1.7, 1.0); main.mats.sirenr.emission_energy_multiplier = 7.0 if a < .5 and fmod(a, .17) < .10 else .1; main.mats.sirenb.emission_energy_multiplier = 7.0 if a >= .5 and fmod(a, .17) < .10 else .1
	var k := Engine.get_physics_interpolation_fraction()
	for r in v:
		if not r.f.is_empty():
			for m in r.f.who:
				if m.age < 14.1 or m.still < 1: m.draw(k)

func berth(o: Dictionary) -> float:   # everyone keeps clear of a fallen bike at first, then squeezes past
	return clampf(.6 - (o.f.t - 7) * .15, -.3, .6)

func clear_beside(k: String, s: float, off: float) -> bool:
	if k == me.k: s = me.s
	for r in v + main.roadside.still[k] + main.walkers.on[k]:
		if r.k == k and minf(absf(r.off - off), absf(r.want - off)) < .85 + r.wd / 2 + .3 and r.s > s - 9 - r.len / 2 - maxf(0, r.v - me.v) * 2.2 and r.s < s + 7 + r.len / 2: return false
	return true

func gap_ahead(k: String, s: float, off: float, fwd := 1e9) -> float:
	var g := 999.0
	if k == me.k: s = me.s
	for r in main.roadside.still[k]:   # parked: compare with where the lane will be over there
		if r.s > s and absf(r.off - lerpf(off, off if fwd > 1e8 else fwd, clampf((r.s - s) / 35, 0, 1))) < .85 + r.wd / 2 + .15: g = minf(g, r.s - s - r.len / 2)
	for r in v + main.walkers.on[k]:
		if r.k != k or r.s < s: continue
		var side: float = absf(r.off - off); var need: float = .85 + r.wd / 2 + (.25 if r.f.is_empty() else .3 + berth(r))
		if side < need or r.s - s > 2.3 + r.len / 2 and (absf(r.want - off) < need or absf(r.fwd - fwd) < need): g = minf(g, r.s - s - r.len / 2)   # those right alongside only count when they are really in the way
	return g

func clash() -> int:   # for tests: pairs of vehicles that overlap
	var n := 0
	for i in v.size():
		for j in range(i + 1, v.size()):
			var a: Dictionary = v[i]; var b: Dictionary = v[j]
			if a.k == b.k and a.f.is_empty() and b.f.is_empty() and absf(a.s - b.s) < (a.len + b.len) / 2 - .15 and absf(a.off - b.off) < (a.wd + b.wd) / 2 - .1: n += 1
	return n

func look() -> void:   # where the player is, in terms of the road
	var c: Node3D = main.car; me.len = c.long_ * 2; me.wd = c.shape.shape.size.x; var k: String = c.near_route; var a: float = c.along(k)[0]; var d: Vector3 = main.dir_at(k, int(a / main.step)); var p: Vector3 = main.at(k, a); var rel: Vector3 = c.global_position - p; var fw := Vector3(-sin(c.yaw), 0, -cos(c.yaw))
	me.k = k if absf(rel.y) < 3 else ""; me.s = a + rel.dot(d); me.off = rel.dot(d.cross(Vector3.UP).normalized()); me.v = c.speed * fw.dot(d); me.want = me.off + c.speed * fw.dot(d.cross(Vector3.UP).normalized()) * .8; me.fwd = me.off

func think(r: Dictionary) -> void:   # a few times a second: who is around, is there a better gap, and is it time to honk
	var nb := []; r.nb = nb
	var at: float = r.s; var key: String = r.k
	for o in v:
		var d: float = o.s - at
		if d < 80 and d > -50 and o.k == key and o != r: nb.append(o)
	if absf(r.s - me.s) < 250:
		for o in main.roadside.still[r.k]:
			var d: float = o.s - r.s
			if d < 50 and d > -9: nb.append(o)
	if me.k == r.k and absf(me.s - r.s) < 90: nb.append(me)
	for o in main.walkers.on[r.k]:
		var d: float = o.s - r.s
		if d < 60 and d > -4: nb.append(o)
	var l: float = r.l0; var w: float = r.lw; var lo: float = l - r.way[2]; var hi: float = l + w + r.way[3]; var home: float = clampf(l + w * r.hp, lo, hi); var vm := top(r); var cl: float = r.way[1]
	if r.park > 0: r.tp = -r.way[2] / w; r.want = lo; return
	var held := false; var pull := .28
	r.give = amb.k == key and r.t != "amb" and at > amb.s - 4 and at < amb.s + 105 and r.kind + r.len * 10 > 0 and int(r.pit * 1000) % 5 > 0   # siren behind: most of them move over to the left a bit
	if r.give:
		gave += 0 if r.get("gv0", false) else 1; home = clampf(minf(home, l + .12 * w) - .4 * float(r.kind < 3), lo, hi); pull = 1.15; vm *= .85
	r.gv0 = r.give; var busy: bool = absf(home - r.off) > .7 or absf(r.want - r.off) > .4
	if not busy:   # all clear? then there is nothing to decide
		for o in nb:
			var d: float = o.s - at
			if d > 0 and d < 18 + r.v * 2.6 and (absf(o.off - r.off) < (o.wd + r.wd) / 2 + cl or absf(o.want - r.off) < (o.wd + r.wd) / 2): busy = true; break
	if busy:
		var best := -NEVER; var here := -NEVER; var pick: float = r.off; var x := lo; var n := int((hi - lo) / r.way[4]) + 1
		for i in range(-2, n + 1):   # stay, carry on, or one of the places across the road
			x = r.off if i == -2 else clampf(r.want, lo, hi) if i == -1 else minf(hi, lo + i * r.way[4])
			var g := 90.0; var gv := vm; var ok := true
			for o in nb:
				var d: float = o.s - r.s; var ext: float = (o.len + r.len) / 2; var need: float = (o.wd + r.wd) / 2 + cl + (0.0 if o.f.is_empty() else berth(o)); var side: float = absf(o.off - x); var hit: bool = side < need or absf(o.want - x) < need and absf(d) < ext + 25
				if d < -ext:   # someone coming up from behind: cut in anyway unless it is really close
					if i > -2 and hit and side < absf(o.off - r.off) + .1 and -d - ext < 1.0 + maxf(0, o.v - r.v) * (1.1 if o.has("me") else .8): ok = false; break
				elif d < ext + .8:   # alongside
					if i > -2 and (hit or (o.off - r.off) * (o.off - x) < 0): ok = false; break
				elif hit and d - ext < g: g = d - ext; gv = o.v
			if not ok: continue
			var f: float = vm if g > 85 else minf(vm, gv + maxf(-4, g - 3 - r.v * r.way[5]) * .22); var q := f - absf(x - r.off) * .30 - absf(x - home) * (.55 if r.kind == 3 and not r.give else pull) - (.6 if x < l - .5 or x > l + w + .6 else 0.0)
			if i == -2: here = q; held = f < vm * .8
			if q > best + (.9 if i > -1 else -.05): best = q; pick = x
		if best > here + .5 or absf(r.want - r.off) < .3: r.tp = (pick - l) / w
	r.want = l + w * r.tp
	r.fl = -NEVER; r.fr = NEVER   # how far it may go sideways before touching someone
	for o in nb:
		if absf(o.s - r.s) < (o.len + r.len) / 2 + .5 + absf(o.v - r.v) * .4:
			var need: float = (o.wd + r.wd) / 2 + cl * .7
			if o.off < r.off: r.fl = maxf(r.fl, o.off + need)
			else: r.fr = minf(r.fr, o.off - need)
	# temper
	var close: bool = me.k == r.k and me.s > r.s and me.s - r.s < 22 + r.v * .6; var now := close and absf(me.off - r.off) < 2.2
	r.ang = r.ang + (.45 if now else .25) if held else maxf(0, r.ang - .15)
	if r.ang > r.pat or (now and r.v > me.v + 3 and rng.randf() < .35) or rng.randf() < .004:
		toot(r, 2 if rng.randf() < .3 else 1, rng.randf() < .08); r.ang = 0.0; r.pat = rng.randf_range(1.2, 6)
	if r.kind == 1 and w > 3.0 and rng.randf() < .0016: r.park = rng.randf_range(5, 11)   # someone wants to get in, right here

func ambulance(dt: float, ps: Dictionary) -> void:   # comes from behind or on the other side every now and then
	if amb.k != "":
		return
	if amb.b.visible: v.erase(amb); amb.b.visible = false; amb.b.collision_layer = 0; sirens.l.stop(); sirens.r.stop(); amb_in = rng.randf_range(75, 170)
	amb_in -= dt if main.car.started else 0.0
	if amb_in > 0 or me.k == "": return
	var k: String = me.k if rng.randf() < .7 else main.OPP[me.k]; var t: float = ps[k] - (rng.randf_range(170, 210) if k == me.k else 330.0); amb_in = 2.0
	if t < 20 or t > main.routes[k].size() * main.step - 500 or v.any(func(o): return o.k == k and absf(o.s - t) < 11): return
	amb.k = k; amb.s = t; amb.v = 20.0; amb.hp = .86; amb.p = .86; amb.tp = .86; amb.lv = 0.0; amb.nb = []; amb.gap = 999.0; amb.gv = 0.0; amb.out = false; amb.park = 0.0; amb.behind = false; amb.fl = -NEVER; amb.fr = NEVER; amb.home = 9.0; measure(amb, 1); put(amb); amb.want = amb.off
	v.append(amb); amb.b.visible = true; amb.b.collision_layer = 12; amb.b.reset_physics_interpolation(); sirens.v = -29.0 + main.car.LOUD; place_horn(sirens); sirens.l.play(); sirens.r.play()

func merging(r: Dictionary) -> bool:   # is someone in the way where the ramp comes up to the highway?
	var l: Dictionary = main.links[r.k]; var d: float = l.s - r.s
	if r.k != "west" or d < 0 or d > 60: return false
	for o in v + [me]:
		if o.k == l.b and o.s > l.t - d - 22 and o.s < l.t - d + 9 and o.off < main.lane(l.b, l.t, 0) + 1.9: return true
	return false

func change(r: Dictionary) -> void:   # from the ramp onto the highway; and some of those on the left of the highway take the slip road to AT Road
	var l: Dictionary = main.links[r.k]; var x: float = r.off
	if r.k == "south":
		x -= main.lane("south", l.s, 0)
		if (r.n * 7 + int(r.s) + tick / 60) % 5 > 2 or absf(x) > 1.4 or r.kind == 3 and r.t != "cbus": return
	else: x += main.lane(l.b, l.t, 0)
	r.s = l.t + r.s - l.s; r.k = l.b; measure(r, 1); r.p = (x - r.l0) / r.lw; r.tp = r.hp; r.out = true; r.off = x; r.want = x; r.nb = []; r.fl = -NEVER; r.fr = NEVER; r.behind = false

func top(r: Dictionary) -> float:   # those in a hurry will not stay behind the player
	return clampf(me.v + 5, r.vm, 30) if r.hot and me.k == r.k and r.s < me.s + 25 and r.s > me.s - 260 and me.v > 4 else r.vm

func _physics_process(tick_: float) -> void:
	var c: Node3D = main.car
	if c.held: return
	look(); var ps := {}; var twin: String = main.OPP[c.near_route]; tick += 1
	for k in main.WAYS: ps[k] = c.along(k)[0]
	ambulance(tick_, ps)
	for j in v.size():
		var r: Dictionary = v[j]; var dt := tick_; var away: float = absf(r.s - ps[r.k])
		if r.hn > 0:
			r.ht -= dt
			if r.ht <= 0: toot(r, r.hn, false, true)
		if r.f.has("car"):
			if lurch(r, dt): continue
		elif not r.f.is_empty():
			slide(r, dt)
			if absf(r.s - ps[r.k]) < 90 and (r.f.t < 25 or main.car.cam.is_position_in_frustum(r.b.global_position) and absf(r.s - ps[r.k]) < 45): continue   # back on the road once nobody is looking
			get_up(r); r.s = -1e6
		if away > 130:   # far away a third of the effort will do
			if (tick + j) % 3: continue
			dt *= 3
		r.n += 1
		if r.n % (16 if away < 130 else 7) == 0: think(r)
		var gap: float = r.gap - (r.v - r.gv) * dt; r.gap = gap
		if r.n % (4 if away < 130 else 2) == 0:   # the nearest one in the way
			measure(r, .35); gap = 999.0; r.gv = 0.0
			for o in r.nb:
				var d: float = o.s - r.s
				if d <= 0 or o.k != r.k: continue
				var ext: float = (o.len + r.len) / 2; var g := d - ext; var need: float = (o.wd + r.wd) / 2 + (.10 if o.f.is_empty() else berth(o)); var side := absf(o.off - r.off)
				if side >= need:
					if absf(o.fwd - r.fwd) < need and g > -ext: g = maxf(g, 3 + o.v * .5)   # lanes about to merge: fall back behind, do not stop dead
					elif absf(o.off - r.want) < need or absf(o.want - r.off) < need and absf(o.want - o.off) > .5: g = maxf(g, 2.2 + o.v * .12)
					else: continue
				if g < gap: gap = g; r.gv = o.v
			r.gap = gap
		var hard := 9.0
		if me.k == r.k and me.s > r.s and me.s - r.s < 40:
			var g: float = me.s - r.s - (me.len + r.len) / 2; var side := minf(absf(me.off - r.off), absf(me.want - r.off))
			if side < (me.wd + r.wd) / 2 + .12 and g < gap:
				gap = g; r.gv = me.v
				if g < 5: hard = 15.0
		r.home -= dt
		if r.home < 0: mood(r)
		var vm := top(r) * (.85 if r.give else 1.0); var keep: float = (1.2 if r.kind == 0 else 2.0) + r.v * r.way[5]; var want := 0.0
		if r.park > 0: r.park -= dt; vm = 5.0 if absf(r.off - r.want) > .5 else 0.0
		if main.caps.has(r.k): vm = minf(vm, main.cap(r.k, r.s))
		if main.links.has(r.k) and merging(r): vm = minf(vm, 5.0)
		want = clampf(r.gv + (sqrt(9.0 * (gap - keep)) if gap > keep else gap - keep), 0, vm) if gap < 200 else vm
		if want < 1.6 and r.park <= 0 and absf(r.want - r.off) > .4 and gap > .7: want = 1.6   # inch round it
		r.v = move_toward(r.v, want, (r.way[6] if want > r.v else hard) * dt); var s0: float = r.s; r.s += r.v * dt
		if main.links.has(r.k) and s0 < main.links[r.k].s and r.s >= main.links[r.k].s: change(r)
		var most := minf(r.way[0], .10 + r.v * .17); r.lv = move_toward(r.lv, clampf((r.want - r.off) * 1.5, -most, most), 4.5 * dt)
		var fl: float = r.fl; var fr: float = r.fr
		if me.k == r.k and absf(me.s - r.s) < (me.len + r.len) / 2 + .6:
			var need: float = (me.wd + r.wd) / 2 + .22
			if me.off < r.off: fl = maxf(fl, me.off + need)
			else: fr = minf(fr, me.off - need)
		if r.lv < 0 and r.off < fl or r.lv > 0 and r.off > fr: r.lv = 0.0
		var rub: float = r.way[1] * .7   # slipped into each other after all: ease apart
		if fl < fr and r.off < fl - rub: r.lv = maxf(r.lv, .4)
		elif fl < fr and r.off > fr + rub: r.lv = minf(r.lv, -.4)
		var wide: float = r.lw; var p0: float = -r.way[2] / wide; var p1: float = 1 + r.way[3] / wide
		if r.out: r.out = r.p < p0 or r.p > p1; p0 = minf(p0, r.p); p1 = maxf(p1, r.p)   # comes back from the verge, where it ended up after a crash
		r.p = clampf(r.p + r.lv * dt / wide, p0, p1)
		if away < NEAR + 5:
			for w in r.w: w.rotate_object_local(Vector3.RIGHT, -r.v * dt / r.wr)
		var n: float = main.routes[r.k].size() * main.step; var d: float = r.s - ps[r.k]; var jump := false
		if r.k == me.k and r.s > me.s + 6 and r.behind: passed += 1
		r.behind = r.k == me.k and (r.s < me.s - 3 or r.behind and r.s <= me.s + 6) and absf(r.s - me.s) < 90
		if r.t == "amb":
			if r.s > n - 10 or absf(d) > 440: r.k = ""; continue
		elif r.s > n - 8 or r.k != c.near_route and r.k != twin and r.b.global_position.distance_squared_to(c.global_position) > 57600 or r.k == twin and d > GONE or r.k == c.near_route and d > AHEAD or d < -(AHEAD if r.k == twin else BEHIND + 65 if r.hot else BEHIND) and (r.k == twin or r.k == c.near_route):
			r.k = c.near_route if v.filter(func(o): return o.k == c.near_route).size() < MANY * .64 else twin; n = main.routes[r.k].size() * main.step; var same: bool = r.k == c.near_route
			for tr in 10:
				var ahead := rng.randf_range(290, 425); var t: float = ps[r.k] + (ahead if same else -ahead)
				if same and rng.randf() < (.75 if r.hot and me.v > 6 else clampf((r.vm - me.v) / 10 + .1, 0, .9)): t = ps[r.k] - rng.randf_range(185, 290 if r.hot else 225)   # comes up from behind
				if t < 10 or t > n - 60: t = ps[r.k] + (1 if t < 10 else -1) * ahead
				if t < 10 or t > n - 60: continue
				var ok := true
				for o in v:
					if o != r and o.k == r.k and absf(o.s - t) < 6 + (o.len + r.len) / 2: ok = false
				if ok: r.s = t; r.v = top(r); jump = true; break
			if not jump and (r.s > n - 8 or r.s < 0): r.s = 12.0 if ps[r.k] > n / 2 else n - 400.0; r.v = 0.0; jump = true
			if jump: r.p = r.hp; r.tp = r.hp; r.lv = 0.0; r.nb = []; r.gap = 999.0; r.behind = false; r.park = 0.0; r.fl = -NEVER; r.fr = NEVER; measure(r, 1)
		put(r)
		if jump: r.want = r.off; r.b.reset_physics_interpolation()
