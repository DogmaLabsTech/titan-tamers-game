// Bare earth: trodden paths, river banks, the pond's shore and the other places' second ground. One tiling picture
// of worn mounds, crumbs and stones pressed into the ground, lit from the top left as the game's camera sees it
// (scripts/story/paint/make_ground_paint.py says what each channel holds; GroundPaint.grass() hands it over with the
// grass). Call earth_at() from fragment() only, outside any branch and before any discard (as town_grass()).

uniform sampler2D earth_paint : repeat_enable, filter_linear_mipmap;

// Metres one picture covers (make_ground_paint.py, EARTH_TILE).
const float EARTH_TILE = 4.0;

vec4 earth_at(vec2 p) {
	return texture(earth_paint, p / EARTH_TILE);
}

// Feet keep the middle dry. The verges hold the grass's cool shade.
vec3 path_shade(float across) {
	return mix(vec3(1.16, 1.09, 1.02), vec3(0.71, 0.78, 0.88), smoothstep(0.25, 1.0, across));
}

// The picture `e` (earth_at()) in colours from `dark` (damp) to `light` (dry), its stones in `stone`: `stones` is how
// much of them shows (0 none, 1 all).
vec3 earth_colour(vec4 e, vec3 dark, vec3 light, vec3 stone, float stones) {
	vec3 c = mix(dark, light, smoothstep(0.1, 0.9, e.a * 0.55 + e.r * 0.5)) * (0.6 + 0.78 * e.r);
	return mix(c, stone * (0.34 + 1.12 * e.g), smoothstep(0.12, 0.4, e.b) * stones);
}
