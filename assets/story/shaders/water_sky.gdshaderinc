// The hour's sky in Story Mode's waters (look_mirror.gdshaderinc has the sums): ponds, rivers, brooks, puddles and the
// cove's sea. DayCycle hands its colours over once a second to every water there is (project.godot, shader_globals), in
// linear light: a new water only includes this and calls water_mirror(), nobody has to look for its material.

#include "res://assets/titans/look/look_space.gdshaderinc"
#include "res://assets/titans/look/look_mirror.gdshaderinc"

global uniform vec3 water_sky_top;
global uniform vec3 water_sky_horizon;
global uniform vec3 water_sky_clouds;
// The way to the sun (by night the moon), and its light: its colour times how strong it sparkles.
global uniform vec3 water_sun_way;
global uniform vec3 water_sun;

// How much the ripples bend what lies on the water, beside how much they tip the light on it.
const float MIRROR_RIPPLE = 0.45;
// And how much more they break up the path of light under the sun.
const float SUN_RIPPLE = 1.7;

// What the water gives back at a spot: the light in rgb, and in a how much of its own colour that hides. `normal` and
// `view` in the world, `puff` a slow noise (0 to 1) that drifts (the clouds), `glint` where a sparkle would wink,
// `least` how much it gives back straight down (MIRROR_LEAST), `clear` 0 under foam.
vec4 water_mirror(vec3 normal, vec3 view, float puff, float glint, float least, float clear) {
	vec3 calm = normalize(vec3(normal.x * MIRROR_RIPPLE, normal.y, normal.z * MIRROR_RIPPLE));
	float share = look_mirror_share(dot(calm, view), least) * clear;
	vec3 way = reflect(-view, calm);
	way.y = abs(way.y);
	vec3 light = look_mirror_sky(way, puff, water_sky_top, water_sky_horizon, water_sky_clouds) * share;
	vec3 choppy = normalize(vec3(normal.x * SUN_RIPPLE, normal.y, normal.z * SUN_RIPPLE));
	vec2 sun = vec2(look_mirror_sun(way, water_sun_way).x, look_mirror_sun(reflect(-view, choppy), water_sun_way).y);
	light += water_sun * clear * (glint * sun.x * 1.6 + sun.y * 0.42);
	return vec4(light, share);
}

// `paint` (a colour as the renderer hands it over) with a `share` of it hidden behind the mirrored sky.
vec3 water_under(vec3 paint, float share) {
	return LOOK_OUT(LOOK_IN(paint) * (1.0 - share));
}
