// Water that mirrors the sky (docs/art-style.md, "Water"): what it gives back is worked out from the sky's own few
// colours, never read off the screen or a picture of the world, so it costs a handful of sums. Everything here is
// linear light in every renderer; the shader that uses it writes with LOOK_OUT. Needs look_space.gdshaderinc.
// Story Mode's waters get the hour's colours from DayCycle (water_sky.gdshaderinc), a fight's creek its own place's sky.

// How much of the sky the water gives back, for `slant`, how squarely the eye looks at it (1 straight down, 0 along
// it): `least` of it from above, nearly all far out. Softer than real water, so the painted bed fades into the sky.
const float MIRROR_LEAST = 0.05;
const float MIRROR_MOST = 0.86;

float look_mirror_share(float slant, float least) {
	float away = 1.0 - clamp(slant, 0.0, 1.0);
	return mix(least, MIRROR_MOST, away * away * away);
}

// The sky `way` looks at: pale at the horizon, deep above, with soft patches of cloud where `puff` (0 to 1) is high.
vec3 look_mirror_sky(vec3 way, float puff, vec3 top, vec3 horizon, vec3 clouds) {
	float low = 1.0 - clamp(way.y, 0.0, 1.0);
	vec3 c = mix(top, horizon, low * low);
	return mix(c, clouds, smoothstep(0.56, 0.74, puff) * 0.5);
}

// The sun (by night the moon) on the water: how much of it `way` meets, in x for the sparkles, on its side only (none with
// the sun behind the eye), and in y for the soft broken path of light under them, which `way` must meet almost straight, brighter in its middle.
vec2 look_mirror_sun(vec3 way, vec3 sun) {
	float near = max(dot(way, sun), 0.0);
	float path = pow(near, 36.0);
	float path2 = path * path;
	return vec2(smoothstep(0.6, 0.95, near), path * 0.8 + path2 * path2 * path2 * 1.6);
}
