shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
// Soft round camera-facing particle; unborn particles have zero scale and are dropped.
varying float ok;
void vertex() {
	float s = length(MODEL_MATRIX[0].xyz); ok = s > .0005 ? 1. : 0.; vec4 c = VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.); c.xy += VERTEX.xy * s;
	POSITION = ok > .5 ? PROJECTION_MATRIX * c : vec4(2., 2., 2., 1.);
}
void fragment() {
	if (ok < .5) discard;
	float r = length(UV - .5) * 2.; float a = clamp(1. - r, 0., 1.); ALBEDO = clamp(COLOR.rgb, 0., 1.); ALPHA = clamp(COLOR.a * a * a * (3. - 2. * a), 0., 1.);
}
