extends Control
# The rear-view mirror at the top of the screen: a small second camera looking back, drawn every other frame and without shadows to keep it cheap.
var main; var car; var vp: SubViewport; var cam: Camera3D; var pic: TextureRect; var tick := 0
const SIZE := Vector2(372, 104); const EDGE := 5.0

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE; size = SIZE; vp = SubViewport.new(); vp.size = Vector2i(496, 132); vp.render_target_update_mode = SubViewport.UPDATE_DISABLED; vp.positional_shadow_atlas_size = 0; add_child(vp)
	cam = Camera3D.new(); cam.cull_mask = 1 | 2 | 32 | 128; cam.near = .1; cam.far = 260; cam.fov = 19; vp.add_child(cam); cam.make_current(); cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	var e: Environment = main.env.duplicate(); e.ssao_enabled = false; e.glow_enabled = false; e.adjustment_enabled = false; e.fog_enabled = true; e.fog_light_color = Color(.82, .85, .88); e.fog_mode = Environment.FOG_MODE_DEPTH; e.fog_density = .84; e.fog_depth_begin = 20.0; e.fog_depth_end = 4200.0; e.fog_depth_curve = .62; e.fog_sky_affect = 0.0; cam.environment = e
	e.sky = e.sky.duplicate()   # see fx.gd
	pic = TextureRect.new(); pic.texture = vp.get_texture(); pic.flip_h = true; pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; pic.mouse_filter = Control.MOUSE_FILTER_IGNORE; pic.position = Vector2(EDGE, EDGE) * .8; pic.size = SIZE - Vector2(EDGE, EDGE) * 1.6; add_child(pic)
	var f := Panel.new(); f.mouse_filter = Control.MOUSE_FILTER_IGNORE; f.size = SIZE; var s := StyleBoxFlat.new(); s.draw_center = false; s.set_border_width_all(int(EDGE)); s.border_color = Color(.035, .035, .04); s.set_corner_radius_all(14); s.corner_detail = 8; f.add_theme_stylebox_override("panel", s); add_child(f)

func aim() -> void:   # from the tail end, so that one's own car is not in the way
	var t: Transform3D = car.get_global_transform_interpolated(); var b := t.basis * Basis(Vector3.RIGHT, car.pitch); cam.global_transform = Transform3D(Basis(-b.x, b.y, -b.z), t.origin + b.y * maxf(1.25, car.tall - .20) + b.z * maxf(1.2, car.tail - .1))

func _process(_dt: float) -> void:
	position = Vector2((get_parent().size.x - SIZE.x) / 2, 12)
	cam.far = [140.0, 170.0, 230.0][main.fx.q]
	if main.warm: cam.global_transform = car.cam.global_transform; cam.fov = 66; vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS; return
	tick += 1; cam.fov = 19
	if visible and tick % (3 if main.fx.q == 0 else 2) == 0: aim(); vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	elif not visible or vp.render_target_update_mode != SubViewport.UPDATE_ONCE: vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
