shader_type spatial;
// Dusty asphalt. Vertex colour: red = standing water, green = cleaner, darker flyover deck, blue below 1 = freshly laid asphalt. Water shows the planar reflection rendered by the mirrored camera.
#include "common.gdshaderinc"
uniform sampler2D alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D nrm : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D orm : filter_linear_mipmap, repeat_enable;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform sampler2D refl : source_color, filter_linear, repeat_disable;
uniform float refl_on = 0.0; uniform vec4 plane = vec4(0, 1, 0, 0); uniform mat4 refl_vp; uniform float wet = 1.0; uniform float gain = 1.0; uniform vec3 dust : source_color = vec3(.62, .57, .49); uniform float vdetail = 1.0;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz; }
void fragment() {
	float d = -VERTEX.z; vec3 c = texture(alb, UV).rgb, o = texture(orm, UV).rgb; vec2 u2 = wp.xz * .55;
	float g = texture(noise, wp.xz * .021).r, g2 = texture(noise, wp.xz * .13).g, near = smoothstep(45., 5., d);
	c *= (.95 + .10 * g);
	c = mix(c, c * vec3(.80, .81, .83), COLOR.g * wet); c = mix(c, dust * (.8 + .4 * g2), smoothstep(.40, .90, g) * .26 * (1. - COLOR.g * wet * .6));
	float fr = (1. - COLOR.b) * wet, li = smoothstep(.36, .52, dot(c, vec3(.333))); c = mix(c, mix(vec3(.082, .084, .090) * (.86 + .28 * g2), c, li), fr);   // the paint stays
	float w = COLOR.r * wet, pn = g * .55 + g2 * .55; float pud = smoothstep(1.02 - w * .72, 1.10 - w * .72, pn + .12 * w) * step(.02, w); float damp = smoothstep(.98 - w * .80, 1.20 - w * .80, pn + .2 * w) * step(.02, w);
	vec3 n0 = normalize(NORMAL); vec3 n = bump(n0, VERTEX, UV, texture(nrm, UV).rgb, .22 * smoothstep(60., 6., d));
	n = mix(n, bump(n0, VERTEX, u2, texture(nrm, u2).rgb, .15), near * .3); n = normalize(mix(n, n0, pud * .97));
	c *= mix(1., .55, max(pud, damp * .85)); float f = .03 + .97 * pow(1. - clamp(dot(n0, VIEW), 0., 1.), 5.);
	ROUGHNESS = mix(mix(o.g, .72, damp * .6), .06, pud); SPECULAR = mix(.22, .5, pud); AO = mix(1., o.r, .35); ALBEDO = c * gain; NORMAL = n;
	float ok = refl_on * smoothstep(.45, .12, abs(dot(vec4(wp, 1.), plane)));
	if (ok > .01 && pud + damp > .004) {   // dry road needs no reflection
		float k = (pud + damp * .15 * (1. - pud)) * f * ok; vec2 off = (n - n0).xy * .06; vec4 h = refl_vp * vec4(wp, 1.); vec2 q = vec2(h.x, -h.y) / h.w * .5 + .5 + off; float b = mix(.012, .0012, pud);
		vec3 r = texture(refl, q).rgb * .4 + texture(refl, q + vec2(0., b)).rgb * .2 + texture(refl, q - vec2(0., b)).rgb * .2 + texture(refl, q + vec2(b * .5, b * 2.)).rgb * .1 + texture(refl, q + vec2(-b * .5, -b * 2.)).rgb * .1;
		EMISSION = r * k; ALBEDO *= 1. - k; SPECULAR = mix(SPECULAR, .12, ok * pud);
	}
}
