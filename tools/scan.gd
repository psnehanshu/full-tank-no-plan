extends SceneTree
# scan.gd: heights of the road surface along polylines. SCAN=json in, json out (env IN, OUT): {"secs":[..],"lines":{name:[[x,z,hint],..]}} -> {name:[[h,name],..]}
func _initialize() -> void:
	var q: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("IN"))); var w := Node3D.new(); root.add_child(w)
	for k in q.secs:
		for f in "ac":
			var i := 0
			while true:
				var p := "res://assets/sec/s%02d%s%s.glb" % [int(k), f, str(i) if i else ""]; i += 1
				if not ResourceLoader.exists(p): break
				w.add_child(load(p).instantiate())
	w.add_child(load("res://assets/base.glb").instantiate())
	for i in 5: await physics_frame
	var sp := w.get_world_3d().direct_space_state; var out := {}
	for n in q.lines:
		var l := []; var y = null
		for p in q.lines[n]:
			var top: float = p[2] if p.size() > 2 else (y + 1.2 if y != null else 40.0); var h := sp.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(p[0], top, p[1]), Vector3(p[0], -12, p[1]), 1))
			if h: y = h.position.y; l.append([snappedf(h.position.y, .001), String(h.collider.get_parent().name), snappedf(h.normal.y, .01)])
			else: l.append([null, "", 0])
		out[n] = l
	var f := FileAccess.open(OS.get_environment("OUT"), FileAccess.WRITE); f.store_string(JSON.stringify(out)); f.close(); quit()
