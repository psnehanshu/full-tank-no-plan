extends CanvasLayer
var main; var car
var root: Control; var spd: Label; var info: Label; var msg: Label; var sub: Label; var map: Control; var start: Control; var hint: Label
var pts := {}; var font: Font; var pad: Control
var fingers := {}       # finger index -> {role, o: where it landed, p: where it is}
var touchy := OS.has_feature("web_android") or OS.has_feature("web_ios")
const REACH := 110.0    # sideways thumb travel for full steering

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
	if touchy: sub.text = "জালুকবাৰীৰ পৰা গড়চুকলৈ\n\nTap to drive\n\nLeft side: top half is gas, bottom half is brake\nRight side: slide your thumb left or right to steer"
	pad = Control.new(); pad.set_anchors_preset(Control.PRESET_FULL_RECT); pad.mouse_filter = Control.MOUSE_FILTER_IGNORE; pad.draw.connect(_draw_pad); root.add_child(pad); root.move_child(pad, 0)

func _draw_pad() -> void:   # left half: gas above, brake below.  right half: a steering stick that appears under the thumb
	if not touchy or not car.started: return
	var z := root.size; var w := z.x / 2; var h := z.y / 2
	for a in [["GAS", Rect2(10, 10, w - 20, h - 15), car.touch.gas, -1.0], ["BRAKE", Rect2(10, h + 5, w - 20, h - 15), car.touch.brake, 1.0]]:
		var s := StyleBoxFlat.new(); s.set_corner_radius_all(24); s.set_border_width_all(2); s.bg_color = Color(1, 1, 1, .16 if a[2] else .03); s.border_color = Color(1, 1, 1, .55 if a[2] else .20); pad.draw_style_box(s, a[1])
		var c: Vector2 = a[1].get_center(); var k: float = a[3]; var ink := Color(1, 1, 1, .95 if a[2] else .5)
		pad.draw_colored_polygon(PackedVector2Array([c + Vector2(0, 30 * k - 14), c + Vector2(-32, -22 * k - 14), c + Vector2(32, -22 * k - 14)]), ink); pad.draw_string(font, c + Vector2(-80, 52), a[0], HORIZONTAL_ALIGNMENT_CENTER, 160, 24, ink)
	var o := Vector2(z.x * .75, z.y * .70); var x := 0.0; var on := false
	for f in fingers.values():
		if f.role == "steer": on = true; o = Vector2(f.o.x, f.o.y); x = f.p.x - f.o.x
	var i := Color(1, 1, 1, .9 if on else .35); pad.draw_line(o - Vector2(REACH, 0), o + Vector2(REACH, 0), Color(0, 0, 0, .28 if on else .16), 64, true)
	for s in [-1.0, 1.0]: pad.draw_circle(o + Vector2(REACH * s, 0), 32, Color(0, 0, 0, .28 if on else .16)); pad.draw_colored_polygon(PackedVector2Array([o + Vector2((REACH + 16) * s, 0), o + Vector2((REACH - 6) * s, -15), o + Vector2((REACH - 6) * s, 15)]), i)
	pad.draw_circle(o + Vector2(x, 0), 40, Color(1, 1, 1, .75 if on else .28))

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
		touchy = true
		if e.pressed: fingers[e.index] = {"role": "steer" if e.position.x >= root.size.x / 2 else "pedal", "o": e.position, "p": e.position}
		else: fingers.erase(e.index)
	elif e is InputEventScreenDrag and fingers.has(e.index):
		var f: Dictionary = fingers[e.index]; f.p = e.position
		if f.role == "steer": f.o.x = clampf(f.o.x, f.p.x - REACH, f.p.x + REACH)   # the stick follows the thumb, so turning back responds at once
	else: return
	var t := {"gas": false, "brake": false, "steer": 0.0}
	for f in fingers.values():
		if f.role == "pedal": t["gas" if f.p.y < root.size.y / 2 else "brake"] = true
		else:
			var x: float = (f.p.x - f.o.x) / REACH
			t.steer = signf(x) * pow(maxf(0, absf(x) - .06) / .94, 1.25)
	car.touch = t

func _go() -> void:
	car.started = true; start.visible = false; msg.text = ""; sub.text = ""; car.engine.play()
	if OS.has_feature("web"): JavaScriptBridge.eval("document.body.classList.add('driving')")   # the page hides the map credit

func _process(_dt: float) -> void:
	pad.queue_redraw()
	spd.text = "%d km/h" % roundi(absf(car.speed) * 3.6)
	var left: float = maxf(0, main.data.marks.south[1] - car.s_along) / 1000
	info.text = "গড়চুক  %.1f km\n%d:%02d%s" % [left, int(car.time) / 60, int(car.time) % 60, ("   autopilot" if car.auto else "") + "   " + main.fx.label()]
	hint.text = "The road ends here for now, so you have been turned around" if car.turned > 0 else ""
	map.queue_redraw()
	if car.finished and msg.text == "": msg.text = "গড়চুক!"; sub.text = "%d:%02d from Jalukbari, %d bumps\nBackspace or tap here to restart. Or turn around and drive back." % [int(car.time) / 60, int(car.time) % 60, car.hits]
	elif not car.finished and car.started and msg.text != "": msg.text = ""; sub.text = ""
	if OS.has_feature("web") and Engine.get_process_frames() % 4 == 0:
		JavaScriptBridge.eval("window.gd={s:%f,v:%f,x:%f,y:%f,z:%f,f:%d,fin:%s,hits:%d,g:%s,t:%s,yaw:%f,w:%d,h:%d}" % [car.s_along, car.speed, car.global_position.x, car.global_position.y, car.global_position.z, Engine.get_frames_per_second(), car.finished, car.hits, car.grounded, JSON.stringify(car.touch), car.yaw, root.size.x, root.size.y])
		var q = JavaScriptBridge.eval("var q=window.gq;window.gq=null;q")
		if q != null: main.fx.locked = true; main.fx.set_q(int(q))
		var tp = JavaScriptBridge.eval("var t=window.tp;window.tp=null;t")   # debug: jump to a distance along the route
		if tp != null: car.place("south", float(tp))
