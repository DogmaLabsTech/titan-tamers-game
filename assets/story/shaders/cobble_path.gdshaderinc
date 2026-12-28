// The town's cobbled paths, painted into the grass by grass_ground.gdshader (no path meshes): rounded
// paving stones in warm sandy shades, worn smooth and pale where feet go, with darker damp sand and
// moss in the gaps. Each path's stones reach past its edge by a wandering amount, and a whole stone is
// laid or not, so the edge is broken stone by stone where grass creeps in; near the edge the stones
// sink, the gaps widen and moss takes them. scripts/story/path_edge.gd gives the paths and mirrors
// the edge (path_wobble, the reach) for the tests: keep the two the same. Needs town_noise.gdshaderinc.

// The paths: middle (x, z) and half size (x, z); PathEdge.apply() fills them from TownLayout.
uniform vec4 paths[8];
uniform int path_count = 0;
// Stones reach edge_base past a path's edge, plus up to edge_reach (edge_share of a narrow path's
// half width) more where the edge wanders out.
uniform float edge_base = 0.25;
uniform float edge_reach = 0.4;
uniform float edge_share = 0.4;
uniform vec3 stone_a : source_color = vec3(0.86, 0.76, 0.6);
uniform vec3 stone_b : source_color = vec3(0.76, 0.66, 0.52);
uniform vec3 stone_worn : source_color = vec3(0.92, 0.86, 0.72);
uniform vec3 gap_color : source_color = vec3(0.68, 0.58, 0.44);
uniform vec3 gap_damp : source_color = vec3(0.52, 0.44, 0.32);
uniform vec3 moss : source_color = vec3(0.34, 0.56, 0.12);
// Stones per metre.
uniform float stones_per_metre = 2.6;
// How tall a stone's rounded top looks (metres; only shading, no triangles).
uniform float stone_bump = 0.035;

// A painted stone's slope in metres on the ground. Read both derivatives outside
// branches. Limit steep lips so a narrow joint cannot turn away from the sun
// altogether and leave a row of black pixels.
vec3 paving_normal(vec2 p, float height) {
	vec2 sx = dFdx(p);
	vec2 sy = dFdy(p);
	vec2 dh = vec2(dFdx(height), dFdy(height)) * stone_bump;
	float det = sx.x * sy.y - sx.y * sy.x;
	vec2 slope = abs(det) > 1e-8 ? vec2(dh.x * sy.y - dh.y * sx.y, dh.y * sx.x - dh.x * sy.x) / det : vec2(0.0);
	return normalize(vec3(-slope.x, 1.0 + 1.8 * length(slope), -slope.y));
}

// The wandering edge, 0 to 1 (PathEdge.wobble).
float path_wobble(vec2 p) {
	float w = 0.5;
	w += 0.22 * sin(p.x * 2.3 + p.y * 1.1);
	w += 0.17 * sin(-p.x * 1.7 + p.y * 3.9 + 1.3);
	w += 0.11 * sin(p.x * 5.3 - p.y * 4.1 + 2.0);
	return clamp(w, 0.0, 1.0);
}

float path_box_distance(vec2 p, vec4 path) {
	vec2 d = abs(p - path.xy) - path.zw;
	return length(max(d, 0.0)) + min(max(d.x, d.y), 0.0);
}

// Below 0 where a stone is laid (inside a path or its wandering edge): how far inside the edge.
float path_stone_margin(vec2 p) {
	float best = 1000.0;
	float wobble = path_wobble(p);
	for (int i = 0; i < path_count; i++) {
		vec2 half_size = paths[i].zw;
		float reach = edge_base + min(edge_reach, edge_share * min(half_size.x, half_size.y)) * wobble;
		best = min(best, path_box_distance(p, paths[i]) - reach);
	}
	return best;
}

float path_inside(vec2 p) {
	float best = 1000.0;
	for (int i = 0; i < path_count; i++) {
		best = min(best, path_box_distance(p, paths[i]));
	}
	return best;
}

// The cobbles at `p`: colour and how much of it covers the grass (1 on a laid stone, so the grass
// need not be worked out there; 0 off the paths). `height` gets the stone's top (0 to 1) for the shading.
vec4 cobble_paint(vec2 p, out float height) {
	height = 0.0;
	if (path_stone_margin(p) > 1.0) {
		return vec4(0.0);
	}
	vec2 q = p * stones_per_metre;
	vec2 cell = floor(q);
	vec2 f = fract(q);
	// Distance to the nearest and second-nearest stone middle (a Voronoi pattern).
	float near = 8.0;
	float second = 8.0;
	vec2 near_cell = cell;
	vec2 near_mid = vec2(0.0);
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 o = vec2(float(x), float(y));
			vec2 mid = o + 0.05 + 0.9 * town_hash2(cell + o);
			float d = length(mid - f);
			if (d < near) {
				second = near;
				near = d;
				near_cell = cell + o;
				near_mid = mid;
			} else if (d < second) {
				second = d;
			}
		}
	}
	float edge = second - near;
	vec2 mid_world = (cell + near_mid) / stones_per_metre;
	float margin = path_stone_margin(mid_world);
	if (margin >= 0.0 && path_inside(p) >= 0.0) {
		// Grass right beside the stones is trodden thin: a little sand shows through.
		return vec4(LOOK_IN(gap_color), 0.3 * (1.0 - smoothstep(0.0, 0.35, margin)));
	}
	// 1 at the edge of the laid stones, 0 well inside the path.
	float wear = smoothstep(-0.7, -0.05, margin);
	float which = town_hash(near_cell + 3.7);
	// Near the edge a stone here and there is gone and grass grows in its place.
	if (path_inside(mid_world) > 0.0 && town_hash(near_cell + 21.3) < 0.3 * wear) {
		return vec4(LOOK_IN(gap_color), 0.25);
	}
	vec3 stone = mix(LOOK_IN(stone_a), LOOK_IN(stone_b), which);
	// The middle of a path is walked smooth and pale, in patches.
	stone = mix(stone, LOOK_IN(stone_worn), (1.0 - wear) * 0.45 * town_noise(p * 0.8 + 5.0));
	stone *= 0.92 + 0.14 * town_noise(p * 6.0);
	// Stones vary in size (some sit in wider gaps) and near the edge they are smaller and chipped.
	float gap = 0.04 + 0.05 * town_hash(near_cell + 9.1) + 0.09 * wear;
	float top = smoothstep(gap, gap + 0.1, edge);
	// Darker, damper sand in the gaps, moss taking them towards the edge and in shady patches.
	vec3 fill = mix(LOOK_IN(gap_color), LOOK_IN(gap_damp), 0.4 + 0.4 * town_noise(p * 3.0 + 1.7));
	float mossy = clamp(wear * 0.85 + smoothstep(0.62, 0.85, town_noise(p * 1.3 + 11.0)) * 0.6, 0.0, 1.0);
	fill = mix(fill, LOOK_IN(moss), mossy);
	// A stone's rim is a touch darker than its top, so each one reads as rounded.
	stone *= mix(vec3(0.54, 0.62, 0.72), vec3(1.09, 1.05, 1.0), smoothstep(gap, gap + 0.34, edge));
	height = top * (0.7 + 0.3 * which) * (1.0 - 0.45 * wear);
	return vec4(mix(fill, stone, top), 1.0);
}
