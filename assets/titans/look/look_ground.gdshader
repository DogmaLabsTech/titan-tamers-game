shader_type spatial;
// The look test's ground (docs/art-style.md, "Grass and ground"): the land's shape is LookLand's (the
// mesh carries it); the grass colour comes from look_land.gdshaderinc, as the grass's does. Painted like the
// field it carries: soft light and dark patches with a round mottle and a fine grain, and bare
// earth (the worn patch and the path) with a soft, broken edge where grass creeps in, pebbles and
// small stones painted in, and darker damp earth along its rim.
// A fight's place makes it its own (FightStage, FightPlaces' "path", "water" and "patches"): the path of
// earth, asphalt with its lines, slabs or planks; a creek with a wet stony rim; patches of a second
// ground colour (fallen leaves, heather, clover).
// No stretched strokes: noise drawn 4:1 along one way looks like a motion blur.
// The mesh is LookGround's disc of rings, finer near the middle, already lifted into the land.

#include "res://assets/titans/look/look_land.gdshaderinc"
#include "res://assets/titans/look/look_space.gdshaderinc"
#include "res://assets/titans/look/look_mirror.gdshaderinc"

uniform vec3 grass_deep : source_color = vec3(0.2, 0.42, 0.08);
uniform vec3 grass_light : source_color = vec3(0.6, 0.76, 0.18);
uniform vec3 grass_dry : source_color = vec3(0.8, 0.76, 0.3);
uniform vec3 earth : source_color = vec3(0.62, 0.45, 0.31);
uniform vec3 earth_dark : source_color = vec3(0.44, 0.31, 0.22);
uniform vec3 stone : source_color = vec3(0.55, 0.5, 0.44);

// What the path is made of: 0 the bare earth, 1 asphalt, 2 slabs with grass between, 3 planks.
uniform int path_kind = 0;
uniform vec3 path_light : source_color = vec3(0.62, 0.45, 0.31);
uniform vec3 path_dark : source_color = vec3(0.44, 0.31, 0.22);
uniform vec3 line_colour : source_color = vec3(0.95, 0.8, 0.3);
uniform vec3 water_deep : source_color = vec3(0.04, 0.26, 0.36);
uniform vec3 water_light : source_color = vec3(0.3, 0.68, 0.74);
// The sky over the fight, which lies on the creek (look_mirror.gdshaderinc), in linear light: its colours, the way to the
// sun and the sun's light (FightStage).
uniform vec3 mirror_top = vec3(0.0086, 0.107, 0.479);
uniform vec3 mirror_horizon = vec3(0.342, 0.674, 0.787);
uniform vec3 mirror_clouds = vec3(1.4, 1.35, 1.25);
uniform vec3 mirror_sun_way = vec3(0.4, 0.64, 0.65);
uniform vec3 mirror_sun = vec3(1.0, 0.83, 0.55);
// Patches of a second ground colour over the grass: how much of it they take (0 none), their size (m).
uniform vec3 patch_colour : source_color = vec3(0.4, 0.34, 0.26);
uniform float patch_share : hint_range(0.0, 1.0) = 0.0;
uniform float patch_size = 3.0;

// How fast the creek runs (noise tiles of 32 units in TIME's hour, a whole number, so its restart at
// 3600 s never shows).
const float WATER_RUN = 32.0 * 90.0 / 3600.0;

varying vec2 ground;

void vertex() {
	ground = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

// Stones: a scatter of small rounded spots in a grid of cells, one at most per cell, `size` metres
// apart. Returns how much of a stone covers p (0 to 1) and, in .y, its light side (top left lit).
vec2 stones(vec2 p, float size, float keep) {
	vec2 cell = floor(p / size);
	vec2 inside = fract(p / size);
	float seed = land_hash(cell);
	if (seed > keep) {
		return vec2(0.0);
	}
	vec2 centre = vec2(0.25) + vec2(land_hash(cell + 7.1), land_hash(cell + 3.3)) * 0.5;
	float radius = mix(0.1, 0.24, land_hash(cell + 1.9));
	vec2 d = (inside - centre) / radius;
	d.x *= 1.0 + 0.4 * land_hash(cell + 5.5);
	float r = length(d);
	float cover = 1.0 - smoothstep(0.75, 1.0, r);
	float lit = clamp(0.5 - dot(d, vec2(0.6, 0.6)) * 0.5, 0.0, 1.0);
	return vec2(cover, lit);
}

// The grain's strength where one speck is `span` pixels' worth wide: gone under about two pixels, so it
// never shimmers or smears in the distance.
float grain_fade(vec2 at) {
	return 1.0 - smoothstep(0.25, 0.6, length(fwidth(at)));
}

// The path of asphalt, slabs or planks at q (its frame), `across` m from its middle; .a is how much of it
// covers the ground there (slabs let the grass through between them).
vec4 made_path(vec2 q, float across, float grain) {
	float lit = land_noise(q * 0.7 + 3.1);
	if (path_kind == 1) {
		vec3 c = mix(path_dark, path_light, lit * 0.6 + 0.4 * grain);
		float edge = 1.0 - smoothstep(0.05, 0.08, abs(abs(across) - (path_half - 0.16)));
		float dash = (1.0 - smoothstep(0.05, 0.08, abs(across))) * step(fract(q.y / 2.4), 0.55);
		float worn = 0.65 + 0.35 * land_noise(q * 3.0);
		c = mix(c, vec3(0.86, 0.85, 0.8), edge * worn);
		return vec4(mix(c, line_colour, dash * worn), 1.0);
	}
	if (path_kind == 2) {
		float row = floor(q.y / 0.62);
		vec2 f = vec2(across / (path_half * 0.92) * 0.5 + 0.5 + (land_hash(vec2(row, 4.0)) - 0.5) * 0.12, fract(q.y / 0.62));
		float split = 0.35 + 0.3 * land_hash(vec2(row, 1.0));
		float side = step(split, f.x);
		float u = mix(f.x / split, (f.x - split) / (1.0 - split), side);
		float tone = land_hash(vec2(row, side + 7.0));
		float gap = min(min(u, 1.0 - u) * path_half, min(f.y, 1.0 - f.y) * 0.62);
		float slab = smoothstep(0.02, 0.05, gap + (grain - 0.5) * 0.03) * step(0.0, f.x) * step(f.x, 1.0);
		return vec4(mix(path_dark, path_light, tone * 0.7 + lit * 0.3) * (0.92 + 0.16 * grain), slab);
	}
	float board = floor(q.y / 0.26);
	float gap = min(fract(q.y / 0.26), 1.0 - fract(q.y / 0.26)) * 0.26;
	vec3 wood = mix(path_dark, path_light, land_hash(vec2(board, 2.0)) * 0.7 + 0.3 * land_noise(vec2(across * 3.0, board * 5.3)));
	float rail = smoothstep(path_half - 0.13, path_half - 0.11, abs(across));
	wood = mix(wood, path_dark * 0.8, rail);
	return vec4(wood * mix(0.35, 1.0, max(smoothstep(0.006, 0.02, gap), rail)), 1.0);
}

void fragment() {
	float tint = field_tint(ground);
	// The grain, round specks turned off the world's axes, and a soft mottle that carries the grass's
	// texture where the grain has faded.
	vec2 turned = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8)) * ground;
	float grain = (land_noise(turned * 11.0) - 0.5) * grain_fade(turned * 11.0) + 0.5;
	float fleck = land_noise(ground * 6.0 + 9.7);
	float mottle = land_soft(turned * 1.7 + 5.3);
	vec3 grass = mix(grass_deep, grass_light, tint);
	grass = mix(grass, grass_dry, smoothstep(0.55, 0.95, land_noise(ground * 0.04 + 2.0)) * 0.45);
	if (patch_share > 0.0) {
		float spot = land_soft(turned / patch_size + 21.0) + (fleck - 0.5) * 0.16;
		float from = mix(0.85, 0.35, patch_share);
		grass = mix(grass, patch_colour * (0.85 + 0.3 * fleck), smoothstep(from, from + 0.1, spot) * 0.8);
	}
	grass *= 0.84 + 0.16 * grain + 0.16 * mottle;

	// The earth's edge is broken up at two sizes, and grass creeps in. A made path (asphalt, slabs, planks)
	// lies over the earth, so the earth is the worn patch alone.
	float reach = path_kind == 0 ? earth_reach(ground) : patch_reach(ground);
	float ragged = (land_soft(ground * 1.6) - 0.5) * 0.55 + (land_noise(ground * 5.5 + 2.0) - 0.5) * 0.35;
	float bare = 1.0 - smoothstep(-0.12, 0.12, reach + ragged);
	float rim = bare * smoothstep(-0.45, 0.0, reach + ragged);
	vec3 soil = mix(earth_dark, earth, land_noise(ground * 2.4 + 1.7) * 0.8 + fleck * 0.2);
	// Worn smooth along the middle of the path, darker and damp at the rim.
	soil *= 1.0 - 0.18 * rim;
	// Pebbles at two sizes, with a soft shade on their far side and grit between.
	vec2 big = stones(ground, 0.34, 0.14);
	vec2 small = stones(ground + 0.13, 0.12, 0.28);
	float grit = smoothstep(0.62, 0.8, land_noise(ground * 38.0));
	soil = mix(soil, soil * 0.82, grit * 0.5);
	soil = mix(soil, stone * (0.7 + 0.45 * big.y), big.x * 0.9);
	soil = mix(soil, stone * (0.75 + 0.35 * small.y), small.x * 0.6);
	// A few stones lie in the grass near the earth as well.
	float near_earth = 1.0 - smoothstep(0.0, 1.2, reach);
	grass = mix(grass, stone * (0.7 + 0.4 * big.y), big.x * near_earth * 0.7);
	vec3 painted = mix(grass, soil, bare);
	if (path_kind != 0) {
		vec2 q = band_frame(ground, path_turn);
		float on_path = 1.0 - smoothstep(-0.04, 0.02, path_reach(ground) + (path_kind == 1 ? (fleck - 0.5) * 0.06 : 0.0));
		vec4 path = made_path(q, band_across(q, path_line), grain);
		painted = mix(painted, path.rgb, on_path * path.a);
	}
	float wet = 0.0;
	vec4 sky = vec4(0.0);
	float shore = water_reach(ground);
	if (shore < 1.5) {
		// The creek: a wet stony rim, then water that gets deeper to the middle, with a light line at its
		// edge and glints running down it. A made path crosses over it.
		float over = path_kind == 0 ? 0.0 : 1.0 - smoothstep(-0.04, 0.02, path_reach(ground));
		float edge = shore + (land_soft(ground * 1.3 + 8.0) - 0.5) * 0.5;
		vec3 rim_soil = mix(earth_dark, stone * (0.7 + 0.4 * big.y), max(big.x, small.x));
		painted = mix(painted, rim_soil, (1.0 - smoothstep(0.25, 0.55, edge)) * (1.0 - over));
		wet = (1.0 - smoothstep(-0.05, 0.03, edge)) * (1.0 - over);
		vec2 run = band_frame(ground, water_turn);
		float ripple = land_noise(vec2(run.x * 1.6, run.y * 0.8 + TIME * WATER_RUN));
		float glint = land_noise(vec2(run.x * 4.0 + ripple * 2.0, run.y * 1.5 + TIME * WATER_RUN * 2.0));
		vec3 water = mix(water_light, water_deep, smoothstep(0.0, 0.8, -edge));
		water = mix(water, water_light, smoothstep(0.55, 0.8, ripple) * 0.5);
		float foam = max(smoothstep(0.78, 0.86, glint) * 0.4, (1.0 - smoothstep(0.0, 0.14, abs(edge + 0.06))) * 0.55);
		water = mix(water, vec3(0.92, 0.98, 1.0), foam);
		painted = mix(painted, water, wet);
		// The sky on it, bent a little by its ripples, and the sun's sparkle on the sun's side only.
		vec3 view = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz;
		vec3 way = reflect(-view, normalize(vec3((ripple - 0.5) * 0.16, 1.0, (glint - 0.5) * 0.08)));
		way.y = abs(way.y);
		sky.a = look_mirror_share(view.y, MIRROR_LEAST) * 0.7 * wet * (1.0 - foam);
		float puff = land_soft(ground * 0.3 - view.xz / (abs(view.y) + 0.3) * 2.4 + ripple * 0.3);
		sky.rgb = look_mirror_sky(way, puff, mirror_top, mirror_horizon, mirror_clouds) * sky.a;
		vec2 sun = look_mirror_sun(way, mirror_sun_way);
		sky.rgb += mirror_sun * wet * (smoothstep(0.76, 0.86, glint) * sun.x * 0.9 + sun.y * ripple * 0.6);
	}
	ALBEDO = LOOK_OUT(LOOK_IN(painted) * (1.0 - sky.a));
	EMISSION = LOOK_OUT(sky.rgb);
	ROUGHNESS = 0.95;
	SPECULAR = mix(0.15, 0.0, wet);
}
