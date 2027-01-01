shader_type spatial;
render_mode cull_disabled;
// Walls, roofs, concrete: albedo + normal + ORM, tinted by vertex colour, weathered with world-space noise.
#include "common.gdshaderinc"
uniform sampler2D alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D nrm : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D orm : filter_linear_mipmap, repeat_enable;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform bool world_uv = false; uniform float scale = 1.0; uniform float bump_k = 1.0; uniform float grime = .5; uniform float tint_k = 1.0; uniform float gain = 1.0;
varying vec3 wp; varying vec3 wn;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz; wn = MODEL_NORMAL_MATRIX * NORMAL; }
void fragment() {
	vec2 uv = UV; if (world_uv) { vec3 a = abs(wn); uv = (a.y > .6 ? wp.xz : a.x > a.z ? vec2(wp.z, -wp.y) : vec2(wp.x, -wp.y)) * scale; }
	vec3 c = texture(alb, uv).rgb; vec3 o = texture(orm, uv).rgb;
	float n = texture(noise, vec2(wp.x + wp.z, wp.y * .6) * .031).r, n2 = texture(noise, wp.xz * .11 + wp.y * .07).g;
	c *= mix(vec3(1.), mix(vec3(dot(COLOR.rgb, vec3(.33))), COLOR.rgb, .74), tint_k); c *= 1. - grime * smoothstep(.45, .8, n) * .55; c *= .88 + .24 * n2;
	ALBEDO = c * gain; AO = o.r; AO_LIGHT_AFFECT = .35; ROUGHNESS = clamp(o.g + (n2 - .5) * .15, .06, 1.); METALLIC = o.b;
	NORMAL = bump(normalize(FRONT_FACING ? NORMAL : -NORMAL), VERTEX, uv, texture(nrm, uv).rgb, bump_k * smoothstep(160., 20., -VERTEX.z));
}
