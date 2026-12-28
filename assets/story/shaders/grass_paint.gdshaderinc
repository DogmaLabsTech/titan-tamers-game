// The painted grass every outdoor ground shares (the town's, the wild area's and the other places'), so they
// meet without a seam. The field is one small tiling picture of tufts seen from the game's camera, which never
// turns: each tuft stands up the screen, dark at the root, light at the tip, the nearer over the farther, so flat
// ground reads as deep grass (scripts/story/paint/make_ground_paint.py says what each channel holds). Five
// reads of the picture, no noise worked out per pixel. GroundPaint.grass() hands the picture to the material.

uniform sampler2D grass_paint : repeat_enable, filter_linear_mipmap;
// How deep the blades are painted (0 flat colour, 1 full).
uniform float grass_depth = 1.0;
// How much of the field has little flowers lying open in it (0 none, 1 everywhere).
uniform float grass_flowers = 0.35;
uniform vec3 grass_petal : source_color = vec3(0.98, 0.96, 0.9);
uniform vec3 grass_petal_heart : source_color = vec3(1.0, 0.8, 0.25);

// Metres one picture covers (make_ground_paint.py, GRASS_TILE).
const float GRASS_TILE = 8.0;
// A little gold where the gust turns the tips over.
const vec3 GRASS_GUST_TINT = vec3(0.35, 0.22, 0.08);

// Slow, soft noise 0 to 1 with patches about `size` metres across, from the picture.
float grass_noise(vec2 p, float size) {
	return texture(grass_paint, p / (size * 5.0)).b;
}

// The grass colour at a point on the ground: swathes of deep and light green, dry patches, and the tufts
// painted over them. `blade` gets how light the blade here is (0 in the gaps at the roots, 1 at a tip), for a
// path or a bank whose edge the grass hangs over. Call it from fragment() only, outside any branch and before
// any discard: the picture's smaller copies are picked by pixel size, so it never shimmers far off.
vec3 town_grass(vec2 p, vec3 dark, vec3 light, vec3 dry, out float blade) {
	// Turned off the world's axes, so no patch lines up with the paths or hedges.
	vec2 q = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8)) * p;
	float big = grass_noise(q, 13.0);
	float mid = grass_noise(q + 17.0, 3.7);
	vec3 c = mix(dark, light, smoothstep(0.19, 0.88, big * 0.63 + mid * 0.37));
	c = mix(c, dry, smoothstep(0.7, 1.0, mid) * smoothstep(0.35, 0.8, big) * 0.55);
	// The same field at two sizes, one taking over from the other in patches, so its repeat never shows.
	vec4 tuft = mix(texture(grass_paint, p / GRASS_TILE), texture(grass_paint, p / (GRASS_TILE * 1.31) + vec2(0.31, 0.57)),
			smoothstep(0.44, 0.56, mid));
	blade = tuft.r;
	// Roots cool and deep, tips warm and light; each tuft leans to its own green.
	vec3 root = c * vec3(0.32, 0.5, 0.83);
	vec3 tip = c * vec3(1.53, 1.38, 1.17);
	float up = mix(0.5, tuft.r * (0.76 + 0.24 * tuft.r), grass_depth);
	c = mix(root, tip, up) * (1.0 + (tuft.g - 0.5) * vec3(0.26, 0.08, -0.1));
	float open = smoothstep(1.0 - grass_flowers, 1.0 - grass_flowers + 0.12, grass_noise(q + 41.0, 5.0));
	c = mix(c, LOOK_IN(grass_petal), smoothstep(0.15, 0.45, tuft.a) * open);
	c = mix(c, LOOK_IN(grass_petal_heart), smoothstep(0.62, 0.85, tuft.a) * open);
	return c;
}
