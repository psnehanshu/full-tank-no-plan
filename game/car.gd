extends CharacterBody3D
# Arcade car: wheel rays find the ground, a raised box handles walls and traffic.
var main; var traffic
var model: Node3D; var cam: Camera3D
var speed := 0.0            # forward m/s
var slip := 0.0             # sideways m/s
var vy := 0.0; var yaw := 0.0; var steer := 0.0; var pitch := 0.0; var roll := 0.0
var grounded := true; var tar := true; var on_tar := true; var lane_now := -2.1
var started := false; var finished := false; var auto := false; var lane := -2.1
var time := 0.0; var s_along := 0.0; var cam_mode := 0; var hits := 0
var touch := {"left": false, "right": false, "gas": false, "brake": false}
var engine: AudioStreamPlayer; var horn: AudioStreamPlayer
var wheels := []; var cam_yaw := 0.0; var body_n := Vector3.UP
const WB := 1.15; const TW := .75

func _ready() -> void:
	var c := CollisionShape3D.new(); c.shape = BoxShape3D.new(); c.shape.size = Vector3(1.75, .85, 3.8); c.position.y = .95; add_child(c)
	collision_layer = 2; collision_mask = 1 | 4; motion_mode = MOTION_MODE_FLOATING
	model = main.models.get_node("hatch").duplicate(); model.transform = Transform3D(); add_child(model); main.skin(model)
	for n in ["fl", "fr", "rl", "rr"]: wheels.append(model.get_node("hatch_w" + n))
	cam = Camera3D.new(); cam.far = 4500; cam.near = .15; cam.fov = 68; cam.top_level = true; cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; add_child(cam); cam.make_current()
	engine = AudioStreamPlayer.new(); var w: AudioStreamWAV = load("res://assets/engine.wav"); w.loop_mode = AudioStreamWAV.LOOP_FORWARD; w.loop_end = int(w.get_length() * w.mix_rate); engine.stream = w; engine.volume_db = -20; add_child(engine)
	horn = AudioStreamPlayer.new(); horn.stream = load("res://assets/horn.wav"); horn.volume_db = -10; add_child(horn)
	restart()

func restart() -> void:
	time = 0; finished = false; hits = 0; place("south", 60.0)

func place(k: String, s: float) -> void:
	var d: Vector3 = main.dir_at(k, int(s / main.step)); yaw = atan2(-d.x, -d.z); cam_yaw = yaw
	global_position = main.at(k, s, -2.1) + Vector3.UP * .1
	speed = 0; slip = 0; vy = 0; rotation = Vector3(0, yaw, 0); reset_physics_interpolation()
	if traffic: traffic.clear_near(global_position)

func nearest() -> Array:   # [route, distance along, distance away]
	var b := ["south", 0.0, INF]
	for k in main.routes:
		var p: PackedVector3Array = main.routes[k]
		for i in range(0, p.size(), 2):
			var d := p[i].distance_squared_to(global_position)
			if d < b[2]: b = [k, i * main.step, d]
	b[2] = sqrt(b[2]); return b

func _unhandled_input(e: InputEvent) -> void:
	if not (e is InputEventKey and e.pressed and not e.echo): return
	match e.physical_keycode:
		KEY_R: rescue()
		KEY_C: cam_mode = (cam_mode + 1) % 3
		KEY_P: auto = not auto
		KEY_H: horn.play()
		KEY_BACKSPACE: restart()

func rescue() -> void:
	var n := nearest(); place(n[0], clampf(n[1], 20, main.routes[n[0]].size() * main.step - 20))

func ray(p: Vector3) -> float:
	var q := PhysicsRayQueryParameters3D.create(p + Vector3.UP * .8, p - Vector3.UP * 6, 1)
	var h := get_world_3d().direct_space_state.intersect_ray(q)
	if h: tar = String(h.collider.get_parent().name).begins_with("hw")
	return h.position.y if h else -INF

func _physics_process(dt: float) -> void:
	var gas := 0.0; var st := 0.0; var hb := false
	if started:
		if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP) or touch.gas: gas += 1
		if Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN) or touch.brake: gas -= 1
		if Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT) or touch.left: st += 1
		if Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT) or touch.right: st -= 1
		hb = Input.is_physical_key_pressed(KEY_SPACE)
		if gas != 0 or st != 0: auto = false
		if auto:
			var n := nearest(); var g0: float = traffic.gap_ahead(n[0], n[1], lane); var g1: float = traffic.gap_ahead(n[0], n[1], -lane)
			if g0 < 32 and g1 > g0 + 25 and traffic.clear_beside(n[0], n[1], -lane): lane = -lane   # overtake
			elif lane > 0 and g1 > 90 and traffic.clear_beside(n[0], n[1], -lane): lane = -lane
			lane_now = move_toward(lane_now, lane, 2.2 * dt)
			var tg: Vector3 = main.at(n[0], n[1] + 10 + absf(speed) * .6, lane_now) - global_position
			st = clampf(wrapf(atan2(-tg.x, -tg.z) - yaw, -PI, PI) * 2.5, -1, 1)
			var lim := 19.0
			lim = minf(lim, maxf(0, minf(g0, traffic.gap_ahead(n[0], n[1], lane_now)) - 9) * .7)
			if n[1] > main.routes[n[0]].size() * main.step - 40: lim = 0
			gas = clampf((lim - speed) * .5, -1, 1)
			if lim < .5 and speed < .5: gas = 0
		if not finished: time += dt
	# engine, brakes, drag
	var top := 40.0
	if grounded:
		if gas > 0: speed += (9.0 if speed < 0 else 6.2 * (1 - pow(clampf(speed / top, 0, 1), 1.6))) * gas * dt
		elif gas < 0: speed += (13.0 if speed > .3 else 4.0 * (1 - clampf(-speed / 9, 0, 1))) * gas * dt
		else: speed = move_toward(speed, 0, (.7 + absf(speed) * .035) * dt)
		if hb: speed = move_toward(speed, 0, 7 * dt)
	steer = move_toward(steer, st, (3.2 if st != 0 else 4.5) * dt)
	var ang := steer * lerpf(.56, .075, clampf(absf(speed) / 33, 0, 1) ** .6)
	var yr := speed * tan(ang) / 2.3
	if grounded:
		if hb and absf(speed) > 6: yr *= 1.7
		yaw = wrapf(yaw + yr * dt, -PI, PI); slip += yr * speed * dt * (.75 if hb else .16)
		slip = lerpf(slip, 0, 1 - exp(-(1.6 if hb else 7.0) * dt))
	var f := Vector3(-sin(yaw), 0, -cos(yaw)); var r := Vector3(cos(yaw), 0, -sin(yaw))
	# ground under each wheel
	var h := []
	for o in [f * WB - r * TW, f * WB + r * TW, -f * WB - r * TW, -f * WB + r * TW]: h.append(ray(global_position + o))
	on_tar = tar
	var gy := -INF
	if h.min() > -INF: gy = (h[0] + h[1] + h[2] + h[3]) / 4
	else: gy = h.max()
	if gy == -INF: rescue(); return
	# flat move with wall slides
	rotation = Vector3(0, yaw, 0)
	var mv := (f * speed + r * slip) * dt
	for i in 3:
		var c := move_and_collide(mv)
		if c == null: break
		var nn := c.get_normal(); nn.y = 0
		if nn.length() < .3: break
		nn = nn.normalized(); var v := f * speed + r * slip; var into := -v.dot(nn)
		if into > 0:
			v += nn * into * 1.15; v *= .985; speed = v.dot(f); slip = v.dot(r)
			if into > 3: hits += 1
			if c.get_collider().has_meta("veh"): traffic.bump(c.get_collider(), 2.5)
		mv = c.get_remainder().slide(nn)
	# vertical
	var y := global_position.y
	if y > gy + .3 or vy > .5: vy -= 14 * dt; grounded = false
	else: grounded = true
	if grounded:
		var ny := lerpf(y, gy, 1 - exp(-22 * dt)); vy = 0; y = maxf(ny, gy - .12)
	else:
		y += vy * dt
		if y <= gy: y = gy; vy = 0; grounded = true
	global_position.y = y
	if grounded and h.min() > -INF:
		var a := atan2((h[0] + h[1] - h[2] - h[3]) / 2, WB * 2); speed -= 5.0 * sin(a) * dt
		pitch = lerpf(pitch, a, 1 - exp(-12 * dt)); roll = lerpf(roll, atan2((h[1] + h[3] - h[0] - h[2]) / 2, TW * 2), 1 - exp(-12 * dt))
	model.rotation = Vector3(pitch + clampf(-gas, -1, 1) * -.012, 0, roll + clampf(yr * speed * .004, -.05, .05) * -1)
	for i in 4:
		wheels[i].rotation = Vector3(wheels[i].rotation.x - speed * dt / .31, ang if i < 2 else 0.0, 0)
	engine.pitch_scale = clampf(.75 + fmod(absf(speed), 11.5) / 11.5 * .75 + absf(speed) * .018, .5, 3); engine.volume_db = -21 + absf(gas) * 5
	if Engine.get_physics_frames() % 10 == 0:
		var p: PackedVector3Array = main.routes.south; var bd := INF
		for i in range(0, p.size(), 3):
			var d := p[i].distance_squared_to(global_position)
			if d < bd: bd = d; s_along = i * main.step
		if started and not finished and s_along > p.size() * main.step - 75 and bd < 900: finished = true

func _process(dt: float) -> void:
	var t := get_global_transform_interpolated(); var p := t.origin
	cam_yaw = lerp_angle(cam_yaw, yaw, 1 - exp(-6.5 * dt))
	var f := Vector3(-sin(cam_yaw), 0, -cos(cam_yaw)); var f0 := Vector3(-sin(yaw), 0, -cos(yaw)); var k := clampf(speed / 40, 0, 1)
	model.visible = cam_mode != 2
	if cam_mode == 2: cam.global_position = p + Vector3.UP * 1.25 + f0 * .7; cam.look_at(cam.global_position + f0 * 10 + Vector3.UP * (tan(pitch) * 10 - .3))
	else:
		var dd := (5.6 if cam_mode == 0 else 10.5) + k * 1.2
		cam.global_position = p - f * dd + Vector3.UP * ((2.15 if cam_mode == 0 else 4.4) - tan(pitch) * dd * .8); cam.look_at(p + Vector3.UP * 1.15 + f * 3)
	cam.fov = lerpf(66, 80, k)
