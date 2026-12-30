shader_type spatial;
render_mode unshaded, shadows_disabled;
// Overhead cables drawn as lines; they fade into the haze instead of turning into a black mesh far away.
uniform vec3 haze : source_color = vec3(.86, .88, .89);
void fragment() { ALBEDO = mix(vec3(.12), haze, smoothstep(8., 190., -VERTEX.z)); }
