extends RefCounted
# What a motorcycle needs that a car does not: it leans into bends, its handlebar turns, somebody sits on it (from tools/people.py),
# whose hands stay on the grips and whose foot goes down at a standstill and after a crash. It has no reverse gear: the feet push it back.
var axis := Vector3.UP   # steering axis, leaning back by the angle in car.gd
var car; var model: Node3D; var fork: Node3D; var who: Node3D; var sk: Skeleton3D; var bone := {}; var bind := {}
var lean := 0.0; var foot := 1.0   # lean: to the left; foot: 1 on the ground, 0 on the peg
var push := 0.0; var step := 0.0   # push: 1 while the feet push the bike back; step: how far they have walked
var halt := 0.0; var stops := 0   # halt: seconds left to stand still after a crash

func mount(c) -> void:
	car = c; model = c.model; var k := deg_to_rad(c.spec.rake); axis = Vector3(0, cos(k), sin(k)); fork = model.get_node(c.spec.id + "_fork"); who = c.main.people.get_node(c.spec.two).duplicate(); who.transform = Transform3D(); model.add_child(who)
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
	var speed: float = car.speed; var t := .48 * tanh(yr * speed / 14.0)
	foot = move_toward(foot, 1.0 if absf(speed) < .9 and car.grounded else 0.0, dt * (7.0 if halt > 0 else 2.6)); var f := smoothstep(0, 1, foot)
	push = move_toward(push, 1.0 if speed < -.04 and car.grounded else 0.0, dt * 3.5); step += maxf(0, -speed) * dt / .64; var b := smoothstep(0, 1, push); var rest := .055 * f * (1 - b)   # rests on the left foot, but is held upright to push it
	lean = lerpf(lean, t + rest, 1 - exp(-7.5 * dt)) if dt > 0 else rest
	var bar := clampf(ang, -.5, .5); var x := Transform3D(Basis(axis, bar), fork.position); fork.basis = x.basis; var o := Transform3D(Basis(), -fork.position)
	for s in ["L", "R"]: limb("ua" + s, "fa" + s, "ha" + s, x * (o * bind["ha" + s].origin))
	for s in [-1.0, 1.0]:   # the left foot next to the bike, or both of them walking backwards
		var k := "L" if s < 0 else "R"; var p: Vector3 = bind["fo" + k].origin; var on := f if s < 0 else b; var w := fposmod(step + (.5 if s > 0 else 0.0), 1.0)
		var g := Vector3(s * (.33 - .05 * b), .105 - s * .33 * sin(lean), .02); g += Vector3(0, .07 * sin((w - .5) * TAU) if w > .5 else 0.0, .19 + .64 * ((.25 - w) if w < .5 else (w - .75))) * b   # under the body, on the road for half a step, then lifted back
		limb("th" + k, "ca" + k, "fo" + k, p.lerp(g, on) + Vector3(s * .12, .05, 0) * sin(on * PI))
	put("head", Basis(Vector3.UP, clampf(yr * .28, -.45, .45)) * Basis(Vector3.BACK, -lean * .45), bind.head.origin)   # looks into the bend, eyes level

func stop() -> void: halt = .6; stops += 1   # ran into something: stands still for a moment, foot down
func ready() -> void: lean = 0; foot = 1; halt = 0; push = 0; pose(0, 0, 0)   # put somewhere else
func seen() -> Transform3D: return Transform3D(Basis(), bind.head.origin + Vector3(0, .13, .02))   # the rider's eyes
func headless(on: bool) -> void: sk.set_bone_pose_scale(bone.head, Vector3.ONE * (.001 if on else 1.0))   # nothing in front of them
