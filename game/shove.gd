extends Node3D
# Parked vehicles that get hit: they slide and turn a bit with the brakes on, as far as weight and speed of the other one take them, push their neighbours, and bikes fall over.
# They are drawn by herd.gd in large numbers, so only the numbers of the one that moves are changed.
class One:   # c: its collision shape, cell: its numbers in herd.gd, still: what the traffic steers round, if it does
	var c: CollisionShape3D; var cell: Dictionary; var still; var two: bool; var size: Vector3; var mass: float; var own := []
	var at := Vector3.INF; var v := Vector3.ZERO; var yaw := 0.0; var spin := 0.0; var tilt := 0.0; var down := 0.0; var fall := 0.0   # down: falling over, to which side
var main; var busy := []; var done := []; var dirty := []   # those on the move; what has to be drawn anew
var box := BoxShape3D.new(); var query := PhysicsShapeQueryParameters3D.new()
const GRIP := 5.0   # m/s2, with the brakes on

func note(c: CollisionShape3D, cell: Dictionary, kind: String, size: Vector3, still) -> void: c.set_meta("parked", [cell, kind, size, still])   # from main.parked; nothing more is done until it is hit

func one(c: Object) -> One:
	var q = c.get_meta("parked")
	if q is One: return q
	var o := One.new(); o.c = c; o.cell = q[0]; o.two = q[1] == "bikep"; o.mass = main.car.traffic.MASS[q[1]]; o.size = q[2]; o.still = q[3]; o.tilt = .13 if o.two else 0.0; c.set_meta("parked", o); return o

func hit(c: Object, m: float, n: Vector3, close: float, from: Vector3) -> void:   # by something of mass m that met it at from, moving along n at speed close
	if c == null or not c.has_meta("parked") or close < .3: return
	var o := one(c); var dv: float = main.car.traffic.kick(m, o.mass, close); var v := (6.0 if o.two else 4.6) * (1 - exp(-dv / 10)); n = Vector3(n.x, 0, n.z).normalized()
	if o.at == Vector3.INF:   # the first time: where it stands, and what it touches already
		var b: PackedFloat32Array = o.cell.b; o.at = Vector3(b[3], b[7], b[11]); o.yaw = atan2(b[2], b[10]); o.own = near(o, o.yaw, o.at).map(func(h): return [h.collider_id, h.shape])
	if o.v.dot(n) >= v: return
	o.v = n * v; var r: Vector3 = from - o.at; var k: float = (o.size.x * o.size.x + o.size.z * o.size.z) / 12.0
	o.spin = clampf((r.z * n.x - r.x * n.z) * v / k * .55, -1.5, 1.5)
	if o.two and not o.down and dv > 1.5: o.down = -1.0 if n.dot(Basis(Vector3.UP, o.yaw).x) > 0 else 1.0; o.fall = .6
	done.erase(o)
	if not busy.has(o): busy.append(o); main.herd.watch(o.cell)

func near(o: One, yaw: float, at: Vector3) -> Array:   # what is in the way there, apart from itself, the traffic and the player
	box.size = Vector3(o.size.x * .94, maxf(.3, o.size.y - .45), o.size.z * .97); query.shape = box; query.transform = Transform3D(Basis(Vector3.UP, yaw), at + Vector3.UP * (.45 + box.size.y / 2)); query.collision_mask = 1 | 4
	var b: Node3D = o.c.get_parent()
	return get_world_3d().direct_space_state.intersect_shape(query, 8).filter(func(h): return not h.collider.has_meta("veh") and not [h.collider_id, h.shape] in o.own and not (h.collider == b and b.shape_owner_get_owner(b.shape_find_owner(h.shape)) == o.c))

func _physics_process(dt: float) -> void:
	for o: One in busy.duplicate():
		if not is_instance_valid(o.c) or o.cell.gone: busy.erase(o); main.herd.rest(o.cell); continue
		var was: float = o.v.length(); var v: Vector3 = o.v.move_toward(Vector3.ZERO, GRIP * dt); var at: Vector3 = o.at + v * dt; var yaw: float = o.yaw + o.spin * dt
		if was > 0:
			var stop := false
			for h in near(o, yaw, at):
				stop = true; var b: Node = h.collider; var s = b.shape_owner_get_owner(b.shape_find_owner(h.shape))
				if s and s.has_meta("parked"): hit(s, o.mass, v, was, at); main.bang.hit(o.mass, one(s).mass, was, "bike" if one(s).two else "car", at)   # the next one in the row
			var g: Dictionary = main.roadside.ray(at + Vector3.UP * .9, at + Vector3.DOWN * .6)
			if not g or absf(g.position.y - o.at.y) > .16: stop = true   # a kerb or an edge
			if stop: v = Vector3.ZERO; at = o.at; yaw = o.yaw
			else: at.y = g.position.y
			o.spin *= v.length() / was
		if o.down:
			o.fall += 9.0 * dt; o.tilt += o.down * o.fall * dt
			if absf(o.tilt) > 1.35: o.tilt = 1.35 * o.down
			if absf(o.tilt) > .7: o.c.disabled = true   # no longer in the way
		if o.still: var d: Vector3 = main.dir_at(o.still.k, int(o.still.s / main.step)); var go: Vector3 = at - o.at; o.still.s += go.dot(d); o.still.off += go.dot(d.cross(Vector3.UP).normalized()); o.still.want = o.still.off; o.still.fwd = o.still.off
		o.v = v; o.at = at; o.yaw = yaw; var x := Basis(Vector3.UP, yaw) * Basis(Vector3.BACK, o.tilt); var b: PackedFloat32Array = o.cell.b
		for i in 3: b[i * 4] = x.x[i]; b[i * 4 + 1] = x.y[i]; b[i * 4 + 2] = x.z[i]; b[i * 4 + 3] = at[i]
		o.cell.b = b; o.cell.at = at; if not dirty.has(o): dirty.append(o)
		o.c.transform = Transform3D(x, at + Vector3.UP * o.size.y / 2)
		if v == Vector3.ZERO and (not o.down or absf(o.tilt) >= 1.35): busy.erase(o); done.append(o)

func _process(_dt: float) -> void:
	if dirty.is_empty(): return
	main.herd.moved(dirty.map(func(o): return o.cell)); dirty.clear()
	for o in done: main.herd.rest(o.cell)
	done.clear()
