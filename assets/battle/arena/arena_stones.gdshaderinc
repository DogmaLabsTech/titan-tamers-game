// Stones that fit together (Voronoi cells) for the floors a fight stands on: every stone whole, its neighbours sharing
// its edge exactly.

// A cut lip in the light above and to the left. Fade it before the lip is a pixel wide.
float stone_lip(float gap, float width, float pixel) {
	vec2 slope = vec2(dFdx(gap), dFdy(gap));
	float facing = dot(slope, vec2(0.18, -0.31)) / max(length(slope), 0.0001);
	float edge = 1.0 - smoothstep(width, width + 0.045, gap);
	return 1.0 + edge * facing * (1.0 - smoothstep(0.014, 0.055, pixel));
}

float stone_number(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

vec2 stone_spot(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yzx + 33.33);
	return (fract((q.xx + q.yz) * q.zy) - 0.5) * 0.62 + 0.5;
}

// The stone at p, stones about `size` m: .x how far to its edge (m), .y its own number (0 to 1).
vec2 fitted_stones(vec2 p, float size) {
	vec2 g = p / size;
	vec2 home = floor(g);
	vec2 f = g - home;
	vec2 best = vec2(0.0);
	vec2 to = vec2(0.0);
	float near = 8.0;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 c = vec2(float(x), float(y));
			vec2 way = c + stone_spot(home + c) - f;
			float d = dot(way, way);
			if (d < near) {
				near = d;
				to = way;
				best = c;
			}
		}
	}
	// The nearest line half way to a neighbour of the stone it lies in.
	float edge = 8.0;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			if (x == 0 && y == 0) {
				continue;
			}
			vec2 c = best + vec2(float(x), float(y));
			vec2 way = c + stone_spot(home + c) - f;
			edge = min(edge, dot(0.5 * (to + way), normalize(way - to)));
		}
	}
	return vec2(edge * size, stone_number(home + best + 5.0));
}

float stone_hash(vec2 p) {
	return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5453);
}

// Asphalt's fine face, sharp near the camera: how much lighter or darker (about 1) the grit makes a spot, fading once a
// grain is smaller than a pixel. .x the grit, .y how deep in a crack the spot is (0 to 1): long broken ones.
vec2 asphalt(vec2 p, float pixel) {
	vec2 g = p / 0.034;
	vec2 cell = floor(g);
	vec2 grain = fract(g) - 0.5 - (vec2(stone_hash(cell), stone_hash(cell + 7.0)) - 0.5) * 0.5;
	float pale = stone_hash(cell + 3.0);
	float chip = (1.0 - smoothstep(0.2, 0.34, length(grain * vec2(1.0, 0.8 + 0.5 * pale)))) * (1.0 - smoothstep(0.006, 0.022, pixel));
	float grit = 1.0 + chip * (pale > 0.8 ? 0.42 : (pale < 0.3 ? -0.24 : 0.09));
	vec2 bent = p + (vec2(soft(p * 5.0), soft(p * 5.0 + 9.0)) - 0.5) * 0.5;
	float gap = fitted_stones(bent, 2.7).x;
	float broken = smoothstep(0.47, 0.56, soft(p * 1.3 + 21.0));
	float wide = 0.007 + 0.012 * soft(p * 7.0);
	return vec2(grit, (1.0 - smoothstep(wide, wide + 0.008 + pixel, gap)) * broken);
}

// Leaves the wind has left lying: .x how much of the spot one covers, .y its own number, .z its shade (a midrib and a
// lighter half). `share` of the squares `size` m wide hold one.
vec3 fallen_leaves(vec2 p, float size, float share, float pixel) {
	vec2 cell = floor(p / size);
	float own = stone_hash(cell + 13.0);
	if (own > share) {
		return vec3(0.0);
	}
	own /= share;
	vec2 m = (fract(p / size) - 0.5 - (vec2(stone_hash(cell + 1.0), stone_hash(cell + 2.0)) - 0.5) * 0.5) * size;
	float turn = own * 40.0;
	m = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * m;
	float reach = mix(0.05, 0.085, fract(own * 7.0));
	float along = clamp(m.x / reach, -1.0, 1.0);
	float half_wide = reach * 0.42 * (1.0 - along * along) * (1.0 + 0.35 * along);
	float inside = 1.0 - smoothstep(-pixel, pixel, max(abs(m.y) - half_wide, abs(m.x) - reach));
	float rib = 1.0 - smoothstep(0.002, 0.004 + pixel, abs(m.y));
	return vec3(inside, own, (m.y > 0.0 ? 1.12 : 0.9) - 0.25 * rib);
}
