// The field's wind, shared by the grass (look_grass.gdshader) and the flowers
// (look_flowers.gdshader), so blades and flowers bend together: gusts roll across the field in
// waves on a broad slow swell, plus each plant's own quick flutter. Every wind speed is a whole
// number of turns an hour, so the hourly restart of TIME never jumps.

// How far a tip bends (m) in a gust, and in the quick flutter.
uniform float gust = 0.11;
uniform float flutter = 0.018;
// The way the wind blows over the ground (x, z), one metre long.
uniform vec2 wind_way = vec2(0.94, 0.342);

const float HOUR_TURN = 6.28318530718 / 3600.0;

// How strong the gust is over a plant rooted at `root` (world x, z): about 0 to 1.15.
float wind_wave(vec2 root, float time) {
	float along = dot(root, wind_way);
	// A rolling gust (narrow, quick) riding on a broad slow swell.
	float swell = 0.5 + 0.5 * sin(along * 0.23 + root.y * 0.12 - time * HOUR_TURN * 900.0);
	float crest = 0.5 + 0.5 * sin(along * 0.6 - time * HOUR_TURN * 1800.0);
	return crest * crest * crest * 0.7 + swell * swell * 0.45;
}

// How far (world metres) a plant's tip moves in the wind `wave`, with its own flutter `phase`
// (radians); multiply by how bent a point is (0 at the root).
vec3 wind_sway(float wave, float phase, float time) {
	float quick = sin(time * HOUR_TURN * 5400.0 + phase);
	vec3 sway = vec3(wind_way.x, 0.0, wind_way.y) * (wave * gust + 0.015) + vec3(quick * flutter, 0.0, quick * flutter * 0.5);
	// A bending tip also dips.
	sway.y -= length(sway) * 0.45;
	return sway;
}

// The sway turned from the world into a plant's own space (turned and evenly scaled only).
vec3 wind_local(vec3 world, mat4 model) {
	mat3 turn_scale = mat3(model);
	float size = length(turn_scale[0]);
	return transpose(turn_scale) / (size * size) * world;
}
