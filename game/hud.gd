extends CanvasLayer
var main; var car
var root: Control; var spd: Label; var info: Label; var msg: Label; var sub: Label; var map: Control; var start: Control; var hint: Label
var pts := {}; var btn := {}; var font: Font

func lab(sz: int, pos: Vector2, preset: int, al := HORIZONTAL_ALIGNMENT_LEFT, p: Control = null) -> Label:
	var l := Label.new(); l.add_theme_font_override("font", font); l.add_theme_font_size_override("font_size", sz)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, .7)); l.add_theme_constant_override("outline_size", 7)
	l.horizontal_alignment = al; l.mouse_filter = Control.MOUSE_FILTER_IGNORE; (p if p else root).add_child(l)
	l.set_anchors_and_offsets_preset(preset); l.position += pos; l.grow_horizontal = [Control.GROW_DIRECTION_END, Control.GROW_DIRECTION_BOTH, Control.GROW_DIRECTION_BEGIN][al]; return l

func _ready() -> void:
	font = FontVariation.new(); var sy := SystemFont.new(); font.base_font = ThemeDB.fallback_font; font.fallbacks = [load("res://assets/bengali.woff2"), sy]
	root = Control.new(); root.set_anchors_preset(Control.PRESET_FULL_RECT); root.mouse_filter = Control.MOUSE_FILTER_IGNORE; add_child(root)
	spd = lab(54, Vector2(-28, 18), Control.PRESET_TOP_RIGHT, HORIZONTAL_ALIGNMENT_RIGHT)
	info = lab(22, Vector2(24, 18), Control.PRESET_TOP_LEFT)
	map = Control.new(); map.size = Vector2(150, 170); map.position = Vector2(24, 92); map.mouse_filter = Control.MOUSE_FILTER_IGNORE; map.draw.connect(_draw_map); root.add_child(map)
	var lo := Vector2.INF; var hi := -Vector2.INF
	for p in main.routes.south: lo = lo.min(Vector2(p.x, p.z)); hi = hi.max(Vector2(p.x, p.z))
	var k: float = minf(130 / (hi.x - lo.x), 150 / (hi.y - lo.y))
	pts = {"lo": lo, "k": k, "l": PackedVector2Array()}
	for i in range(0, main.routes.south.size(), 8): pts.l.append(mp(main.routes.south[i]))
	start = ColorRect.new(); start.color = Color(.02, .07, .05, .45); start.set_anchors_preset(Control.PRESET_FULL_RECT); start.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.add_child(start)
	msg = lab(64, Vector2(0, -120), Control.PRESET_CENTER, HORIZONTAL_ALIGNMENT_CENTER); msg.text = "Full Tank, No Plan"
	hint = lab(24, Vector2(0, 90), Control.PRESET_CENTER_TOP, HORIZONTAL_ALIGNMENT_CENTER)
	sub = lab(24, Vector2(0, -20), Control.PRESET_CENTER, HORIZONTAL_ALIGNMENT_CENTER)
	sub.text = "জালুকবাৰীৰ পৰা গড়চুকলৈ\n\nTap or press Enter to drive\n\nArrows / WASD drive    Space handbrake    C camera\nH horn    R back to road    P autopilot    G graphics"
	for b in [["left", "◀", 0], ["right", "▶", 1], ["brake", "■", 2], ["gas", "▲", 3]]:
		var c := Panel.new(); var st := StyleBoxFlat.new(); st.bg_color = Color(0, 0, 0, .32); st.set_corner_radius_all(20); st.border_color = Color(1, 1, 1, .5); st.set_border_width_all(2)
		c.add_theme_stylebox_override("panel", st); c.size = Vector2(120, 120); c.mouse_filter = Control.MOUSE_FILTER_IGNORE; root.add_child(c)
		c.draw.connect(_arrow.bind(c, b[0])); btn[b[0]] = c; c.visible = false

func _arrow(c: Control, k: String) -> void:
	var a: PackedVector2Array = {"left": [[40, 60], [76, 36], [76, 84]], "right": [[80, 60], [44, 36], [44, 84]], "gas": [[60, 36], [86, 80], [34, 80]], "brake": [[60, 84], [34, 40], [86, 40]]}[k].map(func(q): return Vector2(q[0], q[1]))
	c.draw_colored_polygon(a, Color(1, 1, 1, .9))

func mp(p: Vector3) -> Vector2: return (Vector2(p.x, p.z) - pts.lo) * pts.k + Vector2(10, 10)

func _draw_map() -> void:
	map.draw_style_box(_bg(), Rect2(Vector2.ZERO, map.size)); map.draw_polyline(pts.l, Color(.95, .8, .2), 4, true)
	map.draw_circle(pts.l[-1], 5, Color(.2, .9, .45)); map.draw_circle(mp(car.global_position), 6, Color.WHITE); map.draw_circle(mp(car.global_position), 4, Color(.85, .1, .1))

func _bg() -> StyleBoxFlat:
	var s := StyleBoxFlat.new(); s.bg_color = Color(0, 0, 0, .42); s.set_corner_radius_all(12); return s

func _input(e: InputEvent) -> void:
	if not car.started:
		if (e is InputEventScreenTouch and e.pressed) or (e is InputEventMouseButton and e.pressed) or (e is InputEventKey and e.pressed): _go()
		return
	if car.finished and (e is InputEventScreenTouch or e is InputEventMouseButton) and e.pressed:
		if Rect2(msg.global_position, msg.size + Vector2(0, 200)).has_point(e.position): car.restart(); return
	if e is InputEventScreenTouch:
		for k in btn: btn[k].visible = true
		tch[e.index] = e.position
		if not e.pressed: tch.erase(e.index)
	elif e is InputEventScreenDrag: tch[e.index] = e.position
	for k in btn: car.touch[k] = btn[k].visible and tch.values().any(func(q): return btn[k].get_global_rect().grow(12).has_point(q))
var tch := {}

func _go() -> void:
	car.started = true; start.visible = false; msg.text = ""; sub.text = ""; car.engine.play()

func _process(_dt: float) -> void:
	var z := root.size
	btn.left.position = Vector2(24, z.y - 146); btn.right.position = Vector2(160, z.y - 146); btn.gas.position = Vector2(z.x - 146, z.y - 146); btn.brake.position = Vector2(z.x - 282, z.y - 146)
	spd.text = "%d km/h" % roundi(absf(car.speed) * 3.6)
	var left: float = maxf(0, main.data.marks.south[1] - car.s_along) / 1000
	info.text = "গড়চুক  %.1f km\n%d:%02d%s" % [left, int(car.time) / 60, int(car.time) % 60, ("   autopilot" if car.auto else "") + "   " + main.fx.label()]
	hint.text = "The road ends here for now, so you have been turned around" if car.turned > 0 else ""
	map.queue_redraw()
	if car.finished and msg.text == "": msg.text = "গড়চুক!"; sub.text = "%d:%02d from Jalukbari, %d bumps\nBackspace or tap here to restart. Or turn around and drive back." % [int(car.time) / 60, int(car.time) % 60, car.hits]
	elif not car.finished and car.started and msg.text != "": msg.text = ""; sub.text = ""
	if OS.has_feature("web") and Engine.get_process_frames() % 4 == 0:
		JavaScriptBridge.eval("window.gd={s:%f,v:%f,x:%f,y:%f,z:%f,f:%d,fin:%s,hits:%d,g:%s}" % [car.s_along, car.speed, car.global_position.x, car.global_position.y, car.global_position.z, Engine.get_frames_per_second(), car.finished, car.hits, car.grounded])
		var q = JavaScriptBridge.eval("var q=window.gq;window.gq=null;q")
		if q != null: main.fx.locked = true; main.fx.set_q(int(q))
		var tp = JavaScriptBridge.eval("var t=window.tp;window.tp=null;t")   # debug: jump to a distance along the route
		if tp != null: car.place("south", float(tp))
