shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled, ambient_light_disabled;
// The sky round the Star Garden (StarSky), above and below: deep blue, a river of coloured dust across it, and stars of
// three sizes, some of them twinkling. Everything hangs on the direction from the dome's middle.

#include "res://assets/story/shaders/town_noise.gdshaderinc"

uniform vec3 top : source_color = vec3(0.025, 0.03, 0.12);
uniform vec3 middle : source_color = vec3(0.09, 0.07, 0.27);
uniform vec3 low : source_color = vec3(0.03, 0.09, 0.22);
uniform vec3 dust_a : source_color = vec3(0.85, 0.32, 0.72);
uniform vec3 dust_b : source_color = vec3(0.2, 0.55, 0.95);
uniform vec3 dust_c : source_color = vec3(1.0, 0.7, 0.45);

varying vec3 way;

void vertex() {
	way = VERTEX;
}

float hash3(vec3 p) {
	return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453);
}

float noise3(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash3(i), hash3(i + vec3(1, 0, 0)), f.x), mix(hash3(i + vec3(0, 1, 0)), hash3(i + vec3(1, 1, 0)), f.x), f.y),
			mix(mix(hash3(i + vec3(0, 0, 1)), hash3(i + vec3(1, 0, 1)), f.x), mix(hash3(i + vec3(0, 1, 1)), hash3(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

float cloud(vec3 p) {
	return noise3(p) * 0.5 + noise3(p * 2.1 + 7.0) * 0.28 + noise3(p * 4.3 + 3.0) * 0.15 + noise3(p * 8.7) * 0.07;
}

// One star to a cell of a grid in the direction's space: size, how many cells have one.
float stars(vec3 d, float grid, float size, float share, out float own) {
	vec3 p = d * grid;
	vec3 cell = floor(p);
	own = hash3(cell + 1.7);
	vec3 at = cell + 0.25 + 0.5 * vec3(hash3(cell), hash3(cell + 5.3), hash3(cell + 11.9));
	vec3 toward = normalize(at);
	float off = length(d - toward) * grid;
	return smoothstep(size, size * 0.25, off) * step(1.0 - share, own);
}

void fragment() {
	vec3 d = normalize(way);
	float up = d.y;
	vec3 c = mix(middle, top, smoothstep(0.05, 0.8, up));
	c = mix(c, low, smoothstep(0.0, -0.7, up));
	// The river of dust: a band round the sky, leaning.
	vec3 lean = normalize(vec3(0.55, 0.62, 0.42));
	float n = cloud(d * 3.1);
	float band = exp(-pow((dot(d, lean) + (n - 0.5) * 0.42) * 2.7, 2.0));
	float fine = cloud(d * 6.3 + 4.0);
	float veil = band * smoothstep(0.32, 0.78, fine * 0.6 + n * 0.5);
	vec3 dust = mix(dust_b, dust_a, smoothstep(0.35, 0.65, cloud(d * 2.3 + 9.0)));
	dust = mix(dust, dust_c, smoothstep(0.62, 0.9, band * fine * 1.5) * 0.7);
	c += dust * (veil * 0.62 + band * 0.1);
	c += dust_b * 0.16 * smoothstep(0.5, 0.8, cloud(d * 2.0 + 20.0));
	float own;
	float s = stars(d, 95.0, 0.16, 0.16 + 0.2 * band, own);
	c += vec3(0.8, 0.86, 1.0) * s * (0.35 + 0.5 * own);
	s = stars(d, 42.0, 0.11, 0.12, own);
	c += mix(vec3(0.75, 0.88, 1.0), vec3(1.0, 0.85, 0.7), fract(own * 31.0)) * s * (0.8 + 0.35 * town_wave(TIME, 1.7, own * 90.0));
	s = stars(d, 17.0, 0.075, 0.1, own);
	c += mix(vec3(0.85, 0.94, 1.0), vec3(1.0, 0.8, 0.9), fract(own * 57.0)) * s * (1.3 + 0.4 * town_wave(TIME, 1.2, own * 70.0));
	ALBEDO = c;
}
