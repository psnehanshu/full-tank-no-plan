shader_type spatial;
render_mode world_vertex_coords;
// Scraps of paper and plastic along the roads, one quad for each scatter, see trash() in tools/potholes.py. The instance colour holds the tint, its alpha picks one of the four pictures.
uniform sampler2D alb : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
void vertex() {
	float c = floor(COLOR.a * 8.0); UV = (UV * .98 + .01 + vec2(mod(c, 2.0), floor(c / 2.0))) * .5; vec3 t = CAMERA_POSITION_WORLD - VERTEX; float d = length(t); VERTEX += t / d * min(.03 + d * .006, .6);   // towards the eye, so the ground never swallows it
}
void fragment() { vec4 t = texture(alb, UV); ALBEDO = t.rgb * COLOR.rgb; ALPHA = t.a; ALPHA_SCISSOR_THRESHOLD = mix(.45, .18, smoothstep(10., 90., -VERTEX.z)); ROUGHNESS = .8; SPECULAR = .25; }
