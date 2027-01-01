// Shared by the two passes of a see-through thing: which pixels belong to it.
#include "hole.gdshaderinc"
uniform sampler2D alb : source_color, filter_linear_mipmap, repeat_enable; uniform vec4 tint : source_color = vec4(1.); uniform float cut = 0.; uniform vec2 shift = vec2(0.); uniform vec2 size = vec2(1.);
uniform bool world_uv = false; uniform float scale = 1.; uniform bool boxed = false;
varying vec3 wp; varying vec3 wn;
vec2 place(vec2 uv) { if (!world_uv) return uv * size + shift; vec3 a = abs(wn); return (a.y > .6 ? wp.xz : a.x > a.z ? vec2(wp.z, -wp.y) : vec2(wp.x, -wp.y)) * scale; }
