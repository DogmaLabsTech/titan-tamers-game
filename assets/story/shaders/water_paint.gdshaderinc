// The painted water the ponds and rivers share: one small tiling picture of the web of light in shallow water, a
// slow noise, foam and sparkles (scripts/story/paint/make_ground_paint.py). GroundPaint.water() hands it over.
// Needs town_noise.gdshaderinc (TOWN_LOOP).

uniform sampler2D water_paint : repeat_enable, filter_linear_mipmap;

// Metres one picture covers (make_ground_paint.py, WATER_TILE).
const float WATER_TILE = 6.0;

// The picture at `p` metres, slid `tiles` whole pictures an hour, so TIME's hourly restart never shows.
vec4 water_at(vec2 p, vec2 tiles, float time) {
	return texture(water_paint, p / WATER_TILE + fract(tiles * time / TOWN_LOOP));
}

// Sparkles that wink: two copies of the picture slide apart, and a glint shows where the slow noise of the one is
// high over a glint of the other.
float water_glints(vec4 a, vec4 b) {
	return smoothstep(0.25, 0.8, a.a) * smoothstep(0.55, 0.85, b.g) + smoothstep(0.25, 0.8, b.a) * smoothstep(0.55, 0.85, a.g);
}
