shader_type spatial;
// The town's grass: a painted field of tufts in soft patches of darker, lighter and drier green
// (grass_paint.gdshaderinc), the cobbled paths painted into it
// (cobble_path.gdshaderinc: worn stones with a broken, mossy edge and rounded tops, shaded without
// extra triangles), with cloud shadows drifting over it all.

#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/story/shaders/grass_paint.gdshaderinc"
#include "res://assets/story/shaders/earth_paint.gdshaderinc"
#include "res://assets/story/shaders/paving_paint.gdshaderinc"
#include "res://assets/story/shaders/cobble_path.gdshaderinc"
// Hearthfield's own paths and marks (off elsewhere: the other places keep the cobbles).
#include "res://assets/story/shaders/hearth_ground.gdshaderinc"
// The sky in its puddles.
#include "res://assets/story/shaders/water_sky.gdshaderinc"
// And what rain and snow do to it.
#include "res://assets/story/shaders/weather_ground.gdshaderinc"

uniform vec3 grass_dark : source_color = vec3(0.2, 0.42, 0.08);
uniform vec3 grass_light : source_color = vec3(0.6, 0.76, 0.18);
uniform vec3 grass_dry : source_color = vec3(0.8, 0.76, 0.3);

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = world_pos.xz;
	vec2 dx = dFdx(p);
	vec2 dy = dFdy(p);
	// The grass first, for every pixel: its picture is read by pixel size, which needs the neighbouring
	// pixels to run it too (not inside a branch, not after a discard).
	float blade;
	vec4 bare = earth_at(p);
	vec3 grass = town_grass(p, grass_dark, grass_light, grass_dry, blade);
	grass *= 1.0 + 0.14 * town_grass_gust(p, TIME) * blade;
	if (hearth_ground && hearth_hole(p)) {
		discard;
	}
	float height;
	float wet = 0.0;
	vec4 stone;
	if (hearth_ground) {
		stone = hearth_paint(p, dx, dy, bare, blade, height, wet);
	} else {
		stone = cobble_paint(p, dx, dy, height);
	}
	vec3 c = stone.rgb;
	if (stone.a < 1.0) {
		if (hearth_ground) {
			grass = hearth_lawn(p, grass);
		}
		c = mix(grass, stone.rgb, stone.a);
	}
	// The stones' rounded tops: the slope of `height` across the screen, turned into a slope on the
	// ground, tips the normal (derivatives taken outside any branch).
	vec2 sx = dFdx(p);
	vec2 sy = dFdy(p);
	vec2 dh = vec2(dFdx(height), dFdy(height)) * stone_bump;
	float det = sx.x * sy.y - sx.y * sy.x;
	vec2 slope = abs(det) > 1e-8 ? vec2(dh.x * sy.y - dh.y * sx.y, dh.y * sx.x - dh.x * sy.x) / det : vec2(0.0);
	vec3 up = normalize(vec3(-slope.x, 1.0, -slope.y));
	NORMAL = normalize((VIEW_MATRIX * vec4(up, 0.0)).xyz);
	float shine = 0.0;
	vec2 rings = vec2(0.0);
	if (weather_now.x + weather_now.z > 0.0) {
		float paved = stone.a;
		c = weather_on(c, p, paved, mix(blade, height, paved), 1.0, wet, shine);
		rings = weather_rings(p, max(length(sx), length(sy)), TIME);
	}
	ALBEDO = c * town_cloud_shade(p, TIME);
	float stony = step(0.001, height);
	ROUGHNESS = mix(mix(0.95, 0.85, stony), 0.15, wet);
	SPECULAR = mix(mix(0.2, 0.3, stony), 0.0, wet);
	if (wet + shine > 0.0) {
		vec4 sky = weather_mirror(p, (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz, rings, wet, shine);
		ALBEDO = water_under(ALBEDO, sky.a);
		EMISSION = LOOK_OUT(sky.rgb);
	}
}
