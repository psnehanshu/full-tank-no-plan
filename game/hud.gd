extends CanvasLayer
var main; var car
var root: Control; var spd: Label; var msg: Label; var sub: Label; var map: Control; var start: Control; var hint: Label
var pts := {}; var font: Font; var pad: Control; var rear: Control
var fingers := {}       # finger index -> {role, o: where it landed, p: where it is}
var touchy := OS.has_feature("web_android") or OS.has_feature("web_ios") or OS.has_feature("mobile")
const PLACES := [[-68, "Amingaon", Vector2(12, 2)], [-34, "Saraighat", Vector2(12, 2)], [7, "Jalukbari", Vector2(12, 0)], [149, "Garchuk", Vector2(-34, -12)], [176, "ISBT", Vector2(-20, 26)], [232, "Lokhra", Vector2(-26, -12)], [346, "Basistha", Vector2(-58, -12)], [370, "Khanapara", Vector2(-78, 26)], [1045, "Maligaon", Vector2(-34, -10)], [1116, "Bharalumukh", Vector2(-106, -4)], [1173, "Paltan Bazar", Vector2(8, 8)]]   # survey station, name, where the label sits
const HORN := 58.0       # radius of the horn button
var mouse_horn := false
var picks := {}; var down := Vector2.INF   # labels of the start screen; where a finger or the mouse went down on it
var veil := ""; var done := 0.0; var back := 0.0; var note := ""; var noted := 0.0; var word := ""; var heard := 0.0; var keyed := false
var idle := 0.0; var told := 0.0; var here := ""; var lately := {}; var ended := ""; var stay := false   # seconds standing still; how long the big text has been up; the place we are in; Khanapara has been announced; its text stays until the player drives on
const STOPS := [[-72, -62, "আমিনগাঁও", "Amingaon"], [-50, -17, "শৰাইঘাট", "Saraighat bridge"], [1, 14, "জালুকবাৰী", "Jalukbari"], [985, 999, "জালুকবাৰী", "Jalukbari"], [1009, 1018, "আদাবাৰী", "Adabari"], [1037, 1052, "মালিগাঁও", "Maligaon"], [1071, 1080, "কামাখ্যা গেট", "Kamakhya Gate"], [1109, 1119, "ভৰলুমুখ", "Bharalumukh"], [1128, 1138, "আঠগাঁও", "Athgaon"], [1142, 1150, "ফাঁচীবজাৰ", "Fancy Bazar"], [1168, 1177, "পল্টন বজাৰ", "Paltan Bazar"], [145, 153, "গড়চুক", "Garchuk"], [171, 187, "আই এছ বি টি", "ISBT"], [227, 237, "লখৰা", "Lokhra"], [306, 314, "গেমছ ভিলেজ", "Games Village"], [342, 350, "বশিষ্ঠ", "Basistha"], [366, 390, "খানাপাৰা", "Khanapara"]]   # from station, to station, names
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
	map = Control.new(); map.size = Vector2(340, 214); map.mouse_filter = Control.MOUSE_FILTER_IGNORE; map.draw.connect(_draw_map); root.add_child(map)
	var lo := Vector2.INF; var hi := -Vector2.INF
	for p in main.routes.south + main.routes.east: lo = lo.min(Vector2(p.x, p.z)); hi = hi.max(Vector2(p.x, p.z))
	var k: float = minf(300 / (hi.x - lo.x), 158 / (hi.y - lo.y))
	pts = {"lo": lo, "k": k, "l": PackedVector2Array(), "e": PackedVector2Array()}
	for a in [["l", "south"], ["e", "east"]]:
		for i in range(0, main.routes[a[1]].size(), 24): pts[a[0]].append(mp(main.routes[a[1]][i]))
	rear = preload("res://mirror.gd").new(); rear.main = main; rear.car = car; root.add_child(rear)
	start = Control.new(); start.set_anchors_preset(Control.PRESET_FULL_RECT); start.mouse_filter = Control.MOUSE_FILTER_IGNORE; start.draw.connect(_draw_start); root.add_child(start)
	msg = lab(64, Vector2(0, -210), Control.PRESET_CENTER, HORIZONTAL_ALIGNMENT_CENTER)
	hint = lab(24, Vector2(0, 128), Control.PRESET_CENTER_TOP, HORIZONTAL_ALIGNMENT_CENTER)
	sub = lab(24, Vector2(0, -112), Control.PRESET_CENTER, HORIZONTAL_ALIGNMENT_CENTER)   # right below the big text
	for a in [["title", 52, 14, Control.PRESET_CENTER_TOP], ["name", 38, -184, Control.PRESET_CENTER_BOTTOM], ["say", 21, -157, Control.PRESET_CENTER_BOTTOM], ["help", 17, -67, Control.PRESET_CENTER_BOTTOM]]: picks[a[0]] = lab(a[1], Vector2(0, a[2]), a[3], HORIZONTAL_ALIGNMENT_CENTER, start)
	picks.title.text = "Full Tank, No Plan"; _title()
	pad = Control.new(); pad.set_anchors_preset(Control.PRESET_FULL_RECT); pad.mouse_filter = Control.MOUSE_FILTER_IGNORE; pad.draw.connect(_draw_pad); root.add_child(pad); root.move_child(pad, 0)

func _title() -> void:   # the start screen: the vehicles, one at a time
	start.visible = true; for c in [spd, map, rear]: c.visible = false
	msg.text = ""; sub.text = ""; pick(0)

func pick(d: int) -> void:
	if d:
		car.choose(car.kind + d); car.drop = .16
		main.keep("car", car.spec.id)
	picks.name.text = car.spec.name; picks.say.text = car.spec.say; start.queue_redraw()
	picks.help.text = ("Swipe or use the arrows to change the vehicle\nLeft side: top half is race, bottom half is brake.   Right side: slide your thumb to steer" if touchy
		else "Left / right arrow: change the vehicle    Enter start\nArrows / WASD drive    Space handbrake    C camera    H horn    R back to road    P autopilot    G graphics")

func gfx_at() -> Rect2: return Rect2(root.size.x - 264, 18, 240, 62) if root.size.x > 1000 else Rect2(root.size.x / 2 - 120, 92, 240, 62)

func cover(t: String) -> void:   # hides the start screen while something has to be prepared
	veil = t; done = 0.0; for k in picks: picks[k].visible = t == ""
	start.queue_redraw()

func progress(f: float) -> void:
	if OS.has_feature("web"): JavaScriptBridge.eval("window.warm&&warm(%f)" % f)   # the bar of the loading page
	done = f; start.queue_redraw()

func credits_at() -> Rect2: return Rect2(root.size.x / 2 - 60, root.size.y - 32, 120, 30)   # the app only; on the web it is part of the page
func go_at() -> Rect2: return Rect2(root.size.x / 2 - 120, root.size.y - 150, 240, 52)

func _veil() -> void:
	var c := root.size / 2; start.draw_string(font, Vector2(0, c.y - 44), "Full Tank, No Plan", HORIZONTAL_ALIGNMENT_CENTER, root.size.x, 60); start.draw_string(font, Vector2(0, c.y + 14), veil, HORIZONTAL_ALIGNMENT_CENTER, root.size.x, 28)
	var b := StyleBoxFlat.new(); b.bg_color = Color(1, 1, 1, .22); b.set_corner_radius_all(6); start.draw_style_box(b, Rect2(c.x - 220, c.y + 46, 440, 12)); b = b.duplicate(); b.bg_color = Color.WHITE
	if done > .03: start.draw_style_box(b, Rect2(c.x - 220, c.y + 46, 440 * done, 12))

func _draw_start() -> void:
	if veil: start.draw_rect(Rect2(Vector2.ZERO, root.size), Color("0a6b3d")); _veil(); return
	var z := root.size; var dark := Color(.02, .07, .05, .72); var none := Color(.02, .07, .05, 0)
	for a in [[0.0, 150.0, dark, none], [z.y - 330, z.y, none, dark]]: start.draw_polygon(PackedVector2Array([Vector2(0, a[0]), Vector2(z.x, a[0]), Vector2(z.x, a[1]), Vector2(0, a[1])]), PackedColorArray([a[2], a[2], a[3], a[3]]))
	start.draw_line(Vector2(9, 9), Vector2(12, 9), none, 2, true)   # invisible: has the browser build the shader for lines now, not when the steering stick appears
	for d in [-1.0, 1.0]:
		var c := Vector2(z.x / 2 + d * minf(z.x * .37, 520), z.y * .42); start.draw_circle(c, 42, Color(0, 0, 0, .38), true, -1, true)
		start.draw_polyline(PackedVector2Array([c + Vector2(-8 * d, -18), c + Vector2(10 * d, 0), c + Vector2(-8 * d, 18)]), Color(1, 1, 1, .95), 6, true)
	var g := gfx_at(); var s := _bg(.5); s.set_corner_radius_all(31); start.draw_style_box(s, g); start.draw_string(font, g.position + Vector2(0, 40), main.fx.label(), HORIZONTAL_ALIGNMENT_CENTER, g.size.x, 25)
	var n: int = car.CARS.size()
	for i in n: start.draw_circle(Vector2(z.x / 2 + (i - (n - 1) / 2.0) * 22, z.y - 250), 5, Color(1, 1, 1, 1.0 if i == car.kind else .38), true, -1, true)
	if main.app: start.draw_string(font, credits_at().position + Vector2(0, 20), "Credits", HORIZONTAL_ALIGNMENT_CENTER, 120, 20, Color(1, 1, 1, .85)); start.draw_line(credits_at().position + Vector2(27, 25), credits_at().position + Vector2(93, 25), Color(1, 1, 1, .7), 1.5)
	var b := StyleBoxFlat.new(); b.bg_color = Color(.95, .78, .12); b.set_corner_radius_all(26); start.draw_style_box(b, go_at()); start.draw_string(font, go_at().position + Vector2(0, 36), "START", HORIZONTAL_ALIGNMENT_CENTER, go_at().size.x, 27, Color(.06, .10, .07))

func _pick_input(e: InputEvent) -> void:   # left and right thirds or a swipe change the car, everything else starts
	if e is InputEventKey and e.pressed and not e.echo:
		if e.physical_keycode in [KEY_LEFT, KEY_A]: pick(-1)
		elif e.physical_keycode in [KEY_RIGHT, KEY_D]: pick(1)
		elif e.physical_keycode == KEY_G: _gfx()
		else: _go()
	elif e is InputEventScreenTouch or e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT and e.device != InputEvent.DEVICE_ID_EMULATION:
		if e is InputEventScreenTouch and not touchy: touchy = true; pick(0)
		if e.pressed: down = e.position; return
		if down == Vector2.INF: return
		var dx: float = e.position.x - down.x; var x := down.x / root.size.x; var at := down; down = Vector2.INF
		if absf(dx) > 50: pick(-1 if dx > 0 else 1)
		elif gfx_at().grow(14).has_point(at): _gfx()
		elif main.app and credits_at().grow(8).has_point(at): OS.shell_open("https://psnehanshu.github.io/full-tank-no-plan/credits.html")
		elif x < .30: pick(-1)
		elif x > .70: pick(1)
		else: _go()

func _gfx() -> void: main.fx.choose(main.fx.wish + 1 if main.fx.wish < 2 else -1); start.queue_redraw()   # auto, low, medium, high, auto

func horn_at() -> Vector2: return Vector2(root.size.x - 86, 350)

func again() -> bool: return car.finished and idle > .5   # the restart button is there only while the car stands still
func again_at() -> Rect2: return Rect2(root.size.x / 2 - 204, root.size.y / 2 - 24, 196, 54)
func other_at() -> Rect2: return Rect2(root.size.x / 2 + 8, root.size.y / 2 - 24, 196, 54)

func _draw_horn() -> void:
	var c := horn_at(); var on: bool = car.honk; var ink := Color(1, 1, 1, .95 if on else .7); pad.draw_circle(c, HORN, Color(0, 0, 0, .5 if on else .3), true, -1, true)
	var u := c + Vector2(-8, -12); pad.draw_colored_polygon(PackedVector2Array([u + Vector2(-18, -8), u + Vector2(-8, -8), u + Vector2(8, -21), u + Vector2(8, 21), u + Vector2(-8, 8), u + Vector2(-18, 8)]), ink)
	for r in [12.0, 21.0]: pad.draw_arc(u + Vector2(8, 0), r, -.85, .85, 12, ink, 4, true)
	pad.draw_string(font, c + Vector2(-50, 34), "HORN", HORIZONTAL_ALIGNMENT_CENTER, 100, 18, ink)

func _draw_pad() -> void:   # left half: race above, brake below.  right half: a steering stick that appears under the thumb
	if not car.started: return
	_draw_horn()
	if again():
		for a in [[again_at(), "RESTART"], [other_at(), "CHANGE CAR"]]: pad.draw_style_box(_bg(.66), a[0]); pad.draw_string(font, a[0].position + Vector2(0, 35), a[1], HORIZONTAL_ALIGNMENT_CENTER, a[0].size.x, 22, Color(1, 1, 1, .95))
	if not touchy: return
	var z := root.size; var h := z.y / 2
	for a in [[Vector2(z.x * .155, h * .62), car.touch.gas, -1.0], [Vector2(z.x * .155, h * 1.5), car.touch.brake, 1.0]]:   # an arrow up, an arrow down
		var c: Vector2 = a[0]; var k: float = a[2]; var ink := Color(1, 1, 1, 1.0 if a[1] else .8); var g := 1.2 if a[1] else 1.0
		pad.draw_colored_polygon(PackedVector2Array([c + Vector2(0, 37 * k * g), c + Vector2(-39 * g, -26 * k * g), c + Vector2(39 * g, -26 * k * g)]), Color(0, 0, 0, .28))
		pad.draw_colored_polygon(PackedVector2Array([c + Vector2(0, 30 * k * g), c + Vector2(-32 * g, -22 * k * g), c + Vector2(32 * g, -22 * k * g)]), ink)
	var o := Vector2(z.x * .75, z.y * .70); var x := 0.0; var on := false
	for f in fingers.values():
		if f.role == "steer": on = true; o = Vector2(f.o.x, f.o.y); x = f.p.x - f.o.x
	var i := Color(1, 1, 1, .9 if on else .35); pad.draw_line(o - Vector2(REACH, 0), o + Vector2(REACH, 0), Color(0, 0, 0, .28 if on else .16), 64, true)
	for s in [-1.0, 1.0]: pad.draw_circle(o + Vector2(REACH * s, 0), 32, Color(0, 0, 0, .28 if on else .16)); pad.draw_colored_polygon(PackedVector2Array([o + Vector2((REACH + 16) * s, 0), o + Vector2((REACH - 6) * s, -15), o + Vector2((REACH - 6) * s, 15)]), i)
	pad.draw_circle(o + Vector2(x, 0), 40, Color(1, 1, 1, .75 if on else .28))

func mp(p: Vector3) -> Vector2: return (Vector2(p.x, p.z) - pts.lo) * pts.k + Vector2(20, 24)

func _draw_map() -> void:
	map.draw_style_box(_bg(), Rect2(Vector2.ZERO, map.size)); map.draw_polyline(pts.e, Color(.93, .62, .22), 4, true); map.draw_polyline(pts.l, Color(.95, .8, .2), 4, true)
	for a in PLACES:
		var w := "east" if a[0] > 900 else "south"; var c := mp(main.at(w, main.s_of(w, a[0]), 0)); map.draw_circle(c, 5, Color(.2, .9, .45) if a[0] in [370, 1173] else Color.WHITE); var t: Vector2 = c + a[2]
		map.draw_string_outline(font, t, a[1], HORIZONTAL_ALIGNMENT_LEFT, -1, 19, 5, Color(0, 0, 0, .6)); map.draw_string(font, t, a[1], HORIZONTAL_ALIGNMENT_LEFT, -1, 19, Color(1, 1, 1, .95))
	map.draw_circle(mp(car.global_position), 7, Color.WHITE); map.draw_circle(mp(car.global_position), 5, Color(.85, .1, .1))

func _bg(k := .42) -> StyleBoxFlat:
	var s := StyleBoxFlat.new(); s.bg_color = Color(0, 0, 0, k); s.set_corner_radius_all(12); return s

func _leave() -> void:   # back to the start screen
	car.restart(); car.started = false; car.auto = false; car.engine.stop(); fingers.clear(); car.touch = {"gas": false, "brake": false, "steer": 0.0}; down = Vector2.INF; ended = ""; stay = false; here = ""; lately = {}; _title()
	if OS.has_feature("web"): JavaScriptBridge.eval("document.body.classList.remove('driving')")

func _notification(w: int) -> void:   # Android's back button or gesture
	if w != NOTIFICATION_WM_GO_BACK_REQUEST or main.warm: return
	if not car.started: get_tree().quit()
	elif back > 0: back = 0.0; _leave()
	else: back = 2.5   # a thumb at the edge of the screen can do this by accident

func _input(e: InputEvent) -> void:
	if e is InputEventKey: keyed = e.physical_keycode in [KEY_G, KEY_P]
	var tap: bool = (e is InputEventScreenTouch or e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT) and e.pressed
	if not car.started:
		if not main.warm: _pick_input(e)
		return
	if tap and again() and again_at().grow(8).has_point(e.position): car.restart(); return
	if tap and again() and other_at().grow(8).has_point(e.position): _leave(); return
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT and e.device != InputEvent.DEVICE_ID_EMULATION:
		mouse_horn = e.pressed and e.position.distance_to(horn_at()) < HORN
		if mouse_horn: car.honk_left = .3
	if e is InputEventScreenTouch:
		touchy = true
		if e.pressed and e.position.distance_to(horn_at()) < HORN + 14: fingers[e.index] = {"role": "horn", "o": e.position, "p": e.position}; car.honk_left = .3
		elif e.pressed: fingers[e.index] = {"role": "steer" if e.position.x >= root.size.x / 2 else "pedal", "o": e.position, "p": e.position}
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

func say(t: String) -> void: word = t; heard = 4.0

func _go() -> void:
	main.fx.fresh()
	car.started = true; start.visible = false; for c in [spd, map, rear]: c.visible = true
	msg.text = ""; sub.text = ""; msg.modulate.a = 0.0; sub.modulate.a = 0.0; car.engine.play()
	if OS.has_feature("web"): JavaScriptBridge.eval("document.body.classList.add('driving')")   # the page hides the link to the credits

func _announce(dt: float) -> void:   # the name of each place on the way, big, for a moment
	var st: float = main.sta_of(car.road, car.s_along); told += dt; for k in lately: lately[k] += dt
	if car.goal != ended and car.goal:   # Khanapara or Paltan Bazar
		ended = car.goal; stay = true; here = ended; told = 0.0; lately[here] = 0.0; msg.text = {"Khanapara": "খানাপাৰা!", "Paltan Bazar": "পল্টন বজাৰ!"}[ended]; sub.text = "%d:%02d from Amingaon, %d bumps\nDrive on, or turn around and come back" % [int(car.time) / 60, int(car.time) % 60, car.hits]
	elif not car.goal: ended = ""; stay = false
	if stay and told > 5 and absf(car.speed) > 2: stay = false; told = 99.0
	if here:
		if not STOPS.any(func(p): return p[3] == here and st > p[0] - 3 and st < p[1] + 3): here = ""   # gone: next time it is announced again
	elif not stay:
		for p in STOPS:
			if st > p[0] and st < p[1] and lately.get(p[3], 99.0) > 60 and (not p[3] in ["Khanapara", "Paltan Bazar"] or car.goal): here = p[3]; lately[here] = 0.0; told = 0.0; msg.text = p[2]; sub.text = p[3]; break
	var a := move_toward(msg.modulate.a, 1.0 if stay or told < 3.5 and here else 0.0, dt * 2); msg.modulate.a = a; sub.modulate.a = a

func _process(dt: float) -> void:
	pad.queue_redraw(); map.position = Vector2(root.size.x - map.size.x - 20, 18)
	spd.text = "%d km/h" % roundi(absf(car.speed) * 3.6)
	back -= dt; hint.text = "Go back once more to leave the drive" if back > 0 else "The road ends here for now, so you have been turned around" if car.turned > 0 else "Loading the road…" if car.held and car.started else word if heard > 0 else note if noted > 0 else ""
	noted -= dt; heard -= dt; var now: String = main.fx.label() + ("   Autopilot" if car.auto else "")   # G and P: say so for a moment
	if now != note: noted = 2.0 if note and keyed and car.started else 0.0; note = now
	map.queue_redraw()
	idle = idle + dt if absf(car.speed) < 1 else 0.0
	if car.started: _announce(dt)
	if OS.has_feature("web") and Engine.get_process_frames() % 4 == 0:
		JavaScriptBridge.eval("window.gd={s:%f,v:%f,x:%f,y:%f,z:%f,f:%d,fin:%s,hits:%d,g:%s,t:%s,yaw:%f,w:%d,h:%d,horn:%s,honks:%d,crashes:%d,plate:'%s',car:'%s',held:%s,todo:%d,sec:%d,way:'%s',st:%f,menu:%s,warm:%s,down:%d,passed:%d,toots:%d,spits:%d,amb:%.1f}" % [car.s_along, car.speed, car.global_position.x, car.global_position.y, car.global_position.z, Engine.get_frames_per_second(), car.finished, car.hits, car.grounded, JSON.stringify(car.touch), car.yaw, root.size.x, root.size.y, car.horn.playing, car.honks, car.crashes, car.plate, car.spec.id, car.held, main.stream.left(), main.stream.here, car.near_route, main.sta_of("south", car.s_along), start.visible, main.warm != null, car.traffic.v.filter(func(r): return not r.f.is_empty()).size(), car.traffic.passed, car.traffic.toots, main.paan.spits, car.traffic.amb.b.global_position.distance_to(car.global_position) if car.traffic.amb.k != "" else -1.0 - car.traffic.amb_in])
		var q = JavaScriptBridge.eval("var q=window.gq;window.gq=null;q")
		if q != null: main.fx.locked = true; main.fx.set_q(int(q))
		var tp = JavaScriptBridge.eval("var t=window.tp;window.tp=null;t")   # debug: jump to a distance along the route
		if tp != null: car.place("south" if float(tp) >= 0 else "north", main.s_of("north", main.sta_of("south", -float(tp))) if float(tp) < 0 else float(tp))   # negative: the way back
		var tc = JavaScriptBridge.eval("var t=window.tc;window.tc=null;t")   # tests: take this car
		if tc != null: car.choose(int(tc)); pick(0)
		if JavaScriptBridge.eval("var t=window.tf;window.tf=null;t"): car.traffic.trip()   # tests: the nearest two-wheeler falls over
		var tg = JavaScriptBridge.eval("var t=window.tg;window.tg=null;t")   # tests: so many things turn to glass, one after the other
		if tg != null: main.glass.probe = int(tg)
		if JavaScriptBridge.eval("var t=window.ta;window.ta=null;t"): car.traffic.amb_in = 0.0   # tests: an ambulance, please
		var ts = JavaScriptBridge.eval("var t=window.tps;window.tps=null;t")   # the same by survey station, for the way out
		if ts != null: var k := "east" if float(ts) > 900 else "south"; car.place(k, main.s_of(k, float(ts)))
		var cv = JavaScriptBridge.eval("var t=window.cv;window.cv=null;t?t.join(','):null")   # debug: look at the world from a fixed point
		if cv != null: car.peek = Array(str(cv).split_floats(","))
