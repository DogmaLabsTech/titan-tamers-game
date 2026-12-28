shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// The light in an open star gate (StarGate): slow arms of blue and violet winding into a bright middle, with small
// stars winking in them, inside the arch's own shape. Every motion makes whole turns an hour, so TIME's hourly
// restart never shows.

#include "res://assets/titans/look/look_space.gdshaderinc"
uniform float open : hint_range(0.0, 1.0) = 1.0;
uniform vec3 deep : source_color = vec3(0.16, 0.2, 0.75);
uniform vec3 bright : source_color = vec3(0.45, 0.85, 1.0);
uniform vec3 rose : source_color = vec3(0.85, 0.45, 1.0);
// Half the opening's width and the height its round top starts at, in the mesh's own metres (its foot at y = 0).
uniform float half_width = 1.3;
uniform float spring = 2.6;

const float TURN = 6.2831853;

varying vec2 at;

void vertex() {
	at = VERTEX.xy;
}

float spark(vec2 p, float t) {
	vec2 cell = floor(p);
	float r = fract(sin(dot(cell, vec2(12.9898, 78.233))) * 43758.5453);
	vec2 spot = vec2(0.3) + 0.4 * vec2(fract(r * 17.0), fract(r * 29.0));
	float wink = 0.5 + 0.5 * sin(TURN * (floor(r * 900.0 + 700.0) * t / 3600.0 + r));
	return smoothstep(0.16, 0.0, length(fract(p) - spot)) * wink * step(0.45, r);
}

void fragment() {
	vec2 middle = at - vec2(0.0, spring * 0.72);
	float far = length(middle * vec2(1.0, 0.72));
	float round_top = length(vec2(at.x, max(at.y - spring, 0.0)));
	float inside = smoothstep(half_width, half_width - 0.22, max(abs(at.x), round_top));
	float angle = atan(middle.y, middle.x);
	float arms = 0.5 + 0.5 * sin(angle * 3.0 + far * 4.2 - TURN * 540.0 * TIME / 3600.0);
	float fine = 0.5 + 0.5 * sin(angle * 5.0 - far * 6.0 - TURN * 830.0 * TIME / 3600.0);
	vec3 c = mix(LOOK_IN(deep), LOOK_IN(rose), fine * fine * 0.68) * (0.2 + 1.18 * arms * arms);
	c += LOOK_IN(bright) * exp(-far * 2.6) * 1.65;
	c += LOOK_IN(bright) * smoothstep(half_width * 0.55, half_width, max(abs(at.x), round_top)) * 0.36;
	c += vec3(1.0) * spark(at * 3.2 + vec2(0.0, 3.0), TIME) * 1.3;
	// Compatibility adds the light in sRGB. Keep the stars clear of the glow.
	ALBEDO = LOOK_OUT(c * inside * open) * (OUTPUT_IS_SRGB ? 0.64 : 1.0);
}
