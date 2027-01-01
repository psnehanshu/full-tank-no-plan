extends RefCounted
# Where one may drive: how far a point is inside the tarmac (+) or beside it (-), from the tiles made by tools/way.py.
const TILE := 64; const SIZE := 6 + 50 + 65 * 65; const FAR := -8.0
var tiles := {}   # Vector3i(east, north, layer) -> its bytes: indices, height of the ground on a 16 m grid, distances on a 1 m grid

func open(k: int) -> Array:   # the tiles of a section; returns their names, for close()
	var f := FileAccess.get_file_as_bytes("res://assets/sec/s%02dr.bin" % k); var out := []
	if f.size() < 5: return out
	var b := f.slice(4).decompress(f.decode_u32(0), FileAccess.COMPRESSION_DEFLATE)
	for o in range(0, b.size(), SIZE): var n := Vector3i(b.decode_s16(o), b.decode_s16(o + 2), b.decode_s16(o + 4)); tiles[n] = b.slice(o, o + SIZE); out.append(n)
	return out

func close(names: Array) -> void:
	for n in names: tiles.erase(n)

func at(p: Vector3) -> float:   # metres to the edge, at most 8; on a ramp, where both layers hold, the better one. Below and beside a raised road counts as just off the road
	var i := floori(p.x / TILE); var j := floori(-p.z / TILE); var x := p.x - i * TILE; var y := -p.z - j * TILE; var a = tiles.get(Vector3i(i, j, 0)); var b = tiles.get(Vector3i(i, j, 1)); var t = a if a else b
	if not t: return FAR
	var gx := mini(int(x / 16), 3); var gy := mini(int(y / 16), 3); var o := 6 + (gy * 5 + gx) * 2; var u := x / 16 - gx; var v := y / 16 - gy
	var h := p.y - .02 * lerpf(lerpf(t.decode_s16(o), t.decode_s16(o + 2), u), lerpf(t.decode_s16(o + 10), t.decode_s16(o + 12), u), v)
	return maxf(_d(a, x, y) if a and h < 2.5 else FAR, FAR if not b else _d(b, x, y) if h > .9 else minf(_d(b, x, y), -1.0))

func _d(t: PackedByteArray, x: float, y: float) -> float:
	var i := mini(int(x), 63); var j := mini(int(y), 63); var o := 56 + j * 65 + i; var u := x - i
	return .064 * lerpf(lerpf(t.decode_s8(o), t.decode_s8(o + 1), u), lerpf(t.decode_s8(o + 65), t.decode_s8(o + 66), u), y - j)

func inward(p: Vector3) -> Vector3:   # the direction that leads back onto the road
	var g := Vector3(at(p + Vector3(.6, 0, 0)) - at(p - Vector3(.6, 0, 0)), 0, at(p + Vector3(0, 0, .6)) - at(p - Vector3(0, 0, .6))); return g.normalized() if g.length() > .15 else Vector3.ZERO
