// The pictures on a card: the type's world and, over it, the titan. Both keep to the card's rounded corners. The world
// carries the version's foil (foil_kit), sits a little deep in its window, and is struck in gold on a Gold card; the
// titan stands out before it with a lit edge, so it is always easy to see.
shader_type canvas_item;

#include "res://assets/pack/foil_kit.gdshaderinc"

uniform vec2 card_size = vec2(430.0, 600.0);
uniform float radius = 24.0;
uniform int version = 0;
uniform vec2 lean = vec2(0.0);
// How much of the foil this picture carries: the world all of it, the titan only a Sparkle card's star dust.
uniform float foil = 1.0;
// The window it is seen through: position and size.
uniform vec4 window = vec4(0.0, 0.0, 430.0, 600.0);
// The titan's picture: a lit edge, no shade of the window.
uniform bool hero = false;

varying vec2 spot;
varying vec4 tint;

void vertex() {
	spot = VERTEX;
	tint = COLOR;
}

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	// COLOR comes in as the picture times the drawing's own fade: that fade is kept.
	float shown = COLOR.a;
	if (shown < 0.004) {
		discard;  // Most of the titan's picture is empty: nothing to work out there.
	}
	bool shadow = tint.r + tint.g + tint.b < 0.02;
	if (shadow) {
		COLOR = vec4(tint.rgb, shown);
	} else {
		vec2 step_ = TEXTURE_PIXEL_SIZE * 2.5;
		if (version == 5) {
			// Gold leaf pressed over the picture: its lights and darks become a relief.
			vec3 grey = vec3(0.3, 0.59, 0.11);
			float here = dot(c.rgb, grey);
			float dx = dot(texture(TEXTURE, UV + vec2(step_.x, 0.0)).rgb, grey) - here;
			float dy = dot(texture(TEXTURE, UV + vec2(0.0, step_.y)).rgb, grey) - here;
			vec2 n = vec2(dx, dy) * 2.4;
			vec2 uv = spot / card_size - 0.5;
			float mirror = studio(n * 1.3 + uv * 0.9 + lean * 0.8 + vec2(0.35 * sin(TIME * 0.5), 0.0));
			vec3 leaf = mix(vec3(0.20, 0.095, 0.025), vec3(1.0, 0.83, 0.40), smoothstep(0.02, 0.75, here));
			leaf += vec3(1.0, 0.88, 0.55) * mirror * 0.29;
			c.rgb = mix(c.rgb, leaf, hero ? 0.32 : 1.0);
		}
		if (hero) {
			// Light round the upper left edge.
			float beyond = texture(TEXTURE, UV + vec2(-2.2, -2.8) * TEXTURE_PIXEL_SIZE * 2.0).a;
			c.rgb += vec3(1.0, 0.95, 0.82) * (1.0 - beyond) * c.a * 0.5 * smoothstep(0.15, 0.6, dot(c.rgb, vec3(0.3, 0.59, 0.11)));
		} else {
			// Soft air: a glow of light behind the titan, the corners deeper.
			vec2 q = (spot - window.xy) / window.zw - vec2(0.5, 0.45);
			float middle = exp(-dot(q, q) * 5.0);
			c.rgb = mix(c.rgb, vec3(1.0, 0.97, 0.88), middle * 0.20);
			// A cooler shadow below the feet, a sunlit opening behind the titan.
			c.rgb *= 1.0 - dot(q, q) * 0.54 - vec3(0.23, 0.17, 0.07) * smoothstep(0.0, 0.55, q.y);
			float deep = -round_box(spot, window.xy + window.zw * 0.5, window.zw * 0.5, 8.0);
			float under = -round_box(spot - vec2(3.0, 5.0), window.xy + window.zw * 0.5, window.zw * 0.5, 8.0);
			c.rgb *= mix(0.55, 1.0, smoothstep(0.0, 13.0, min(deep, under)));
		}
		if (foil > 0.0) {
			vec4 f = card_foil(version, spot, lean, TIME) * foil;
			// Let the foil stand out in the shade without turning pale paint white.
			c.rgb = c.rgb * (1.0 - f.a) + f.rgb * (0.90 - 0.32 * c.rgb);
		}
		COLOR = vec4(c.rgb, shown);
	}
	float away = round_box(spot, card_size * 0.5, card_size * 0.5, radius);
	COLOR.a *= clamp(0.5 - away, 0.0, 1.0);
}
