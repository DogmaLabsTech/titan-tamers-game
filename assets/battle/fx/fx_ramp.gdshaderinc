// The battle effects' shared paint: three colours from a shape's cool edge to its hot core, and the
// painted pictures (scripts/battle/fx_art/paint_fx.py says what each channel holds).
uniform vec3 core : source_color = vec3(1.0, 0.96, 0.8);
uniform vec3 mid : source_color = vec3(1.0, 0.6, 0.2);
uniform vec3 edge : source_color = vec3(0.8, 0.2, 0.1);
// How much brighter than paint the core shines (it blooms above 1.1).
uniform float gain = 0.6;
// 0: painted over what is behind it (reads on a bright meadow); 1: pure light added to it.
uniform float additive : hint_range(0.0, 1.0) = 0.2;
uniform float fade : hint_range(0.0, 1.0) = 1.0;
// How far its light swings, slow and soft: 0 still, 1 from 0.9 to 1.3 of its brightness. (Never faster than FX_BEAT:
// about two swells a second, far under what a flicker is.)
uniform float pulse : hint_range(0.0, 1.0) = 0.0;
const float FX_BEAT = 12.6;

float fx_beat(float turn) {
	return 1.0 + pulse * (0.1 + 0.2 * sin(turn));
}

vec3 fx_ramp(float heat) {
	vec3 c = mix(edge, mid, smoothstep(0.05, 0.45, heat));
	c = mix(c, core, smoothstep(0.55, 0.92, heat));
	return c * (1.0 + gain * heat * heat);
}
