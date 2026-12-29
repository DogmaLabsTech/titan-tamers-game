shader_type spatial;
// Over a titan's own look as the Tamer Ball takes it in or lets it out (BallThrow): it turns to soft blue light,
// brightest at its outline, so its shape still reads. `level` 0 (nothing) to 1. It lies a little outside the titan:
// a tail's flame licks and an eye blinks under it (the titan's own shader moves them), and must not show through.
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, fog_disabled;

#include "res://assets/titans/look/look_space.gdshaderinc"

uniform float level : hint_range(0.0, 1.0) = 0.0;
uniform float hot : hint_range(0.0, 1.0) = 0.0; // whiter and whiter as it is drawn in
uniform vec3 colour : source_color = vec3(0.16, 0.52, 1.0);

varying float high;

const float OUTSIDE = 0.022; // metres of the model

void vertex() {
	high = VERTEX.y;
	VERTEX += NORMAL * OUTSIDE * level;
}

void fragment() {
	float outline = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	// Deep blue in its middle and at its feet, paler to its head, white round its outline: its form still reads.
	vec3 light = mix(LOOK_IN(colour), vec3(0.085, 0.46, 1.0), smoothstep(0.1, 1.3, high));
	light = mix(light, vec3(0.90, 0.98, 1.0), max(0.9 * smoothstep(0.35, 0.95, outline), hot * hot * 0.85));
	ALBEDO = LOOK_OUT(light);
	// Its own face still shows through, kind as ever, until it is all light.
	ALPHA = clamp(level * mix(mix(0.40, 1.0, smoothstep(0.35, 0.8, hot)), 1.0, outline), 0.0, 1.0);
}
