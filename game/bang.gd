extends Node
# What a crash sounds like. The momentum that changes hands (the two weights and the speed at which they meet) decides between a tap, a dent, a crunch and a smash, and how loud and how deep it is.
# The sounds are mixed from real recordings by tools/crashes.py. One file per crash, so it costs no more than a horn.
var main; var near: AudioStreamPlayer; var more: AudioStreamPlayer; var far: AudioStreamPlayer; var sounds := {}; var last := {}; var cries := 0; var heard := []   # near: the player's own, more: what comes on top of it, far: other people's; last: for tests
const KINDS := ["tap", "dent0", "dent1", "crunch0", "crunch1", "smash", "wall", "bike0", "bike1", "soft", "splash"]
const CRIES := {"man": 4, "woman": 3}; var mouths := []; var bag := {"man": [], "woman": []}   # how many screams there are, see tools/screams.py; who can scream at the same time; what has not been used yet

func _ready() -> void:
	for k in KINDS: sounds[k] = load("res://assets/hit/%s.wav" % k)
	for w in CRIES: for i in CRIES[w]: sounds[w + str(i)] = load("res://assets/hit/%s%d.wav" % [w, i])
	for i in 3: mouths.append(voice(1))
	near = voice(2); more = voice(2); far = voice(3)

func voice(n: int) -> AudioStreamPlayer: var p := AudioStreamPlayer.new(); p.max_polyphony = n; add_child(p); return p

static func force(m: float, other: float, close: float) -> float:   # 0 a touch .. 1 a pickup into a lorry at full speed.  other: weight of the other one, INF for a wall
	var j := close * (m if other == INF else m * other / (m + other)); return clampf(log(maxf(j, 1) / 250) / log(30000.0 / 250), 0, 1)

func play(p: AudioStreamPlayer, k: String, db: float, pitch: float) -> void:
	p.stream = sounds[k]; p.volume_db = db; p.pitch_scale = clampf(pitch * randf_range(.94, 1.06), .5, 2); p.play()

func hit(m: float, other: float, close: float, what := "car", at := Vector3.INF, along := 0.0) -> void:   # what: car, bike, wall or soft; at: where, if the player is not in it; along: how fast it slides past
	var k := force(m, other, close); var own := at == Vector3.INF; var p := near if own else far; var db := lerpf(-19, -1.5, pow(k, .7))
	var deep := clampf(pow(1500.0 / (m + minf(other, 3 * m)), .13), .78, 1.25)   # the heavier the deeper
	if not own:
		var d: float = main.car.global_position.distance_to(at); db -= 5 + 20 * log(1 + d / 9) / log(10)
		if db < -34: return
	var s := ""
	if what == "soft": s = "soft"; db = minf(db, -7)
	elif what == "bike": s = "bike0" if k < .36 else "bike1"; deep = lerpf(1.12, .94, k); db += 1
	elif close < 2.2 or k < .34: s = "tap"   # the bumper takes that
	elif what == "wall" and along > close * 1.3 and k < .8: s = "wall"
	elif k < .62 or close < 4.5: s = "dent%d" % (randi() % 2)
	elif k < .83 or close < 9: s = "crunch%d" % (randi() % 2)
	else: s = "smash"
	play(p, s, db, deep); last = {"k": k, "s": s, "db": db, "pitch": p.pitch_scale, "own": own}
	if own and what == "bike" and k > .45: play(more, "dent%d" % (randi() % 2), db - 5, deep * 1.1)   # the front of the car gets its share
	elif own and what == "wall" and s != "wall" and along > 6 and k > .45: play(more, "wall", db - 6, deep)

func cry(woman: bool, hard: float, after := 0.0) -> void:   # somebody the player has hit; hard: 0 .. 1; after: seconds later than the first one
	var w := "woman" if woman else "man"; var b: Array = bag[w]
	if b.is_empty():
		for i in CRIES[w]: b.append(w + str(i))
		b.shuffle()
		if b.back() == bag.get(w + "!", ""): b.push_front(b.pop_back())   # never the same one twice running
	var k: String = b.pop_back(); bag[w + "!"] = k; var p: AudioStreamPlayer = mouths[cries % 3]; cries += 1; heard.append([k, after]); if heard.size() > 20: heard.pop_front()
	get_tree().create_timer(.10 + after).timeout.connect(func(): play(p, k, lerpf(-9, -2, clampf(hard, 0, 1)) - (4.0 if after > 0 else 0.0), 1))

func screaming() -> bool: return mouths.any(func(p): return p.playing)

func splash(at: Vector3) -> void: play(far, "splash", -4 - 20 * log(1 + main.car.global_position.distance_to(at) / 22) / log(10), 1)
