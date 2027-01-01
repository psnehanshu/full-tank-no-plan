shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_always, shadows_disabled, fog_disabled;
// First pass of a see-through thing: nothing but its depth, so that only the outermost surface shows afterwards and not every seat, pillar and back wall behind it.
#include "glass.gdshaderinc"
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz; wn = MODEL_NORMAL_MATRIX * NORMAL; vec4 v = MODELVIEW_MATRIX * vec4(VERTEX, 1.); v.xyz *= 1.002; POSITION = PROJECTION_MATRIX * v; }
void fragment() { if (boxed && box_at(wp) < 0. || texture(alb, place(UV)).a * tint.a < cut) discard; ALBEDO = vec3(0.); ALPHA = 0.; }
