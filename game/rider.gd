extends RefCounted
# What a motorcycle needs that a car does not: it leans into bends, its handlebar turns, somebody sits on it (from tools/people.py),
# whose hands stay on the grips and whose foot goes down at a standstill, and after a hard crash both lie on the road for a moment.
const Tumble := preload("res://tumble.gd")
const AXIS := Vector3(0, .8988, .4384)   # steering axis, 26 degrees back, as in tools/meteor.py
var car; var model: Node3D; var fork: Node3D; var who: Node3D; var sk: Skeleton3D; var bone := {}; var bind := {}
var lean := 0.0; var foot := 1.0   # lean: to the left; foot: 1 on the ground, 0 on the peg
var fell := 0.0; var tilt := 0.0; var tv := 0.0; var side := 1.0; var spin := 0.0; var tum = null   # fell: seconds since the crash, 0 = riding
var falls := 0

func mount(c) -> void:
	car = c; model = c.model; fork = model.get_node(c.spec.id + "_fork"); who = c.main.people.get_node(c.spec.two).duplicate(); who.transform = Transform3D(); model.add_child(who)
	c.main.skin(who, {"helmet": c.main.mat(Color(.85, .85, .82), .22)}); sk = who.find_children("*", "Skeleton3D", true, false)[0]
	for i in sk.get_bone_count(): bone[sk.get_bone_name(i)] = i; bind[sk.get_bone_name(i)] = sk.get_bone_global_rest(i)
	for m in who.find_children("*", "MeshInstance3D", true, false): m.custom_aabb = AABB(Vector3(-.8, -.2, -.9), Vector3(1.6, 2.1, 1.8))
	pose(0, 0, 0)

func put(k: String, b: Basis, at: Vector3) -> void:
	sk.set_bone_pose_position(bone[k], at); sk.set_bone_pose_rotation(bone[k], (b * bind[k].basis).get_rotation_quaternion())

func swing(a: Vector3, b: Vector3) -> Basis:
	a = a.normalized(); b = b.normalized(); var c := a.cross(b); var s := c.length()
	return Basis() if s < 1e-5 else Basis(c / s, atan2(s, a.dot(b)))

func limb(up: String, low: String, end: String, to: Vector3) -> void:   # bend an arm or a leg so that its end arrives there
	var a: Vector3 = bind[up].origin; var e: Vector3 = bind[low].origin; var h: Vector3 = bind[end].origin; var l1 := a.distance_to(e); var l2 := e.distance_to(h)
	var d := to - a; var l := minf(d.length(), (l1 + l2) * .998); d = d.normalized(); var x := (l1 * l1 - l2 * l2 + l * l) / (2 * l); var out := e - a; out -= d * out.dot(d)   # knees and elbows keep pointing where they did
	var k := a + d * x + out.normalized() * sqrt(maxf(0, l1 * l1 - x * x)); var b := swing(e - a, k - a); put(up, b, a); put(low, swing(b * (h - e), a + d * l - k) * b, k)

func pose(ang: float, yr: float, dt: float) -> void:   # ang: of the front wheel, yr: turning speed
	var speed: float = car.speed; var t := .78 * tanh(yr * speed / 15.0) if fell <= 0 else 0.0
	foot = move_toward(foot, 1.0 if absf(speed) < .9 and car.grounded else 0.0, dt * 2.6); var f := smoothstep(0, 1, foot)
	lean = lerpf(lean, t + .055 * f, 1 - exp(-7.5 * dt)) if dt > 0 else .055 * f
	if fell > 0: return
	var bar := clampf(ang, -.5, .5); var x := Transform3D(Basis(AXIS, bar), fork.position); fork.basis = x.basis; var o := Transform3D(Basis(), -fork.position)
	for s in ["L", "R"]: limb("ua" + s, "fa" + s, "ha" + s, x * (o * bind["ha" + s].origin))
	var p: Vector3 = bind.foL.origin; var g := Vector3(-.315, .105 + .315 * sin(lean), .02)   # the left foot, next to the bike
	limb("thL", "caL", "foL", p.lerp(g, f) + Vector3(-.12, .05, 0) * sin(f * PI))
	put("head", Basis(Vector3.UP, clampf(yr * .28, -.45, .45)) * Basis(Vector3.BACK, -lean * .45), bind.head.origin)   # looks into the bend, eyes level

func fall(v: Vector3, n: Vector3) -> void:   # v: speed before the crash, n: out of the obstacle
	var r: Vector3 = car.global_transform.basis.x; var s := n.dot(r); side = 1.0 if (s < 0 if absf(s) > .25 else randf() < .5) else -1.0   # falls away from it: 1 to the left
	fell = .001; tilt = lean * side; tv = 1.6; spin = randf_range(-1.3, 1.3); falls += 1; var k := clampf(v.length() / 14, .3, 1); var along := v - n * minf(0, v.dot(n)); var out := n * 1.1 - r * side * .9   # along: what is left of the speed beside the obstacle
	tum = Tumble.new(); tum.own = true; tum.start(who, car.get_parent(), along * .5 + v * .05 + out + Vector3.UP * (.8 + 1.0 * k), along * .6 + v * .22 + out * .5 + Vector3.UP * (.4 + .5 * k), -side, 1.0 / Engine.physics_ticks_per_second)

func up() -> void:   # back in the saddle
	if tum: tum.back(); tum = null
	for m in who.find_children("*", "MeshInstance3D", true, false): m.custom_aabb = AABB(Vector3(-.8, -.2, -.9), Vector3(1.6, 2.1, 1.8))
	lean = tilt * side if fell > 0 else 0.0; fell = 0; tilt = 0; foot = 1; pose(0, 0, 0 if lean == 0 else .0001)

func lie(dt: float, hurry: bool) -> void:   # the bike on its side
	fell += dt; tv += 9 * dt; tilt += tv * dt
	if tilt > 1.20: tilt = 1.20; tv *= -.2
	spin = move_toward(spin, 0, 1.2 * dt); tum.step(dt, car, Vector3.ZERO)
	if fell > (1.3 if hurry else 2.8) and absf(car.speed) < .6: up()

func roll() -> float: return lean if fell <= 0 else tilt * side
func seen() -> Transform3D: return Transform3D(Basis(), bind.head.origin + Vector3(0, .13, .02))   # the rider's eyes
func headless(on: bool) -> void: sk.set_bone_pose_scale(bone.head, Vector3.ONE * (.001 if on else 1.0))   # nothing in front of them
