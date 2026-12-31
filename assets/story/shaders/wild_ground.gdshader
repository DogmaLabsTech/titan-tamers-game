shader_type spatial;
// The wild area's rolling ground: the town's grass, a winding dirt path (its middle line comes from
// WildLayout.PATH, so the shader and the layout always agree), a muddy shore round the pond, mud
// under the water, the river's banks (wet mud at the water, pebbly earth up the slope), the forest
// floor past the hedges (darker the deeper in), and bare rock where the ground climbs steeply to the
// cliff top. The grass is the town's painted field (grass_paint.gdshaderinc). The river is not looked up here: each ground point carries its distance
// from the river's middle line and the water's height there (UV2, from WildGround), so a pixel
// costs no loop over the river's line.

#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/story/shaders/grass_paint.gdshaderinc"
#include "res://assets/story/shaders/earth_paint.gdshaderinc"
#include "res://assets/story/shaders/water_sky.gdshaderinc"
#include "res://assets/story/shaders/weather_ground.gdshaderinc"

uniform vec3 grass_dark : source_color = vec3(0.2, 0.42, 0.08);
uniform vec3 grass_light : source_color = vec3(0.6, 0.76, 0.18);
uniform vec3 grass_dry : source_color = vec3(0.8, 0.76, 0.3);
uniform vec3 dirt : source_color = vec3(0.62, 0.45, 0.31);
uniform vec3 dirt_dark : source_color = vec3(0.44, 0.31, 0.22);
uniform vec3 pebble : source_color = vec3(0.55, 0.5, 0.44);
uniform vec3 mud : source_color = vec3(0.36, 0.3, 0.2);
uniform vec3 rock : source_color = vec3(0.48, 0.46, 0.43);
// The path's middle line, point by point (x, z), and how wide it is.
uniform vec2 path_points[16];
uniform int path_count = 0;
uniform float path_half_width = 1.3;
// The tall grass patches: middle (x, z) and half size (x, z); the ground under them is darker.
uniform vec4 tall_grass[4];
uniform int tall_grass_count = 0;
uniform vec3 grass_deep : source_color = vec3(0.12, 0.3, 0.05);
uniform vec2 pond_middle;
uniform float shore_radius = 4.3;
uniform float water_level = -0.25;
// The river's water's edge and the banks' outer edge, from its middle line (WildLayout).
uniform float river_half = 1.5;
uniform float river_outer = 2.7;
uniform vec3 bank_earth : source_color = vec3(0.42, 0.33, 0.22);
// The forest past the hedges: where it starts (|x| and z of the hedges and the cliff), its floor's
// colour, and how much darker its far band gets.
uniform float forest_side = 18.0;
uniform float forest_north = -55.0;
uniform vec3 forest_floor : source_color = vec3(0.17, 0.24, 0.09);
uniform float forest_dark = 0.45;

// How far past the path's half width its broken edge can reach (m): the edge noise is at most
// 0.275 + 0.1 + 0.17 (the grass's hang) = 0.55 m, plus the 0.05 m blend.
const float PATH_REACH = 0.7;

varying vec3 world_pos;
varying vec3 world_normal;
// The river from this point: distance from its middle line, the water's height there.
varying vec2 river;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	river = UV2;
}

float path_distance(vec2 p) {
	float best = 1000.0;
	for (int i = 0; i < path_count - 1; i++) {
		vec2 a = path_points[i];
		vec2 ab = path_points[i + 1] - a;
		float t = clamp(dot(p - a, ab) / dot(ab, ab), 0.0, 1.0);
		best = min(best, length(p - a - ab * t));
	}
	return best;
}

// How far `p` is inside a tall grass patch's outline (negative outside), in metres: its rectangle
// with the corners rounded by 1.5 m (TallGrass.CORNER and TallGrass.outline_distance(); keep both the
// same), so the darker ground follows the grass's soft outline, not a box.
float tall_grass_inside(vec2 p, vec4 patch) {
	float r = min(1.5, min(patch.z, patch.w));
	vec2 d = abs(p - patch.xy) - (patch.zw - vec2(r));
	return -(length(max(d, vec2(0.0))) + min(max(d.x, d.y), 0.0) - r);
}

void fragment() {
	vec2 p = world_pos.xz;
	float blade;
	vec4 bare = earth_at(p);
	// How the shore's and the banks' edges wander (0 to 1).
	float px = max(length(dFdx(p)), length(dFdy(p)));
	float wander = grass_noise(p + 5.0, 1.3, px);
	vec3 c = town_grass_at(p, px, grass_dark, grass_light, grass_dry, blade);
	c *= 1.0 + 0.14 * town_grass_gust(p, TIME) * blade;
	// How far the grass hangs over an edge here (metres): a tip reaches out, a gap falls back.
	float hang = (blade - 0.5) * 0.34;
	for (int i = 0; i < tall_grass_count; i++) {
		c = mix(c, grass_deep * (0.7 + 0.6 * blade), smoothstep(-0.2, 0.6, tall_grass_inside(p, tall_grass[i])) * 0.8);
	}
	// The path: painted earth (earth_paint.gdshaderinc), its edge broken up at two sizes where grass hangs over it
	// in tufts, worn ruts, and more stones towards the sides, where feet have pushed them. Its edge is worked out
	// only near it (it reaches at most PATH_REACH past its half width).
	float d = path_distance(p);
	float trodden = 0.0;
	if (d < path_half_width + PATH_REACH) {
		float ragged_edge = (town_soft_noise(p * 1.6) - 0.5) * 0.55 + (town_soft_noise(p * 5.5 + 2.0) - 0.5) * 0.2 + hang;
		float reach = d - path_half_width;
		float on_path = 1.0 - smoothstep(-0.05, 0.05, reach + ragged_edge);
		// The grass stands over the earth: a soft shade under its edge.
		float rim = on_path * smoothstep(-0.4, 0.0, reach + ragged_edge);
		// No path down the river's banks (the bridge carries it over).
		on_path *= smoothstep(river_outer - 0.6, river_outer, river.x);
		float ruts = (1.0 - smoothstep(0.0, 0.25, abs(d - path_half_width * 0.45))) * 0.25;
		vec3 earth = earth_colour(bare, dirt_dark, dirt, pebble, mix(0.45, 1.0, smoothstep(path_half_width * 0.3, path_half_width * 0.8, d)));
		earth *= (1.0 - 0.4 * rim * rim) * (1.0 - ruts * 0.4);
		c = mix(c, earth, on_path);
		trodden = on_path;
	}
	// The pond's shore: wet mud near the water, under the water too.
	float from_pond = length(p - pond_middle);
	float shore_edge = from_pond - shore_radius - 0.45 - wander * 0.4 + hang;
	float shore = 1.0 - smoothstep(-0.12, 0.12, shore_edge);
	float dry = smoothstep(0.0, 0.7, from_pond - shore_radius);
	vec3 shore_c = earth_colour(bare, mud * 0.7, mix(mud, bank_earth, dry), pebble * mix(0.6, 0.95, dry), 1.0);
	shore_c *= 1.0 - 0.3 * smoothstep(-0.4, 0.0, shore_edge);
	c = mix(c, shore_c, shore);
	c *= mix(0.6, 1.0, smoothstep(water_level - 0.4, water_level, world_pos.y));
	// The river's banks: wet mud at the water, earth with pebbles up the slope, its ragged top
	// edge fading into the grass; darker just above the water line, where it is wet.
	if (river.x < river_outer + 0.6) {
		float ragged = (wander - 0.5) * 0.7 + hang;
		float bank = 1.0 - smoothstep(river_outer - 0.3, river_outer + 0.05, river.x + ragged);
		float up_bank = smoothstep(river_half, river_half + 0.8, river.x + ragged * 0.5);
		vec3 bank_c = earth_colour(bare, mud * 0.8, mix(mud, bank_earth, up_bank), pebble * mix(0.6, 0.95, up_bank), 1.0);
		c = mix(c, bank_c, bank);
		// Only on the bank itself: further out UV2 still carries the water's height, and low grass
		// there would darken in patches with no bank under it.
		c *= mix(1.0, mix(0.72, 1.0, smoothstep(0.0, 0.25, world_pos.y - river.y)), bank);
	}
	// The forest floor past the hedges and behind the cliff: mossy and shaded, darker further in.
	float in_forest = max(smoothstep(forest_side + 0.6, forest_side + 4.0, abs(p.x)), 1.0 - smoothstep(forest_north - 8.0, forest_north - 4.0, p.y));
	float deep = max(smoothstep(forest_side + 3.0, forest_side + 12.0, abs(p.x)), 1.0 - smoothstep(forest_north - 18.0, forest_north - 8.0, p.y));
	if (in_forest > 0.0) {
		c = mix(c, forest_floor * (0.55 + 0.6 * blade + 0.3 * town_noise(p * 0.8)), in_forest * 0.85);
		c *= mix(1.0, forest_dark, deep);
	}
	// Steep ground (only the climb behind the cliff rocks) is bare rock.
	c = mix(c, rock, 1.0 - smoothstep(0.55, 0.75, world_normal.y));
	float pool = 0.0;
	float shine = 0.0;
	vec2 rings = vec2(0.0);
	if (weather_now.x + weather_now.z > 0.0) {
		c = weather_on(c, p, trodden * 0.7, mix(blade, bare.r * 0.5, trodden), smoothstep(0.985, 0.997, world_normal.y), pool, shine);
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
