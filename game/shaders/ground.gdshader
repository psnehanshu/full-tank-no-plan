shader_type spatial;
// Terrain: grass and soil blended by vertex colour and noise, sampled at two scales to hide tiling.
#include "common.gdshaderinc"
uniform sampler2D grass : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grass_n : filter_linear_mipmap, repeat_enable;
uniform sampler2D dirt : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dirt_n : filter_linear_mipmap, repeat_enable;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz; }
void fragment() {
	vec2 u = wp.xz * .22; float d = -VERTEX.z, far = smoothstep(15., 120., d); float n = texture(noise, wp.xz * .017).r, m = texture(noise, wp.xz * .09).g;
	vec3 g = mix(texture(grass, u).rgb, texture(grass, u * .17).rgb, .35 + .4 * far), s = mix(texture(dirt, u).rgb, texture(dirt, u * .21).rgb, .4);
	float t = smoothstep(.40, .60, (COLOR.g - COLOR.r) / max(COLOR.g + COLOR.r, .01) * 1.5 + .24 + (n - .5) * 1.1 + (m - .5) * .7);
	vec3 c = mix(s, g * 1.25, t); c *= .75 + .5 * n; c = mix(vec3(dot(c, vec3(.33))), c, .86); c = mix(c, c * vec3(1.10, 1.02, .85), smoothstep(.5, .8, m) * t);
	float shade = smoothstep(.16, .04, COLOR.g); c = mix(c, vec3(.045, .055, .022) * (.6 + n), shade * .85);   // floor of the woods
	ALBEDO = c; ROUGHNESS = .95; SPECULAR = .2; NORMAL = bump(normalize(NORMAL), VERTEX, u, mix(texture(dirt_n, u).rgb, texture(grass_n, u).rgb, t), 1. - far);
}
