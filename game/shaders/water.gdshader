shader_type spatial;
// The Brahmaputra: broad, silty, slowly moving. Colour from the silt, shine from the sky.
#include "common.gdshaderinc"
uniform sampler2D nrm : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz; }
void fragment() {
	float d = -VERTEX.z; vec2 flow = vec2(-.55, .12) * TIME; vec2 p = wp.xz; float t = TIME * .35;
	vec2 a = texture(noise, p * .031 + flow * .02).rg - .5, b = texture(noise, p * .11 - flow * .03 + a * .06).gr - .5, c = texture(noise, p * .43 + vec2(t, -t) * .12).rg - .5;
	float far = smoothstep(60., 700., d); vec2 s = (a * .10 + b * .10 * (1. - far * .6) + c * .09 * (1. - far)) * mix(1., .45, far);
	vec3 n = normalize(vec3(s.x, 1., s.y)); NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.)).xyz);
	float g = texture(noise, p * .0016 + flow * .0004).r, st = texture(noise, vec2(p.x * .0009, p.y * .006) + a * .02).g;
	ALBEDO = mix(vec3(.17, .165, .125), vec3(.27, .25, .185), smoothstep(.35, .7, g * .6 + st * .4)) * .8; ROUGHNESS = mix(.10, .24, far); SPECULAR = .55; METALLIC = 0.;
}
