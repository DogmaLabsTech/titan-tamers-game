shader_type spatial;
// Another place's own ground (the world kit's "ground" key, PlaceArea; docs/world-kit.md): its
// grass with a second colour in soft patches, and its town paths painted in one of several
// materials instead of Hearthfield's cobbles: 0 cobble (cobble_path.gdshaderinc, in the place's
// colours), 1 brick (running bond), 2 planks (boards across the way, with grain), 3 flagstone (big
// slabs in staggered rows), 4 gravel or ash (loose speckled grit with pebbles), 5 asphalt (smooth and
// dark, with painted dashes down the middle and lines along the edges when `lines` is on). A kerb
// of its own colour can line every path. The stones' tops and the mortar are shaded without extra
// triangles, as the cobbles. A place without the "ground" key keeps grass_ground.gdshader.

#include "res://assets/titans/look/look_space.gdshaderinc"
#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/story/shaders/grass_paint.gdshaderinc"
#include "res://assets/story/shaders/earth_paint.gdshaderinc"
#include "res://assets/story/shaders/cobble_path.gdshaderinc"

uniform vec3 grass_dark : source_color = vec3(0.2, 0.42, 0.08);
uniform vec3 grass_light : source_color = vec3(0.6, 0.76, 0.18);
uniform vec3 grass_dry : source_color = vec3(0.8, 0.76, 0.3);
// The second ground colour (soil, moss, ash, sand...): how much of the ground it takes (0 none)
// and how big its patches are (metres across).
uniform vec3 ground_second : source_color = vec3(0.5, 0.4, 0.3);
uniform float second_share = 0.0;
uniform float second_size = 6.0;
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
// longest one that holds `p` (so its boards or bricks run on straight through the crossing), else
// the nearest.
int nearest_path(vec2 p) {
	int best = 0;
	float near = 1000.0;
	float longest = -1.0;
	for (int i = 0; i < path_count; i++) {
		float d = path_box_distance(p, paths[i]);
		float length = max(paths[i].z, paths[i].w);
		if (d <= 0.0 ? length > longest : (longest < 0.0 && d < near)) {
			near = d;
			best = i;
			if (d <= 0.0) {
				longest = length;
			}
		}
	}
	return best;
}

// `p` in the path's own frame: x along its long side, y across, from its middle.
vec2 along_path(vec2 p, vec4 path) {
	vec2 local = p - path.xy;
	return path.z >= path.w ? local : vec2(local.y, local.x);
}

// A laid piece (brick, plank, slab): colour, and its top's height in `height` (0 in the gaps).
vec3 pieces(vec2 q, vec2 size, float stagger, out float height) {
	float row = floor(q.y / size.y);
	vec2 cell = vec2(floor((q.x + stagger * row * size.x) / size.x), row);
	vec2 f = vec2(fract((q.x + stagger * row * size.x) / size.x), fract(q.y / size.y));
	vec2 edge = min(f, 1.0 - f) * size;
	float gap = (path_kind == 1 ? 0.005 : 0.012) + 0.008 * town_hash(cell + 4.1);
	float top = smoothstep(gap, gap + 0.012, min(edge.x, edge.y));
	vec3 c = mix(LOOK_IN(stone_a), LOOK_IN(stone_b), town_hash(cell + 1.3));
	c *= 0.9 + 0.16 * town_noise(q * 5.0 + cell);
	height = top;
	// A shaded bevel under the lip. Recess the pale joints of the small bricks.
	float bevel = smoothstep(gap, gap + min(0.085, size.y * 0.29), min(edge.x, edge.y));
	c *= mix(vec3(0.62, 0.69, 0.78), vec3(1.1, 1.06, 1.0), bevel);
	return mix(LOOK_IN(gap_color) * (path_kind == 1 ? 0.51 : 1.0), c, top);
}

// The path's own material at `p` (inside it): colour, and the top's height in `height`.
vec3 paint_path(vec2 p, vec4 bare, out float height) {
	vec4 path = paths[nearest_path(p)];
	vec2 q = along_path(p, path);
	float half_across = min(path.z, path.w);
	height = 0.0;
	if (path_kind == 1) {
		return pieces(q, piece_size, 0.5, height);
	}
	if (path_kind == 2) {
		// Boards run across the way; grain along each board.
		vec3 c = pieces(vec2(q.y, q.x), vec2(4.0, piece_size.x), 0.37, height);
		float grain = town_noise(vec2(q.y * 1.5, q.x * 40.0));
		return c * (0.88 + 0.2 * grain);
	}
	if (path_kind == 3) {
		return pieces(q, piece_size, 0.31, height) * (0.94 + 0.1 * town_noise(p * 0.7));
	}
	if (path_kind == 4) {
		height = smoothstep(0.12, 0.4, bare.b) * 0.4;
		return earth_colour(bare, LOOK_IN(stone_a), LOOK_IN(stone_b), LOOK_IN(gap_color) * 1.3, 0.9);
	}
	if (path_kind == 5) {
		vec3 c = mix(LOOK_IN(stone_a), LOOK_IN(stone_b), town_noise(p * 0.6)) * (0.92 + 0.12 * town_hash(floor(p * 40.0)));
		if (lines) {
			float middle = abs(q.y);
			float dash = step(0.5, fract(q.x / 3.0));
			float centre = (1.0 - smoothstep(0.05, 0.07, middle)) * dash;
			float side = 1.0 - smoothstep(0.04, 0.06, abs(abs(q.y) - (half_across - 0.25)));
			c = mix(c, LOOK_IN(line_color), max(centre, side) * (0.85 + 0.15 * town_noise(p * 9.0)));
		}
		return c;
	}
	float h;
	vec4 stone = cobble_paint(p, h);
	height = h;
	return stone.rgb;
}

void fragment() {
	vec2 p = world_pos.xz;
	float height = 0.0;
	float blade;
	vec4 bare = earth_at(p);
	vec3 grass = town_grass(p, LOOK_IN(grass_dark), LOOK_IN(grass_light), LOOK_IN(grass_dry), blade);
	grass *= 1.0 + GRASS_GUST_TINT * town_grass_gust(p, TIME) * blade;
	if (second_share > 0.0) {
		// The grass thins out into the second ground blade by blade, not along a soft smear.
		float patch = town_soft_noise(p / max(second_size, 0.1) + 31.0) - (blade - 0.5) * 0.22;
		vec3 second = earth_colour(bare, LOOK_IN(ground_second) * 0.78, LOOK_IN(ground_second) * 1.12, mix(LOOK_IN(ground_second), vec3(0.6), 0.35) * 1.15, 0.8);
		grass = mix(grass, second, smoothstep(1.0 - second_share, 1.0 - second_share + 0.12, patch));
	}
	vec3 c = grass;
	if (path_kind == 0) {
		float h;
		vec4 stone = cobble_paint(p, h);
		height = h;
		c = mix(grass, stone.rgb, stone.a);
	} else {
		float inside = path_inside(p);
		float soft = fwidth(inside) + 0.01;
		float cover = 1.0 - smoothstep(-soft, soft, inside);
		if (cover > 0.0) {
			float h;
			vec3 laid = paint_path(p, bare, h);
			height = h * cover;
			c = mix(grass, laid, cover);
		}
	}
	if (kerb_width > 0.0) {
		float d = path_inside(p);
		float kerb = (1.0 - smoothstep(0.0, 0.02, d)) * smoothstep(-kerb_width - 0.02, -kerb_width, d);
		vec3 stone = LOOK_IN(kerb_color) * (0.9 + 0.12 * town_hash(floor(p * 2.0)));
		stone *= mix(0.68, 1.08, smoothstep(0.0, 0.08, -d));
		c = mix(c, stone, kerb);
		height = mix(height, 0.9, kerb);
	}
	vec3 up = paving_normal(p, height);
	NORMAL = normalize((VIEW_MATRIX * vec4(up, 0.0)).xyz);
	ALBEDO = LOOK_OUT(c * town_cloud_shade(p, TIME));
	float stony = step(0.001, height);
	ROUGHNESS = mix(0.95, 0.85, stony);
	SPECULAR = mix(0.2, 0.3, stony);
}
