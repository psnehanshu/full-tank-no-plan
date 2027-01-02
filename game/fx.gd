extends Node3D
# Screen effects, mirrored camera for wet-road reflections, particles, and quality levels that adapt to the device.
var main; var car
var post: MeshInstance3D; var pm: ShaderMaterial; var vp: SubViewport; var rc: Camera3D
var q := 2; var locked := false; var prev := Projection(); var has_prev := false
var dust: CPUParticles3D; var smoke: CPUParticles3D; var motes: CPUParticles3D
var acc := 0.0; var frames := 0; var warm := 0.0
const ROADS := ["road", "road2", "road3", "roadt", "side", "lane"]
const NAMES := ["Low", "Medium", "High"]

var wish := -1; var ready_ := 2   # what the player chose, -1: automatic; the highest level whose shaders the browser has built already

func label() -> String: return "Graphics: " + (NAMES[wish] if wish >= 0 else "Auto")
const NEAR := 130.0           # what puddles mirror: only things this close
const EASE := [1.0, .8, .65]; var hand := false; var dry := false; var eased := 0; var bad := 0   # sharpness of the picture when the device cannot keep up, see relieve()

func usual() -> int: return 1 if DisplayServer.is_touchscreen_available() else 2

func choose(n: int) -> void:   # from the start screen or with G
	eased = 0; bad = 0; wish = n; locked = n >= 0; var to := n if n >= 0 else usual()
	main.keep("gfx", str(n))
	if to <= ready_: set_q(to); return
	main.warm = preload("res://warm.gd").new(); main.warm.main = main; main.add_child(main.warm); main.hud.cover("Preparing %s graphics…" % NAMES[to].to_lower())   # a better level than the one the game was loaded for
	for i in 3: await get_tree().process_frame
	await main.warm.run(to, ready_ + 1); main.hud.cover("")

func _ready() -> void:
	process_priority = 100   # after the car has moved the camera
	hand = main.app; if hand: Engine.max_fps = 60   # many phones would run at 120, get hot within minutes and then slow down a lot
	pm = main.shd("post", {"sun_dir": main.SUN}); pm.render_priority = -128   # first of the transparent pass, so particles draw on top
	post = MeshInstance3D.new(); post.mesh = QuadMesh.new(); post.mesh.size = Vector2(2, 2); post.material_override = pm; post.extra_cull_margin = 16000; post.layers = 4
	post.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(post)
	vp = SubViewport.new(); vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS; vp.msaa_3d = Viewport.MSAA_DISABLED; add_child(vp)
	rc = Camera3D.new(); rc.cull_mask = 1 | 32 | 64; rc.near = .1; rc.far = NEAR; vp.add_child(rc); rc.make_current()
	var e: Environment = main.env.duplicate(); e.ssao_enabled = false; e.glow_enabled = false; e.adjustment_enabled = false; e.tonemap_mode = Environment.TONE_MAPPER_LINEAR; e.tonemap_exposure = 1.0; rc.environment = e
	e.sky = e.sky.duplicate()   # a sky of its own: with one sky for views whose haze differs, Godot rebuilds its reflections all the time
	for k in ROADS: main.mats[k].set_shader_parameter("refl", vp.get_texture())
	dust = main.puff(Color(.50, .41, .30, .30), 36, 1.6, .4, 3.0); smoke = main.puff(Color(.82, .82, .82, .30), 36, 1.3, .3, 2.6)
	for p in [dust, smoke]: p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX; p.emission_box_extents = Vector3(.75, .05, .15); p.direction = Vector3(0, .6, .7); p.initial_velocity_min = .6; p.initial_velocity_max = 2.2; p.gravity = Vector3(0, .35, 0); p.position = Vector3(0, .2, 1.3); car.add_child(p)
	motes = main.puff(Color(1, .92, .7, .55), 60, 6, .02, .035); motes.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX; motes.emission_box_extents = Vector3(14, 3, 14); motes.direction = Vector3(1, .1, .3); motes.initial_velocity_max = .7; motes.gravity = Vector3.ZERO; motes.preprocess = 6; add_child(motes); motes.emitting = true
	if main.kept("gfx") in ["0", "1", "2"]: wish = int(main.kept("gfx")); locked = true
	set_q(wish if wish >= 0 else usual())

func set_q(n: int) -> void:
	q = n; main.herd.tune(q); main.sight(q); if main.stream: main.stream.span = [[3, 2], [4, 3], [4, 3]][q]
	if q < 2: vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	for k in ROADS: main.mats[k].set_shader_parameter("refl_on", 1.0 if q == 2 else 0.0)
	post.visible = q > 0; main.env.ssao_enabled = q == 2; main.env.glow_enabled = q > 0; motes.visible = q > 0
	# with the post pass off, plain distance fog stands in for the haze. Fog, split count and filter stay the same on every level, because changing them makes the browser rebuild all shaders mid-drive
	main.env.fog_enabled = true; main.env.fog_light_color = Color(.82, .85, .88); main.env.fog_mode = Environment.FOG_MODE_DEPTH; main.env.fog_density = .84 if q == 0 else 0.0; main.env.fog_depth_begin = 20.0; main.env.fog_depth_end = 4200.0; main.env.fog_depth_curve = .62; main.env.fog_sky_affect = 0.0
	main.sun.directional_shadow_max_distance = [70, 110, 140][q]; RenderingServer.directional_shadow_atlas_set_size([1024, 2048, 2048 if hand else 4096][q], true)
	get_viewport().scaling_3d_scale = [.75, .9, 1.0][q] * EASE[eased] * (.8 if hand else 1.0);   # a phone has more pixels than one can tell apart
	get_viewport().msaa_3d = Viewport.MSAA_DISABLED if q == 0 else Viewport.MSAA_2X
	acc = 0; frames = 0; warm = 0

func fresh() -> void:   # a new drive gets the chosen level again
	if eased == 0 and (wish < 0 or q == wish) or wish > ready_: return
	eased = 0; bad = 0; set_q(wish if wish >= 0 else q)

func relieve(fps: float) -> void:   # the chosen level is too much for the device, or became too much because it got hot: first a little less sharp, then a level down
	if eased < 2 and q > 0: eased += 1; set_q(q); warm = 2
	elif fps < 15 and q > 0: eased = 0; set_q(q - 1); main.hud.say("Graphics eased to %s, the device could not keep up" % NAMES[q].to_lower())

func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and e.physical_keycode == KEY_G and car.started: choose(mini((q + 2) % 3, ready_))   # never a level that would have to be prepared first

func _process(dt: float) -> void:
	var c: Camera3D = car.cam; var xf := c.global_transform
	var vt := Transform3D(xf.basis.orthonormalized(), xf.origin).affine_inverse(); var now := c.get_camera_projection() * Projection(vt)
	var ct: Transform3D = car.get_global_transform_interpolated()
	pm.set_shader_parameter("prev_vp", prev); pm.set_shader_parameter("car_inv", ct.affine_inverse()); pm.set_shader_parameter("ground_y", ct.origin.y); pm.set_shader_parameter("car_size", Vector4(car.shape.shape.size.x / 2 + .28 + absf(sin(car.model.rotation.z)) * 1.3, car.tall + car.head + .10, car.long_ + .16, car.shape.position.z))
	pm.set_shader_parameter("blur_k", clampf(.55 / 60.0 / maxf(dt, .004), 0, 1) if has_prev and q > 0 else 0.0); prev = now; has_prev = true
	var fw := -xf.basis.z; var ahead: float = fw.dot(main.SUN); var uv := Vector2(.5, .5)
	if ahead > .05: uv = c.unproject_position(xf.origin + main.SUN * 1000) / get_viewport().get_visible_rect().size; uv.y = uv.y
	pm.set_shader_parameter("sun_uv", uv); pm.set_shader_parameter("sun_vis", smoothstep(.15, .6, ahead) if q > 0 else 0.0)
	if q == 2 and not dry and (main.warm or Engine.get_process_frames() % 2):   # mirror the camera in the road surface under the car. Takes turns with the rear-view mirror
		var s := get_viewport().get_visible_rect().size; var sz := Vector2i(s * get_viewport().get_screen_transform().get_scale() * .4).clamp(Vector2i(64, 64), Vector2i(900, 560))
		if vp.size != sz: vp.size = sz
		var n: Vector3 = (Basis(Vector3.UP, car.yaw) * Basis(Vector3.RIGHT, car.pitch)).y; var p: Vector3 = ct.origin; var pl := Vector4(n.x, n.y, n.z, -n.dot(p))
		for k in ROADS: main.mats[k].set_shader_parameter("plane", pl)
		var b := xf.basis.orthonormalized(); var o := xf.origin - n * 2 * n.dot(xf.origin - p); var m := func(v: Vector3) -> Vector3: return v - n * 2 * n.dot(v)
		rc.global_transform = Transform3D(Basis(m.call(b.x), -m.call(b.y), m.call(b.z)), o); rc.fov = c.fov; vp.render_target_update_mode = SubViewport.UPDATE_ONCE
		var see := rc.get_camera_projection() * Projection(rc.global_transform.affine_inverse())
		for k in ROADS: main.mats[k].set_shader_parameter("refl_vp", see)
	motes.global_position = ct.origin + fw * 12 + Vector3.UP * 2
	for p in [dust, smoke]: p.position.z = car.wb + .08; p.emission_box_extents.x = maxf(car.tw, .12) + .05
	dust.emitting = car.grounded and not car.on_tar and absf(car.speed) > 4 and q > 0
	smoke.emitting = car.grounded and car.on_tar and absf(car.slip) > 1.6 and absf(car.speed) > 5
	if car.finished or main.warm or locked and not car.started: return
	warm += dt; if warm < 3: return
	acc += dt; frames += 1
	if locked:
		if acc < 1.5: return
		var fps := frames / acc; bad = bad + 1 if fps < 26 else 0; acc = 0; frames = 0
		if fps < 15 or bad > 2: bad = 0; relieve(fps)
		return
	if acc > 4: # step down when the device cannot keep up
		if frames / acc < 33 and q > 0: set_q(q - 1)
		acc = 0; frames = 0
