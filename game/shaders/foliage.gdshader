shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx;
// Leaves: alpha-tested cards, wind, and BACKLIGHT for sunlight scattering through the leaf (web-friendly subsurface scattering).
uniform sampler2D alb : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float sway = .05; uniform float cut = .42; uniform vec3 through : source_color = vec3(.55, .62, .12); uniform float fade = 0.0;
varying float v; varying float dist;
void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz; float h = max(VERTEX.y, 0.); vec3 o = MODEL_MATRIX[3].xyz; v = fract(sin(dot(o.xz, vec2(12.98, 78.2))) * 4375.5);
	float a = sin(TIME * 1.6 + o.x * .13 + o.z * .09) * .6 + sin(TIME * 4.3 + w.x * 1.1 + w.z * .8) * .4; VERTEX.xz += a * sway * min(h, 6.) * .25;
	dist = length((VIEW_MATRIX * vec4(o, 1.)).xyz);
}
void fragment() {
	vec4 t = texture(alb, UV); vec3 c = t.rgb * COLOR.rgb * mix(vec3(.78, .86, .75), vec3(1.18, 1.10, .92), v);
	ALPHA = t.a; ALPHA_SCISSOR_THRESHOLD = cut * mix(1., .55, smoothstep(20., 160., dist)); ALBEDO = c;
	BACKLIGHT = c * through * 2.2; ROUGHNESS = .55; SPECULAR = .28; if (!FRONT_FACING) NORMAL = -NORMAL;
}
