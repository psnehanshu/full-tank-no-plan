extends CharacterBody3D
# Arcade car: wheel rays find the ground, a raised box handles walls and traffic.
var main; var traffic
var model: Node3D; var cam: Camera3D
var speed := 0.0            # forward m/s
var slip := 0.0             # sideways m/s
const HELD := deg_to_rad(10)   # so far one hold of the steering turns the vehicle; to turn further, let go and hold again
const FREE := 30 / 3.6   # m/s: up to here it turns as long as the steering is held, for U-turns
var arc := 0.0; var held_to := 0.0; var spent := false   # by how much this hold has turned it, to which side, and whether that was all
var vy := 0.0; var yaw := 0.0; var steer := 0.0; var pitch := 0.0; var roll := 0.0
var grounded := true; var tar := true; var on_tar := true; var lane_now := -2.6
var started := false; var finished := false; var auto := false; var lane := 0
var time := 0.0; var s_along := 0.0; var cam_mode := 0; var hits := 0; var turned := 0.0
var touch := {"gas": false, "brake": false, "steer": 0.0}   # steer: -1 left to 1 right
var engine: AudioStreamPlayer; var horn: AudioStreamPlayer
var wheels := []; var cam_yaw := 0.0; var cam_w := 0.0; var peek := []   # debug: fixed camera, position and target
var body_n := Vector3.UP; var top_y := 0.0   # highest point of a jump or fall
var plate := ""; var honk := false; var honk_left := 0.0; var honks := 0; var crash_wait := 0.0; var crashes := 0   # honk: horn button held; honk_left: how long it keeps sounding, so a quick tap is heard
var duck := 0.0   # quieter engine while someone honks close by, in dB
const LOUD := 12.04   # overall level in dB: 4x the original amplitude
var road := "south"; var goal := ""; var turn_to := ""; var auto_on := "south"   # the road we are on, by its first carriageway; the place reached last; tests: where the autopilot leaves the highway; the carriageway it follows
var near_route := "south"; var held := false   # held: the road here is still loading
const CARS := [   # models from tools/indigo.py, tools/cars.py, tools/meteor.py, tools/speed400.py and tools/ntorq.py.  top in m/s, pull and brake in m/s2, turn: largest steering angle, hold: grip, tone: engine pitch, mass in kg, with the rider on two wheels
	{"id": "indigo", "name": "Tata Indigo", "mass": 1130.0, "say": "The loyal old sedan", "paint": Color(.80, .81, .82), "top": 40.0, "pull": 6.2, "brake": 13.0, "turn": .56, "hold": 7.0, "tone": 1.0},
	{"id": "tiago", "name": "Tata Tiago", "mass": 1000.0, "say": "Small, solid and willing", "paint": Color(.80, .81, .82), "top": 41.0, "pull": 6.6, "brake": 13.5, "turn": .57, "hold": 7.4, "tone": 1.06},
	{"id": "maruti", "name": "Maruti 800", "mass": 650.0, "say": "Tiny, slow, fits into any gap", "paint": Color(.42, .018, .022), "top": 35.0, "pull": 5.4, "brake": 11.5, "turn": .62, "hold": 6.4, "tone": 1.24},
	{"id": "alto", "name": "Alto K10", "mass": 740.0, "say": "Light and nippy", "paint": Color(.020, .19, .43), "top": 40.0, "pull": 6.8, "brake": 13.0, "turn": .60, "hold": 7.0, "tone": 1.15},
	{"id": "dmax", "name": "Isuzu V-Cross", "mass": 1950.0, "say": "Big, heavy, everyone makes way", "paint": Color(.030, .031, .034), "top": 43.0, "pull": 5.9, "brake": 12.0, "turn": .53, "hold": 6.2, "tone": .74},
	{"id": "xuv", "name": "Mahindra XUV 3XO", "mass": 1200.0, "say": "The quick one", "paint": Color(.80, .81, .82), "top": 46.0, "pull": 7.6, "brake": 14.5, "turn": .56, "hold": 7.8, "tone": .92},
	{"id": "meteor", "name": "Royal Enfield Meteor 350", "mass": 300.0, "say": "Two wheels, one thump, no traffic jam", "paint": Color(.026, .090, .215), "metal": .35, "top": 33.5, "pull": 6.4, "brake": 12.5, "turn": .37, "fine": .043, "hold": 8.0, "tone": .72, "two": "met_m014", "sound": "thump", "rake": 26.0, "plates": [.10, -.26]},
	{"id": "speed400", "name": "Triumph Speed 400", "mass": 290.0, "say": "The sporty one: quick, and quick to stop", "paint": Color(.50, .006, .012), "metal": .20, "top": 42.0, "pull": 8.4, "brake": 13.6, "turn": .40, "fine": .046, "hold": 8.6, "tone": 1.02, "two": "tri_m014", "sound": "thump", "rake": 24.6, "plates": [.08, -.31]},
	{"id": "ntorq", "name": "TVS Ntorq 125", "mass": 225.0, "say": "Hop on, twist, go", "paint": Color(.52, .010, .014), "metal": .10, "top": 27.0, "pull": 5.6, "brake": 11.5, "turn": .46, "fine": .055, "hold": 7.6, "tone": .95, "two": "nto_m014", "sound": "more/purr", "rake": 20.0, "plates": [-.83, -.50]},
	{"id": "gogo", "name": "Bajaj GoGo", "mass": 620.0, "say": "Three wheels, no fuel tank, still no plan", "paint": Color(.0072, .355, .570), "top": 21.0, "pull": 5.2, "brake": 10.5, "turn": .60, "hold": 5.8, "tone": 1.0, "sound": "more/whine",
		"crew": [["drv_m012", Vector3(0, .385, -.24)], ["sit_f005", Vector3(-.37, .37, .90)], ["sit_m017", Vector3(.38, .37, .90)]], "hang": [[Vector3(0, 1.094, -1.088), PI, -.39, Vector2(.206, .103)], [Vector3(0, .8165, 1.337), 0.0, -.17, Vector2(.296, .102)]]}]   # two: a two-wheeler and who rides it, rake: how far its steering axis leans back, plates: how the number plates lean, fine: steering angle at speed; crew: who sits where, hang: where the number plates of the three-wheeler are
var kind := 0; var spec: Dictionary = CARS[0]
var wb := 1.225; var tw := .70; var wheel_r := .292; var long_ := 2.0; var tall := 1.45   # half wheelbase and track, wheel radius, half length, height: read from the model
var shape := CollisionShape3D.new(); var plate_mat: StandardMaterial3D; var plate2_mat: StandardMaterial3D; var plate3_mat: StandardMaterial3D; var plate4_mat: StandardMaterial3D
var sag := 0.0; var perch := 0   # how far it went down in the last step, and for how many steps in a row something pushed it up again
var half := Vector2(.80, 2.07)   # half width and length, for people who get in the way
const Rider := preload("res://rider.gd")
var rider = null; var head := 0.0   # only on the motorcycle; how far somebody's head sticks out of it
var sounds := {}
var drop := 0.0   # a newly chosen car settles on its wheels
var tail := 2.1   # how far the car reaches behind its middle
var show_t := 0.0; var glide := 0.0   # turns the camera round the car on the start screen; from there to behind the car

func _ready() -> void:
	shape.shape = BoxShape3D.new(); add_child(shape)
	collision_layer = 2; collision_mask = 1 | 4; motion_mode = MOTION_MODE_FLOATING
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--car="): kind = maxi(0, CARS.map(func(q): return q.id).find(a.get_slice("=", 1)))
	if main.kept("car"): kind = maxi(0, CARS.map(func(o): return o.id).find(main.kept("car")))   # the car of the last visit
	choose(kind)
	cam = Camera3D.new(); cam.far = 14500; cam.near = .15; cam.fov = 68; cam.cull_mask = 0xFFFFF & ~(32 | 128); cam.top_level = true; cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; add_child(cam); cam.make_current()
	engine = AudioStreamPlayer.new(); engine.volume_db = -20 + LOUD; add_child(engine)
	for n in ["engine", "thump", "more/purr", "more/whine"]: var w: AudioStreamWAV = load("res://assets/%s.wav" % n); w.loop_mode = AudioStreamWAV.LOOP_FORWARD; w.loop_begin = w.mix_rate / 4; w.loop_end = w.mix_rate * 5 / 4; sounds[n] = w   # one second, with spare sound on both sides: browsers click when a loop starts or ends at the edge of the file
	_voice()
	horn = AudioStreamPlayer.new(); horn.stream = load("res://assets/horn.wav"); horn.volume_db = -10 + LOUD; add_child(horn)
	horn.stream.loop_mode = AudioStreamWAV.LOOP_FORWARD; horn.stream.loop_begin = 2205; horn.stream.loop_end = 8820   # three whole periods, so holding it is seamless
	_plate(); restart()

func choose(i: int) -> void:
	kind = wrapi(i, 0, CARS.size()); spec = CARS[kind]; var id: String = spec.id
	if model: model.queue_free(); remove_child(model)
	model = main.models.get_node(id).duplicate(); model.transform = Transform3D(); main.skin(model, {"paint": paint_of(kind)}); wheels = []
	var box: AABB = model.get_node(id + "_body").get_aabb(); var a: Vector3; var b: Vector3; rider = null; head = 0.0; half = Vector2(.80, 2.07)
	if spec.has("two"):
		var fk: Node3D = model.get_node(id + "_fork"); wheels = [fk.get_node(id + "_wf"), model.get_node(id + "_wr")]; a = fk.position + wheels[0].position; b = wheels[1].position; wb = (b.z - a.z) / 2; tw = .03; wheel_r = a.y
		var z: float = a.z - wheel_r; box = AABB(Vector3(-.39, 0, z), Vector3(.78, 1.45, box.end.z - z)); head = .33; half = Vector2(.42, 1.07); rider = Rider.new()
	elif spec.has("crew"):   # three wheels, the front one in the middle
		for n in ["f", "l", "r"]: wheels.append(model.get_node(id + "_w" + n))
		a = wheels[0].position; b = wheels[2].position; wb = (b.z - a.z) / 2; tw = b.x; wheel_r = a.y; half = Vector2(.68, 1.43)
		for q in spec.crew: var w: Node3D = main.people.get_node(q[0]).duplicate(); w.transform = Transform3D(Basis(), q[1]); main.skin(w); model.add_child(w)
	else:
		for n in ["fl", "fr", "rl", "rr"]: wheels.append(model.get_node(id + "_w" + n))
		a = wheels[0].position; b = wheels[3].position; wb = (b.z - a.z) / 2; tw = (b.x - a.x) / 2; wheel_r = a.y
	model.position.z = -(a.z + b.z) / 2   # the car turns about the middle between its wheels
	long_ = box.size.z / 2; tall = box.end.y; tail = model.position.z + box.end.z; var low := .525 if wheel_r < .33 or rider else .62   # high enough to pass over kerbs
	shape.shape.size = Vector3(box.size.x + .02, tall - low - .10, box.size.z - .16); shape.position = Vector3(0, low + shape.shape.size.y / 2, model.position.z + box.get_center().z)
	add_child(model); tilt.fill(0.0)
	if rider: rider.mount(self)
	_hang(); shade()
	if engine: _voice()
	if is_inside_tree(): model.reset_physics_interpolation()

static var dull := {}   # mesh -> its plain shape
func shade() -> void:   # one plain shape throws the shadow of each part, instead of every material of it on its own
	for o: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		if o.skin or o.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_ON or o.mesh.get_surface_count() < 2: continue
		if not dull.has(o.mesh):
			var v := PackedVector3Array(); var x := PackedInt32Array()
			for i in o.mesh.get_surface_count():
				var a: Array = o.mesh.surface_get_arrays(i); var n := v.size(); v.append_array(a[Mesh.ARRAY_VERTEX])
				for k: int in a[Mesh.ARRAY_INDEX]: x.append(n + k)
			var l := []; l.resize(Mesh.ARRAY_MAX); l[Mesh.ARRAY_VERTEX] = v; l[Mesh.ARRAY_INDEX] = x; var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, l); dull[o.mesh] = m
		var s := MeshInstance3D.new(); s.name = "shade"; s.mesh = dull[o.mesh]; s.material_override = main.mats.dark; s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY; o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; o.add_child(s)

func _voice() -> void:
	var k: String = spec.get("sound", "engine"); if engine.stream == sounds[k]: return
	var on := engine.playing; engine.stream = sounds[k]
	if on: engine.play()

var paints := {}
func paint_of(i: int) -> StandardMaterial3D:
	if not paints.has(i): paints[i] = main.car_paint(CARS[i].paint); paints[i].metallic = CARS[i].get("metal", .15)
	return paints[i]

func _hang() -> void:   # the number plates, front and back
	if plate_mat == null: return
	if rider:   # a slim one that turns with the fork, and one in two lines at the back
		for a in [[model.find_child(spec.id + "_pf", true, false), PI, spec.plates[0], Vector2(.244, .061), plate_mat], [model.get_node(spec.id + "_pb"), 0.0, spec.plates[1], Vector2(.28, .165), plate2_mat]]:
			var q := MeshInstance3D.new(); q.mesh = QuadMesh.new(); q.mesh.size = a[3]; q.material_override = a[4]; q.basis = Basis(Vector3.UP, a[1]) * Basis(Vector3.RIGHT, a[2]); a[0].add_child(q)
		return
	if spec.has("hang"):   # an electric auto has green ones with yellow letters
		for a in spec.hang: var q := MeshInstance3D.new(); q.mesh = QuadMesh.new(); q.mesh.size = a[3]; q.material_override = plate3_mat if a[3].x < a[3].y * 2.4 else plate4_mat; q.position = a[0]; q.basis = Basis(Vector3.UP, a[1]) * Basis(Vector3.RIGHT, a[2]); model.add_child(q)
		return
	var f := model.get_node_or_null(spec.id + "_pf"); var b := model.get_node_or_null(spec.id + "_pb")
	for a in [[f.position if f else Vector3(0, .468, -2.105), PI, Vector2(.49, .1225)], [b.position if b else Vector3(0, .838, 2.021), 0.0, Vector2(.49, .1225) if b else Vector2(.52, .130)]]:
		var q := MeshInstance3D.new(); q.mesh = QuadMesh.new(); q.mesh.size = a[2]; q.material_override = plate_mat; q.position = a[0]; q.rotation.y = a[1]; model.add_child(q)

func _plate() -> void:   # a random Guwahati (AS 01) number, painted once into a texture for both ends of the car
	const L := "ABCDEFGHJKLMNPQRSTUVWXYZ"   # plates never use I or O
	var g := RandomNumberGenerator.new(); g.randomize(); plate = "AS 01 %s%s %04d" % [L[g.randi() % 24], L[g.randi() % 24], g.randi_range(1, 9999)]
	if DisplayServer.get_name() == "headless": return
	plate_mat = await _paint(false); plate2_mat = await _paint(true); plate3_mat = await _paint(true, true); plate4_mat = await _paint(false, true); _hang()

func _paint(two: bool, ev := false) -> StandardMaterial3D:   # two: in two lines, as at the back of a motorcycle; ev: of an electric auto
	var v := SubViewport.new(); v.size = Vector2i(512, 256) if two else Vector2i(1024, 352 if ev else 256); var up := 48.0 if ev and not two else 0.0; var ground := Color(.02, .30, .12) if ev else Color(.93, .93, .90); var ink := Color(.98, .80, .05) if ev else Color(.03, .03, .04); var blue := ink if ev else Color(.10, .22, .55); v.disable_3d = true; v.render_target_update_mode = SubViewport.UPDATE_ONCE; add_child(v)
	var c := Control.new(); c.size = v.size; v.add_child(c); var f := FontVariation.new(); f.base_font = ThemeDB.fallback_font; f.variation_embolden = 1.1; var w := float(v.size.x)
	c.draw.connect(func():
		c.draw_rect(Rect2(0, 0, w, v.size.y), ink if ev else Color(.03, .03, .04)); c.draw_rect(Rect2(10, 10, w - 20, v.size.y - 20), ground); c.draw_set_transform(Vector2(0, up))
		c.draw_arc(Vector2(66, 92), 26, 0, TAU, 32, blue, 7, true); c.draw_circle(Vector2(66, 92), 8, blue); c.draw_string(f, Vector2(26, 178), "IND", HORIZONTAL_ALIGNMENT_CENTER, 80, 38, blue)
		for l in ([[plate.left(8), 98, 352, 92], [plate.right(4), 212, 352, 118]] if two else [[plate, 0, 876, 170]]):
			var z: int = l[3]
			while f.get_string_size(l[0], HORIZONTAL_ALIGNMENT_LEFT, -1, z).x > l[2]: z -= 2
			c.draw_string(f, Vector2(120, l[1] if two else 128 + z * .36), l[0], HORIZONTAL_ALIGNMENT_CENTER, l[2] + 8, z, ink))
	await RenderingServer.frame_post_draw; await RenderingServer.frame_post_draw
	var im := v.get_texture().get_image(); v.queue_free(); im.generate_mipmaps()
	var m := StandardMaterial3D.new(); m.albedo_texture = ImageTexture.create_from_image(im); m.roughness = .5; m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return m

func _crash(v: float, other := INF, what := "wall", along := 0.0) -> void:   # v: speed into the obstacle in m/s, other: its weight, what: see bang.gd.  brushing along a barrier stays silent
	if v < 1.2 or (crash_wait > 0 and v < 5) or crash_wait > .25: return
	main.bang.hit(spec.mass, other, v, what, Vector3.INF, along); crash_wait = .45; crashes += 1

func _horn(dt: float) -> void:
	crash_wait -= dt
	if started and (honk or Input.is_physical_key_pressed(KEY_H)): honk_left = maxf(honk_left, .05)
	if honk_left > 0:
		honk_left -= dt; horn.volume_db = -10 + LOUD
		if not horn.playing: horn.play(); honks += 1
	elif horn.playing:
		horn.volume_db -= 600 * dt   # a quick fade, so it stops without a click
		if horn.volume_db < -50: horn.stop()

func restart() -> void:
	time = 0; finished = false; hits = 0; near_route = "south"; goal = ""; place("south", main.s_of("south", main.START))

func place(k: String, s: float) -> void:
	var d: Vector3 = main.dir_at(k, int(s / main.step)); yaw = atan2(-d.x, -d.z); cam_yaw = yaw; cam_w = 0
	lane_now = main.lane(k, s, 0); global_position = main.at(k, s, lane_now) + Vector3.UP * .1; near_route = k
	if rider: rider.ready()
	near_i.clear(); scan.clear(); turn_to = ""; auto_on = k; speed = 0; slip = 0; vy = 0; bend = 0; thrown = 0; grounded = true; top_y = global_position.y; tilt.fill(0.0); lane = 0; rotation = Vector3(0, yaw, 0); reset_physics_interpolation()
	if traffic: traffic.arrive()

const LAZY := .5   # seconds the camera is behind in a bend
const LAZY_MAX := .75   # but never further round than this, in radians
var scan := {}     # when a far-away carriageway was last searched from end to end
var near_i := {}   # last known sample on each carriageway, so that only a short window is searched
func along(k: String) -> Array:   # [distance along, distance away squared]
	var p: PackedVector3Array = main.routes[k]; var g := global_position; var c: int = near_i.get(k, -1); var bd := INF; var bi := 0
	if c < 0 or p[c].distance_squared_to(g) > 3600 and Engine.get_physics_frames() - scan.get(k, -99) > 14:
		scan[k] = Engine.get_physics_frames()
		for i in range(0, p.size(), 6):
			var d := p[i].distance_squared_to(g)
			if d < bd: bd = d; bi = i
		c = bi; bd = INF
	for i in range(maxi(0, c - 7), mini(p.size(), c + 8)):
		var d := p[i].distance_squared_to(g)
		if d < bd: bd = d; bi = i
	near_i[k] = bi; return [bi * main.step, bd]

func nearest() -> Array:   # [route, distance along, distance away]
	var best := []; var bd := INF
	for k in main.WAYS:
		var a := along(k); var d := sqrt(a[1]); var e := d + (0.0 if k == near_route or k == main.OPP[near_route] else 1.5)   # where ramps leave or join, stay with the road we are on until it is clear
		if e < bd: bd = e; best = [k, a[0], d]
	return best

func signed_off(k: String, s: float) -> float: return (global_position - main.at(k, s)).dot(main.rights[k][clampi(int(s / main.step), 0, main.rights[k].size() - 1)])

func _unhandled_input(e: InputEvent) -> void:
	if not (e is InputEventKey and e.pressed and not e.echo): return
	match e.physical_keycode:
		KEY_R: rescue()
		KEY_C: cam_mode = (cam_mode + 1) % 3
		KEY_P: auto = not auto; auto_on = near_route
		KEY_H: honk_left = .3
		KEY_BACKSPACE: restart()

func hold() -> Array:   # the autopilot keeps to its carriageway, even when it has been pushed across, and goes on where that leads into another
	var was := auto_on; var a := along(auto_on)
	if a[1] > 300: auto_on = nearest()[0]
	elif main.links.has(auto_on) and a[0] > main.links[auto_on].s and a[0] < main.links[auto_on].s + 24 and (auto_on == "west" or turn_to): auto_on = main.links[auto_on].b; near_route = auto_on; turn_to = ""
	if auto_on != was: lane = 0; a = along(auto_on); lane_now = signed_off(auto_on, a[0])
	return [auto_on, a[0], sqrt(a[1])]

func rescue() -> void:
	var n := nearest(); place(n[0], clampf(n[1], 20, main.routes[n[0]].size() * main.step - 20))

func cast(a: Vector3, b: Vector3) -> Dictionary: return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a, b, 1))
func paved(h: Dictionary) -> bool: return String(h.collider.get_parent().name).left(2) in ["hw", "sv", "rp"]

func ray(p: Vector3) -> float:
	var h := cast(p + Vector3.UP * .8, p - Vector3.UP * 6)
	if h: tar = paved(h)
	return h.position.y if h else -INF

# The ground under the four wheels and the height the car should have. A ray is thinner than a tyre: where kerbs, verges and
# slabs meet it can slip through and find the ground metres below, which used to pull the car into the road for good.
var tilt := [0.0, 0.0, 0.0, 0.0]   # each wheel's height compared with the car's
var bare := [0.0, 0.0, 0.0, 0.0]   # for how long the ground has been missing under each wheel
func ground(f: Vector3, r: Vector3, dt: float) -> Array:
	var h := []; var low := []; var y := global_position.y; var P := []; var firm := INF; var t := false
	for o: Vector3 in [f * wb - r * tw, f * wb + r * tw, -f * wb - r * tw, -f * wb + r * tw]:
		P.append(global_position + o); h.append(ray(P[-1])); t = tar
	for j in 4:
		if h[j] >= y + tilt[j] - .45: firm = minf(firm, h[j])   # what surely carries the car
	for j in 4:
		var at: float = y + tilt[j]
		if h[j] < at - .45:   # look around it, as wide as a tyre reaches, but do not take the top of the railing beside it for the road
			for q: Vector3 in [f, -f, r, -r]:
				var g := ray(P[j] + q * .35)
				if g < firm + .35: h[j] = maxf(h[j], g)
		# A wheel that comes off a railing or a kerb also finds its ground far below. That is no gap: it lies level with the ground under
		# the other wheels, or a little lower and stays there. Without this the car kept the slant of the climb and hung in the air.
		if h[j] >= at - .6: bare[j] = 0.0
		else:
			bare[j] += dt
			if firm == INF or h[j] < firm - (.45 if bare[j] < .15 else .95): low.append(j)
	tar = t
	if low.size() in [1, 2]:   # over an edge, but the others still carry the car
		var up := 0.0
		for j in 4:
			if not j in low: up += (h[j] - tilt[j]) / (4 - low.size())
		for j in low: tilt[j] *= exp(-6 * dt); h[j] = up + tilt[j]   # and comes level while it hangs over the edge
	elif low.size() == 3: h = h.filter(func(g): return g < y - .3 and g > -INF)   # the fourth does not hold it
	var n := h.filter(func(g): return g > -INF); var gy := -INF
	if n: gy = n.reduce(func(a, b): return a + b) / n.size()
	if h.size() == 4 and n.size() == 4:
		for j in 4: tilt[j] = clampf(h[j] - gy, -1.2, 1.2)
	return [h, gy]

# The car stays near the road: 10 ft beside the tarmac are free, also across a divider with nothing on it. Further out it is led along, like a wheel along a kerb.
const OUT := 3.9   # metres from the tarmac to the outermost corner: the middle of the car is then 10 ft out
var lost := 0.0; var kept := 0   # for how long it has been off the road; how often it was held back
func _keep(dt: float) -> void:
	var p := global_position; var f := Vector3(-sin(yaw), 0, -cos(yaw)); var r := Vector3(cos(yaw), 0, -sin(yaw)); var v := f * speed + r * slip; var held_ := false
	for o: Vector3 in [f * (half.y - .1) + r * (half.x - .1), f * (half.y - .1) - r * (half.x - .1), -f * (half.y - .1) + r * (half.x - .1), -f * (half.y - .1) - r * (half.x - .1)]:
		var d: float = main.way.at(p + o) + OUT
		if d >= 0: continue
		var n: Vector3 = main.way.inward(p + o)
		if n == Vector3.ZERO: continue
		held_ = true; p += n * minf(-d, 3.0 * dt + maxf(0, -v.dot(n)) * dt * 1.2); var into := -v.dot(n)
		if into > 0:
			v += n * into; var way_ := v.normalized(); var go := f * signf(speed)
			if v.length() > 1.0 and go.dot(way_) > .5: yaw = wrapf(yaw + clampf(go.signed_angle_to(way_, Vector3.UP), -2.2 * dt, 2.2 * dt), -PI, PI)   # turns along the edge
	if held_: kept += 1; speed = v.dot(f); slip = v.dot(r); global_position = Vector3(p.x, global_position.y, p.z)
	lost = lost + dt if main.way.at(p) < -OUT - 1.2 and grounded and not held else 0.0
	if lost > .8: lost = 0.0; rescue()

func sunk() -> float:   # height of a surface that cuts through the car, or of a road just above it: there it belongs
	var p := global_position; var h := cast(p + Vector3.UP * 2.3, p + Vector3.UP * .35)
	if not h or h.normal.y < .7: return -INF
	if paved(h) and h.position.y > p.y + 1.3: return h.position.y
	if h.position.y > p.y + 1.3: return -INF
	var wide := 0   # a railing or barrier under the middle of the car is no floor
	for q: Vector3 in [Vector3(.5, 0, 0), Vector3(-.5, 0, 0), Vector3(0, 0, .9), Vector3(0, 0, -.9)]:
		var o := p + q.rotated(Vector3.UP, yaw); var g := cast(o + Vector3.UP * 2.3, o + Vector3.UP * .1)
		if g and absf(g.position.y - h.position.y) < .3: wide += 1
	return h.position.y if wide > 2 else -INF

func _physics_process(dt: float) -> void:
	held = main.stream != null and not main.stream.solid(global_position)
	if main.stream: main.stream.waiting = held
	if held: engine.pitch_scale = .75 * spec.tone; return   # wait for the ground to arrive
	var gas := 0.0; var st := 0.0; var hb := false
	if started:
		if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP) or touch.gas: gas += 1
		if Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN) or touch.brake: gas -= 1
		if Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT): st += 1
		if Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT): st -= 1
		st = clampf(st - touch.steer, -1, 1)
		hb = Input.is_physical_key_pressed(KEY_SPACE)
		if gas != 0 or st != 0: auto = false
		var sd := signf(st) if absf(st) > .1 else 0.0
		if sd == 0 or sd != held_to or absf(speed) <= FREE: arc = 0.0; spent = false
		held_to = sd
		if spent: st = 0.0
		if auto:
			var n := hold()
			if turn_to: lane = 0
			var LN := [0, 1, 2].map(func(l): return main.lane(n[0], n[1], l)); var AH := [0, 1, 2].map(func(l): return main.lane(n[0], n[1] + 35, l)); var g0: float = traffic.gap_ahead(n[0], n[1], LN[lane], AH[lane])
			for l in [lane - 1, lane + 1] if not turn_to else []:   # overtake when held up, drift back to the left when it is free
				if l < 0 or l > 2 or absf(LN[l] - LN[lane]) < 1 or absf(lane_now - LN[lane]) > .3: continue
				var g1: float = traffic.gap_ahead(n[0], n[1], LN[l], AH[l])
				if (g0 < 32 and g1 > g0 + (22 if speed > 1 else 7) or l < lane and g1 > 90) and traffic.clear_beside(n[0], n[1], LN[l]): lane = l; break
			lane_now = move_toward(lane_now, LN[lane], 2.4 * dt)
			var tg: Vector3 = main.at(n[0], n[1] + 10 + absf(speed) * .6, lane_now) - global_position
			st = clampf(wrapf(atan2(-tg.x, -tg.z) - yaw, -PI, PI) * 2.5, -1, 1)
			var lim: float = minf(19.0, main.cap(n[0], n[1] + 6) * 1.1)
			lim = minf(lim, maxf(0, minf(g0, traffic.gap_ahead(n[0], n[1], lane_now, AH[lane] + lane_now - LN[lane])) - 9) * .7)
			if n[1] > main.data.marks[n[0]][1] + 50: lim = 0
			gas = clampf((lim - speed) * .5, -1, 1)
			if lim < .5 and speed < .5: gas = 0
		time += dt
	calm -= dt; spare -= dt; thrown -= dt
	if bend: var b := clampf(bend, -3.2 * dt, 3.2 * dt); yaw = wrapf(yaw + b, -PI, PI); bend -= b
	# engine, brakes, drag
	var top: float = spec.top
	if grounded:
		if gas > 0: speed += (9.0 if speed < 0 else spec.pull * (1 - pow(clampf(speed / top, 0, 1), 1.6))) * gas * dt
		elif gas < 0 and rider and speed < .3: speed = maxf(speed - 1.2 * dt, -.7)   # no reverse gear: pushed back with the feet
		elif gas < 0: speed += (spec.brake if speed > .3 else 4.0 * (1 - clampf(-speed / 9, 0, 1))) * gas * dt
		else: speed = move_toward(speed, 0, (.7 + absf(speed) * .035) * dt)
		if hb: speed = move_toward(speed, 0, 7 * dt)
	if rider: speed = maxf(speed, -.7)
	steer = move_toward(steer, st, (3.2 if st != 0 else 4.5) * dt)
	var ang := steer * lerpf(spec.turn, spec.get("fine", .075), clampf(absf(speed) / 33, 0, 1) ** .6)
	var yr := speed * tan(ang) / (wb * 2)
	if grounded:
		if hb and absf(speed) > 6: yr *= 1.7
		if held_to: arc += absf(yr) * dt; spent = spent or arc + absf(yr * steer) / 9 >= HELD   # what the wheel still turns on its way back counts too
		yaw = wrapf(yaw + yr * dt, -PI, PI); slip += yr * speed * dt * (.75 if hb else .16)
		slip = lerpf(slip, 0, 1 - exp(-(1.6 if hb else 3.2 if thrown > 0 else spec.hold) * dt))
	var f := Vector3(-sin(yaw), 0, -cos(yaw)); var r := Vector3(cos(yaw), 0, -sin(yaw))
	# ground under each wheel
	var over := sunk()
	if over > -INF: global_position.y = over; vy = 0; grounded = true; tilt.fill(0.0)
	var gr := ground(f, r, dt); var h: Array = gr[0]; var gy: float = gr[1]; on_tar = tar
	if gy == -INF: rescue(); return
	# flat move with wall slides
	rotation = Vector3(0, yaw, 0)
	var mv := (f * speed + r * slip) * dt; var y0 := global_position.y
	for i in 3:
		var c := move_and_collide(mv, false, .001, false, 4)
		if c == null: break
		var nn := c.get_normal(); nn.y = 0
		if nn.length() < .3: break
		nn = nn.normalized(); var v := f * speed + r * slip; var veh: Dictionary = c.get_collider().get_meta("veh", {})
		if v.dot(nn) < 0:
			v = _ram(c.get_collider(), veh, v, nn) if veh else _scrape(c, v, nn, dt); speed = v.dot(f); slip = v.dot(r)
			if veh and veh.rd: mv = c.get_remainder(); continue   # a two-wheeler is knocked over and no longer in the way
		mv = c.get_remainder().slide(nn)
	if main.way.tiles and peek.is_empty(): _keep(dt)
	# vertical
	var y := maxf(global_position.y, y0)   # bumping into something may push the car aside or up, never into the ground
	var flew := not grounded
	perch = perch + 1 if sag > .012 and global_position.y - y0 > sag * .4 else 0
	if perch > 5:   # wants to go down, but something between the wheels holds it up: it sits on a wall. Off to its own side of the road
		vy = maxf(vy, -1.2); slip = 1.8 * (1 if (main.at(near_route, along(near_route)[0], 0) - global_position).dot(r) > 0 else -1)
	if y > gy + .3 or vy > .5: vy -= 14 * dt; grounded = false
	else: grounded = true
	if grounded:
		var ny := lerpf(y, gy, 1 - exp(-22 * dt)); vy = 0; y = maxf(ny, gy - .12)
	else:
		y += vy * dt
		if y <= gy: y = gy; vy = 0; grounded = true
	sag = maxf(global_position.y, y0) - y; global_position.y = y
	if not grounded: top_y = maxf(top_y, y)
	else:
		if flew and top_y - y > 2.5:   # fell through between two roads or off a bridge and is now shut in below it
			var c := cast(global_position + Vector3.UP * 1.6, global_position + Vector3.UP * 14)
			if c and paved(c): rescue(); return
		top_y = y
	if (grounded or y - gy < .8) and h.size() == 4 and h.min() > -INF:   # also on the last bit of a fall, so that it lands on its wheels
		var a := atan2((h[0] + h[1] - h[2] - h[3]) / 2, wb * 2); var q := 1 - exp(-(12 if grounded else 7) * dt)
		if grounded: speed -= 5.0 * sin(a) * dt
		pitch = lerpf(pitch, a, q); roll = lerpf(roll, atan2((h[1] + h[3] - h[0] - h[2]) / 2, tw * 2), q)
	drop = move_toward(drop, 0, dt * .9); model.position.y = drop
	if rider:   # stands upright whatever the ground under it does, and leans by itself
		rider.pose(ang, yr if grounded else 0.0, dt); model.rotation = Vector3(pitch + clampf(-gas, -1, 1) * -.02, 0, rider.lean)
		for w in wheels: w.rotation.x -= speed * dt / wheel_r
	else:
		model.rotation = Vector3(pitch + clampf(-gas, -1, 1) * -.012, 0, roll + clampf(yr * speed * .004, -.05, .05) * -1)
		for i in wheels.size(): wheels[i].rotation = Vector3(wheels[i].rotation.x - speed * dt / wheel_r, ang if i < wheels.size() - 2 else 0.0, 0)
	turned = maxf(0, turned - dt)
	engine.pitch_scale = spec.tone * clampf(.75 + fmod(absf(speed), 11.5) / 11.5 * .75 + absf(speed) * .018, .5, 3); engine.volume_db = -21 + LOUD + (0.0 if rider and speed < .3 and gas < 0 else absf(gas)) * 5 - (16.0 if horn.playing else 8.0 if main.bang.screaming() else 6.0 if main.bang.near.playing else duck)   # dips under the horn and crashes so the sum does not clip
	if spec.get("sound") == "more/whine": engine.pitch_scale = .40 + absf(speed) * .075; engine.volume_db -= 24 * (1 - smoothstep(0, 4, absf(speed)))   # an electric motor: no gears, and silent when it stands
	if Engine.get_physics_frames() % 10 == 0:
		var e := nearest(); near_route = e[0]; road = main.MAIN[near_route]; var a := along(road); s_along = a[0]; var to: String = {"south": "Khanapara", "east": "Paltan Bazar"}[road]
		if started and goal != to and s_along > main.data.marks[road][1] and a[1] < 900: finished = true; goal = to
		var len_: float = main.routes[e[0]].size() * main.step
		if e[1] > len_ - (250 if road == "south" else 52) and e[0] != "west" or e[1] < 40 and e[0] != "east":   # the modelled road stops here: turn back on the other carriageway
			if e[1] < 40: place(e[0], 90)
			else: place(main.OPP[e[0]], 260 if road == "south" else 70); turned = 4.0

# A crash costs half the speed at most and never throws the car back. Only what is met head-on stops it.
var calm := 0.0; var spare := 0.0; var least := 0.0; var way_s := 1.0   # seconds in which further contact is the same crash, with a vehicle and with a wall; the speed kept along the wall, and forwards or backwards
var thrown := 0.0; var bend := 0.0   # seconds in which the tyres still slide after a knock on the side; how far the car still has to turn away
func jolt(by: float) -> float:   # how fast a knock on its side throws the car over to the other side
	if thrown > .25: return 0.0
	thrown = .5; return lerpf(2.4, 5.0, by)

func _ram(o: Node3D, veh: Dictionary, v: Vector3, nn: Vector3) -> Vector3:   # into a vehicle, which then loses control: see traffic.gd.  Returns the speed afterwards
	var ov: Vector3 = veh.f.v if veh.f else -o.global_transform.basis.z * veh.v; var close := (ov - v).dot(nn); var side := absf(v.normalized().dot(nn)) < .5
	if close <= 0: return v
	var x := (o.global_position - global_position).dot(Vector3(cos(yaw), 0, -sin(yaw)))
	if not side and absf(x) > (half.x + veh.wd / 2) * .68: side = true; nn = Vector3(cos(yaw), 0, -sin(yaw)) * -signf(x)   # only a corner: both go to their own side
	var front: bool = ov.dot(v.normalized()) < -1.5 and not side and not veh.rd
	var go := Vector3.ZERO if front else v * (lerpf(.985, .78 if side else .5, clampf((close - 1) / 4, 0, 1)) if calm <= 0 else 1.0)
	if side:
		go += nn * maxf(0, (ov - go).dot(nn)); var fw := Vector3(-sin(yaw), 0, -cos(yaw)) * (-1.0 if speed < 0 else 1.0); var in_ := minf(0, fw.dot(nn))
		if close > .6: go += nn * jolt(clampf(close / 5, 0, 1)); bend = clampf(fw.signed_angle_to(fw - nn * in_, Vector3.UP), -.35, .35) if in_ else 0.0
	_crash(close + .5, traffic.MASS[veh.t], "bike" if veh.rd else "car")
	if calm <= 0 and (close > 3 or veh.rd): hits += 1
	if close > 2: calm = .7
	traffic.bump(o, v, go, close, side, spec.mass)
	return go.limit_length(maxf(veh.v + 1, v.length() * .25)) if veh.kind == 3 and not side else go   # a bus or a lorry hardly gives way: the car stays behind it

func _scrape(c: KinematicCollision3D, v: Vector3, nn: Vector3, dt: float) -> Vector3:   # along a wall, a railing or something that stands about
	var into := -v.dot(nn); var t := (v + nn * into) * .993; var q = main.shove.one(c.get_collider_shape()) if c.get_collider_shape().has_meta("parked") else null; _crash(into, q.mass if q else INF, "wall" if not q else "bike" if q.two else "car", t.length()); main.shove.hit(c.get_collider_shape(), spec.mass, -nn, into, c.get_position())
	if spare <= 0: way_s = -1.0 if speed < 0 else 1.0
	var go := Vector3(-sin(yaw), 0, -cos(yaw)) * way_s; var steep := -go.dot(nn) > .85
	if into > 2.5 and spare <= 0:
		spare = .6; least = v.length() * .5
		if into > 3: hits += 1
	if t.length() > .05 and go.dot(t.normalized()) > .1 and not c.get_collider_shape().has_meta("parked"): bend = go.signed_angle_to(t, Vector3.UP) * clampf(absf(speed) / 3, 0, 1)   # turns along it
	if not steep:
		if into > 1.2 and perch < 6: t += nn * jolt(clampf(into / 8, 0, 1))   # thrown off to the other side
		return t + go * maxf(0, (least if spare > 0 else v.dot(go) * .5) - t.dot(go))
	if spare <= 0:
		bend = steer * 1.6 * dt; return t   # pressed against it: turns away when steered
	var x := 0.0; var r := Vector3(cos(yaw), 0, -sin(yaw)); var space := get_world_3d().direct_space_state
	for i in c.get_collision_count(): x += (c.get_position(i) - global_position).dot(r) / c.get_collision_count()
	for o: float in [-signf(x) * half.x * .7 if absf(x) > half.x * .3 else 0.0, -signf(x) * 2.2, signf(x) * 2.2]:   # only a corner, or something narrow like a parked car: slips past it
		var a := global_position + r * o + Vector3.UP * .6
		if o and not space.intersect_ray(PhysicsRayQueryParameters3D.create(a, a + go * (half.y + 3.5), 1 | 4)): return go * least + r * signf(o) * 4.5
	return t   # head-on into a wall

func _process(dt: float) -> void:
	_horn(dt)
	var t := get_global_transform_interpolated(); var p := t.origin
	# The camera swings after the tail like something on a soft spring: it starts late, catches up and settles without overshooting
	var late := clampf(wrapf(cam_yaw - yaw, -PI, PI), -LAZY_MAX, LAZY_MAX); var om := 2.0 / LAZY; var od := om * dt; var ease_ := 1.0 / (1 + od + .48 * od * od + .235 * od * od * od); var pull := (cam_w + om * late) * dt
	cam_w = (cam_w - om * pull) * ease_; cam_yaw = wrapf(yaw + (late + pull) * ease_, -PI, PI)
	var f := Vector3(-sin(cam_yaw), 0, -cos(cam_yaw)); var f0 := Vector3(-sin(yaw), 0, -cos(yaw)); var k := clampf(speed / 40, 0, 1)
	var far := 1 + maxf(0, long_ - 2.05) * .20 - maxf(0, 2.0 - long_) * .10   # a long car is seen from further away
	if rider: far = .76; rider.headless(cam_mode == 2)
	model.visible = cam_mode != 2 or rider != null
	if cam_mode == 2 and rider:   # through the rider's eyes, hands and handlebar in view
		var e: Transform3D = model.get_global_transform_interpolated() * rider.seen(); cam.global_position = e.origin; cam.look_at(e.origin + f0 * 10 + Vector3.UP * (tan(pitch) * 10 - 2.3))   # the horizon stays level, only the bike leans
	elif cam_mode == 2: cam.global_position = p + Vector3.UP * (tall - .22) + f0 * (wb * .57); cam.look_at(cam.global_position + f0 * 10 + Vector3.UP * (tan(pitch) * 10 - .3))
	else:
		var dd := ((5.6 if cam_mode == 0 else 10.5) + k * 1.2) * far
		cam.global_position = p - f * dd + Vector3.UP * ((2.15 if cam_mode == 0 else 4.4) + (tall - 1.45) * .8 - tan(pitch) * dd * .8); cam.look_at(p + Vector3.UP * 1.15 + f * 3)
	cam.fov = lerpf(66, 80, k)
	if not started: show_t += dt; glide = 1.0
	elif glide > 0: glide = maxf(0, glide - dt / 1.1)
	if glide > 0 and not main.warm:
		var aim := .16 + head * .55   # keeps the rider's head clear of the title
		var g := smoothstep(0, 1, glide); var a := -.62 + sin(show_t * .33) * .42; var dir := f0.rotated(Vector3.UP, -a)   # from the verge, so that no traffic drives through the picture
		var eye := p + dir * (6.1 * (.55 + .45 * long_ / 2.0)) + Vector3.UP * 1.30; var seen := Transform3D(Basis(), eye).looking_at(p + Vector3.UP * aim)
		if g >= 1: cam.global_transform = seen; cam.fov = 48
		else:
			var to := cam.global_transform; var turn := wrapf(atan2(to.origin.x - p.x, to.origin.z - p.z) - atan2(eye.x - p.x, eye.z - p.z), -PI, PI)   # round the car, not through it
			var o := (eye - p).rotated(Vector3.UP, turn * (1 - g)); var far0 := Vector2(o.x, o.z).length(); var far1 := Vector2(to.origin.x - p.x, to.origin.z - p.z).length(); var kk := lerpf(far1, far0, g) / far0
			o = Vector3(o.x * kk, lerpf(to.origin.y - p.y, o.y, g), o.z * kk); cam.global_position = p + o; cam.look_at(p + Vector3.UP * lerpf(1.15, aim, g) + f * 3 * (1 - g)); cam.fov = lerpf(cam.fov, 48, g)
	if peek.size() == 6: cam.global_position = Vector3(peek[0], peek[1], peek[2]); cam.look_at(Vector3(peek[3], peek[4], peek[5]))
