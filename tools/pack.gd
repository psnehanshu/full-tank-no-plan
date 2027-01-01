extends SceneTree
# Packs the road sections, ten to a file, next to the web build. usage: godot --headless --path game -s ../tools/pack.gd -- <out dir>
func _init() -> void:
	var out: String = OS.get_cmdline_user_args()[0]; var n: int = JSON.parse_string(FileAccess.get_file_as_string("res://assets/world.json")).sections; var per: int = preload("res://stream.gd").PER_PACK
	for p in ceili(n / float(per)):
		var k := PCKPacker.new(); k.pck_start("%s/w%d.pck" % [out, p]); var c := 0
		for i in range(p * per, mini(n, (p + 1) * per)):
			var b := "res://assets/sec/s%02d" % i
			for e in [".json", ".bin", "r.bin"]: k.add_file(b + e, b + e); c += 1
			for w in "abc":
				var f := "%s%s.glb.import" % [b, w]
				if not FileAccess.file_exists(f): continue
				var q := ConfigFile.new(); q.load(f); var s: String = q.get_value("remap", "path"); k.add_file(f, f); k.add_file(s, s); c += 2
		k.flush(); print("w%d.pck: %d files" % [p, c])
	quit()
