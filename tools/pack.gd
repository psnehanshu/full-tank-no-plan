extends SceneTree
# Packs the road sections, eight to ten in a file, and assets/more (x.pck: later vehicles and their riders) next to the web build; GitHub and the artifact host take no file over 32 MB. usage: godot --headless --path game -s ../tools/pack.gd -- <out dir>
func _init() -> void:
	var out: String = OS.get_cmdline_user_args()[0]; var n: int = JSON.parse_string(FileAccess.get_file_as_string("res://assets/world.json")).sections; var st := preload("res://stream.gd")
	for p in st.pack_of(n - 1) + 1:
		var k := PCKPacker.new(); k.pck_start("%s/w%d.pck" % [out, p]); var c := 0
		for i in range(n).filter(func(q): return st.pack_of(q) == p):
			var b := "res://assets/sec/s%02d" % i
			for e in [".json", ".bin", "r.bin", "v.bin", "h.bin", "t.bin"]: k.add_file(b + e, b + e); c += 1
			for w in 90:   # a, a1, a2 ... b, b1 ... c
				var f := "%s%s%s.glb.import" % [b, "abc"[w / 30], str(w % 30) if w % 30 else ""]
				if not FileAccess.file_exists(f): continue
				var q := ConfigFile.new(); q.load(f); var s: String = q.get_value("remap", "path"); k.add_file(f, f); k.add_file(s, s); c += 2
		k.flush(); print("w%d.pck: %d files" % [p, c])
	var x := PCKPacker.new(); x.pck_start(out + "/x.pck"); var m := 0
	for f in DirAccess.get_files_at("res://assets/more"):
		if not f.ends_with(".import"): continue
		var q := ConfigFile.new(); f = "res://assets/more/" + f; q.load(f); x.add_file(f, f); m += 1
		for s in q.get_value("deps", "dest_files"): x.add_file(s, s); m += 1
	x.flush(); print("x.pck: %d files" % m); quit()
