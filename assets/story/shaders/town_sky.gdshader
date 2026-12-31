shader_type sky;
// Story Mode's sky: a deep top easing to a pale horizon, the game's painted clouds (look_clouds), the sun's (by
// night the moon's) disc and glow, and stars at night. DayCycle (scripts/story/day_cycle.gd) sets the colours for
// the time of day; the defaults are noon's. It reads neither the shader time nor the scene's lights: either would
// make Godot redraw the sky's light every frame as the sun moves; DayCycle hands over the sun as uniforms, once a
// second.
// The picture Godot keeps of the sky to light the shade with (its cubemap pass) is not this sky but the hour's shade
// light by direction: cooler from above, warmer from the sun's side, the ground's soft bounce from below, round the
// hour's ambient colour. So a wall, a roof and the ground each take a shade tone of their own (DayCycle.SKY_SHADE).

uniform vec3 top_color : source_color = vec3(0.09, 0.36, 0.72);
uniform vec3 horizon_color : source_color = vec3(0.56, 0.8, 0.9);
uniform vec3 ground_color : source_color = vec3(0.36, 0.5, 0.3);
uniform vec3 cloud_color : source_color = vec3(1.0, 0.98, 0.95);
// From the ground towards the sun (by night the moon), its colour and strength.
uniform vec3 sun_direction = vec3(0.29, 0.79, 0.54);
uniform vec3 sun_color : source_color = vec3(1.0, 0.92, 0.8);
uniform float sun_energy = 1.35;
// 0 by day, 1 at night: the stars, and the moon's disc instead of the sun's.
uniform float night = 0.0;
// How far the sky is closed over (rain, snow: Weather): 0 the day's own, 1 one low lid of cloud, no sun and no stars.
uniform float overcast = 0.0;
// The hour's ambient light (colour and strength), which the shade light is built round.
uniform vec3 shade_color : source_color = vec3(0.54, 0.69, 0.88);

#include "res://assets/titans/look/look_clouds.gdshaderinc"

float star_hash(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1030));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x);
}

// Small round stars, thinner towards the horizon.
float stars(vec3 d) {
	vec2 p = d.xz / (1.0 + d.y) * 62.0;
	vec2 cell = floor(p);
	float here = star_hash(cell);
	vec2 at = vec2(0.25) + 0.5 * vec2(star_hash(cell + 17.0), star_hash(cell + 41.0));
	float size = mix(0.045, 0.145, star_hash(cell + 5.0));
	float r = length(fract(p) - at) / size;
	float star = 1.0 - smoothstep(0.35, 1.0, r);
	// Only the brightest stars have a soft blue halo.
	star += smoothstep(0.965, 1.0, here) * 0.26 * (1.0 - smoothstep(0.0, 2.5, r));
	return star * step(0.8, here) * smoothstep(0.02, 0.36, d.y);
}

void sky() {
	vec3 d = EYEDIR;
	vec3 sun = normalize(sun_direction);
	if (AT_CUBEMAP_PASS) {
		vec3 up = shade_color * vec3(0.85, 1.02, 1.18);
		vec3 side = shade_color * vec3(1.0, 0.95, 0.9);
		vec3 down = shade_color * vec3(0.81, 0.59, 0.43);
		vec3 c = d.y > 0.0 ? mix(side, up, smoothstep(0.0, 0.7, d.y)) : mix(side, down, smoothstep(0.0, 0.5, -d.y));
		float facing = dot(d.xz, normalize(sun.xz + vec2(1e-4)));
		// None of it while the light is off: at sunrise and sunset it swaps from sun to moon, the other way round.
		facing *= clamp(sun_energy * 2.5, 0.0, 1.0);
		c *= 1.0 + 0.32 * facing * (1.0 - abs(d.y));
		c = mix(c, c * sun_color * 1.25, 0.5 * max(facing, 0.0) * (1.0 - night));
		COLOR = c;
	} else {
		float h = max(d.y, 0.0);
		// Carry the amber horizon higher while the sun is low.
		float amber = max(horizon_color.r - horizon_color.b, 0.0);
		vec3 c = mix(horizon_color, top_color, 1.0 - pow(1.0 - min(h, 1.0), 5.4 - 3.4 * amber));
		c += vec3(0.75, 0.85, 1.0) * stars(d) * smoothstep(0.55, 1.0, night) * 0.9;
		float to_sun = max(dot(d, sun), 0.0);
		float power = min(sun_energy, 1.3);
		c += sun_color * power * (pow(to_sun, 5.0) * 0.12 + pow(to_sun, 40.0) * 0.26) * mix(1.0, 0.45, night);
		c += sun_color * power * mix(3.0 * smoothstep(0.9990, 0.9997, to_sun), 2.2 * smoothstep(0.9982, 0.9986, to_sun), night);
		if (overcast > 0.0) {
			// Heavy soft folds in the lid, paler towards the horizon.
			vec2 at = d.xz / (h + 0.42);
			float fold = cloud_noise(at * 1.9 + 3.0) * 0.6 + cloud_noise(at * 4.7 + 9.0) * 0.4;
			vec3 lid = mix(horizon_color, top_color, smoothstep(0.0, 0.7, h)) * mix(0.8, 1.16, smoothstep(0.25, 0.75, fold));
			c = mix(c, lid, overcast);
		}
		vec3 lit = cloud_color * mix(1.35, 1.0, night);
		vec3 shade = mix(cloud_color, mix(horizon_color, top_color, 0.55), 0.72) * mix(0.76, 0.5, night);
		c = painted_clouds(d, c, sun, lit, mix(shade, lit * 0.62, overcast), mix(0.55, 0.2, overcast));
		COLOR = mix(c, mix(horizon_color, ground_color, smoothstep(0.0, 0.25, -d.y)), 1.0 - smoothstep(-0.02, 0.05, d.y));
	}
}
