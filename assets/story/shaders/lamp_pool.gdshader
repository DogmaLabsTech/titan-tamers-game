shader_type spatial;
// Lamplight at night (LampPools, scripts/story/lamp_pools.gd), in the lamp's own colour (the instance colour): a soft
// round pool added to the ground under a lamp, and a small halo round its glass that always faces the camera. Unlit
// and writing no depth. Both are one mesh (UV2.x: 0 the pool, 1 the halo), so every lamp of a place is one draw.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "res://assets/titans/look/look_space.gdshaderinc"

uniform float strength = 0.0;
// The halo's radius (m) and its strength beside the pool's.
uniform float halo_size = 0.95;
uniform float halo_share = 0.75;

varying vec3 tint;
varying flat float halo;

void vertex() {
	tint = COLOR.rgb;
	halo = UV2.x;
	if (halo > 0.5) {
		// Round the glass (INSTANCE_CUSTOM.x: its height over the pool), a little towards the camera so the glass
		// does not cut it in half. The pools' node is never turned, so the world's directions are its own.
		vec3 middle = vec3(0.0, INSTANCE_CUSTOM.x, 0.0);
		vec3 to_eye = normalize(CAMERA_POSITION_WORLD - (MODEL_MATRIX * vec4(middle, 1.0)).xyz);
		vec2 corner = (UV * 2.0 - 1.0) * halo_size;
		VERTEX = middle + INV_VIEW_MATRIX[0].xyz * corner.x + INV_VIEW_MATRIX[1].xyz * corner.y + to_eye * 0.35;
	}
}

void fragment() {
	float r = length(UV * 2.0 - 1.0);
	float edge = clamp(1.0 - r, 0.0, 1.0);
	// A bright core and a long soft skirt: one even slope looks like an airbrushed disc.
	float pool = 0.72 * edge * edge * (3.0 - 2.0 * edge) + 0.28 * pow(edge, 4.0);
	float glow = edge * edge * halo_share;
	// The falloff is painted as the eye sees it (sRGB) on every renderer, so the rim deepens in colour as light thins
	// out: added up in linear light the pool is a pale flat disc, a fog on the ground.
	vec3 c = mix(tint, vec3(1.0, 0.86, 0.62), 0.22) * mix(pool, glow, step(0.5, halo)) * strength;
	// Compatibility adds light in sRGB, where even the skirt would wash out the ground.
	ALBEDO = LOOK_OUT(look_to_linear(c)) * (OUTPUT_IS_SRGB ? 0.43 : 1.0);
	ALPHA = 1.0;
}
