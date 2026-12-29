shader_type spatial;
render_mode blend_mix, unshaded, depth_draw_never, cull_disabled, shadows_disabled;
// A road of starlight from one island to the next (StarTrail): soft bands of colour that drift along it, bright edges, and
// small stars that twinkle in it. It is laid from its south end as the star flies (shown: 0 to 1). It loops with TIME.

#include "res://assets/story/shaders/town_noise.gdshaderinc"

uniform vec3 mint : source_color = vec3(0.35, 0.95, 0.85);
uniform vec3 violet : source_color = vec3(0.55, 0.4, 1.0);
uniform vec3 rose : source_color = vec3(1.0, 0.5, 0.8);
uniform vec3 gold : source_color = vec3(1.0, 0.86, 0.5);
uniform float long = 6.0;
uniform float wide = 2.8;
uniform float shown = 0.0;

void fragment() {
	float along = (1.0 - UV.y) * long;
	float across = (UV.x - 0.5) * wide;
	float half_wide = wide * 0.5 - 0.25;
	float sway = 0.07 * town_wave(TIME, 0.9, along * 1.6);
	float in_by = half_wide - abs(across + sway);
	float drift = 0.5 + 0.5 * town_wave(TIME, 0.7, along * 0.55 + across * 0.5);
	vec3 c = mix(mint, violet, smoothstep(0.1, 0.9, drift));
	c = mix(c, rose, smoothstep(0.55, 1.0, 0.5 + 0.5 * town_wave(TIME, 0.5, along * 0.4 - across * 0.9 + 2.0)) * 0.7);
	float edge = smoothstep(0.24, 0.04, abs(in_by - 0.1));
	// Stars in it: one to a cell, each with a beat of its own.
	vec2 p = vec2(along, across) * 2.6;
	vec2 cell = floor(p);
	vec2 off = fract(p) - 0.2 - 0.6 * town_hash2(cell);
	float own = town_hash(cell + 9.1);
	float ray = max(0.0, 1.0 - (abs(off.x) * abs(off.y) * 260.0 + dot(off, off) * 26.0));
	float star = ray * step(0.4, own) * (0.35 + 0.65 * smoothstep(-0.2, 1.0, town_wave(TIME, 1.6, own * 40.0)));
	float front = shown * (long + 1.2);
	float laid = smoothstep(0.0, 0.8, front - along);
	float lead = exp(-pow((front - along - 0.5) * 1.6, 2.0)) * step(0.001, shown) * (1.0 - step(0.999, shown));
	ALBEDO = c * (0.95 + 0.35 * drift) + gold * edge * 1.1 + vec3(1.0, 0.97, 0.88) * star + gold * lead;
	float ends = smoothstep(0.0, 0.45, along) * smoothstep(0.0, 0.45, long - along);
	ALPHA = clamp(smoothstep(0.0, 0.1, in_by) * (0.86 + 0.14 * edge) + star * 0.6 * step(0.0, in_by), 0.0, 1.0) * laid * ends;
}
