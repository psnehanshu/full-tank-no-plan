extends Node3D
# Vehicles left along the edge of the highway, none of them quite straight: lorries, cars, bunches of autos near the junctions, rows of bikes. Always the same ones in the same place.
var main; var cells := {}; var todo := []; var tick := 0
const CELL := 80.0; const REACH := 330.0
const BUSY := [[-3, 16, .9], [55, 64, .6], [140, 156, 1.0], [168, 190, 1.0], [226, 240, .9], [262, 270, .6], [338, 352, .9], [360, 374, 1.0]]   # survey stations of junctions and markets
const SIZE := {0: Vector2(1.75, 3.9), 1: Vector2(.7, 1.9), 2: Vector2(1.8, 4.4), 3: Vector2(1.8, 5.0), 4: Vector2(1.37, 2.8), 5: Vector2(1.1, 2.8), 6: Vector2(1.75, 4.6), 7: Vector2(2.5, 8.6), 8: Vector2(2.5, 10.2), 9: Vector2(2.5, 8.8)}   # by index in main.PARK
var still := {"south": [], "north": [], "east": [], "west": []}   # what the traffic has to steer round
var rows := {}           # along AT Road they are part of the world: all of them in order, [distance, offset, length, width], see tools/join.py

func _ready() -> void:
	rows = JSON.parse_string(FileAccess.get_file_as_string("res://assets/rows.json"))
	for k in rows: rows[k] = rows[k].map(func(a): return {"k": k, "s": a[0], "off": a[1], "want": a[1], "fwd": a[1], "v": 0.0, "len": a[2], "wd": a[3], "f": {}, "still": true})

func ray(a: Vector3, b: Vector3) -> Dictionary: return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a, b, 1))

func _physics_process(_dt: float) -> void:
	var c: Node3D = main.car; tick += 1
	if c.held: return
	if tick % 20 == 1:
		var want := {}; todo.clear()
		for k in rows:
			var a: Array = c.along(k); var l: Array = rows[k]; var by := func(o, s): return o.s < s
			still[k] = [] if a[1] > 160000 else l.slice(l.bsearch_custom(a[0] - 450, by), l.bsearch_custom(a[0] + 450, by))
		for x in 2:
			var k: String = ["south", "north"][x]; var a: Array = c.along(k)
			if a[1] > 6400: continue
			for y in range(maxi(1, int((a[0] - REACH) / CELL)), int((a[0] + REACH) / CELL) + 1):
				if (y + 1) * CELL < main.routes[k].size() * main.step - 60: want[Vector2i(x, y)] = absf((y + .5) * CELL - a[0])
		for q in cells.keys():
			if not want.has(q):
				if cells[q].node: cells[q].node.queue_free()
				var l: Array = still[["south", "north"][q.x]]
				for o in cells[q].list: l.erase(o)
				cells.erase(q)
		for q in want:
			if not cells.has(q): todo.append(q)
		todo.sort_custom(func(a, b): return want[a] > want[b])
	if tick % 3 == 0 and not todo.is_empty(): fill(todo.pop_back())

func fill(q: Vector2i) -> void:
	var k: String = ["south", "north"][q.x]; var g := RandomNumberGenerator.new(); g.seed = q.y * 6151 + q.x * 49157 + 3; var s0 := q.y * CELL; var mid: Vector3 = main.at(k, s0 + CELL / 2)
	if not ray(mid + Vector3.UP, mid + Vector3.DOWN * 2): return   # not loaded yet
	var st: float = main.sta_of(k, s0 + CELL / 2); var busy := .30
	for b in BUSY:
		if st > b[0] and st < b[1]: busy = b[2]
	var list := []; var mine := []; var s := s0 + g.randf_range(0, 25)
	while s < s0 + CELL - 6 and g.randf() < .35 + .6 * busy:
		var kind: int = ([4, 4, 4, 5, 5, 1, 1, 0, 2, 3] if g.randf() < busy else [7, 7, 9, 0, 2, 3, 6, 1, 4, 8])[g.randi() % 10]; var many := g.randi_range(2, 5) if kind in [4, 5] and busy > .5 else g.randi_range(2, 6) if kind == 1 else 1; var lined := g.randf() < .7   # bikes side by side
		for j in many:
			var z: Vector2 = SIZE[kind]; var step_: float = z.y + g.randf_range(.5, 2.2) if kind != 1 else g.randf_range(.75, 1.1) if lined else 2.3; var at := s + (z.y / 2 if kind != 1 else 0.0); s += step_
			if s > s0 + CELL - 3: break
			var turn := g.randfn(0, .05) if g.randf() < .65 else g.randf_range(-.34, .34); if kind in [7, 8, 9]: turn = clampf(turn, -.07, .07)
			if kind == 1 and lined: turn = -PI / 2 + g.randf_range(-.35, .35)   # nose to the kerb is the other way round, see below
			var wide: float = absf(z.x * cos(turn)) + absf(z.y * sin(turn)); var deep: float = absf(z.y * cos(turn)) + absf(z.x * sin(turn)); var off := spot(k, at, wide, g)
			if off == INF or shut(k, main.sta_of(k, at - deep / 2 - .5), main.sta_of(k, at + deep / 2 + .5)): continue
			var p: Vector3 = main.at(k, at, off); var h := ray(p + Vector3.UP * .8, p + Vector3.DOWN * .8)
			if not h or h.normal.y < .97: continue
			var d: Vector3 = main.dir_at(k, int(at / main.step)); list.append([p.x, h.position.y, p.z, atan2(-d.x, -d.z) + turn + (PI if g.randf() < .12 else 0.0), kind, 0])
			mine.append({"k": k, "s": at, "off": off, "want": off, "fwd": off, "v": 0.0, "len": deep, "wd": wide, "f": {}, "still": true})
		s += g.randf_range(3, 30) * (1.4 - busy)
	var n: Node3D = null
	if not list.is_empty(): n = Node3D.new(); add_child(n); main.parked(n, list, mine)
	still[k].append_array(mine); cells[q] = {"node": n, "list": mine}

func shut(k: String, a: float, b: float) -> bool:   # a side road or a crossing meets the highway between these stations, see tools/keepclear.py
	return main.data.keep[k].any(func(g): return maxf(a, b) > g[0] and minf(a, b) < g[1])

func spot(k: String, s: float, wide: float, g: RandomNumberGenerator) -> float:   # offset next to the left edge, INF where there is no room
	if main.lifts[k][clampi(int(s / main.step), 0, main.lifts[k].size() - 1)] > .8 or k == "south" and absf(s - main.data.marks.south[0]) < 45: return INF
	var l: float = main.lane(k, s, 0); var a: Vector3 = main.at(k, s, l - 1.0) + Vector3.UP * .10; var left: Vector3 = -main.dir_at(k, int(s / main.step)).cross(Vector3.UP).normalized(); var room := 9.0
	for z in [-1.8, 0.0, 1.8]:
		var f: Vector3 = main.dir_at(k, int(s / main.step)) * z; var h := ray(a + f, a + f + left * 5.0)
		if h: room = minf(room, 1.0 + h.position.distance_to(a + f))
	var kb: Vector2 = main.kerb(k, s)
	if room > 8 and kb.x < INF: room = l - kb.x
	var edge := minf(room, 4.3) - g.randf_range(.08, .45) * (.4 if wide > 2.3 else 1.0)   # from the middle of the left lane to the outer side of the vehicle
	return l - edge + wide / 2 if edge - wide > 1.12 else INF
