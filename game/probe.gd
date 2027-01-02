extends Label
# Only in test builds of the app: one line with the state of things, and below it for a while how long the last freezes were and where the time went.
var main; var t: Array[int] = [0, 0, 0, 0]; var n := 0; var left := 0.0; var lines := []; var acc := 0.0; var count := 0; var begun := 0; var head := ""
const LIMIT := 120.0   # ms

func _ready() -> void:
	z_index = 50; position = Vector2(16, 124); size.x = 400; add_theme_font_size_override("font_size", 15); add_theme_color_override("font_outline_color", Color.BLACK); add_theme_constant_override("outline_size", 6); mouse_filter = Control.MOUSE_FILTER_IGNORE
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

func _process(dt: float) -> void:
	if not main.car.started: begun = Time.get_ticks_msec(); text = ""; return
	acc += dt; count += 1; left -= dt
	if acc > 1:
		var fps := count / acc; acc = 0.0; count = 0; var s := (Time.get_ticks_msec() - begun) / 1000
		head = "%d fps, %s, %.1f M triangles, %d MB, %d:%02d min, km %.1f" % [fps, sharp(), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1e6, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576, s / 60, s % 60, km()]
		if left < 0: lines.clear()
		text = head + "\n" + "\n".join(lines)
