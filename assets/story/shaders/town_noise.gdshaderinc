// Shared helpers for the town's ground, path and hedge shaders: cheap value noise (no textures,
// so nothing extra to load on the iPad) and the slow cloud shade that drifts over the ground.

float town_hash(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

vec2 town_hash2(vec2 p) {
	float h = town_hash(p);
	return vec2(h, town_hash(p + h * 19.19));
}

// Smooth noise between 0 and 1.
float town_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	float a = town_hash(i);
	float b = town_hash(i + vec2(1.0, 0.0));
	float c = town_hash(i + vec2(0.0, 1.0));
	float d = town_hash(i + vec2(1.0, 1.0));
	return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}

// Smooth gradient noise between 0 and 1: rounder blobs than town_noise, without its square cells.
float town_soft_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
	vec2 ga = town_hash2(i) * 2.0 - 1.0;
	vec2 gb = town_hash2(i + vec2(1.0, 0.0)) * 2.0 - 1.0;
	vec2 gc = town_hash2(i + vec2(0.0, 1.0)) * 2.0 - 1.0;
	vec2 gd = town_hash2(i + vec2(1.0, 1.0)) * 2.0 - 1.0;
	float a = dot(ga, f);
	float b = dot(gb, f - vec2(1.0, 0.0));
	float c = dot(gc, f - vec2(0.0, 1.0));
	float d = dot(gd, f - vec2(1.0, 1.0));
	return clamp(mix(mix(a, b, u.x), mix(c, d, u.x), u.y) * 1.4 + 0.5, 0.0, 1.0);
}

// Godot's TIME starts again at 0 every hour (the project's time rollover, 3600 s). Everything that
// moves with time repeats a whole number of times per hour, so the restart never shows as a jump.
// Keep TOWN_LOOP equal to rendering/limits/time/time_rollover_secs (tests/story/test_wild_fixes.gd).
const float TOWN_LOOP = 3600.0;
const float TOWN_TAU = 6.28318531;

// A speed (radians a second) rounded to a whole number of turns an hour.
float town_loop_rate(float speed) {
	return max(round(speed * TOWN_LOOP / TOWN_TAU), 1.0) * TOWN_TAU / TOWN_LOOP;
}

// sin(time * speed + phase), with the speed rounded to a whole number of turns an hour.
float town_wave(float time, float speed, float phase) {
	return sin(time * town_loop_rate(speed) + phase);
}

// One layer of cloud shade, slid `drift` metres.
float town_cloud_layer(vec2 world_xz, vec2 drift) {
	vec2 p = (world_xz + drift) * 0.035;
	float n = town_noise(p) * 0.65 + town_noise(p * 2.3 + 7.1) * 0.35;
	return 1.0 - 0.17 * smoothstep(0.42, 0.78, n);
}

// Seconds the clouds drift before their slide starts over (divides TOWN_LOOP).
const float TOWN_CLOUD_CYCLE = 600.0;

// Big soft cloud shadows drifting over the town (1.0 in the sun, a little darker under a cloud).
// The ground, paths, hedge and tufts use it; houses and props do not, so it stays faint.
// Two layers slide the same way, half a cycle apart; each fades out just as its slide starts
// over, so the drift never jumps (not at the end of a cycle, not when TIME restarts).
float town_cloud_shade(vec2 world_xz, float time) {
	float phase = fract(time / TOWN_CLOUD_CYCLE);
	float other = fract(phase + 0.5);
	vec2 wind = vec2(0.9, 0.35) * TOWN_CLOUD_CYCLE;
	float weight = 1.0 - abs(phase * 2.0 - 1.0);
	float a = town_cloud_layer(world_xz, wind * phase);
	float b = town_cloud_layer(world_xz + vec2(391.0, -152.0), wind * other);
	return mix(b, a, weight);
}

// Gusts running over the grass: broad, wandering bands of light that travel with the wind, 0 between them and 1 on
// a crest. The ground, its tufts and the tall grass all read this one, so a gust crosses them together.
float town_grass_gust(vec2 p, float time) {
	float along = dot(p, vec2(0.92, 0.39));
	float across = dot(p, vec2(-0.39, 0.92));
	float wander = 0.9 * sin(across * 0.31 + along * 0.07) + 0.5 * sin(across * 0.83 - along * 0.21 + 2.0);
	float band = town_wave(time, 0.95, wander - along * 0.36);
	return smoothstep(0.35, 1.0, band) * (0.6 + 0.4 * sin(across * 0.17 + town_wave(time, 0.11, 0.0)));
}
