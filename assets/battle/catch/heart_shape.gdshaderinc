// A soft, rounded heart as a distance (below 0 inside), for the catch game's shaders: two drops leaning out from one
// tip, each a small round end and a big one joined by their tangent lines, the left one the right one mirrored.
// p: y up, the heart about 1 to each side, its tip at -0.94 and its lobes' tops at 0.9.
float heart_distance(vec2 p) {
	p.x = abs(p.x);
	const vec2 tip = vec2(0.0, -0.84);
	const vec2 lobe = vec2(0.47, 0.37);
	const float small = 0.10;
	const float big = 0.53;
	vec2 way = lobe - tip;
	float len = length(way);
	way /= len;
	vec2 from = p - tip;
	// Across the drop (outwards) and along it.
	vec2 q = vec2(from.x * way.y - from.y * way.x, dot(from, way));
	float s = (small - big) / len;
	vec2 n = vec2(sqrt(1.0 - s * s), s); // the outer tangent line's own direction out
	float along = dot(q, vec2(-n.y, n.x));
	if (along < 0.0) {
		return length(q) - small;
	}
	// Round the lobe, from where the line meets it over the top and down to the cleft, where the two lobes cross.
	vec2 out_of = p - lobe;
	vec2 cleft = vec2(0.0, lobe.y + sqrt(big * big - lobe.x * lobe.x));
	if (along > len * n.x || (out_of.x < 0.0 && out_of.y * lobe.x > -out_of.x * (cleft.y - lobe.y))) {
		return length(out_of) - big;
	}
	// Inside the heart the nearest edge is the line or the cleft. The two drops have no line between them.
	return max(dot(q, n) - small, -distance(p, cleft));
}
