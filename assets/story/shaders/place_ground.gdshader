shader_type spatial;
// Another place's own ground (the world kit's "ground" key, PlaceArea; docs/world-kit.md): its
// grass with a second colour in soft patches, and its town paths painted in one of several
// materials instead of Hearthfield's cobbles: 0 cobble (cobble_path.gdshaderinc, in the place's
// colours), 1 brick (running bond), 2 planks (boards across the way, with grain), 3 flagstone (hewn
// slabs in staggered rows), 4 gravel or ash (small stones packed close), 5 asphalt (dark, with painted
// dashes down the middle and lines along the edges when `lines` is on): all read from one painted picture
// (paving_paint.gdshaderinc), worn pale where feet go and mossy along the sides. A kerb of blocks in its own
// colour can line every path; grass hangs over it and thins into earth and pebbles. The stones' tops and the
// mortar are shaded without extra triangles, as the cobbles. A place without the "ground" key keeps grass_ground.gdshader.

#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/story/shaders/grass_paint.gdshaderinc"
#include "res://assets/story/shaders/earth_paint.gdshaderinc"
#include "res://assets/story/shaders/paving_paint.gdshaderinc"
#include "res://assets/story/shaders/cobble_path.gdshaderinc"
#include "res://assets/story/shaders/water_sky.gdshaderinc"
#include "res://assets/story/shaders/weather_ground.gdshaderinc"

uniform vec3 grass_dark : source_color = vec3(0.2, 0.42, 0.08);
uniform vec3 grass_light : source_color = vec3(0.6, 0.76, 0.18);
uniform vec3 grass_dry : source_color = vec3(0.8, 0.76, 0.3);
// The second ground colour (soil, moss, ash, sand...): how much of the ground it takes (0 none)
// and how big its patches are (metres across).
uniform vec3 ground_second : source_color = vec3(0.5, 0.4, 0.3);
uniform float second_share = 0.0;
uniform float second_size = 6.0;
// Sand instead of grass, in the grass's three colours: soft mounds and the tide's ripples, no blades.
uniform bool sand = false;
uniform int path_kind = 0;
// One stone, brick, plank or slab (metres): along the way and across it.
uniform vec2 piece_size = vec2(0.25, 0.12);
// The kerb along every path's edge (metres wide, 0 none) and its colour.
uniform float kerb_width = 0.0;
uniform vec3 kerb_color : source_color = vec3(0.62, 0.6, 0.56);
// Asphalt's painted lines: on or off, and their colour.
uniform bool lines = false;
uniform vec3 line_color : source_color = vec3(0.95, 0.9, 0.7);

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

// The path whose pieces are laid at `p` (its long side tells the way along): where paths cross, the
// longest one that holds `p` (so its boards or bricks run on straight through the crossing), else the
// nearest. `rim` gets the path whose edge is nearest, `inside` how far past that edge `p` lies (below 0 inside).
int path_here(vec2 p, out int rim, out float inside) {
	int best = 0;
	float longest = -1.0;
	rim = 0;
	inside = 1000.0;
	for (int i = 0; i < path_count; i++) {
		float d = path_box_distance(p, paths[i]);
		float length = max(paths[i].z, paths[i].w);
		if (d < inside) {
			inside = d;
			rim = i;
		}
		if (d <= 0.0 && length > longest) {
			longest = length;
			best = i;
		}
	}
	return longest > 0.0 ? best : rim;
}

// The path's own material at `p` (inside it): colour, and the top's height in `height`. `dx`, `dy`: how `p` moves from
// pixel to pixel; `inside`: how far in from the path's edge (below 0).
vec3 paint_path(vec2 p, vec2 dx, vec2 dy, vec4 path, float inside, out float height) {
	bool long_x = path.z >= path.w;
	vec2 q = p - path.xy;
	if (!long_x) {
		q = q.yx;
		dx = dx.yx;
		dy = dy.yx;
	}
	float half_across = min(path.z, path.w);
	// Most feet keep to the middle, some wander: worn there, mossy and sunk along the sides.
	float walked = (1.0 - smoothstep(0.1, 0.85, abs(q.y) / half_across)) * smoothstep(0.2, 0.7, town_noise(p * 0.7 + 2.0) * 0.7 + 0.3);
	float side = smoothstep(-0.75, -0.2, inside) * smoothstep(0.3, 0.75, town_noise(p * 1.4 + 9.0));
	if (path_kind == 1 || path_kind == 3) {
		vec4 t = path_kind == 1 ? paving_at(q, piece_size * PAVING_BRICKS_IN, PAVING_BRICKS, dx, dy)
				: paving_at(q, vec2(piece_size.y * PAVING_FLAG_ROWS), PAVING_FLAGS, dx, dy);
		vec3 c = paving_colour(t, p, stone_a, stone_b, gap_color);
		c = paving_worn(c, t, mix(gap_color, stone_a, 0.4), walked);
		// Moss in the joints by the sides, creeping over a brick here and there.
		c = mix(c, moss * (0.45 + 0.7 * t.r), side * (1.0 - smoothstep(0.1, 0.75, t.a)) * 0.75);
		height = t.b * (path_kind == 1 ? 0.35 : 0.5);
		return c;
	}
	if (path_kind == 2) {
		// Boards run across the way.
		vec4 t = paving_at(q.yx, vec2(piece_size.x * PAVING_BOARDS_IN), PAVING_BOARDS, dx.yx, dy.yx);
		height = t.b * 0.5;
		return paving_worn(paving_colour(t, p, stone_a, stone_b, gap_color), t, stone_a, walked * 0.6);
	}
	if (path_kind == 4) {
		vec4 t = paving_at(p, vec2(PAVING_GRAVEL_TILE), PAVING_GRAVEL, long_x ? dx : dx.yx, long_x ? dy : dy.yx);
		height = t.b * 0.25;
		return paving_colour(t, p, stone_a, stone_b, gap_color);
	}
	// Tar: stones showing through where tyres have rubbed it, patches, a crack or two.
	vec4 t = paving_at(p, vec2(PAVING_STONE_TILE), PAVING_STONE, long_x ? dx : dx.yx, long_x ? dy : dy.yx);
	vec3 c = mix(stone_a, stone_b, town_noise(p * 0.6)) * (0.66 + 0.68 * t.r) * (0.93 + 0.14 * town_noise(p * 0.23 + 5.0));
	c = mix(c, gap_color * 0.8, (1.0 - t.b) * 0.7);
	height = 0.0;
	if (lines) {
		float middle = abs(q.y);
		float dash = step(0.5, fract(q.x / 3.0));
		float centre = (1.0 - smoothstep(0.05, 0.07, middle)) * dash;
		float edge = 1.0 - smoothstep(0.04, 0.06, abs(abs(q.y) - (half_across - 0.25)));
		c = mix(c, line_color, max(centre, edge) * (0.85 + 0.15 * town_noise(p * 9.0)));
	}
	return c;
}

// What lies on the path at `p`: its kerb (of the path `rim`, whose edge is nearest) or the paving of the path `here`.
vec3 lay_path(vec2 p, vec2 dx, vec2 dy, vec4 here, vec4 rim, float inside, float px, out float height) {
	if (inside > -kerb_width) {
		vec2 local = p - rim.xy;
		float along = abs(local.x) - rim.z > abs(local.y) - rim.w ? local.y : local.x;
		vec4 face = paving_at(p, vec2(PAVING_STONE_TILE * 0.5), PAVING_STONE, dx, dy);
		return paving_kerb(along, clamp(-inside / kerb_width, 0.0, 1.0), 0.52, kerb_color, face, px, height);
	}
	vec3 laid = paint_path(p, dx, dy, here, inside, height);
	// The kerb stands a little proud of the paving.
	return laid * mix(0.72, 1.0, smoothstep(0.0, 0.1, -inside - kerb_width));
}

// The lawn at `p` (or the sand, or the second ground), with a path's edge or its cobbles where one lies: `bare` is the earth's
// paint here, `here`, `rim` and `inside` as path_here() has them, `gust` the wind on the grass, `height` gets the stones' tops.
vec3 lawn_and_edge(vec2 p, vec2 dx, vec2 dy, float px, vec4 bare, int here, int rim, float inside, float gust, out float height) {
	height = 0.0;
	float blade;
	vec3 grass = town_grass_at(p, px, grass_dark, grass_light, grass_dry, blade);
	grass *= 1.0 + 0.14 * gust * blade;
	if (sand) {
		float mounds = town_soft_noise(p / 5.0 + 7.0);
		float bend = town_soft_noise(p / 2.6 + 19.0) * 7.0;
		float ripple = 0.5 + 0.5 * sin(p.y * 9.0 + p.x * 1.7 + bend);
		grass = mix(grass_dark, grass_light, smoothstep(0.15, 0.75, mounds * 0.7 + ripple * 0.14 + bare.r * 0.24));
		grass = mix(grass, grass_dry, smoothstep(0.62, 0.95, mounds + ripple * 0.12) * 0.7);
		grass *= 0.9 + 0.2 * bare.r;
		blade = bare.r;
	}
	if (second_share > 0.0) {
		// The grass thins out into the second ground blade by blade, not along a soft smear.
		float patch = town_soft_noise(p / max(second_size, 0.1) + 31.0) - (blade - 0.5) * 0.22;
		vec3 second = earth_colour(bare, ground_second * 0.78, ground_second * 1.12, mix(ground_second, vec3(0.6), 0.35) * 1.15, 0.8);
		grass = mix(grass, second, smoothstep(1.0 - second_share, 1.0 - second_share + 0.12, patch));
	}
	vec3 c = grass;
	if (path_kind == 0) {
		float h;
		vec4 stone = cobble_paint(p, dx, dy, h);
		height = h;
		c = mix(grass, stone.rgb, stone.a);
	} else if (inside < 0.6) {
		// The kerb stands whole; here and there a tuft of the lawn hangs over it, blade by blade.
		float hang = smoothstep(0.42, 0.62, town_soft_noise(p * 0.9 + 4.0));
		float ragged = inside + 0.01 + hang * ((town_soft_noise(p * 2.3 + 4.0) - 0.35) * 0.16 + (blade - 0.5) * 0.26);
		// Trodden earth and pebbles where the grass gives out, in patches: elsewhere the lawn meets the stone.
		float bare_lip = 1.0 - smoothstep(0.02, 0.05 + 0.34 * smoothstep(0.35, 0.8, town_soft_noise(p * 0.8 + 13.0)), ragged + (blade - 0.5) * 0.12);
		vec3 earth = earth_colour(bare, mix(grass_dry, ground_second, 0.5) * 0.62, mix(grass_dry, ground_second, 0.6) * 0.95, mix(ground_second, vec3(0.62), 0.5), 1.0);
		c = mix(c, earth, bare_lip * 0.75);
		float cover = 1.0 - smoothstep(-0.02 - px, 0.012 + px, ragged);
		if (cover > 0.0) {
			float h;
			vec3 laid = lay_path(p, dx, dy, paths[here], paths[rim], inside, px, h);
			// The grass's shade on the stone under it.
			laid *= mix(1.0, mix(0.7, 1.0, smoothstep(0.0, 0.1, -ragged)), hang);
			height = h * cover;
			c = mix(c, laid, cover);
		}
	}
	return c;
}

void fragment() {
	vec2 p = world_pos.xz;
	vec2 dx = dFdx(p);
	vec2 dy = dFdy(p);
	// How much ground a pixel covers (metres).
	float px = max(length(dx), length(dy));
	float height = 0.0;
	vec4 bare = earth_at(p);
	int rim = 0;
	int here = 0;
	float inside = 1000.0;
	if (path_kind != 0) {
		here = path_here(p, rim, inside);
	}
	vec3 c;
	if (inside < -0.35 - px) {
		// Well inside a path nothing of the lawn reaches: only the paving is worked out.
		c = lay_path(p, dx, dy, paths[here], paths[rim], inside, px, height);
	} else {
		c = lawn_and_edge(p, dx, dy, px, bare, here, rim, inside, town_grass_gust(p, TIME), height);
	}
	vec2 dh = vec2(dFdx(height), dFdy(height)) * stone_bump;
	float det = dx.x * dy.y - dx.y * dy.x;
	vec2 slope = abs(det) > 1e-8 ? vec2(dh.x * dy.y - dh.y * dx.y, dh.y * dx.x - dh.x * dy.x) / det : vec2(0.0);
	vec3 up = normalize(vec3(-slope.x, 1.0, -slope.y));
	NORMAL = normalize((VIEW_MATRIX * vec4(up, 0.0)).xyz);
	float pool = 0.0;
	float shine = 0.0;
	vec2 rings = vec2(0.0);
	if (weather_now.x + weather_now.z > 0.0) {
		float paved = path_kind == 0 ? step(0.001, height) : step(inside, 0.0);
		c = weather_on(c, p, paved, mix(bare.r, height, paved), 1.0, pool, shine);
		rings = weather_rings(p, px, TIME);
	}
	ALBEDO = c * town_cloud_shade(p, TIME);
	float stony = step(0.001, height);
	ROUGHNESS = mix(0.95, 0.85, stony);
	SPECULAR = mix(0.2, 0.3, stony) * (1.0 - max(pool, shine));
	if (pool + shine > 0.0) {
		vec4 sky = weather_mirror(p, (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz, rings, pool, shine);
		ALBEDO = water_under(ALBEDO, sky.a);
		EMISSION = LOOK_OUT(sky.rgb);
	}
}
