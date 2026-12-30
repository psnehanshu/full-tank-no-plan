shader_type spatial;
// Asphalt with rain puddles that show the planar reflection rendered by the mirrored camera.
#include "common.gdshaderinc"
uniform sampler2D alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D nrm : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D orm : filter_linear_mipmap, repeat_enable;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform sampler2D refl : source_color, filter_linear, repeat_disable;
uniform float refl_on = 0.0; uniform vec4 plane = vec4(0, 1, 0, 0); uniform float wet = .5; uniform float vdetail = 1.0;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz; }
void fragment() {
	float d = -VERTEX.z; vec3 c = texture(alb, UV).rgb, o = texture(orm, UV).rgb; vec2 u2 = wp.xz * .55;
	float g = texture(noise, wp.xz * .021).r, g2 = texture(noise, wp.xz * .13).g, near = smoothstep(45., 5., d);
	c *= mix(1., .62 + .76 * texture(noise, wp.xz * 1.7).g, near * .7) * (.82 + .36 * g);
	float pud = smoothstep(.585 - wet * .14, .68 - wet * .13, g * .72 + g2 * .30 - o.r * .02); float damp = smoothstep(.34, .60, g * .7 + g2 * .3) * wet;
	vec3 n0 = normalize(NORMAL); vec3 n = bump(n0, VERTEX, UV, texture(nrm, UV).rgb, .6 * smoothstep(90., 8., d));
	n = mix(n, bump(n0, VERTEX, u2, texture(nrm, u2).rgb, .45), near * .5); n = normalize(mix(n, n0, pud * .97));
	c *= mix(1., .62, max(pud, damp * .8)); float f = .03 + .97 * pow(1. - clamp(dot(n0, VIEW), 0., 1.), 5.);
	ROUGHNESS = mix(mix(o.g, .72, damp * .6), .06, pud); SPECULAR = mix(.28, .5, pud); AO = o.r; ALBEDO = c * 1.35; NORMAL = n;
	float ok = refl_on * smoothstep(.45, .12, abs(dot(vec4(wp, 1.), plane)));
	if (ok > .01) {
		float k = (pud + damp * .22 * (1. - pud)) * f * ok; vec2 off = (n - n0).xy * .06; vec2 q = vec2(SCREEN_UV.x, 1. - SCREEN_UV.y) + off; float b = mix(.012, .0012, pud);
		vec3 r = texture(refl, q).rgb * .4 + texture(refl, q + vec2(0., b)).rgb * .2 + texture(refl, q - vec2(0., b)).rgb * .2 + texture(refl, q + vec2(b * .5, b * 2.)).rgb * .1 + texture(refl, q + vec2(-b * .5, -b * 2.)).rgb * .1;
		EMISSION = r * k; ALBEDO *= 1. - k; SPECULAR = mix(SPECULAR, .12, ok * pud);
	}
}
