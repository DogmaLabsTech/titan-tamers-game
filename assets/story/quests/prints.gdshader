shader_type spatial;
render_mode blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
// Prints on the ground (scripts/story/quests/quest_prints.gd): one cell of a picture of four, lit as the ground is. The
// picture's red is the pressed earth, its green the pale lines of a mark in it, its blue the drops, which glint a little.
uniform sampler2D picture : filter_linear_mipmap_anisotropic, repeat_disable;
uniform int cell = 0;
uniform vec3 earth : source_color = vec3(0.17, 0.11, 0.07);
uniform vec3 mark : source_color = vec3(0.93, 0.88, 0.74);
uniform vec3 drop_colour : source_color = vec3(0.72, 0.72, 0.82);

varying float seen;

void vertex() {
	seen = COLOR.a;
}

void fragment() {
	vec4 p = texture(picture, vec2((UV.x + float(cell)) / 4.0, UV.y));
	float drops = p.b;
	vec3 look = mix(earth, mark, p.g);
	ALBEDO = mix(look, drop_colour, drops);
	EMISSION = mix(mark * p.g * 0.16, drop_colour * 0.35, drops);
	ROUGHNESS = mix(1.0, 0.25, drops);
	SPECULAR = 0.3;
	ALPHA = p.a * seen;
}
