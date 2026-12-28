// The painted leaves the hedges and the bushes share: one small tiling picture of leaves in soft round clusters
// (scripts/story/paint/make_ground_paint.py says what each channel holds). GroundPaint.leaves() hands it over.

uniform sampler2D leaf_paint : repeat_enable, filter_linear_mipmap;

// Metres one picture covers (make_ground_paint.py, LEAF_TILE).
const float LEAF_TILE = 2.4;

// The leaves at `p`, metres along a face (x along it, y up it): how light (x), the leaf's own number (y), and
// which way it faces (z along, w up; 0 is straight out).
vec4 leaves_at(vec2 p) {
	vec4 t = texture(leaf_paint, vec2(p.x, -p.y) / LEAF_TILE);
	return vec4(t.rg, t.ba * 2.0 - 1.0);
}

// A leaf's colour from how light it is: `deep` in the gaps, `mid` on most leaves, `sun` on the lit ones.
vec3 leaf_colour(vec4 leaf, vec3 deep, vec3 mid, vec3 sun) {
	vec3 c = mix(deep * vec3(0.5, 0.68, 1.08), mid, smoothstep(0.12, 0.6, leaf.x));
	c = mix(c, sun, smoothstep(0.54, 0.91, leaf.x + (leaf.y - 0.5) * 0.16) * 0.88);
	return c * (1.0 + (leaf.y - 0.5) * vec3(0.24, 0.08, -0.08));
}
