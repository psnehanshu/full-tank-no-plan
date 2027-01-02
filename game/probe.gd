extends Label
# Only in test builds of the app: one line with the state of things, below it for a while how long the last freezes were and where the time went, and a button on the start screen that measures what each effect costs on this device.
var main; var t: Array[int] = [0, 0, 0, 0]; var n := 0; var left := 0.0; var lines := []; var acc := 0.0; var count := 0; var begun := 0; var head := ""; var power = null; var room := ""; var asked := -99999; var button: Button; var busy := false
const LIMIT := 120.0   # ms

func _ready() -> void:
	z_index = 50; position = Vector2(16, 124); size.x = 400; add_theme_font_size_override("font_size", 15); add_theme_color_override("font_outline_color", Color.BLACK); add_theme_constant_override("outline_size", 6); mouse_filter = Control.MOUSE_FILTER_IGNORE
	if Engine.has_singleton("AndroidRuntime"): power = Engine.get_singleton("AndroidRuntime").getApplicationContext().getSystemService("power")
	button = Button.new(); button.text = "  Measure (40 s)  "; button.position = Vector2(8, -100); button.add_theme_font_size_override("font_size", 24); button.pressed.connect(measure); add_child(button); mouse_filter = Control.MOUSE_FILTER_PASS
	get_tree().physics_frame.connect(step); get_tree().process_frame.connect(go)
	RenderingServer.frame_pre_draw.connect(func(): t[2] = Time.get_ticks_usec()); RenderingServer.frame_post_draw.connect(func(): t[3] = Time.get_ticks_usec())

func step() -> void:
	n += 1
	if n == 1: frame()
func go() -> void:
	if n == 0: frame()
	n = 0; t[1] = Time.get_ticks_usec()

func km() -> float: return (main.sta_of("south", main.car.s_along) + 72) * .05
func sharp() -> String: return "%s x%.2f" % [main.fx.NAMES[main.fx.q], get_viewport().scaling_3d_scale]

func frame() -> void:   # a new frame begins: how long was the last one?
	var now := Time.get_ticks_usec(); var ms: float = (now - t[0]) / 1000.0
	if t[0] and ms > LIMIT and main.car.started and not main.warm and t[3] > t[0]:
		lines.push_front("%d ms: chip %d, drawing %d, game %d   (%s, km %.1f)%s" % [ms, (now - t[3]) / 1000, (t[3] - t[2]) / 1000, (t[2] - t[0]) / 1000, sharp(), km(), "  loading " + main.stream.slow if main.stream.slow else ""])
		lines.resize(mini(lines.size(), 5)); left = 15.0
	main.stream.slow = ""; t[0] = now

func heat() -> String:   # Android: 0 cool, 3 and more: slowed down. Second number: how close to being slowed down, 100 %
	if not power: return ""
	if Time.get_ticks_msec() - asked > 12000: asked = Time.get_ticks_msec(); var h = power.getThermalHeadroom(5); room = " %d%%" % (h * 100) if h is float and is_finite(h) else ""
	return ", heat %s%s" % [power.getCurrentThermalStatus(), room]

func measure() -> void:
	busy = true; button.visible = false; main.hud.pick(1)   # the tap has also changed the vehicle
	var f = main.fx; var c = main.car; var h = main.hud; var wish: int = f.wish; f.choose(2)
	while main.warm or h.veil: await get_tree().process_frame
	h._go(); c.place("south", main.s_of("south", -60.5)); text = "Measuring…"
	for i in 5: await get_tree().process_frame
	while main.stream.left() > 0: await get_tree().process_frame
	for o in [c.traffic, main.walkers]: o.process_mode = Node.PROCESS_MODE_DISABLED
	Engine.max_fps = 0; DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED); var v := get_viewport(); var full: float = v.scaling_3d_scale
	var trees := []; var shades := []
	for k in main.herd.kinds: if k.begins_with("tree"): for l in main.herd.kinds[k].lv: (shades if l.o.cast_shadow == 3 else trees).append(l.o)
	var away := func(a: Array, on: bool): for o in a: o.position.y = -5000.0 if on else 0.0
	var all := [["all", func(_on): pass], ["no shadows", func(on): main.sun.shadow_enabled = not on], ["no tree shadows", func(on): away.call(shades, on)], ["no trees", func(on): away.call(trees, on)], ["no haze/blur", func(on): f.post.visible = not on], ["no occlusion", func(on): main.env.ssao_enabled = not on], ["no glow", func(on): main.env.glow_enabled = not on],
		["no puddles", func(on): f.dry = on], ["no mirror", func(on): h.rear.visible = not on], ["no smoothing", func(on): v.msaa_3d = Viewport.MSAA_DISABLED if on else Viewport.MSAA_2X], ["half sharp", func(on): v.scaling_3d_scale = full * .5 if on else full], ["Medium", func(on): f.set_q(1 if on else 2)], ["Low", func(on): f.set_q(0 if on else 2)], ["all again", func(_on): pass]]
	var out := ["%s, %s, sharp %.2f, screen %d Hz" % [RenderingServer.get_video_adapter_name(), v.size, full, DisplayServer.screen_get_refresh_rate()], "start" + heat()]
	for a in all:
		a[1].call(true); f.warm = -1e9; var t0 := Time.get_ticks_msec()
		while Time.get_ticks_msec() - t0 < 1000: await get_tree().process_frame
		var k := 0; t0 = Time.get_ticks_msec()
		while Time.get_ticks_msec() - t0 < 1600: await get_tree().process_frame; k += 1
		out.append("%s: %.1f ms" % [a[0], float(Time.get_ticks_msec() - t0) / k]); a[1].call(false); text = "\n".join(out)
	out.append("end" + heat()); text = "\n".join(out) + "\nDone. A screenshot of this, please. Then go back twice."
	Engine.max_fps = 60; DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED); f.choose(wish)
	for o in [c.traffic, main.walkers]: o.process_mode = Node.PROCESS_MODE_INHERIT
	while c.started: await get_tree().process_frame
	busy = false

func _process(dt: float) -> void:
	button.visible = not main.car.started and not main.warm and not busy
	if busy: return
	if not main.car.started: begun = Time.get_ticks_msec(); text = ""; return
	acc += dt; count += 1; left -= dt
	if acc > 1:
		var fps := count / acc; acc = 0.0; count = 0; var s := (Time.get_ticks_msec() - begun) / 1000
		head = "%d fps, %s, %.1f M triangles, %d MB, %d:%02d min, km %.1f%s" % [fps, sharp(), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1e6, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576, s / 60, s % 60, km(), heat()]
		if left < 0: lines.clear()
		text = head + "\n" + "\n".join(lines)
