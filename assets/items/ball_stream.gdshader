shader_type spatial;
// A ribbon of light (BallThrow): the trail behind the flying ball (v 0 at the ball, 1 at its end) and the titan
// streaming into it (`rooted` 1: its far end is on the titan and does not thin out). Strands run along it; its long
// edges melt away.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "res://assets/titans/look/look_space.gdshaderinc"

uniform float strength : hint_range(0.0, 1.0) = 0.0;
uniform float clock = 0.0;
uniform float rooted : hint_range(0.0, 1.0) = 0.0;
uniform vec3 colour : source_color = vec3(0.50, 0.82, 1.0);

void fragment() {
	float across = abs(UV.x * 2.0 - 1.0);
	float edge = 1.0 - smoothstep(0.25, 1.0, across);
	float strands = 0.6 + 0.4 * sin(UV.x * 21.0 + sin(UV.y * 7.0 + clock * 18.0) * 1.6);
	float heart = 1.0 - smoothstep(0.0, 0.32, across);
	float end = 1.0 - smoothstep(mix(0.35, 0.80, rooted), 1.0, UV.y);
	vec3 light = mix(LOOK_IN(colour), vec3(0.94, 0.99, 1.0), clamp(heart + 0.18 * strands * edge, 0.0, 1.0));
	ALBEDO = LOOK_OUT(light);
	ALPHA = clamp(edge * strands * 0.90 + heart * 0.62, 0.0, 1.0) * strength * mix(end, 1.0, 0.05);
}
