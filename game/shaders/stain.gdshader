shader_type spatial;
render_mode world_vertex_coords, cull_disabled;
// Dried paan spit on roads and kerbs, one quad each, alpha-tested like the road paint. The instance colour holds the tint, its alpha picks one of the eight pictures.
#include "common.gdshaderinc"
uniform sampler2D alb : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
varying vec3 wp;
void vertex() {
	float c = floor(COLOR.a * 8.0); UV = (UV * .97 + .015 + vec2(mod(c, 4.0), floor(c / 4.0))) / vec2(4.0, 2.0); wp = VERTEX;
	vec3 t = CAMERA_POSITION_WORLD - VERTEX; float d = length(t); VERTEX += t / d * min(.018 + d * .006, .6);   // towards the eye, so the road never swallows it
}
void fragment() {
	vec4 t = texture(alb, UV); float g = texture(noise, wp.xz * 2.3 + wp.y).r; ALBEDO = t.rgb * COLOR.rgb * (.72 + .56 * g);
	ALPHA = t.a * (.80 + .40 * g); ALPHA_SCISSOR_THRESHOLD = mix(.42, .20, smoothstep(6., 50., -VERTEX.z)); ROUGHNESS = .62; SPECULAR = .3;
}
