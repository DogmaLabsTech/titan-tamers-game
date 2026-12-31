shader_type spatial;
// The other places' trodden wild path (PlaceArea._add_wild_path()): the same painted earth as Hearthfield's wild path
// (earth_paint.gdshaderinc), laid just over the ground in overlapping strips. Each point works out how far it is from
// the path's middle line itself, so the strips and their round corners join without a seam, and cuts itself off along
// an edge that the ground's own painted grass hangs over.

#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/story/shaders/grass_paint.gdshaderinc"
#include "res://assets/story/shaders/earth_paint.gdshaderinc"
#include "res://assets/story/shaders/water_sky.gdshaderinc"
#include "res://assets/story/shaders/weather_ground.gdshaderinc"

const int POINTS = 8;
// The path's middle line, corner by corner (x, z), and half its width.
uniform vec2 points[POINTS];
uniform int point_count = 0;
uniform float half_width = 1.3;
uniform vec3 dirt : source_color = vec3(0.62, 0.45, 0.31);
uniform vec3 pebble : source_color = vec3(0.6, 0.56, 0.5);

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = world_pos.xz;
	vec4 bare = earth_at(p);
	float px = max(length(dFdx(p)), length(dFdy(p)));
	float d = 1000.0;
	for (int i = 0; i < point_count - 1; i++) {
		vec2 ab = points[i + 1] - points[i];
		float t = clamp(dot(p - points[i], ab) / dot(ab, ab), 0.0, 1.0);
		d = min(d, length(p - points[i] - ab * t));
	}
	// Broad, soft bites, the blades over them: never a torn outline.
	float blade = 0.5;
	if (abs(d - half_width) < 0.5) {
		// (The blades matter only near the edge.)
		town_grass_at(p, px, vec3(0.0), vec3(1.0), vec3(1.0), blade);
	}
	float edge = d - half_width + (town_soft_noise(p * 0.95) - 0.5) * 0.62 + (blade - 0.5) * 0.36;
	if (edge > 0.0) {
		discard;
	}
	vec3 c = earth_colour(bare, dirt * 0.72, dirt * 1.06, pebble, mix(0.45, 1.0, smoothstep(half_width * 0.3, half_width * 0.8, d)));
	// Worn ruts, and the grass's shade under the edge.
	c *= 1.0 - (1.0 - smoothstep(0.0, 0.25, abs(d - half_width * 0.45))) * 0.1;
	// Trodden pale down the middle, in stretches; damper by the grass.
	c *= 0.9 + 0.3 * (1.0 - smoothstep(0.0, half_width * 0.9, d)) * town_noise(p * 0.55 + 3.0);
	c *= mix(0.84, 1.0, smoothstep(0.0, 0.22, -edge));
	// Flat ground, the thin rims of the corner discs too (they would draw a dark line across the path).
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	float pool = 0.0;
	float shine = 0.0;
	vec2 rings = vec2(0.0);
	if (weather_now.x + weather_now.z > 0.0) {
		c = weather_on(c, p, 0.7, bare.r * 0.5, 1.0, pool, shine);
		rings = weather_rings(p, px, TIME);
	}
	ALBEDO = c * town_cloud_shade(p, TIME);
	ROUGHNESS = 0.95;
	SPECULAR = 0.2 * (1.0 - max(pool, shine));
	if (pool + shine > 0.0) {
		vec4 sky = weather_mirror(p, (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz, rings, pool, shine);
		ALBEDO = water_under(ALBEDO, sky.a);
		EMISSION = LOOK_OUT(sky.rgb);
	}
}
