shader_type spatial;
// The lawn's painted grass (FightStage), laid over the ground's own colours in a field's fight: short strokes in tufts
// (lawn_strokes.png, painted by scripts/battle/paint_lawn.py), so between the real tufts (FightGrass) the ground is grass
// as well and not a smooth green. Drawn on the ground's own triangles near the fight (FightStage._lawn), never on
// the path, the bare earth or the creek.
render_mode blend_mix, depth_draw_never, diffuse_lambert, specular_disabled;

#include "res://assets/titans/look/look_space.gdshaderinc"
#include "res://assets/titans/look/look_land.gdshaderinc"

uniform sampler2D strokes : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 grass_deep : source_color = vec3(0.26, 0.46, 0.06);
uniform vec3 grass_light : source_color = vec3(0.6, 0.75, 0.15);
uniform vec3 grass_dry : source_color = vec3(0.85, 0.78, 0.3);
// The path is the ground's own bare earth: the grass thins out towards it. A made one (planks, slabs, a road) it meets.
uniform bool earth_path = true;

// One picture's size on the ground (m): longer away from the camera, whose low view squeezes it.
const vec2 TILE = vec2(2.3, 3.7);

varying vec2 ground;

void vertex() {
	ground = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	float far = length(ground - vec2(0.0, 1.0));
	float bare = min(patch_reach(ground), min(path_reach(ground) - 0.02, water_reach(ground) - 0.5));
	float patchy = land_noise(ground * 0.9 + 11.0);
	// Two takes of the picture, now one and now the other, so it never shows its repeats.
	vec2 at = ground / TILE;
	vec2 one = texture(strokes, at).rg;
	vec2 two = texture(strokes, vec2(-at.x, at.y) * 0.83 + vec2(0.37, 0.61)).rg;
	vec2 s = mix(one, two, smoothstep(0.42, 0.58, land_noise(ground * 0.6 + 3.0)));
	float tint = field_tint(ground);
	vec3 deep = LOOK_IN(grass_deep);
	vec3 light = LOOK_IN(grass_light);
	vec3 low = mix(deep, light, tint * 0.46) * vec3(0.42, 0.54, 0.72);
	vec3 high = mix(mix(deep, light, 0.55), light * 1.12, tint) * vec3(1.12, 1.04, 0.94);
	vec3 c = mix(low, high, smoothstep(0.14, 0.9, s.r));
	c *= mix(0.72, 1.1, smoothstep(0.34, 0.68, patchy));
	c = mix(c, LOOK_IN(grass_dry), smoothstep(0.66, 0.9, patchy) * s.r * 0.45);
	ALBEDO = LOOK_OUT(c);
	ALPHA = s.g * (1.0 - smoothstep(6.5, 12.6, far)) * smoothstep(0.02, 0.4, bare + (patchy - 0.5) * 0.4) * mix(0.72, 0.95, patchy);
}
