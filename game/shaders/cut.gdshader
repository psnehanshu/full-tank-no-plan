shader_type spatial;
render_mode cull_disabled;
// Fences, nets, road paint and round signs: alpha-tested so they stay in the opaque pass and get haze and blur like everything else.
uniform sampler2D alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float cut = .45; uniform float cut_far = .18; uniform vec3 tint : source_color = vec3(1.); uniform float thin = 0.0;
void fragment() {
	vec4 t = texture(alb, UV); ALBEDO = t.rgb * COLOR.rgb * tint; ALPHA = t.a; ALPHA_SCISSOR_THRESHOLD = mix(cut, cut_far, smoothstep(10., 90., -VERTEX.z));
	ROUGHNESS = .8; SPECULAR = .25; BACKLIGHT = ALBEDO * thin; if (!FRONT_FACING) NORMAL = -NORMAL;
}
