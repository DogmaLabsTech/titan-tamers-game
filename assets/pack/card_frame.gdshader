// A card's body: thick card with a round, lit edge, painted in the type's colour (or struck in gold), a raised metal
// line inside it and, for the special versions, their foil in the paint.
shader_type canvas_item;

#include "res://assets/pack/foil_kit.gdshaderinc"

uniform vec2 card_size = vec2(430.0, 600.0);
uniform float radius = 24.0;
uniform int version = 0;
uniform vec2 lean = vec2(0.0);
uniform vec4 colour : source_color = vec4(0.9, 0.4, 0.2, 1.0);
uniform vec4 deep : source_color = vec4(0.08, 0.09, 0.23, 1.0);

varying vec2 spot;

void vertex() {
	spot = VERTEX;
}

// Which way the edge of the rounded box looks here.
vec2 edge_way(vec2 p) {
	vec2 e = vec2(1.0, 0.0);
	float d = round_box(p, card_size * 0.5, card_size * 0.5, radius);
	return vec2(round_box(p + e.xy, card_size * 0.5, card_size * 0.5, radius) - d, round_box(p + e.yx, card_size * 0.5, card_size * 0.5, radius) - d);
}

void fragment() {
	vec2 uv = spot / card_size;
	float away = -round_box(spot, card_size * 0.5, card_size * 0.5, radius);
	vec2 way = edge_way(spot);
	float light = dot(way, normalize(vec2(-0.6, -0.8)));
	// Paint: light in the upper left and the lower right, deep between them, with a soft brush.
	float slant = uv.x * 0.42 + uv.y * 0.58;
	float band = smoothstep(0.10, 0.44, slant) * (1.0 - smoothstep(0.62, 0.95, slant));
	float brush = noise2(vec2(spot.x + spot.y, spot.x - spot.y) * vec2(0.012, 0.11)) - 0.5;
	vec3 c = mix(colour.rgb * 1.02, deep.rgb, band * 0.94) * (1.0 + brush * 0.16);
	if (version == 5) {
		float mirror = studio(vec2(uv.x + uv.y * 0.7 - 0.85 + lean.x * 0.8 + 0.3 * sin(TIME * 0.5), uv.y - 0.5 + lean.y));
		float brushed = noise2(spot * vec2(0.03, 0.9)) - 0.5;
		c = mix(vec3(0.44, 0.22, 0.035), vec3(1.0, 0.84, 0.42), 0.35 + 0.35 * sin(slant * 9.0) + brushed * 0.12) + vec3(1.0, 0.9, 0.62) * mirror * 0.38;
	}
	vec4 f = card_foil(version, spot + 90.0, lean, TIME);
	c = c * (1.0 - f.a * 0.7) + f.rgb * 0.8;
	// The round outer edge.
	float rim = 1.0 - smoothstep(0.0, 6.5, away);
	c *= 1.0 + rim * light * 0.75;
	c = mix(c, c * 0.45, 1.0 - smoothstep(0.0, 1.6, away));
	// The metal line: a small half-round bead, lit from the upper left.
	float bead = (away - 9.0) / 2.6;
	float on = 1.0 - smoothstep(0.8, 1.15, abs(bead));
	float lift = dot(way * bead, normalize(vec2(-0.6, -0.8)));
	vec3 metal = version == 4 ? spectrum(slant * 2.0 + lean.x + TIME * 0.08) * 1.15 : vec3(0.93, 0.72, 0.30);
	metal *= 0.74 + 0.59 * lift + 0.35 * studio(vec2(slant * 2.0 - 1.0 + lean.x, lean.y));
	// Warm catch on the crown of the bead, tight shade in its seat.
	metal += vec3(0.48, 0.43, 0.29) * (1.0 - smoothstep(0.0, 0.58, abs(lift - 0.25)));
	float groove = 1.0 - smoothstep(1.0, 2.4, abs((away - 9.6) / 2.6));
	c = mix(c * (1.0 - 0.55 * groove), metal, on);
	COLOR = vec4(c, clamp(away + 0.5, 0.0, 1.0)) * vec4(1.0, 1.0, 1.0, COLOR.a);
}
