shader_type spatial;
// Rays of light bursting from one point (GrowthScene, as an evolution breaks open): drawn, not a
// picture, so their edges stay soft however large they grow. It faces the camera.
render_mode unshaded, blend_premul_alpha, cull_disabled, shadows_disabled, fog_disabled, depth_draw_never;

#include "res://assets/battle/fx/fx_ramp.gdshaderinc"

uniform float own_turn = 0.0;
varying float height;

void vertex() {
	float wide = length(MODEL_MATRIX[0].xyz);
	height = (MODEL_MATRIX[3].xyz + (INV_VIEW_MATRIX[0].xyz * VERTEX.x + INV_VIEW_MATRIX[1].xyz * VERTEX.y) * wide).y;
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * wide, INV_VIEW_MATRIX[1] * wide, INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}

// `count` rays all round, each its own length and width, feathered at the sides and the tip.
float rays(float turn, float r, float count, float seed) {
	float a = (turn / TAU + 0.5) * count;
	float which = mod(floor(a), count);
	float one = fract(sin((which + seed) * 12.9898) * 43758.5453);
	float across = abs(fract(a) - 0.5) * 2.0;
	float side = 1.0 - smoothstep(0.0, 0.55 + 0.35 * one, across);
	return side * side * (1.0 - smoothstep(0.10, 0.55 + 0.45 * one, r));
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float r = length(p);
	float a = atan(p.y, p.x + 0.00001);
	float light = rays(mod(a + own_turn + PI, TAU) - PI, r, 13.0, 1.0) * 0.8 + rays(mod(a - own_turn * 0.6 + 0.3 + PI, TAU) - PI, r, 8.0, 5.0) * 0.6;
	light += pow(max(1.0 - r * 1.6, 0.0), 2.0) * 0.8;
	// It melts away before it meets the ground, never cut off by it.
	light = clamp(light, 0.0, 1.0) * fade * smoothstep(0.05, 0.95, height);
	ALBEDO = LOOK_OUT(fx_ramp(clamp(light * 0.75 + 0.25, 0.0, 1.0))) * light;
	ALPHA = light * (1.0 - additive);
}
