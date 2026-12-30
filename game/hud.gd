extends CanvasLayer
var main; var car
var root: Control; var spd: Label; var info: Label; var msg: Label; var sub: Label; var map: Control; var start: Control; var hint: Label
var pts := {}; var font: Font; var pad: Control
var fingers := {}       # finger index -> {role, o: where it landed, p: where it is}
var touchy := OS.has_feature("web_android") or OS.has_feature("web_ios")
const PLACES := [[-34, "Saraighat", Vector2(12, 2)], [7, "Jalukbari", Vector2(12, 0)], [149, "Garchuk", Vector2(-34, -12)], [176, "ISBT", Vector2(-20, 26)], [232, "Lokhra", Vector2(-26, -12)], [346, "Basistha", Vector2(-58, -12)], [370, "Khanapara", Vector2(-78, 26)]]   # survey station, name, where the label sits
const HORN := 58.0       # radius of the horn button
var mouse_horn := false; var went := false
const REACH := 110.0    # sideways thumb travel for full steering

func lab(sz: int, pos: Vector2, preset: int, al := HORIZONTAL_ALIGNMENT_LEFT, p: Control = null) -> Label:
	var l := Label.new(); l.add_theme_font_override("font", font); l.add_theme_font_size_override("font_size", sz)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, .7)); l.add_theme_constant_override("outline_size", 7)
	l.horizontal_alignment = al; l.mouse_filter = Control.MOUSE_FILTER_IGNORE; (p if p else root).add_child(l)
	l.set_anchors_and_offsets_preset(preset); l.position += pos; l.grow_horizontal = [Control.GROW_DIRECTION_END, Control.GROW_DIRECTION_BOTH, Control.GROW_DIRECTION_BEGIN][al]; return l

func _ready() -> void:
	font = FontVariation.new(); var sy := SystemFont.new(); font.base_font = ThemeDB.fallback_font; font.fallbacks = [load("res://assets/bengali.woff2"), sy]
	root = Control.new(); root.set_anchors_preset(Control.PRESET_FULL_RECT); root.mouse_filter = Control.MOUSE_FILTER_IGNORE; add_child(root)
	spd = lab(54, Vector2(24, 8), Control.PRESET_TOP_LEFT)
	info = lab(22, Vector2(26, 84), Control.PRESET_TOP_LEFT)
	map = Control.new(); map.size = Vector2(340, 214); map.mouse_filter = Control.MOUSE_FILTER_IGNORE; map.draw.connect(_draw_map); root.add_child(map)
	var lo := Vector2.INF; var hi := -Vector2.INF
	for p in main.routes.south: lo = lo.min(Vector2(p.x, p.z)); hi = hi.max(Vector2(p.x, p.z))
	var k: float = minf(300 / (hi.x - lo.x), 158 / (hi.y - lo.y))
	pts = {"lo": lo, "k": k, "l": PackedVector2Array()}
	for i in range(0, main.routes.south.size(), 24): pts.l.append(mp(main.routes.south[i]))
	start = ColorRect.new(); start.color = Color(.02, .07, .05, .45); start.set_anchors_preset(Control.PRESET_FULL_RECT); start.mouse_filter = Control.MOUSE_FILTER_IGNORE; start.draw.connect(_draw_cards); root.add_child(start)
	msg = lab(64, Vector2(0, -210), Control.PRESET_CENTER, HORIZONTAL_ALIGNMENT_CENTER)
	hint = lab(24, Vector2(0, 90), Control.PRESET_CENTER_TOP, HORIZONTAL_ALIGNMENT_CENTER)
	sub = lab(24, Vector2(0, 0), Control.PRESET_CENTER, HORIZONTAL_ALIGNMENT_CENTER); _menu()
	pad = Control.new(); pad.set_anchors_preset(Control.PRESET_FULL_RECT); pad.mouse_filter = Control.MOUSE_FILTER_IGNORE; pad.draw.connect(_draw_pad); root.add_child(pad); root.move_child(pad, 0)

func _menu() -> void:   # title and the four places to start from
	car.started = false; start.visible = true; for c in [spd, info, map]: c.visible = false
	msg.text = "Full Tank, No Plan"; sub.position.y = root.size.y / 2 + 70
	sub.text = "Left side: top half is race, bottom half is brake\nRight side: slide your thumb left or right to steer\nTap the map to pick another start" if touchy else "Arrows / WASD drive    Space handbrake    C camera    H horn\nR back to road    P autopilot    G graphics    M start somewhere else"

func card(i: int) -> Rect2:
	var n: int = main.PLACES.size(); var w := minf(250, (root.size.x - 60) / n - 16); var x := root.size.x / 2 - (n * (w + 16) - 16) / 2 + i * (w + 16); return Rect2(x, root.size.y / 2 - 86, w, 126)

func _draw_cards() -> void:
	for i in main.PLACES.size():
		var r := card(i); var p: Array = main.PLACES[i]; var on: bool = i == car.start_at; var b := StyleBoxFlat.new(); b.set_corner_radius_all(14); b.bg_color = Color(.93, .76, .18, .96) if on else Color(.03, .16, .10, .82); b.set_border_width_all(2); b.border_color = Color(1, 1, 1, .55); start.draw_style_box(b, r)
		var ink := Color(.08, .08, .06) if on else Color.WHITE; var z := 26
		while font.get_string_size(p[0], HORIZONTAL_ALIGNMENT_LEFT, -1, z).x > r.size.x - 20: z -= 1
		var y := 21
		while font.get_string_size(p[1], HORIZONTAL_ALIGNMENT_LEFT, -1, y).x > r.size.x - 20: y -= 1
		start.draw_string(font, r.position + Vector2(0, 42), p[0], HORIZONTAL_ALIGNMENT_CENTER, r.size.x, z, ink); start.draw_string(font, r.position + Vector2(0, 74), p[1], HORIZONTAL_ALIGNMENT_CENTER, r.size.x, y, ink)
		start.draw_string(font, r.position + Vector2(0, 106), "%.0f km to drive" % ((main.data.marks.south[1] - main.s_of("south", p[2])) / 1000), HORIZONTAL_ALIGNMENT_CENTER, r.size.x, 18, Color(ink, .8))

func horn_at() -> Vector2: return Vector2(root.size.x - 86, 350)

func _draw_horn() -> void:
	var c := horn_at(); var on: bool = car.honk; var ink := Color(1, 1, 1, .95 if on else .7); pad.draw_circle(c, HORN, Color(0, 0, 0, .5 if on else .3), true, -1, true)
	var u := c + Vector2(-8, -12); pad.draw_colored_polygon(PackedVector2Array([u + Vector2(-18, -8), u + Vector2(-8, -8), u + Vector2(8, -21), u + Vector2(8, 21), u + Vector2(-8, 8), u + Vector2(-18, 8)]), ink)
	for r in [12.0, 21.0]: pad.draw_arc(u + Vector2(8, 0), r, -.85, .85, 12, ink, 4, true)
	pad.draw_string(font, c + Vector2(-50, 34), "HORN", HORIZONTAL_ALIGNMENT_CENTER, 100, 18, ink)

func _draw_pad() -> void:   # left half: race above, brake below.  right half: a steering stick that appears under the thumb
	if not car.started: return
	_draw_horn()
	if not touchy: return
	var z := root.size; var w := z.x / 2; var h := z.y / 2
	for a in [["RACE", Vector2(w / 2, h / 2), car.touch.gas, -1.0], ["BRAKE", Vector2(w / 2, h * 1.5), car.touch.brake, 1.0]]:
		var c: Vector2 = a[1]; var k: float = a[3]; var ink := Color(1, 1, 1, 1.0 if a[2] else .8); var g := 1.2 if a[2] else 1.0
		pad.draw_colored_polygon(PackedVector2Array([c + Vector2(0, 37 * k * g - 14), c + Vector2(-39 * g, -26 * k * g - 14), c + Vector2(39 * g, -26 * k * g - 14)]), Color(0, 0, 0, .28))
		pad.draw_colored_polygon(PackedVector2Array([c + Vector2(0, 30 * k * g - 14), c + Vector2(-32 * g, -22 * k * g - 14), c + Vector2(32 * g, -22 * k * g - 14)]), ink); pad.draw_string_outline(font, c + Vector2(-80, 52), a[0], HORIZONTAL_ALIGNMENT_CENTER, 160, 24, 7, Color(0, 0, 0, .45)); pad.draw_string(font, c + Vector2(-80, 52), a[0], HORIZONTAL_ALIGNMENT_CENTER, 160, 24, ink)
	var o := Vector2(z.x * .75, z.y * .70); var x := 0.0; var on := false
	for f in fingers.values():
		if f.role == "steer": on = true; o = Vector2(f.o.x, f.o.y); x = f.p.x - f.o.x
	var i := Color(1, 1, 1, .9 if on else .35); pad.draw_line(o - Vector2(REACH, 0), o + Vector2(REACH, 0), Color(0, 0, 0, .28 if on else .16), 64, true)
	for s in [-1.0, 1.0]: pad.draw_circle(o + Vector2(REACH * s, 0), 32, Color(0, 0, 0, .28 if on else .16)); pad.draw_colored_polygon(PackedVector2Array([o + Vector2((REACH + 16) * s, 0), o + Vector2((REACH - 6) * s, -15), o + Vector2((REACH - 6) * s, 15)]), i)
	pad.draw_circle(o + Vector2(x, 0), 40, Color(1, 1, 1, .75 if on else .28))

func mp(p: Vector3) -> Vector2: return (Vector2(p.x, p.z) - pts.lo) * pts.k + Vector2(20, 24)

func _draw_map() -> void:
	map.draw_style_box(_bg(), Rect2(Vector2.ZERO, map.size)); map.draw_polyline(pts.l, Color(.95, .8, .2), 4, true)
	for a in PLACES:
		var c := mp(main.at("south", main.s_of("south", a[0]), 0)); map.draw_circle(c, 5, Color(.2, .9, .45) if a[0] == 370 else Color.WHITE); var t: Vector2 = c + a[2]
		map.draw_string_outline(font, t, a[1], HORIZONTAL_ALIGNMENT_LEFT, -1, 19, 5, Color(0, 0, 0, .6)); map.draw_string(font, t, a[1], HORIZONTAL_ALIGNMENT_LEFT, -1, 19, Color(1, 1, 1, .95))
	map.draw_circle(mp(car.global_position), 7, Color.WHITE); map.draw_circle(mp(car.global_position), 5, Color(.85, .1, .1))

func _bg() -> StyleBoxFlat:
	var s := StyleBoxFlat.new(); s.bg_color = Color(0, 0, 0, .42); s.set_corner_radius_all(12); return s

func _input(e: InputEvent) -> void:
	var tap: bool = (e is InputEventScreenTouch or e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT) and e.pressed
	if not car.started:
		if e is InputEventMouseMotion:
			for i in main.PLACES.size():
				if card(i).has_point(e.position): car.start_at = i
		elif tap:
			for i in main.PLACES.size():
				if card(i).has_point(e.position): car.start_at = i
			_go()
		elif e is InputEventKey and e.pressed and not e.echo:
			var n: int = e.physical_keycode - KEY_1
			if e.physical_keycode in [KEY_LEFT, KEY_RIGHT]: car.start_at = posmod(car.start_at + (1 if e.physical_keycode == KEY_RIGHT else -1), main.PLACES.size())
			else:
				if n >= 0 and n < main.PLACES.size(): car.start_at = n
				_go()
		return
	var over: bool = (e is InputEventScreenTouch or e is InputEventMouseButton) and map.get_global_rect().has_point(e.position)
	var quick: bool = e is InputEventScreenTouch and not e.pressed and fingers.has(e.index) and map.get_global_rect().has_point(fingers[e.index].at) and (Time.get_ticks_msec() - fingers[e.index].ms < 350 or Engine.get_process_frames() - fingers[e.index].fr < 3) and fingers[e.index].p.distance_to(fingers[e.index].at) < 14   # a steering thumb may rest on the map, only a quick tap opens the picker
	if e is InputEventKey and e.pressed and not e.echo and e.physical_keycode == KEY_M or quick or tap and over and e is InputEventMouseButton and e.device != InputEvent.DEVICE_ID_EMULATION: fingers.clear(); car.touch = {"gas": false, "brake": false, "steer": 0.0}; _menu(); return
	if car.finished and (e is InputEventScreenTouch or e is InputEventMouseButton) and e.pressed:
		if Rect2(msg.global_position, msg.size + Vector2(0, 200)).has_point(e.position): car.restart(); return
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT and e.device != InputEvent.DEVICE_ID_EMULATION:
		mouse_horn = e.pressed and e.position.distance_to(horn_at()) < HORN
		if mouse_horn: car.honk_left = .3
	if e is InputEventScreenTouch:
		touchy = true
		if e.pressed and e.position.distance_to(horn_at()) < HORN + 14: fingers[e.index] = {"role": "horn", "o": e.position, "p": e.position, "at": e.position, "ms": 0, "fr": 0}; car.honk_left = .3
		elif e.pressed: fingers[e.index] = {"role": "steer" if e.position.x >= root.size.x / 2 else "pedal", "o": e.position, "p": e.position, "at": e.position, "ms": Time.get_ticks_msec(), "fr": Engine.get_process_frames()}
		else: fingers.erase(e.index)
	elif e is InputEventScreenDrag and fingers.has(e.index):
		var f: Dictionary = fingers[e.index]; f.p = e.position
		if f.role == "steer": f.o.x = clampf(f.o.x, f.p.x - REACH, f.p.x + REACH)   # the stick follows the thumb, so turning back responds at once
	elif not e is InputEventMouseButton: return
	car.honk = mouse_horn
	var t := {"gas": false, "brake": false, "steer": 0.0}
	for f in fingers.values():
		if f.role == "pedal": t["gas" if f.p.y < root.size.y / 2 else "brake"] = true
		elif f.role == "horn": car.honk = true
		else:
			var x: float = (f.p.x - f.o.x) / REACH
			t.steer = signf(x) * pow(maxf(0, absf(x) - .06) / .94, 1.25)
	car.touch = t

func _go() -> void:
	if car.at_start != car.start_at or went: car.restart()
	went = true; car.started = true; start.visible = false; for c in [spd, info, map]: c.visible = true
	msg.text = ""; sub.text = ""; car.engine.play()
	if OS.has_feature("web"): JavaScriptBridge.eval("document.body.classList.add('driving')")   # the page hides the map credit

func _process(_dt: float) -> void:
	pad.queue_redraw(); map.position = Vector2(root.size.x - map.size.x - 20, 18)
	spd.text = "%d km/h" % roundi(absf(car.speed) * 3.6)
	var left: float = maxf(0, main.data.marks.south[1] - car.s_along) / 1000
	info.text = "খানাপাৰা  %.1f km\n%d:%02d%s" % [left, int(car.time) / 60, int(car.time) % 60, ("   autopilot" if car.auto else "") + "   " + main.fx.label()]
	hint.text = "The road ends here for now, so you have been turned around" if car.turned > 0 else "Loading the road…" if car.held and car.started else ""
	if start.visible: start.queue_redraw()
	map.queue_redraw()
	if car.finished and msg.text == "": msg.text = "খানাপাৰা!"; sub.text = "%d:%02d from %s, %d bumps\nBackspace or tap here to restart. Or drive on, turn around and come back." % [int(car.time) / 60, int(car.time) % 60, main.PLACES[car.at_start][0], car.hits]
	elif not car.finished and car.started and msg.text != "": msg.text = ""; sub.text = ""
	if OS.has_feature("web") and Engine.get_process_frames() % 4 == 0:
		JavaScriptBridge.eval("window.gd={s:%f,v:%f,x:%f,y:%f,z:%f,f:%d,fin:%s,hits:%d,g:%s,t:%s,yaw:%f,w:%d,h:%d,horn:%s,honks:%d,crashes:%d,plate:'%s',held:%s,todo:%d,sec:%d,way:'%s',st:%f,menu:%s}" % [car.s_along, car.speed, car.global_position.x, car.global_position.y, car.global_position.z, Engine.get_frames_per_second(), car.finished, car.hits, car.grounded, JSON.stringify(car.touch), car.yaw, root.size.x, root.size.y, car.horn.playing, car.honks, car.crashes, car.plate, car.held, main.stream.left(), main.stream.here, car.near_route, main.sta_of("south", car.s_along), start.visible])
		var q = JavaScriptBridge.eval("var q=window.gq;window.gq=null;q")
		if q != null: main.fx.locked = true; main.fx.set_q(int(q))
		var tp = JavaScriptBridge.eval("var t=window.tp;window.tp=null;t")   # debug: jump to a distance along the route
		if tp != null: car.place("south" if float(tp) >= 0 else "north", main.s_of("north", main.sta_of("south", -float(tp))) if float(tp) < 0 else float(tp))   # negative: the way back
		var cv = JavaScriptBridge.eval("var t=window.cv;window.cv=null;t?t.join(','):null")   # debug: look at the world from a fixed point
		if cv != null: car.peek = Array(str(cv).split_floats(","))
