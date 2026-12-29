// A clear plastic pocket over a card in the binder (CardBinder): a welded edge, an open top and light sliding on the
// plastic. Premultiplied: rgb adds light, alpha darkens a little.
shader_type canvas_item;
render_mode blend_premul_alpha;

#include "res://assets/pack/foil_kit.gdshaderinc"

uniform vec2 pocket = vec2(196.0, 268.0);
// Each pocket hangs a little differently.
uniform float hang = 0.0;

void fragment() {
	vec2 p = UV * pocket;
	float edge = -round_box(p, pocket * 0.5, pocket * 0.5, 9.0);
	float line = (1.0 - smoothstep(0.8, 2.2, abs(edge - 2.5)));
	float inside = smoothstep(0.0, 1.5, edge);
	float slant = (p.x + p.y * 0.62) / pocket.x + hang * 0.35 + 0.03 * noise2(p * 0.05);
	float light = (1.0 - smoothstep(0.11, 0.16, abs(slant - 0.62))) * 0.046 + (1.0 - smoothstep(0.015, 0.035, abs(slant - 0.86))) * 0.06;
	// The open mouth: a bright lip across the top.
	float lip = (1.0 - smoothstep(0.5, 2.0, abs(p.y - 11.0 - 2.0 * sin(p.x * 0.03 + hang * 6.0)))) * smoothstep(0.0, 14.0, edge + 9.0);
	vec3 add = vec3(0.86, 0.93, 1.0) * (light + line * 0.28 + lip * 0.32);
	COLOR = vec4(add * inside, (0.035 + line * 0.12 + 0.22 * (1.0 - smoothstep(0.0, 9.0, edge))) * inside) * COLOR.a;
}
