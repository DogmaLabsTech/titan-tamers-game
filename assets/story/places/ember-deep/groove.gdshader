shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// The groove a great crystal is pushed along (PushCrystals): a worn channel in the floor (UV.x: metres along it, UV.y
// across), a line at each side, and arrows of ember light that run from the crystal to its seat. Quiet once it is home.

#include "res://assets/story/shaders/town_noise.gdshaderinc"

uniform vec3 floor_tone : source_color = vec3(0.2, 0.13, 0.22);
uniform vec3 line_tone : source_color = vec3(0.86, 0.6, 0.3);
uniform vec3 glow : source_color = vec3(1.0, 0.5, 0.14);
uniform vec3 ice : source_color = vec3(0.35, 0.85, 1.0);
uniform float long = 4.0;
// How far along the crystal stands (m), and 1 once it is home.
uniform float gone = 0.0;
uniform float home = 0.0;

void fragment() {
	float across = abs(UV.y * 2.0 - 1.0);
	float worn = town_noise(vec2(UV.x * 3.0, UV.y * 4.0));
	float line = smoothstep(0.07, 0.03, abs(across - 0.84));
	// An arrow every metre, its point ahead, a light running over them.
	float beat = fract(UV.x + across * 0.42);
	float arrow = smoothstep(0.30, 0.36, beat) * smoothstep(0.58, 0.52, beat) * smoothstep(0.66, 0.6, across);
	float run = fract(UV.x / 4.0 - TIME * town_loop_rate(2.4) / TOWN_TAU);
	float lit = 0.35 + 0.9 * smoothstep(0.55, 1.0, run);
	float ahead = smoothstep(gone + 0.7, gone + 1.1, UV.x);
	vec3 shine = glow * arrow * lit * ahead * (1.0 - home) + ice * arrow * 0.35 * home;
	ALBEDO = mix(floor_tone * (0.75 + 0.5 * worn), line_tone, line * 0.8);
	EMISSION = shine;
	ROUGHNESS = 0.9;
	ALPHA = smoothstep(1.0, 0.94, across) * 0.92;
}
