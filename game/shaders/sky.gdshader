shader_type sky;
// HDR panorama stored as sqrt(v / (v + 1)); sun disc and halo added on top.
uniform sampler2D pano : filter_linear, repeat_enable; uniform vec3 sun_dir = vec3(0, 1, 0); uniform float gain = 1.0;
void sky() {
	float u = atan(EYEDIR.x, -EYEDIR.z) / TAU; vec2 q = vec2(u < 0. ? u + 1. : u, acos(clamp(EYEDIR.y, -1., 1.)) / PI);
	vec3 e = textureLod(pano, q, 0.).rgb; e *= e; vec3 c = e / max(1. - e, .02) * gain; c = mix(vec3(dot(c, vec3(.3, .6, .1))), c, .84) * 1.12; float m = max(dot(EYEDIR, sun_dir), 0.);
	if (!AT_CUBEMAP_PASS) c += vec3(1., .86, .62) * (smoothstep(.99985, .99993, m) * 20. + pow(m, 900.) * 1.0 + pow(m, 60.) * .10);
	COLOR = c;
}
