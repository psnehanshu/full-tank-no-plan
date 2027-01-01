shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
// Painted surfaces like those of the standard material, for the moments when part of them is left out (glass.gd).
uniform sampler2D alb : source_color, filter_linear_mipmap, repeat_enable; uniform vec4 tint : source_color = vec4(1.); uniform float vcol = 0.; uniform float rough = .5; uniform float metal = 0.;
void fragment() { ALBEDO = texture(alb, UV).rgb * tint.rgb * mix(vec3(1.), COLOR.rgb, vcol); ROUGHNESS = rough; METALLIC = metal; if (!FRONT_FACING) NORMAL = -NORMAL; }
