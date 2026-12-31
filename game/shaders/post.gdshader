shader_type spatial;
render_mode unshaded, depth_test_disabled, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// One full-screen pass: camera motion blur, ground haze, light shafts, colour grade.
uniform sampler2D scr : hint_screen_texture, source_color, repeat_disable, filter_linear;
uniform sampler2D dep : hint_depth_texture, repeat_disable, filter_nearest;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform mat4 prev_vp; uniform mat4 car_inv; uniform vec4 car_size = vec4(1.1, 1.7, 2.15, 0.); uniform float blur_k = 0.0; uniform vec3 sun_dir; uniform vec2 sun_uv; uniform float sun_vis = 0.0; uniform float mist = 1.0; uniform vec3 haze = vec3(.64, .69, .74); uniform float ground_y = 0.0;
void vertex() { POSITION = vec4(VERTEX.xy, 0., 1.); }
vec3 view_at(vec2 uv, mat4 inv) { vec4 p = inv * vec4(vec3(uv, textureLod(dep, uv, 0.).r) * 2. - 1., 1.); return p.xyz / p.w; }
bool on_car(vec3 w) { vec3 c = abs((car_inv * vec4(w, 1.)).xyz - vec3(0., car_size.y * .5 - .03, car_size.w)); return c.x < car_size.x && c.y < car_size.y * .5 + .03 && c.z < car_size.z; }
void fragment() {
	vec2 uv = SCREEN_UV; vec3 vp = view_at(uv, INV_PROJECTION_MATRIX); float d = length(vp); vec3 w = (INV_VIEW_MATRIX * vec4(vp, 1.)).xyz; bool sky = -vp.z > 14150.;
	if (sky) for (int i = -1; i < 2; i += 2) { vec3 v = view_at(uv + vec2(0., float(i) / VIEWPORT_SIZE.y), INV_PROJECTION_MATRIX); if (-v.z < 14150. && -v.z > 1200.) { vp = v; d = length(v); w = (INV_VIEW_MATRIX * vec4(v, 1.)).xyz; sky = false; } }   // smoothed ridge pixels are half hill, haze them too
	float j = fract(52.98 * fract(dot(FRAGCOORD.xy, vec2(.0671, .00584)))); vec3 c = textureLod(scr, uv, 0.).rgb; if (!(c.r + c.g + c.b >= 0.)) c = vec3(.25); c = min(c, 12.);
	if (blur_k > 0. && !on_car(w)) {
		vec4 q = prev_vp * vec4(w, 1.); vec2 vel = (uv - (vec2(q.x, -q.y) / q.w * .5 + .5)) * blur_k; float l = length(vel); if (l > .045) vel *= .045 / l;
		if (l > .0008 && q.w > 0.) { float s = 1.; for (int i = 0; i < 7; i++) { vec2 p = uv - vel * ((float(i) + j) / 7. - .5); if (on_car((INV_VIEW_MATRIX * vec4(view_at(p, INV_PROJECTION_MATRIX), 1.)).xyz)) continue; c += textureLod(scr, p, 0.).rgb; s += 1.; } c /= s; }
	}
	vec3 dir = normalize(w - CAMERA_POSITION_WORLD); float sd = max(dot(dir, sun_dir), 0.);
	if (!sky) { // aerial haze that pools near the ground and glows towards the sun
		float hz = exp(-max(w.y - ground_y, 0.) * .022); float n = texture(noise, w.xz * .0016 + TIME * .002).r; float a = (1. - exp(-max(d - 25., 0.) * .00095 * mist * (.7 + .6 * n) * (.55 + .45 * hz)));
		c = mix(c, mix(haze, vec3(.95, .92, .86), pow(sd, 6.)), a * mix(mix(.97, .80, smoothstep(2500., 9000., d)), .99, smoothstep(10500., 14000., d)));   // far ranges stay visible as pale shapes
	}
	if (sun_vis > 0.) { // shafts: how much bright sky lies between this pixel and the sun
		vec2 st = (sun_uv - uv) / 20.; float s = 0., dk = 1.; for (int i = 0; i < 20; i++) { vec2 p = uv + st * (float(i) + j); if (p.x < 0. || p.x > 1. || p.y < 0. || p.y > 1.) break; float z = -view_at(p, INV_PROJECTION_MATRIX).z; s += (z > 14150. ? 1. : 0.) * dk; dk *= .955; }
		c += vec3(1., .80, .52) * s / 20. * sun_vis * (.01 + .16 * pow(sd, 9.));
	}
	// colour grade: cool shadows, warm highlights, slight contrast, vignette, fine grain
	float y = dot(c, vec3(.2126, .7152, .0722)); c *= mix(vec3(.99, 1., 1.02), vec3(1.015, 1.0, .975), smoothstep(.02, .75, y)); c = mix(vec3(y), c, .94);
	vec2 e = uv - .5; c *= 1. - dot(e, e) * .22; c *= 1. + (j - .5) * .025; c = clamp(c, 0., 12.); if (!(c.r + c.g + c.b >= 0.)) c = vec3(.25); ALBEDO = c;
}
