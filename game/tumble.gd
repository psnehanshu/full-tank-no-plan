extends RefCounted
# Someone thrown off a two-wheeler: thirteen points joined by sticks fall, roll and slide, and the bones follow the points.
const P := ["thL", "thR", "uaL", "uaR", "top", "faL", "faR", "haL", "haR", "caL", "caR", "foL", "foR"]   # hips, shoulders, head, elbows, hands, knees, feet
const RAD := [.10, .10, .09, .09, .14, .05, .05, .04, .04, .07, .07, .08, .08]
const STICK := [[0, 1], [2, 3], [0, 2], [1, 3], [0, 3], [1, 2], [4, 2], [4, 3], [2, 5], [5, 7], [3, 6], [6, 8], [0, 9], [9, 11], [1, 10], [10, 12]]
const APART := [[4, 0, .62], [4, 1, .62], [2, 7, .24], [3, 8, .24], [0, 11, .42], [1, 12, .42], [9, 10, .17], [11, 12, .14], [7, 8, .12], [5, 1, .22], [6, 0, .22]]   # never closer than this
var node: Node3D; var sk: Skeleton3D; var home: Node; var stay: Transform3D; var p := PackedVector3Array(); var o := PackedVector3Array(); var q := PackedVector3Array()
var rest := PackedVector3Array(); var len_ := PackedFloat32Array(); var bone := {}; var bind := {}; var age := 0.0; var still := 0.0; var space: PhysicsDirectSpaceState3D; var ray := PhysicsRayQueryParameters3D.new()

const WATER := -8.05
var off := 1.0   # the side of the car they come off
func start(n: Node3D, to: Node3D, low: Vector3, high: Vector3, side: float, dt: float) -> void:   # low, high: speed of the hips and of the head
	off = side; node = n; home = n.get_parent(); stay = n.transform; sk = n.find_children("*", "Skeleton3D", true, false)[0]; space = to.get_world_3d().direct_space_state; ray.collision_mask = 1
	for i in sk.get_bone_count(): bone[sk.get_bone_name(i)] = i; bind[sk.get_bone_name(i)] = sk.get_bone_global_rest(i)
	var x := sk.global_transform
	for k in P: rest.append(bind[k].origin); p.append(x * sk.get_bone_global_pose(bone[k]).origin)
	for s in STICK: len_.append(rest[s[0]].distance_to(rest[s[1]]))
	o = p.duplicate(); q = p.duplicate()
	for i in p.size():
		var h := clampf((rest[i].y - rest[0].y) / .75, 0, 1); o[i] = p[i] - (low.lerp(high, h) + Vector3(randf_range(-.5, .5), randf_range(-.2, .5), randf_range(-.5, .5))) * dt
	n.reparent(to); n.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	for m in n.find_children("*", "MeshInstance3D", true, false): m.custom_aabb = AABB(Vector3(-1.6, -1.6, -1.6), Vector3(3.2, 3.2, 3.2))
	draw(1)

func back() -> void:   # on the seat again
	sk.reset_bone_poses(); node.reparent(home, false); node.transform = stay; node.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_INHERIT; node.reset_physics_interpolation()
	for m in node.find_children("*", "MeshInstance3D", true, false): m.custom_aabb = AABB()

func shove(v: Vector3, hx: float, top: float, z0: float, z1: float) -> Vector3:   # shortest way out of a box
	if absf(v.x) > hx or v.y > top or v.y < -.3 or v.z < z0 or v.z > z1: return v
	var a := hx - absf(v.x); var b := top - v.y; var c := v.z - z0; var d := z1 - v.z; var m := minf(minf(a, b), minf(c, d))
	if m == a: v.x = hx * (1 if v.x >= 0 else -1)
	elif m == b: v.y = top
	elif m == c: v.z = z0
	else: v.z = z1
	return v

func step(dt: float, car: Node3D, cv: Vector3) -> bool:   # true: just fell into the river
	var dry := p[0].y > WATER; age += dt; var was := p.duplicate(); q = was
	if still > 1.2 and age > 3.2:   # dazed, sits up
		var hip := (p[0] + p[1]) / 2; var side := (p[1] - p[0]).normalized(); side.y = 0
		for i in [2, 3, 4]:
			var t: Vector3 = hip + Vector3.UP * (.52 if i < 4 else .86) + side * ([-.17, .17, 0.0][i - 2]); p[i] += (t - p[i]) * minf(1, dt * 2.2) + Vector3.UP * 9.8 * dt * dt; o[i] = p[i] - (p[i] - was[i]) * .5
	var fast := 0.0
	for i in p.size():
		var v := (p[i] - o[i]) * .996
		if p[i].y < WATER: v *= .90; v.y += minf(1.6, (WATER - p[i].y) * 2.5) * 9.8 * dt * dt   # in the river: bobs up again
		fast = maxf(fast, v.length() / dt); o[i] = p[i]; p[i] += v.limit_length(22 * dt) + Vector3.DOWN * 9.8 * dt * dt
	still = still + dt if fast < .9 else 0.0 if age < 3.2 else still
	for it in 6:
		for k in STICK.size():
			var a: int = STICK[k][0]; var b: int = STICK[k][1]; var d := p[b] - p[a]; var l := maxf(d.length(), 1e-4); d *= (l - len_[k]) / l * .5; p[a] += d; p[b] -= d
		for k in APART:
			var d := p[k[1]] - p[k[0]]; var l := maxf(d.length(), 1e-4)
			if l < k[2]: d *= (l - k[2]) / l * .5; p[k[0]] += d; p[k[1]] -= d
		var up := ((p[2] + p[3]) - (p[0] + p[1])).normalized(); var fw := up.cross(p[1] - p[0]).normalized()   # out of the chest
		for s in 2:   # knees bend forwards, elbows back
			var k := (p[9 + s] - (p[s] + p[11 + s]) / 2).dot(fw)
			if k < .02: p[9 + s] += fw * (.02 - k) * .5; p[11 + s] -= fw * (.02 - k) * .25; p[s] -= fw * (.02 - k) * .25
			var e := (p[5 + s] - (p[2 + s] + p[7 + s]) / 2).dot(fw)
			if e > .02: p[5 + s] -= fw * (e - .02) * .5
	var cx := car.global_transform; var inv := cx.affine_inverse()
	for i in p.size():
		var v := inv * p[i]; var w := v; var r: float = RAD[i]
		if absf(v.x) < 1.2 and absf(v.z) < 2.5 and v.y < 1.8:
			w = shove(w, car.half.x + r, .93 + r, -car.half.y - r, car.half.y + r)
			if car.rider == null: w = shove(w, .70 + r, 1.50 + r, -.75, 1.45)
			if w.y > v.y: p[i] = cx * w; o[i].y = p[i].y; o[i] -= cx.basis.x * off * 7.0 * dt * dt   # on the bonnet or the roof: slides off
			elif w != v: p[i] = cx * w; o[i] = p[i] - (cv * .95 + cx.basis.x * off * 1.5) * dt
		ray.from = was[i] + Vector3.UP * .10; ray.to = p[i] + (p[i] - was[i]).normalized() * r * .5 + Vector3.DOWN * r; var h := space.intersect_ray(ray)
		if h:
			if h.normal.y > .5:
				var mv := p[i] - o[i]; p[i].y = maxf(p[i].y, h.position.y + r); mv.y = 0; o[i] = p[i] - mv * (.90 if i != 4 else .93); o[i].y = p[i].y + minf(0, 0)
			else: p[i] = Vector3(was[i].x, p[i].y, was[i].z); o[i] = p[i] + Vector3(p[i].x - o[i].x, 0, p[i].z - o[i].z) * -.2
	return dry and p[0].y <= WATER

func frame(x: Vector3, y: Vector3) -> Basis:
	y = y.normalized(); var z := x.cross(y).normalized(); return Basis(y.cross(z), y, z)

func swing(a: Vector3, b: Vector3) -> Basis:
	a = a.normalized(); b = b.normalized(); var c := a.cross(b); var s := c.length()
	return Basis() if s < 1e-5 else Basis(c / s, atan2(s, a.dot(b)))

func draw(f: float) -> void:   # f: how far between the last two steps
	var v := PackedVector3Array(); v.resize(p.size())
	for i in p.size(): v[i] = q[i].lerp(p[i], f)
	var mid := (v[0] + v[1]) / 2; node.global_transform = Transform3D(Basis(), mid)
	for i in v.size(): v[i] -= mid
	var h0 := (rest[0] + rest[1]) / 2; var s0 := (rest[2] + rest[3]) / 2; var s1 := (v[2] + v[3]) / 2
	var pel := frame(v[1] - v[0], s1) * frame(rest[1] - rest[0], s0 - h0).inverse(); var che := frame(v[3] - v[2], s1) * frame(rest[3] - rest[2], s0 - h0).inverse()
	put("pelvis", pel, pel * (bind.pelvis.origin - h0)); put("chest", che, s1 + che * (bind.chest.origin - s0))
	var n0: Vector3 = bind.head.origin; var n1 := s1 + che * (n0 - s0); put("head", swing(che * (rest[4] - n0), v[4] - n1) * che, n1)
	for s in 2:
		var u := swing(che * (rest[5 + s] - rest[2 + s]), v[5 + s] - v[2 + s]) * che; put(P[2 + s], u, v[2 + s]); put(P[5 + s], swing(u * (rest[7 + s] - rest[5 + s]), v[7 + s] - v[5 + s]) * u, v[5 + s])
		var t := swing(pel * (rest[9 + s] - rest[s]), v[9 + s] - v[s]) * pel; put(P[s], t, v[s]); put(P[9 + s], swing(t * (rest[11 + s] - rest[9 + s]), v[11 + s] - v[9 + s]) * t, v[9 + s])

func put(k: String, b: Basis, at: Vector3) -> void:
	var i: int = bone[k]; sk.set_bone_pose_position(i, at); sk.set_bone_pose_rotation(i, (b * bind[k].basis).get_rotation_quaternion())
