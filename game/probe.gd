extends Label
# Only in test builds of the app: after a freeze, says for a while how long it was and where the time went. Shows nothing as long as the game runs smoothly.
var main; var t: Array[int] = [0, 0, 0, 0]; var n := 0; var left := 0.0; var lines := []
const LIMIT := 120.0   # ms

func _ready() -> void:
	z_index = 50; position = Vector2(16, 76); add_theme_font_size_override("font_size", 17); add_theme_color_override("font_outline_color", Color.BLACK); add_theme_constant_override("outline_size", 6); mouse_filter = Control.MOUSE_FILTER_IGNORE
	get_tree().physics_frame.connect(step); get_tree().process_frame.connect(go)
	RenderingServer.frame_pre_draw.connect(func(): t[2] = Time.get_ticks_usec()); RenderingServer.frame_post_draw.connect(func(): t[3] = Time.get_ticks_usec())

func step() -> void:
	n += 1
	if n == 1: frame()
func go() -> void:
	if n == 0: frame()
	n = 0; t[1] = Time.get_ticks_usec()
func frame() -> void:   # a new frame begins: how long was the last one?
	var now := Time.get_ticks_usec(); var ms: float = (now - t[0]) / 1000.0
	if t[0] and ms > LIMIT and main.car.started and not main.warm and t[3] > t[0]:
		lines.push_front("Freeze of %d ms: moving %d, game %d, drawing %d, waiting for the graphics chip %d%s   (%s, km %.1f)" % [ms, (t[1] - t[0]) / 1000, (t[2] - t[1]) / 1000, (t[3] - t[2]) / 1000, (now - t[3]) / 1000, "\n     loading: " + main.stream.slow if main.stream.slow else "", main.fx.NAMES[main.fx.q], main.sta_of("south", main.car.s_along) / 1000.0])
		lines.resize(mini(lines.size(), 4)); text = "\n".join(lines); left = 12.0
	main.stream.slow = ""; t[0] = now

func _process(dt: float) -> void:
	left -= dt; if left < 0 and text: text = ""
