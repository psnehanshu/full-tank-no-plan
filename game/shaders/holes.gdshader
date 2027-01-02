shader_type spatial;
render_mode world_vertex_coords;
// Potholes, cracks, repair patches and tar seams, one quad each, see tools/potholes.py. The instance colour holds the tone, its alpha picks one of the sixteen pictures; from .5 up the hole is full of water.
#include "common.gdshaderinc"
uniform sampler2D alb : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D asph : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform float gain = 1.0; uniform vec3 dust : source_color = vec3(.62, .57, .49);
const float DEEP = .20;   // metres between black and white in the height picture
varying vec3 wp; varying vec3 ax; varying vec3 az; varying vec3 up; varying vec3 eye; varying flat vec2 cell; varying flat vec3 tone;
void vertex() {
	ax = MODEL_MATRIX[0].xyz; az = MODEL_MATRIX[2].xyz; up = normalize(MODEL_MATRIX[1].xyz); wp = VERTEX; float c = floor(COLOR.a * 32.0), w = step(16.0, c); c -= 16.0 * w; cell = vec2(mod(c, 4.0), floor(c / 4.0)); tone = vec3(COLOR.r, w, c);
	eye = CAMERA_POSITION_WORLD - VERTEX; float d = length(eye); VERTEX += eye / d * min(.018 + d * .006, .6);   // towards the eye, so the road never swallows it
}
vec4 pic(vec2 uv) { return texture(alb, (clamp(uv, .008, .992) + cell) * .25); }
void fragment() {
	float d = -VERTEX.z, lx = length(ax), lz = length(az); vec3 e = normalize(eye); vec4 t = textureGrad(alb, (UV * .984 + .008 + cell) * .25, dFdx(UV) * .25, dFdy(UV) * .25);
	ALPHA = t.a; ALPHA_SCISSOR_THRESHOLD = mix(.5, .22, smoothstep(8., 60., d));
	vec2 see = vec2(dot(e, ax) / (lx * lx), dot(e, az) / (lz * lz)) / max(dot(e, up), .22);   // how far one looks along under the edge, per metre of depth
	float near = smoothstep(45., 12., d); vec2 uv = UV; uv -= see * (.5 - t.g) * DEEP * near; vec4 q = pic(uv); uv = UV - see * (.5 - mix(t.g, q.g, .6)) * DEEP * near; q = pic(uv);
	vec2 s = vec2(.014 / lx, .014 / lz) * (1. + d * .12); float hx = pic(uv + vec2(s.x, 0.)).g - pic(uv - vec2(s.x, 0.)).g, hz = pic(uv + vec2(0., s.y)).g - pic(uv - vec2(0., s.y)).g;
	vec3 n = normalize(up - (normalize(ax) * hx / (s.x * lx * 2.) + normalize(az) * hz / (s.y * lz * 2.)) * DEEP * near);
	float g = texture(noise, wp.xz * .021).r, g2 = texture(noise, wp.xz * .13).g; vec3 a = texture(asph, wp.xz * .31).rgb; float l = dot(a, vec3(.333));
	vec3 c = mix(a, vec3(l), .5) * mix(.20, 1.22, q.r) * tone.x; c = mix(c, vec3(.30, .215, .135) * (.45 + 2.6 * l), q.b); c = mix(c, dust * (.8 + .4 * g2) * .8, smoothstep(.40, .90, g) * .20);
	float deep = clamp((.5 - q.g) * 2.6, 0., 1.); c *= 1. - .48 * deep; float pud = tone.y * smoothstep(.30, .24, q.g + .05 * (g2 - .5));
	c *= 1. - .55 * tone.y * smoothstep(.46, .30, q.g); n = normalize(mix(n, up, pud * .98));
	ALBEDO = mix(c, vec3(.060, .050, .038), pud * .75) * gain; ROUGHNESS = mix(mix(.92, .55, step(q.r, .12)), .05, pud); SPECULAR = mix(.22, .6, pud); AO = 1. - .5 * deep * (1. - pud); NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.)).xyz);
}
