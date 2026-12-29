shader_type canvas_item;
render_mode blend_premul_alpha;
// A titan as a hologram on the Titan-dex's stage: the page's living picture (DexModelView's see-through view) drawn in light.
// Its own colours stay (a child must know it again), washed with the beam's, brightest at its outline, with fine lines that
// run up it, a soft glow round it and now and then a bright band that passes. `made`: how much of it stands, from its feet up.

// A SubViewport's picture: linear light (use_hdr_2d), its colours multiplied by their alpha.
uniform bool linear_light = false;
uniform float exposure = 1.22;
uniform vec4 beam : source_color = vec4(0.42, 0.93, 1.0, 1.0);
uniform float made : hint_range(0.0, 1.0) = 1.0;
// Its head and its feet (0 top, 1 bottom of the picture), and the picture's width over its height.
uniform vec2 span = vec2(0.1, 0.85);
uniform float aspect = 1.0;
// The picture's height on the screen, for lines of the same width everywhere.
uniform float tall = 600.0;

varying vec4 tone;

void vertex() {
	tone = COLOR;
}

vec3 to_screen(vec3 c) {
	return mix(c * 12.92, 1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), c));
}

// Rounds off the light over KNEE, as titan.gdshader does for the photos: the page and the cards show the same colours.
const float KNEE = 0.42;
const float REACH = 2.6;

vec3 curve(vec3 c) {
	vec3 over = clamp((c - KNEE) / (REACH - KNEE), vec3(0.0), vec3(1.0));
	return min(c, vec3(KNEE)) + (0.97 - KNEE) * (vec3(1.0) - pow(vec3(1.0) - over, vec3(2.6)));
}

vec3 roll(vec3 c) {
	c = max(c, vec3(0.0));
	float most = max(max(c.r, c.g), max(c.b, 0.0001));
	return mix(c * curve(vec3(most)).r / most, curve(c), 0.55);
}

float hash(vec2 p) {
	p = fract(p * vec2(0.3183, 0.3678) + 0.1);
	p *= 17.0;
	return fract(p.x * p.y * (p.x + p.y));
}

void fragment() {
	// A slow small waver sideways, a line at a time.
	vec2 uv = UV + vec2(0.0012 * sin(UV.y * 90.0 + TIME * 2.2) / aspect, 0.0);
	vec4 t = vec4(0.0);
	// The living picture is drawn finer than the screen: four looks a pixel make its edges soft.
	vec2 dx = dFdx(UV) * 0.25;
	vec2 dy = dFdy(UV) * 0.25;
	t = 0.25 * (texture(TEXTURE, uv + dx + dy) + texture(TEXTURE, uv + dx - dy) + texture(TEXTURE, uv - dx + dy) + texture(TEXTURE, uv - dx - dy));
	// How much of the titan is round this spot: near (its outline) and further off (its glow).
	float close = 0.0;
	float far = 0.0;
	for (int k = 0; k < 8; k++) {
		vec2 way = vec2(cos(float(k) * 0.7854 + 0.2) / aspect, sin(float(k) * 0.7854 + 0.2));
		close += texture(TEXTURE, uv + way * 0.011).a * 0.125;
		far += texture(TEXTURE, uv + way * 0.034).a * 0.125;
	}
	vec3 c = t.a > 0.002 ? t.rgb / t.a : vec3(0.0);
	if (linear_light) {
		c = to_screen(roll(c * exposure));
	}
	c = clamp(c, vec3(0.0), vec3(1.0));
	float light = dot(c, vec3(0.30, 0.55, 0.15));
	// (Light is added to its colours, never mixed in: orange and blue mixed are mud.)
	float lines = 0.5 + 0.5 * sin((UV.y * tall / 5.0 + TIME * 1.6) * 6.2832);
	vec3 shown = c * (0.86 + 0.14 * lines) + beam.rgb * (0.014 + 0.060 * light + 0.019 * lines);
	float rim = t.a * (1.0 - close);
	// Fine bright edge, then a softer band just inside the silhouette.
	shown += beam.rgb * (rim * 0.92 + (1.0 - far) * 0.26) * (1.0 - 0.42 * light);
	// The band that passes, from the feet up.
	float at = mix(span.y + 0.12, span.x - 0.25, fract(TIME * 0.21));
	shown += beam.rgb * 0.22 * exp(-abs(UV.y - at) * 46.0);
	float here = t.a * 0.97;
	float halo = (0.55 * far + 0.25 * close) * (1.0 - t.a) * 0.42;
	// It is built from the feet up: over the line only sparks, on it the light is brightest.
	float line = mix(span.y + 0.04, span.x - 0.10, made);
	float up = line - UV.y;
	float stands = made >= 1.0 ? 1.0 : smoothstep(0.004, -0.012, up);
	float spark = step(0.80, hash(floor(vec2(UV.x * aspect, UV.y) * 95.0) + floor(TIME * 14.0))) * smoothstep(0.20, 0.0, up) * step(0.0, up);
	float front = made >= 1.0 ? 0.0 : exp(-abs(up) * 70.0);
	vec3 all = shown * here * stands + beam.rgb * halo * stands;
	all += beam.rgb * (spark * 0.8 * close + front * (0.9 * t.a + 0.35 * far));
	float alpha = max(here * stands, max(front * 0.6 * t.a, 0.0));
	COLOR = vec4(all * tone.rgb * tone.a, clamp(alpha, 0.0, 1.0) * tone.a);
}
