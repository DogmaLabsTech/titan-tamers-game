// The game's painted clouds (docs/art-style.md, "Light and shadow"), shared by the style's sky (look_sky: the
// fights, the look test) and Story Mode's (town_sky, which follows the time of day): heaped white clouds along the
// horizon, a few floating higher up and a thin high veil. A heap is many round puffs standing side by side, big ones
// behind and small ones before them; each is shaded as the ball it is, a bright warm crown on the sun's side, a body
// that takes the sky's colour and a soft shaded foot that melts into the haze, with a brushy edge from LookLand's
// noise picture (land_noise_map). No time and no light is read here, so Godot works out the sky's light only when a
// setting changes.

// Soft noise, 0 to 1, one feature per unit of p: LookLand's tiling picture (32 units across). Its full size
// everywhere: the way round the horizon starts over behind the camera, where a smaller copy would show a seam.
uniform sampler2D land_noise_map : filter_linear, repeat_enable;

float cloud_noise(vec2 p) {
	return textureLod(land_noise_map, p / 32.0, 0.0).r;
}

vec3 cloud_hash(float n) {
	vec3 p = fract(vec3(n) * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yzx + 33.33);
	return fract((p.xxy + p.yzz) * p.zyx);
}

// A row of puffs seen from the side: `at` is the point (x along the row, one puff a unit; y up from its foot), `count`
// how many puffs go round the whole sky, `fill` (0 to 1) how much of the way round has clouds, `sun` the way to the
// sun in the picture (x along, y up, z towards us), `floating` 1 for a cloud with a soft flat foot of its own (0: it
// stands in the haze). Returns (how much cloud, how much light: 0 foot to 1 crown).
vec2 cloud_row(vec2 at, float count, float fill, float seed, vec3 sun, float floating) {
	if (at.y > 3.6 || at.y < -1.0) {
		return vec2(0.0);
	}
	// The brush: the outline and the shading wobble a little.
	float brush = cloud_noise(at * 2.6 + seed) - 0.5;
	float fine = cloud_noise(at * 6.3 + seed * 1.7) - 0.5;
	at += vec2(brush, fine * 0.3) * 0.16;
	float cell = floor(at.x);
	float most = -1.0;
	vec3 normal = vec3(0.0);
	float weights = 0.0;
	for (float i = -2.0; i <= 2.0; i += 1.0) {
		float n = mod(cell + i + count * 0.5, count);
		vec3 r = cloud_hash(n + seed);
		// Where the way round has a cloud: a slow swell that closes on itself, so whole puffs grow and shrink.
		float way = n / count * 6.28318530718;
		float swell = 0.5 + 0.27 * sin(way * 5.0 + seed) + 0.23 * sin(way * 9.0 + seed * 2.3);
		float grown = smoothstep(1.0 - fill, 1.0 - fill + 0.4, swell);
		if (grown < 0.03) {
			continue;
		}
		float radius = (0.62 + 0.6 * r.x) * (0.4 + 0.6 * grown);
		vec2 centre = vec2(cell + i + 0.5 + (r.y - 0.5) * 0.8, grown * (0.15 + 1.75 * r.z * grown));
		vec2 d = (at - centre) / radius;
		// Down to its foot a puff is a column, so nothing floats loose.
		d.y *= d.y < 0.0 ? mix(0.42, 0.8, floating) : 1.0;
		float s = 1.0 - dot(d, d);
		most = max(most, s);
		if (s > 0.0) {
			float ball = sqrt(s);
			float weight = exp(7.0 * (ball * radius + r.y * 0.5));
			normal += vec3(d, ball) * weight;
			weights += weight;
		}
	}
	if (weights == 0.0) {
		return vec2(0.0);
	}
	normal = normalize(normal / weights + vec3(brush * 0.5, fine * 0.15, 0.0));
	float light = 0.5 + 0.5 * dot(normal, sun);
	// The foot lies in the cloud's own shade.
	light *= mix(0.55, 1.0, smoothstep(-0.3, 1.5, at.y));
	float foot = mix(1.0, smoothstep(-0.12, 0.3, at.y + brush * 0.4), floating);
	return vec2(smoothstep(0.0, 0.16, most + fine * 0.15) * foot, light);
}

// `sky` with a cloud of `row` (cloud_row) over it.
vec3 cloud_over(vec3 sky, vec2 row, float strength, vec3 lit, vec3 shade) {
	// Keep a cool foot under each puff and save the brightest paint for its crown.
	vec3 body = mix(shade, lit, 0.36);
	vec3 c = mix(shade, body, smoothstep(0.16, 0.52, row.y));
	c = mix(c, lit, smoothstep(0.52, 0.88, row.y));
	return mix(sky, c, row.x * strength);
}

// The clouds over the sky colour `sky` in the direction `d` (one metre long), with the sun towards `sun`.
// `share` (0 to 1) is how much of the way round has clouds; `lit` and `shade` their two ends.
vec3 painted_clouds(vec3 d, vec3 sky, vec3 sun, vec3 lit, vec3 shade, float share) {
	float h = d.y;
	if (h <= 0.0) {
		return sky;
	}
	// The high veil: long thin strands, hardly there.
	vec2 far = d.xz / (h + 0.35);
	float veil = cloud_noise(vec2(far.x * 1.1 + far.y * 0.5, far.y * 4.0 - far.x * 1.4) + 11.0) * cloud_noise(far * 0.9 + 4.0);
	// A lighter blue, not cream over blue: that mixes to a grey smear.
	sky = mix(sky, sky * 1.45 + lit * 0.1, smoothstep(0.16, 0.6, veil) * 0.3 * smoothstep(0.12, 0.5, h));
	// The way round (0 to 1) and up (radians), and the sun as each cloud's picture sees it.
	float turn = atan(-d.x, -d.z) / 6.28318530718 + 0.5;
	float up = asin(min(h, 1.0));
	vec2 ring = normalize(d.xz + vec2(1e-5));
	vec2 flat_sun = normalize(sun.xz + vec2(1e-4));
	float side = flat_sun.x * ring.y - flat_sun.y * ring.x;
	vec3 to_sun = normalize(vec3(side * 0.75, 0.75, 0.25 - 0.45 * dot(ring, flat_sun)));
	// Floating heaps, higher up and smaller, only where the picture is not yet pulled apart overhead.
	float high = 1.0 - smoothstep(0.75, 1.0, up);
	if (high > 0.0 && up > 0.3) {
		vec2 row = cloud_row(vec2(turn * 62.0, (up - 0.42) * 11.5), 62.0, share * 0.72, 31.0, to_sun, 1.0);
		sky = cloud_over(sky, row, high * 0.96, lit, shade);
	}
	// The horizon's: big heaps behind, small ones before them, their feet in the haze.
	if (up < 0.62) {
		float haze = smoothstep(0.0, 0.16, up);
		sky = cloud_over(sky, cloud_row(vec2(turn * 44.0, up * 7.0 - 0.1), 44.0, share, 3.0, to_sun, 0.0), haze * 0.95, lit, shade);
		sky = cloud_over(sky, cloud_row(vec2(turn * 90.0, up * 14.3 - 0.1), 90.0, share + 0.12, 57.0, to_sun, 0.0), haze * 0.92, lit, shade);
	}
	return sky;
}
