// The battle effects' shared paint: three colours from a shape's cool edge to its hot core, and the
// painted pictures (scripts/battle/fx_art/paint_fx.py says what each channel holds).
#include "res://assets/titans/look/look_space.gdshaderinc"
uniform vec3 core : source_color = vec3(1.0, 0.96, 0.8);
uniform vec3 mid : source_color = vec3(1.0, 0.6, 0.2);
uniform vec3 edge : source_color = vec3(0.8, 0.2, 0.1);
// How much brighter than paint the core shines (it blooms above 1.1).
uniform float gain = 0.6;
// 0: painted over what is behind it (reads on a bright meadow); 1: pure light added to it.
uniform float additive : hint_range(0.0, 1.0) = 0.2;
uniform float fade : hint_range(0.0, 1.0) = 1.0;

vec3 fx_ramp(float heat) {
	// Hold the deep colour longer. Only the hottest strokes turn pale.
	vec3 c = mix(LOOK_IN(edge), LOOK_IN(mid), smoothstep(0.16, 0.52, heat));
	c = mix(c, LOOK_IN(core), smoothstep(0.66, 0.93, heat));
	return c * (1.0 + gain * heat * heat * heat);
}
