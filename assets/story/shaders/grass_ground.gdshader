shader_type spatial;
// The town's grass: a painted field of tufts in soft patches of darker, lighter and drier green
// (grass_paint.gdshaderinc), the cobbled paths painted into it
// (cobble_path.gdshaderinc: worn stones with a broken, mossy edge and rounded tops, shaded without
// extra triangles), with cloud shadows drifting over it all.

#include "res://assets/titans/look/look_space.gdshaderinc"
#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/story/shaders/grass_paint.gdshaderinc"
#include "res://assets/story/shaders/earth_paint.gdshaderinc"
#include "res://assets/story/shaders/cobble_path.gdshaderinc"
// Hearthfield's own paths and marks (off elsewhere: the other places keep the cobbles).
#include "res://assets/story/shaders/hearth_ground.gdshaderinc"

uniform vec3 grass_dark : source_color = vec3(0.2, 0.42, 0.08);
uniform vec3 grass_light : source_color = vec3(0.6, 0.76, 0.18);
uniform vec3 grass_dry : source_color = vec3(0.8, 0.76, 0.3);

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = world_pos.xz;
	// The grass first, for every pixel: its picture is read by pixel size, which needs the neighbouring
	// pixels to run it too (not inside a branch, not after a discard).
	float blade;
	vec4 bare = earth_at(p);
	vec3 grass = town_grass(p, LOOK_IN(grass_dark), LOOK_IN(grass_light), LOOK_IN(grass_dry), blade);
	grass *= 1.0 + GRASS_GUST_TINT * town_grass_gust(p, TIME) * blade;
	if (hearth_ground && hearth_hole(p)) {
		discard;
	}
	float height;
	float wet = 0.0;
	vec4 stone;
	if (hearth_ground) {
		stone = hearth_paint(p, bare, blade, height, wet);
	} else {
		stone = cobble_paint(p, height);
	}
	vec3 c = stone.rgb;
	if (stone.a < 1.0) {
		if (hearth_ground) {
			grass = hearth_lawn(p, grass);
		}
		c = mix(grass, stone.rgb, stone.a);
	}
	vec3 up = paving_normal(p, height);
	NORMAL = normalize((VIEW_MATRIX * vec4(up, 0.0)).xyz);
	ALBEDO = LOOK_OUT(c * town_cloud_shade(p, TIME));
	float stony = step(0.001, height);
	ROUGHNESS = mix(mix(0.95, 0.85, stony), 0.15, wet);
	SPECULAR = mix(mix(0.2, 0.3, stony), 0.6, wet);
}
