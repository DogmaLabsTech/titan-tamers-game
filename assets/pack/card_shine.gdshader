// The gloss over the whole card, words and all: thin and soft, so every word stays easy to read. `lean` follows the
// finger, the mouse or the card's own sway. What makes a version special is under the words (foil_kit).
// Premultiplied: rgb is added to the card.
shader_type canvas_item;
render_mode blend_premul_alpha;

#include "res://assets/pack/foil_kit.gdshaderinc"

uniform vec2 card_size = vec2(430.0, 600.0);
uniform float radius = 24.0;
uniform int version = 0;
uniform vec2 lean = vec2(0.0);

varying vec2 spot;

void vertex() {
	spot = VERTEX;
}

void fragment() {
	// The card's own fade (a sliding card goes see-through), before COLOR is written over.
	float fade = COLOR.a;
	vec2 uv = spot / card_size;
	float glare = 1.0 - smoothstep(0.0, 0.6, distance(uv * vec2(1.0, 1.35), vec2(0.35 + lean.x * 0.8, (0.16 + lean.y * 0.8) * 1.35)));
	float slant = uv.x + uv.y * 0.55;
	float at = 0.62 + lean.x * 1.1;
	float pane = (1.0 - smoothstep(0.14, 0.17, abs(slant - at))) + 0.6 * (1.0 - smoothstep(0.02, 0.035, abs(slant - at - 0.25)));
	vec3 add = vec3(1.0, 0.98, 0.94) * (glare * 0.052 + pane * 0.026);
	if (version >= 2) {
		// The foils answer with a light that crosses the card now and then.
		float run = mix(-0.4, 2.0, clamp(fract(TIME / 4.2) / 0.5, 0.0, 1.0));
		float d = slant - run;
		vec3 tone = version == 5 ? vec3(1.0, 0.9, 0.6) : mix(vec3(1.0), spectrum(d * 2.0 + 0.2), 0.5);
		add += tone * exp(-d * d / 0.0036) * 0.15;
	}
	float inside = clamp(0.5 - round_box(spot, card_size * 0.5, card_size * 0.5, radius), 0.0, 1.0);
	COLOR = vec4(add * inside, 0.0) * fade;
}
