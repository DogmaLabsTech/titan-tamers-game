shader_type canvas_item;
render_mode unshaded;
// Over the opening's picture: the dream's soft, light edge (haze), the white it melts into (white) and two eyelids
// that close over everything (lids: 0 open, 1 shut), the way the hero sees.

uniform float haze : hint_range(0.0, 1.0) = 0.0;
uniform float white : hint_range(0.0, 1.0) = 0.0;
uniform float lids : hint_range(0.0, 1.0) = 0.0;
uniform float clock = 0.0;
uniform vec3 light : source_color = vec3(1.0, 0.97, 0.9);
uniform vec3 dark : source_color = vec3(0.05, 0.07, 0.16);

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float wave = 0.03 * sin(p.x * 3.0 + clock * 0.7) + 0.03 * sin(p.y * 4.0 - clock * 0.5 + 1.7);
	float edge = smoothstep(0.62, 1.38, length(p * vec2(0.86, 0.94)) + wave) * haze;
	float cover = max(edge * 0.9, white);
	// Each lid is an arc: lowest in the middle for the upper one.
	float open = 1.0 - lids;
	float upper = mix(0.02, 1.75, open) * (1.0 - 0.42 * p.x * p.x);
	float lower = mix(0.02, 1.45, open) * (1.0 - 0.42 * p.x * p.x);
	float soft = 0.03 + 0.16 * open;
	float shut = max(smoothstep(upper - soft, upper + 0.02, -p.y), smoothstep(lower - soft, lower + 0.02, p.y));
	shut = lids <= 0.0 ? 0.0 : max(shut, smoothstep(0.985, 1.0, lids));
	float all = max(cover, shut);
	COLOR = vec4(mix(light, dark, clamp(shut / max(all, 0.001), 0.0, 1.0)), all);
}
