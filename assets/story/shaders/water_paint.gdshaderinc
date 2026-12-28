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

// The same shallows on either side of the river mouth. The sky catches the high
// side of a swell. Leave the troughs clear enough to see the colour of the bed.
vec3 water_colour(vec3 shallow, vec3 deep, float depth, float swell) {
	vec3 pool = mix(shallow * vec3(0.68, 1.08, 1.04), deep * vec3(0.56, 0.72, 0.94), depth);
	return pool * mix(0.74, 1.2, smoothstep(0.22, 0.8, swell));
}

float water_sky(float facing, float swell) {
	float crest = smoothstep(0.54, 0.88, swell);
	float slant = 1.0 - facing;
	return slant * slant * (0.42 * slant * slant + 0.14 * crest) + 0.042 * crest;
}

// Sparkles that wink: two copies of the picture slide apart, and a glint shows where the slow noise of the one is
// high over a glint of the other.
float water_glints(vec4 a, vec4 b) {
	return smoothstep(0.18, 0.68, a.a) * smoothstep(0.48, 0.81, b.g) + smoothstep(0.18, 0.68, b.a) * smoothstep(0.48, 0.81, a.g);
}
