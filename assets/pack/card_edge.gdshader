// A card seen almost edge-on, in "Check the sides" (PileSides): its back leans away above, and its side is pressed
// board, or foil in the colours of a special version. Premultiplied, so the foil can shine glowing the card.
shader_type canvas_item;
render_mode blend_premul_alpha;

#include "res://assets/pack/foil_kit.gdshaderinc"

// The whole piece in units (PileSides: PIECE), and the card's side in it.
uniform vec2 piece = vec2(660.0, 104.0);
uniform vec2 side = vec2(540.0, 11.0);
// 0 plain board, 1 foil in three colours, 2 foil in all colours.
uniform int look = 0;
// The card's back, seen very flat.
uniform sampler2D crest : source_color, filter_linear_mipmap;
uniform vec4 tint_a : source_color = vec4(1.0);
uniform vec4 tint_b : source_color = vec4(1.0);
uniform vec4 tint_c : source_color = vec4(1.0);
uniform float shift = 0.0;

void fragment() {
	vec2 p = UV * piece - vec2(piece.x * 0.5, 62.0);
	// The back of the card: a flat strip, narrower the further it goes.
	float depth = clamp((-side.y * 0.5 - p.y) / 24.0, 0.0, 1.0);
	float wide = side.x * 0.5 - 3.0 - depth * 30.0;
	// Its far corners are round.
	float far_corner = smoothstep(0.62, 1.0, depth);
	wide -= far_corner * far_corner * 13.0;
	float over = p.y + side.y * 0.5;
	float on_top = step(over, 3.0) * smoothstep(-25.0, -23.5, over) * (1.0 - smoothstep(-1.0, 1.0, abs(p.x) - wide));
	vec3 back = textureLod(crest, vec2(0.5 + p.x / (2.0 * wide), 1.0 - depth), 3.6).rgb * mix(0.95, 0.55, depth);
	back += vec3(0.5, 0.55, 0.7) * (1.0 - smoothstep(0.0, 0.16, abs(p.x / side.x + 0.22 - depth * 0.05))) * 0.30;

	// Its side.
	float d = round_box(p, vec2(0.0), side * 0.5, 5.0);
	float on_side = (1.0 - smoothstep(-0.8, 0.8, d));
	float up = p.y / side.y + 0.5;
	float along = p.x / side.x + 0.5;
	float grain = noise2(vec2(p.x * 0.35, up * 14.0)) * 0.6 + noise2(vec2(p.x * 1.7, up * 30.0)) * 0.4;
	vec3 board = mix(vec3(0.93, 0.89, 0.80), vec3(0.80, 0.74, 0.63), grain * 0.55);
	// Two sheets glued on a darker core.
	board *= 1.0 - 0.24 * (1.0 - smoothstep(0.04, 0.10, abs(up - 0.5))) - 0.12 * (1.0 - smoothstep(0.02, 0.05, abs(up - 0.27))) - 0.12 * (1.0 - smoothstep(0.02, 0.05, abs(up - 0.76)));
	vec3 lit = board;
	vec3 glowing = vec3(0.0);
	if (look > 0) {
		float t = along * 2.0 + sin(TIME * 0.5 + shift) * 0.18;
		vec3 dye = mix(mix(tint_a.rgb, tint_b.rgb, smoothstep(0.1, 1.0, t)), tint_c.rgb, smoothstep(1.0, 1.9, t));
		if (look == 2) {
			dye = mix(spectrum(along * 1.3 - TIME * 0.06), vec3(1.0), 0.16);
		}
		// Brushed foil: thin streaks, and a light that walks along it.
		float streak = noise2(vec2(p.x * 0.05, up * 9.0 + shift));
		float stroll = fract(TIME * 0.16 + shift * 0.37) * 1.7 - 0.35;
		float flash = exp(-(along - stroll) * (along - stroll) * 81.0);
		lit = dye * (0.62 + 0.55 * streak) + vec3(1.0, 0.98, 0.92) * (flash * 0.75 + 0.12 * smoothstep(0.75, 0.95, streak));
		float far_off = max(d, 0.0);
		glowing = dye * (exp(-far_off * 0.13) * 0.42 + exp(-far_off * 0.035) * 0.13) * (0.85 + 0.15 * sin(TIME * 1.7 + shift));
	}
	lit *= mix(1.12, 0.66, smoothstep(0.1, 1.0, up));
	lit += vec3(1.0, 0.97, 0.9) * (1.0 - smoothstep(0.05, 0.16, up)) * 0.35;
	lit *= 1.0 - 0.35 * smoothstep(-5.0, 0.0, d);
	// The shadow it throws on the card below.
	float shadow = (1.0 - smoothstep(0.0, 20.0, round_box(p, vec2(0.0, 12.0), side * 0.5 - vec2(6.0, 2.0), 8.0))) * 0.42;
	float solid = max(on_side, on_top);
	vec3 color = mix(back * on_top, lit, on_side);
	// The glow fades to nothing before the piece ends.
	vec2 edge = min(UV, 1.0 - UV) * piece;
	glowing *= smoothstep(0.0, 24.0, min(edge.x, edge.y)) * (1.0 - on_side) * mix(1.0, 0.45, on_top);
	COLOR = vec4(color + glowing, max(solid, shadow * (1.0 - solid))) * COLOR.a;
}
