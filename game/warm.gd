extends Node3D
# Draws one of everything, tiny and right in front of the camera, while the loading page still covers the screen.
# A browser builds each shader the first time it is seen, which would otherwise freeze the drive for a moment every time.
var main; var mirror: Node3D; var box: ArrayMesh
const PER := 14   # things per step; all at once on the lower quality levels, which need almost nothing new

func _ready() -> void: process_priority = 90   # after the car has moved the camera

func _process(_dt: float) -> void:
	var c: Transform3D = main.car.cam.global_transform; global_transform = Transform3D(c.basis, c * Vector3(0, 0, -3))
	if mirror: var r: Transform3D = main.fx.rc.global_transform; mirror.global_transform = Transform3D(r.basis, r * Vector3(0, 0, -3))

func one(m: Mesh, over: Material, many: bool, tint := false) -> Node3D:
	var o: GeometryInstance3D; var k: float = .12 / maxf(.01, m.get_aabb().get_longest_axis_size()); var x := Transform3D(Basis().scaled(Vector3.ONE * k), -m.get_aabb().get_center() * k)
	if many:
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = tint; mm.mesh = m; mm.instance_count = 1; mm.set_instance_transform(0, x)
		if tint: mm.set_instance_color(0, Color.WHITE)
		o = MultiMeshInstance3D.new(); o.multimesh = mm
	else: o = MeshInstance3D.new(); o.mesh = m; o.transform = x
	if over: o.material_override = over
	var h := Node3D.new(); h.add_child(o); return h

func run(top := -1, low := 0) -> void:   # the quality levels to prepare, from the best one down; without numbers: the one the game starts with and all below
	var first := top < 0; if first: top = main.fx.q
	mirror = Node3D.new(); mirror.top_level = true; add_child(mirror)
	var b := BoxMesh.new().get_mesh_arrays(); var w := PackedColorArray(); w.resize(b[Mesh.ARRAY_VERTEX].size()); w.fill(Color.WHITE); b[Mesh.ARRAY_COLOR] = w; box = ArrayMesh.new(); box.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, b)
	var jobs := []
	for k in main.mats: jobs.append(func(): return one(box, main.mats[k], false))
	for c in main.models.get_children():
		if c is MeshInstance3D: var m: Mesh = main.mesh_of(c.name); jobs.append(func(): return one(m, null, true))
	for k in ["people", "people2"]: jobs.append(func(): var h := Node3D.new(); var p: Node3D = main.people.get_child(0).duplicate(); p.scale = Vector3.ONE * .07; main.skin(p, {"people": main.mats[k]}); h.add_child(p); return h)
	for p in main.PARK:
		for far in ["", "far", "mini"]: jobs.append(func(): return one(main.baked(p[0] + far), null, true, true))
	jobs.append(func(): var h := Node3D.new(); main.wires(h, [[-.1, -9, 0, .1, -9, 0]]); return h)
	for c in [main.fx.dust, main.fx.motes]: jobs.append(func(): var h := Node3D.new(); var p: CPUParticles3D = main.puff(Color(.5, .5, .5, .3), 8, 1, .05, .1); p.preprocess = .5; h.add_child(p); return h)
	jobs.append(func(): return one(main.stream.handful(), main.mats.plain, true))
	for q in [[main.stream.spot, "holes"], [main.stream.spot, "scrap"], [main.paan.mm.mesh, "stain"], [main.paan.drops.mesh, "spit"]]: jobs.append(func(): return one(q[0], main.mats[q[1]], true, true))
	for k in ["hatchfar", "gogofar", "gogo1far", "gogo2far", "bikefar", "bautofar", "cbusfar", "ambfar", "magicfar", "tankerfar", "cbus", "amb", "magic", "tanker"]: jobs.append(func(): return one(main.baked(k), null, false))
	for i in 6: var m: Mesh = main.mesh_of("ppl%d" % i); jobs.append(func(): return one(m, null, true))
	for n in ["drv_m017", "sit_f005", "walk_m014", "walk_f005"]: jobs.append(func(): var h := Node3D.new(); var p: Node3D = main.people.get_node(n).duplicate(); p.transform = Transform3D(Basis().scaled(Vector3.ONE * .07), Vector3.ZERO); main.skin(p); h.add_child(p); return h)
	for m in main.glass.samples(): jobs.append(func(): return one(box, m, false))
	if first and OS.has_feature("web"): for s in main.car.sounds.values() + [main.car.horn.stream, main.paan.sound.stream] + main.bang.sounds.values() + main.car.traffic.sounds.values().reduce(func(a, b): return a + b, []): AudioServer.register_stream_as_sample(s)
	var levels := range(top, low - 1, -1); var n := 0; var all := levels.size() - 1 + ceili(jobs.size() / float(PER))
	for q in levels:
		main.fx.set_q(q); var per := PER if q == levels[0] else jobs.size()
		for i in range(0, jobs.size(), per):
			var made := []
			for j in mini(per, jobs.size() - i):
				var at := Vector3((j % 14 - 6.5) * .16, (j / 14 % 12 - 5.5) * .16, 0); var o: Node3D = jobs[i + j].call(); o.position = at; add_child(o); made.append(o)
				if q == 2: var d := o.duplicate(); d.position = at; mirror.add_child(d); made.append(d)
			for o in made:
				for p in o.find_children("*", "CPUParticles3D", true, false): p.emitting = true
			await RenderingServer.frame_post_draw; await RenderingServer.frame_post_draw
			for o in made: o.queue_free()
			n += 1; main.hud.progress(.95 * n / all)
			if main.stream.prof: print("WARM ", q, " ", i)
	main.fx.set_q(levels[0]); main.fx.ready_ = top
	while main.stream.left() > 0 or main.car.held: await get_tree().process_frame
	await RenderingServer.frame_post_draw; await RenderingServer.frame_post_draw
	main.hud.progress(1); main.warm = null; queue_free()
	if first and main.app: main.hud.cover("")
