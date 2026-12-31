// What rain and snow do to Story Mode's grounds and waters (scripts/story/weather.gd hands `weather_now` to every one
// of them at once, as WaterSky does the sky): the ground soaks dark, paving takes a shine, puddles grow in its low
// spots with the hour's sky and the drops' rings on them, and snow comes to lie. On a dry day a ground asks one
// question of it and goes on. Needs town_noise.gdshaderinc and water_sky.gdshaderinc.

// x how wet the ground is, y how hard it rains, z how much snow lies (0 to 1 each; w is not used).
global uniform vec4 weather_now;

const vec3 SNOW_LIT = vec3(0.93, 0.935, 1.0);
const vec3 SNOW_DEEP = vec3(0.76, 0.81, 0.94);
// How deep in shade soaked earth, stone and grass go.
const float SOAKED_STONE = 0.56;
const float SOAKED_GRASS = 0.74;
// Drops a second on one spot of the rings' grid, and how many places they take in turn: a whole number of drops an hour and
// of rounds, so TIME's restart never shows.
const float RING_RATE = 5040.0 / 3600.0;
const float RING_SPOTS = 60.0;

// How the rings of falling drops tip still water at `p` (its slope along x and z). `px`: how much ground a pixel
// covers (m); far off, where a ring is finer than the pixels, there are none.
vec2 weather_rings(vec2 p, float px, float time) {
	float clear = weather_now.y * (1.0 - smoothstep(0.012, 0.045, px));
	if (clear <= 0.0) {
		return vec2(0.0);
	}
	vec2 slope = vec2(0.0);
	for (int i = 0; i < 2; i++) {
		float size = i == 0 ? 0.62 : 0.4;
		vec2 q = p / size + float(i) * vec2(3.71, 8.13);
		vec2 cell = floor(q);
		float turn = time * RING_RATE + town_hash(cell + float(i) * 17.0);
		float age = fract(turn);
		// Every drop falls on a new spot of its cell, never so near the edge that its ring is cut off.
		vec2 at = fract(q) - 0.32 - 0.36 * town_hash2(cell + mod(floor(turn), RING_SPOTS) * 1.37);
		float r = length(at);
		float reach = 0.03 + 0.28 * sqrt(age);
		float band = 1.0 - smoothstep(0.0, 0.085, abs(r - reach));
		slope += at / max(r, 0.001) * band * sin((r - reach) * 62.0) * (1.0 - age) * (1.0 - age);
	}
	return slope * clear;
}

// The ground `c` at `p` in the weather. `hard`: how much of it is paving (1) rather than grass (0). `height`: the
// paving's tops, or how far up a blade it is (0 to 1). `flat_here`: 1 on level ground, where water stands. Gives the
// colour, and in `pool` how much of the spot is standing water, in `shine` how much of the sky a wet stone gives back.
vec3 weather_on(vec3 c, vec2 p, float hard, float height, float flat_here, inout float pool, out float shine) {
	shine = 0.0;
	if (weather_now.x > 0.0) {
		float wet = weather_now.x;
		// The first drops darken it in spots, then all of it.
		float soaked = smoothstep(0.0, 0.35, wet * 1.35 - 0.35 * town_noise(p * 3.1));
		// The low spots fill first; the stones' tops look out of a shallow one.
		float low = town_soft_noise(p * 0.42 + 17.0) * 0.8 + town_soft_noise(p * 1.3 + 3.0) * 0.2 - height * 0.012;
		float full = mix(0.86, mix(0.68, 0.6, hard), wet * wet);
		float stands = smoothstep(full, full + 0.035, low) * flat_here;
		float rim = smoothstep(full - 0.09, full, low) * flat_here;
		c *= mix(1.0, mix(SOAKED_GRASS, SOAKED_STONE, hard) * mix(1.0, 0.86, rim * hard), soaked);
		c = mix(c, c * vec3(0.55, 0.62, 0.7), stands);
		pool = max(pool, stands);
		shine = soaked * hard * (0.34 + 0.3 * rim) * mix(0.55, 1.0, height);
	}
	if (weather_now.z > 0.0) {
		float drift = town_soft_noise(p * 0.8 + 29.0) * 0.65 + town_soft_noise(p * 2.9 + 5.0) * 0.35;
		// Blades and the stones' tops look out of it for longer than the hollows; feet keep the paving thinner.
		float bare = height * mix(0.42, 0.3, hard) + hard * 0.3;
		float lies = smoothstep(0.0, 0.3, weather_now.z * 1.32 - bare - (1.0 - drift) * 0.62) * mix(1.0, 0.86, hard);
		vec3 snow = mix(SNOW_DEEP, SNOW_LIT, smoothstep(0.25, 0.7, drift + (town_noise(p * 21.0) - 0.5) * 0.16));
		c = mix(c, snow, lies);
	}
	return c;
}

// A ring's lit side, which shows also where the sky it mirrors is one flat grey.
vec3 weather_ring_light(vec2 rings) {
	return water_sky_horizon * 0.5 * max(rings.x * 0.5 - rings.y, 0.0);
}

// The sky a wet ground gives back (water_mirror's answer): in standing water (`pool`) with the drops' `rings` on it,
// and on soaked stone (`shine`), softer. `view` in the world.
vec4 weather_mirror(vec2 p, vec3 view, vec2 rings, float pool, float shine) {
	float water = max(pool, shine);
	vec3 up = normalize(vec3(rings.x * 0.9 * pool, 1.0, rings.y * 0.9 * pool));
	float puff = town_soft_noise(p * 0.4 - view.xz / (abs(view.y) + 0.3) * 2.6 + rings * pool);
	vec4 sky = water_mirror(up, view, puff, 0.0, mix(0.1, 0.3, pool), water);
	sky.rgb += weather_ring_light(rings) * pool;
	return sky;
}
