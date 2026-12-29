// The nightdust on a dark titan (scripts/titans/night_dust.gd): black and purple dust lies all over it, creeping slowly,
// purple grains glitter in it, and its eyes burn red. Read by look_toon.gdshaderinc only with LOOK_DUST
// (look_toon_titan_dust.gdshader), so every other titan draws as before. It works on whatever model and paint a titan has.
// How big the titan is beside Driplet (LookToon.water_size): the drifts of dust grow with it.
uniform float dust_size = 1.0;
uniform vec3 dust_black = vec3(0.004, 0.003, 0.008);
uniform vec3 dust_purple = vec3(0.110, 0.008, 0.210);
uniform vec3 dust_glitter = vec3(0.560, 0.060, 1.000);
uniform vec3 dust_eyes = vec3(0.270, 0.0, 0.008);
// How light an eye's paint must be to start burning and to burn in full, and 1 for eyes that are black all over (or dark
// glasses): those burn all over (NightDust.EYES_FROM, BLACK_EYES).
uniform vec2 dust_eyes_from = vec2(0.02, 0.32);
uniform float dust_eyes_all = 0.0;

float dust_grain(vec2 cell) {
	vec3 p = fract(vec3(cell.xyx) * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

float dust_dot(vec3 cell) {
	cell = fract(cell * vec3(0.1031, 0.1030, 0.0973));
	cell += dot(cell, cell.yxz + 33.33);
	return fract((cell.x + cell.y) * cell.z);
}

float dust_smoke(vec3 p) {
	vec3 cell = floor(p);
	vec3 f = p - cell;
	f = f * f * (3.0 - 2.0 * f);
	vec4 low = vec4(dust_dot(cell), dust_dot(cell + vec3(1.0, 0.0, 0.0)), dust_dot(cell + vec3(0.0, 1.0, 0.0)), dust_dot(cell + vec3(1.0, 1.0, 0.0)));
	vec4 high = vec4(dust_dot(cell + vec3(0.0, 0.0, 1.0)), dust_dot(cell + vec3(1.0, 0.0, 1.0)), dust_dot(cell + vec3(0.0, 1.0, 1.0)), dust_dot(cell + vec3(1.0)));
	vec4 mid = mix(low, high, f.z);
	return mix(mix(mid.x, mid.y, f.x), mix(mid.z, mid.w, f.x), f.y);
}

// Specks of every size with soft round edges: the dust's own grain, on the titan's skin (its UV), so it stays where it lies.
float dust_specks(vec2 at) {
	vec2 cell = floor(at);
	vec2 f = at - cell;
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(dust_grain(cell), dust_grain(cell + vec2(1.0, 0.0)), f.x),
		mix(dust_grain(cell + vec2(0.0, 1.0)), dust_grain(cell + vec2(1.0)), f.x), f.y);
}

float dust_light(vec3 c) {
	return dot(c, vec3(0.3, 0.55, 0.15));
}

// How thick the purple dust lies at `at` (the model's own space): 0 the black, 1 a drift of purple. The drifts creep over
// the body like smoke, so nobody sees them slide on a leg that moves; their edges are grains, not a line.
float dust_drift(vec3 at, vec2 uv, float up, float time) {
	vec3 p = at / dust_size * 5.5;
	p += 0.6 * vec3(sin(time * 0.31 + p.y), sin(time * 0.23 + p.z) - time * 0.12, sin(time * 0.27 + p.x));
	float thick = dust_smoke(p) * 0.62 + dust_smoke(p * 2.7 + 7.0) * 0.38;
	vec2 cells = uv * 460.0;
	float wide = length(fwidth(cells));
	thick += (dust_specks(cells) - 0.5) * 0.40 * (1.0 - smoothstep(0.35, 0.9, wide)) + (up - 0.5) * 0.12;
	thick += (dust_specks(cells * 2.7 + 31.0) - 0.5) * 0.42 * (1.0 - smoothstep(0.14, 0.36, wide));  // finer, once it is near
	return smoothstep(0.52, 0.62, thick);
}

// The titan's paint under the dust: its own light and dark parts still show, so it stays that titan.
vec3 dust_paint(vec3 paint, float drift) {
	float own = pow(clamp(dust_light(paint), 0.0, 1.0), 0.6);
	vec3 black = mix(dust_black, dust_purple * vec3(0.05, 0.20, 0.06), own);
	vec3 purple = dust_purple * mix(0.55, 1.15, own);
	return mix(black, purple, drift);
}

// The grains that catch the light: a few of them at a time, each coming and going by itself.
vec3 dust_glow(vec2 uv, float drift, float outline, float up, float time) {
	vec2 cells = uv * 230.0;
	vec2 cell = floor(cells);
	float which = dust_grain(cell + 17.0);
	float near = 1.0 - smoothstep(0.5, 1.3, length(fwidth(cells)));
	float round_one = 1.0 - smoothstep(0.18, 0.46, length(cells - cell - 0.5));
	float lit = pow(0.5 + 0.5 * sin(time * (1.1 + 2.3 * dust_grain(cell + 5.0)) + which * 700.0), 6.0);
	vec3 out_glow = dust_glitter * step(0.955, which) * round_one * lit * near * 1.5;
	// A veil of it round the outline: a black titan still stands out from the night behind it.
	float veil = outline * outline * outline;
	return out_glow + dust_glitter * veil * (0.10 + 0.32 * up) * (0.75 + 0.5 * drift);
}

// Red eyes: the paint's light parts burn, its dark ones (the pupil, the line round it) stay black.
vec3 dust_eye(vec3 paint) {
	float own = smoothstep(dust_eyes_from.x, dust_eyes_from.y, max(paint.r, max(paint.g, paint.b)));
	return mix(dust_eyes * own, dust_eyes + vec3(0.45, 0.10, 0.10) * own, dust_eyes_all);
}

// How brightly they burn: they smoulder, swelling slowly (once in two seconds) and never blinking.
float dust_eye_light(float time) {
	return 0.62 + 0.27 * sin(time * 3.1);
}

// A glow that was the titan's own (lava, sparks, a cold mouth) burns purple.
vec3 dust_burn(vec3 light) {
	float own = max(light.r, max(light.g, light.b));
	own *= smoothstep(0.25, 0.75, own);  // a glow that only lit the fur a little is gone under the dust
	return mix(dust_glitter, vec3(0.80, 0.40, 1.0), smoothstep(0.8, 1.8, own)) * own * 0.62;
}

// A painted flame (`v` along it, 1 at its root): black where it grows out of the fur, purple in the middle, hot at the points' edge.
vec3 dust_fire(vec3 paint, float v) {
	float own = dust_light(paint);
	return mix(vec3(0.05, 0.002, 0.14), vec3(0.34, 0.02, 0.72), smoothstep(0.2, 0.75, own) * (0.35 + 0.65 * v)) * mix(0.55, 1.0, smoothstep(0.0, 0.5, 1.0 - v));
}
