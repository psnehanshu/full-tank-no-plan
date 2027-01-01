shader_type spatial;
render_mode unshaded, cull_back, depth_draw_never, shadows_disabled, fog_disabled;
// For the surfaces of a mesh that are not to be drawn: every corner lands outside the picture, so not a single pixel is touched.
void vertex() { POSITION = vec4(2., 2., 2., 1.); }
void fragment() { ALBEDO = vec3(0.); }
