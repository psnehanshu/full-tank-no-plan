shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
// Second pass: the colours, lit in a simple way, faint, and fainter still right in front of the camera.
#include "glass.gdshaderinc"
uniform float vcol = 0.; uniform float gain = 1.; uniform float own = 0.; uniform vec3 sun = vec3(0., 1., 0.);
instance uniform float see = 1.; instance uniform vec4 hue = vec4(1.);
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz; wn = MODEL_NORMAL_MATRIX * NORMAL; }
void fragment() {
	float s = see; if (boxed) { s = box_at(wp); if (s < 0.) discard; }
	vec4 t = texture(alb, place(UV)) * tint; if (t.a < cut) discard;
	vec3 n = normalize(wn), e = CAMERA_POSITION_WORLD - wp; float d = length(e); if (dot(n, e) < 0.) n = -n;
	vec3 c = t.rgb * mix(vec3(1.), COLOR.rgb, vcol) * mix(vec3(1.), hue.rgb, own) * gain;
	ALBEDO = c * (vec3(.50, .53, .58) + .22 * n.y + vec3(1.05, .98, .88) * max(dot(n, sun), 0.)); ALPHA = s * mix(.30, 1., smoothstep(.5, 4.5, d));
}
