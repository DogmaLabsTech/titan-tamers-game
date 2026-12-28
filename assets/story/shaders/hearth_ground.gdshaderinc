// Hearthfield's own ground (paths, kerbs, edges and marks), painted into
// the town's grass by grass_ground.gdshader when `hearth_ground` is on (scripts/story/hearth_ground.gd
// sets every number; the other places leave it off and keep the cobbles). Each path has its own look
// (path_look, by the same index as cobble_path.gdshaderinc's `paths`): 0 the cobbles, 1 Main Street's
// herringbone brick, 2 the rail trail's packed gravel with old rail ties, 3 running-bond brick (Tree
// Street, the inn's walk), 4 limestone slabs (the shop), 5 stepping stones in moss (the gym), 6 smooth pale
// concrete with a painted blue line (the clinic). Brick and slab paths have a kerb KERB wide
// (TownLayout.KERB_WIDTH): a thin limestone gutter, then bricks stood side by side; the gravel thins out into loose stones. Painted on top: the white crosswalk,
// two iron drain grates, puddles, mowing stripes and clover in the lawns, a worn earth patch, petals under
// the blossom trees and fallen leaves on Tree Street. Needs town_noise.gdshaderinc and cobble_path's paths.

uniform bool hearth_ground = false;
uniform int path_look[8];
uniform float kerb = 0.25;
// The crosswalk: x from .x to .y; the stripes' north edges at stripe_z, each stripe_width deep.
uniform vec2 crosswalk_x = vec2(-1.5, 1.5);
uniform float stripe_z[4];
uniform float stripe_width = 0.4;
// Drain grates: middle (x, z), half size (x, z).
uniform vec4 drains[2];
// Puddles: middle (x, z), half size (x, z).
uniform vec4 puddles[4];
// The worn earth patch where people cut the corner: middle (x, z), half size (x, z).
uniform vec4 worn_patch;
// Mowing stripes: band width (m), how much lighter / darker the bands are, and how far (m) one fades
// into the next.
uniform float mow_band = 1.5;
uniform float mow_strength = 0.04;
uniform float mow_soft = 0.5;
// Blossom trees whose petals lie round them: (x, z, reach, kind: 0 white dogwood, 1 pink redbud).
uniform vec4 petal_trees[6];
uniform int petal_count = 0;
// The gravel trail's ties: every tie_step metres along it, tie_width wide.
uniform float tie_step = 4.0;
uniform float tie_width = 0.32;
// The creek and the splash pool are sunk into the lawn (HearthScenery draws their channel below):
// the grass leaves a hole there. creek_hole: middle (x, z), half size; pool_hole: middle (x, z), radius.
uniform vec4 creek_hole = vec4(0.0, 0.0, -1.0, -1.0);
uniform vec3 pool_hole = vec3(0.0, 0.0, -1.0);

bool hearth_hole(vec2 p) {
	return (abs(p.x - creek_hole.x) < creek_hole.z && abs(p.y - creek_hole.y) < creek_hole.w)
		|| length(p - pool_hole.xy) < pool_hole.z;
}

uniform vec3 brick_main : source_color = vec3(0.647, 0.267, 0.18);
uniform vec3 brick_old : source_color = vec3(0.725, 0.396, 0.29);
uniform vec3 mortar : source_color = vec3(0.78, 0.72, 0.62);
uniform vec3 limestone : source_color = vec3(0.91, 0.863, 0.769);
uniform vec3 gravel : source_color = vec3(0.788, 0.682, 0.518);
uniform vec3 gravel_dark : source_color = vec3(0.6, 0.5, 0.37);
uniform vec3 tie_wood : source_color = vec3(0.353, 0.243, 0.169);
uniform vec3 concrete : source_color = vec3(0.86, 0.85, 0.82);
uniform vec3 line_blue : source_color = vec3(0.247, 0.486, 0.753);
uniform vec3 paint_white : source_color = vec3(0.97, 0.953, 0.918);
uniform vec3 grate_iron : source_color = vec3(0.16, 0.17, 0.18);
uniform vec3 puddle_tint : source_color = vec3(0.36, 0.42, 0.5);
uniform vec3 earth : source_color = vec3(0.55, 0.42, 0.28);

float jg_box(vec2 p, vec4 r) {
	vec2 d = abs(p - r.xy) - r.zw;
	return length(max(d, 0.0)) + min(max(d.x, d.y), 0.0);
}

// A running-bond brick pattern at q (in bricks: x along, y across): colour shade and mortar share.
vec2 jg_bond(vec2 q) {
	float row = floor(q.y);
	q.x += 0.5 * mod(row, 2.0);
	vec2 cell = vec2(floor(q.x), row);
	vec2 f = fract(q);
	float joint = min(min(f.x, 1.0 - f.x) * 2.4, min(f.y, 1.0 - f.y) * 1.2);
	return vec2(town_hash(cell + 17.0), smoothstep(0.03, 0.09, joint));
}

// Herringbone at q (in metres): bricks 0.24 x 0.08 laid at right angles in a zigzag.
vec2 jg_herringbone(vec2 q) {
	vec2 g = q / 0.08;
	float n = 3.0;
	vec2 cell = floor(g);
	// Cell (x, y) belongs to a brick lying along x when (x - y) mod 2n is under n (it started k cells
	// west), else to one standing along y (it started 2n - 1 - k cells south).
	float k = mod(cell.x - cell.y, 2.0 * n);
	bool along_x = k < n;
	vec2 f;
	vec2 id;
	if (along_x) {
		float start = cell.x - k;
		f = vec2((g.x - start) / n, fract(g.y));
		id = vec2(start, cell.y);
	} else {
		float start = cell.y - (2.0 * n - 1.0 - k);
		f = vec2(fract(g.x), (g.y - start) / n);
		id = vec2(cell.x, start) + 50.0;
	}
	float jx = along_x ? min(f.x, 1.0 - f.x) * n : min(f.x, 1.0 - f.x);
	float jy = along_x ? min(f.y, 1.0 - f.y) : min(f.y, 1.0 - f.y) * n;
	float joint = min(jx, jy);
	return vec2(town_hash(id + 3.1), smoothstep(0.05, 0.14, joint));
}

// Hearthfield's ground at p: colour and cover (0 off every path and mark); `height` gets a raised
// share for the shading; `wet` gets how wet (a puddle) the spot is.
vec4 hearth_paint(vec2 p, vec4 bare, float blade, out float height, out float wet) {
	height = 0.0;
	wet = 0.0;
	// The path the point is inside (the highest look wins where paths cross), else the nearest kerb.
	int inside = -1;
	int inside_rank = -1;
	int near = -1;
	float near_d = 1000.0;
	for (int i = 0; i < path_count; i++) {
		float d = path_box_distance(p, paths[i]);
		int look = path_look[i];
		// Main Street over the trail over the door paths.
		int rank = look == 1 ? 9 : (look == 3 ? 7 : (look == 2 ? 6 : look));
		if (d < 0.0 && rank > inside_rank) {
			inside = i;
			inside_rank = rank;
		}
		if (d < near_d) {
			near_d = d;
			near = i;
		}
	}
	vec4 out_c = vec4(0.0);
	if (inside >= 0) {
		vec4 r = paths[inside];
		bool long_x = r.z > r.w;
		vec2 local = p - r.xy;
		vec2 q = long_x ? local : local.yx;
		int look = path_look[inside];
		vec3 c;
		if (look == 1) {
			vec2 b = jg_herringbone(p);
			c = mix(LOOK_IN(brick_main) * 0.82, LOOK_IN(brick_main) * 1.16, b.x);
			c = mix(c, LOOK_IN(brick_old) * 1.05, step(0.88, b.x));
			c *= 0.94 + 0.1 * town_noise(p * 0.7);
			c = mix(LOOK_IN(mortar) * 0.46, c, b.y);
			height = b.y * 0.6;
		} else if (look == 3) {
			vec2 b = jg_bond(vec2(q.x / 0.24, q.y / 0.1));
			c = mix(LOOK_IN(brick_old) * 0.85, LOOK_IN(brick_old) * 1.12, b.x);
			c = mix(c, LOOK_IN(brick_main), step(0.85, b.x));
			c = mix(LOOK_IN(mortar) * 0.53, c, b.y);
			height = b.y * 0.55;
		} else if (look == 2) {
			float across = abs(local.x) / r.z;
			// Packed gravel: the painted earth in the trail's pale colours, its stones pushed to the sides.
			c = earth_colour(bare, LOOK_IN(gravel_dark) * 1.05, LOOK_IN(gravel) * 1.12, mix(LOOK_IN(gravel), vec3(0.62, 0.6, 0.56), 0.5), mix(0.4, 0.95, smoothstep(0.3, 0.8, across)));
			c *= mix(vec3(1.05, 1.0, 0.91), vec3(0.61, 0.67, 0.78), smoothstep(0.34, 1.0, across));
			// Worn pale where feet go, in the middle.
			c = mix(c, LOOK_IN(gravel) * 1.12, (1.0 - smoothstep(0.0, 0.5, across)) * 0.35 * town_noise(p * 0.6));
			height = smoothstep(0.12, 0.4, bare.b) * 0.3 * smoothstep(0.3, 0.8, across);
			// The old rail ties across the trail (not where Main Street's brick takes over).
			float along = q.x;
			float t = abs(fract(along / tie_step + 0.5) - 0.5) * tie_step;
			float tie = 1.0 - smoothstep(tie_width * 0.5 - 0.02, tie_width * 0.5, t);
			tie *= 1.0 - smoothstep(r.z - 0.25, r.z - 0.05, abs(local.x));
			vec3 wood = LOOK_IN(tie_wood) * (0.85 + 0.25 * town_noise(vec2(along * 3.0, local.x * 0.6)));
			c = mix(c, wood, tie);
			height = max(height, tie * 0.7);
		} else if (look == 4) {
			vec2 b = jg_bond(vec2(q.x / 0.6, q.y / 0.6 + 0.5));
			c = LOOK_IN(limestone) * (0.88 + 0.14 * b.x) * (0.95 + 0.08 * town_noise(p * 2.0));
			c = mix(LOOK_IN(mortar) * 0.7, c, b.y);
			height = b.y * 0.4;
		} else if (look == 5) {
			// Round stepping stones every 0.6 m along the path, moss between.
			vec2 s = vec2(fract(q.x / 0.6 + 0.5) - 0.5, q.y / 0.6) * 0.6;
			float stone_d = length(s) - 0.24 - 0.03 * town_noise(p * 6.0);
			vec3 moss_c = LOOK_IN(moss) * (0.8 + 0.3 * town_noise(p * 4.0));
			c = mix(LOOK_IN(limestone) * mix(0.95, 0.54, smoothstep(-0.08, 0.0, stone_d)), moss_c, smoothstep(-0.02, 0.02, stone_d));
			height = 1.0 - smoothstep(-0.04, 0.02, stone_d);
		} else if (look == 6) {
			c = LOOK_IN(concrete) * (0.95 + 0.06 * town_noise(p * 3.0));
			float seam = abs(fract(q.x / 1.2) - 0.5);
			c *= mix(0.86, 1.0, smoothstep(0.47, 0.49, 0.5 - seam + 0.47));
			c = mix(c, LOOK_IN(line_blue), 1.0 - smoothstep(0.06, 0.08, abs(q.y)));
			height = 0.2;
		} else {
			return vec4(0.0);
		}
		out_c = vec4(c, 1.0);
	} else if (near >= 0 && near_d < kerb && path_look[near] != 0 && path_look[near] != 5) {
		int look = path_look[near];
		if (look == 2) {
			// The trail's edge: the same gravel, darker, thinning out between the blades hanging over it.
			float keep = 1.0 - smoothstep(-0.06, 0.06, near_d / kerb - 0.55 + (town_noise(p * 3.0) - 0.5) * 0.7 + (blade - 0.5) * 0.9);
			out_c = vec4(earth_colour(bare, LOOK_IN(gravel_dark) * 0.8, LOOK_IN(gravel_dark) * 1.1, LOOK_IN(gravel), 0.9), keep);
			height = keep * 0.3;
		} else {
			// The kerb: a row of bricks stood side by side (each 0.12 m along), and between them and the
			// path a thin gutter of limestone blocks 0.6 m long.
			vec4 r = paths[near];
			vec2 local = p - r.xy;
			float along = abs(local.x) - r.z > abs(local.y) - r.w ? local.y : local.x;
			float joint = abs(fract(along / 0.6) - 0.5);
			vec3 c = LOOK_IN(limestone) * (0.86 + 0.1 * town_hash(floor(vec2(along / 0.6, 3.0))));
			c = mix(LOOK_IN(mortar) * 0.7, c, smoothstep(0.47, 0.49, 0.5 - joint + 0.47));
			float brick = along / 0.12;
			float gap = min(fract(brick), 1.0 - fract(brick));
			vec3 b = mix(LOOK_IN(brick_main) * 0.72, LOOK_IN(brick_old) * 0.92, town_hash(vec2(floor(brick), 11.0)));
			b = mix(LOOK_IN(mortar) * 0.43, b, smoothstep(0.05, 0.14, gap));
			c = mix(c, b, smoothstep(kerb * 0.26, kerb * 0.34, near_d));
			// The kerb's outer edge a touch darker (it stands up from the grass).
			c *= mix(1.0, 0.82, smoothstep(kerb * 0.75, kerb, near_d));
			out_c = vec4(c, 1.0);
			height = 0.9;
		}
	}
	// The crosswalk's white stripes over Main Street, inside the trail's width.
	if (p.x > crosswalk_x.x && p.x < crosswalk_x.y) {
		for (int k = 0; k < 4; k++) {
			if (p.y > stripe_z[k] && p.y < stripe_z[k] + stripe_width) {
				float worn = 0.75 + 0.25 * step(0.25, town_noise(p * 5.0));
				out_c = vec4(mix(out_c.rgb, LOOK_IN(paint_white), worn), 1.0);
				height = 0.15;
			}
		}
	}
	// Iron drain grates in the kerb.
	for (int k = 0; k < 2; k++) {
		float d = jg_box(p, drains[k]);
		if (d < 0.0) {
			vec2 local = p - drains[k].xy;
			float slot = step(0.5, fract(local.x / 0.06));
			float rim = step(-0.03, d);
			out_c = vec4(mix(LOOK_IN(grate_iron) * (0.6 + 0.6 * slot), LOOK_IN(grate_iron) * 1.6, rim), 1.0);
			height = 0.3 * slot;
		}
	}
	// Puddles after rain: darker, bluer and glossy, with a soft edge.
	for (int k = 0; k < 4; k++) {
		vec2 e = (p - puddles[k].xy) / max(puddles[k].zw, vec2(0.01));
		float d = length(e) + 0.25 * (town_noise(p * 4.0 + float(k)) - 0.5);
		float w = 1.0 - smoothstep(0.85, 1.0, d);
		if (w > 0.0 && out_c.a > 0.5) {
			out_c.rgb = mix(out_c.rgb, mix(out_c.rgb * 0.7, LOOK_IN(puddle_tint) * 1.5, 0.55), w);
			wet = max(wet, w);
			height *= 1.0 - w;
		}
	}
	return out_c;
}

// The lawn's own marks over the grass colour `c` at p: mowing stripes, clover and dandelions, the worn
// patch, petals under the blossom trees.
vec3 hearth_lawn(vec2 p, vec3 c) {
	// Each stripe melts into the next over mow_soft metres, its edge wandering a little as a mower does.
	float row = p.y + 0.22 * (town_noise(p * 0.45 + 3.0) - 0.5);
	float ramp = abs(fract(row / (2.0 * mow_band)) - 0.5) * 2.0;
	float soft = mow_soft / (2.0 * mow_band);
	float band = smoothstep(0.5 - soft, 0.5 + soft, ramp);
	c *= 1.0 + mow_strength * (band * 2.0 - 1.0);
	// Clover drifts with white heads, dandelions in yellow, in patches.
	float drift = smoothstep(0.6, 0.8, town_noise(p * 0.35 + 7.0));
	// Round heads, each in its own small cell, soft-edged (no square pixels from far off).
	vec2 hq = p * 6.0;
	vec2 hc = floor(hq);
	float head = 1.0 - smoothstep(0.07, 0.12, length(fract(hq) - 0.25 - 0.5 * town_hash2(hc)));
	float speck = town_hash(hc + 2.0);
	c = mix(c, vec3(0.97, 0.97, 0.92), drift * step(0.75, speck) * head * 0.85);
	c = mix(c, vec3(1.0, 0.83, 0.15), (1.0 - drift) * step(0.97, speck) * head * smoothstep(0.4, 0.6, town_noise(p * 0.5)));
	// Bare earth where people cut the corner.
	vec2 e = (p - worn_patch.xy) / max(worn_patch.zw, vec2(0.01));
	float wear = 1.0 - smoothstep(0.5, 1.0, length(e) + 0.3 * (town_noise(p * 3.0) - 0.5));
	c = mix(c, LOOK_IN(earth) * (0.9 + 0.2 * town_noise(p * 6.0)), wear * 0.85);
	// Petals lying round the blossom trees, thinning out to their reach.
	for (int k = 0; k < petal_count; k++) {
		float d = length(p - petal_trees[k].xy) / petal_trees[k].z;
		vec2 pq = p * 9.0 + float(k) * 3.7;
		vec2 pc = floor(pq);
		float spot = 1.0 - smoothstep(0.06, 0.1, length(fract(pq) - 0.25 - 0.5 * town_hash2(pc)));
		float lie = step(0.45, town_hash(pc + 5.0)) * spot * (1.0 - smoothstep(0.4, 1.0, d));
		vec3 petal = petal_trees[k].w > 0.5 ? vec3(0.85, 0.34, 0.61) : vec3(1.0, 0.96, 0.97);
		c = mix(c, petal, lie);
	}
	return c;
}
