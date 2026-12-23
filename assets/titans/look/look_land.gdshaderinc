// The look test's land for the shaders that paint it (docs/art-style.md, "Grass and ground"). The
// land itself is LookLand (scripts/titans/look_land.gd): it works out the heights once, at the start.
// These are its painting helpers, the same sums on the same noise picture (land_noise_map, set by
// LookLand.paint); tests/titans/test_look_test.gd checks the numbers below match LookLand's.
// - field_tint(p): 0 (deep green) to 1 (light, sunny) patches across the field.
// - earth_reach(p): metres from the bare earth (the worn patch under the models and the path off to
//   the back left); 0 or less is on it.
// - water_reach(p): metres from the creek's edge, when the place has one; 0 or less is in it.
// The path and the creek are LookLand.shape's (a fight's stage sets its place's own; the look test's are
// the defaults here and there).
// p is a point on the ground (world x, z), in metres.

const vec2 PATCH_CENTRE = vec2(0.0, 0.2);
const vec2 PATCH_HALF = vec2(2.3, 1.45);
const float PATH_HALF_WIDTH = 0.55;
const float PATH_FROM_Z = -0.6;

// The path: its turn (cosine and sine), its middle line in that turned frame (shift, slope, bend, wave:
// x = shift + slope z + bend sin(wave z)), and how wide half of it is; path_through runs it on both ways,
// else it starts at the worn patch (PATH_FROM_Z) and runs off (-z).
uniform vec2 path_turn = vec2(1.0, 0.0);
uniform vec4 path_line = vec4(-0.5, 0.22, 1.1, 0.16);
uniform float path_half = 0.55;
uniform bool path_through = false;
// The creek, the same way (always through); no creek at half width 0.
uniform vec2 water_turn = vec2(1.0, 0.0);
uniform vec4 water_line = vec4(0.0);
uniform float water_half = 0.0;

uniform sampler2D land_noise_map : filter_linear_mipmap, repeat_enable;

float land_hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

// Soft noise, 0 to 1, one feature per unit of p: read from LookLand's tiling picture (32 units
// across), which is far cheaper than working it out here.
float land_noise(vec2 p) {
	return texture(land_noise_map, p / 32.0).r;
}

// Noise in layers, each turned and shifted, so the picture never shows its tiling.
float land_soft(vec2 p) {
	mat2 turn = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8));
	return land_noise(p) * 0.6 + land_noise(turn * p * 2.03 + 5.2) * 0.3 + land_noise(turn * turn * p * 4.1 + 1.3) * 0.1;
}

// p in a band's turned frame: x across it, y along it.
vec2 band_frame(vec2 p, vec2 turn) {
	return vec2(turn.x * p.x - turn.y * p.y, turn.y * p.x + turn.x * p.y);
}

// Metres from a band's middle line (signed: which side), at q in its frame.
float band_across(vec2 q, vec4 line) {
	return q.x - (line.x + line.y * q.y + line.z * sin(q.y * line.w));
}

float path_reach(vec2 p) {
	vec2 q = band_frame(p, path_turn);
	float edge = abs(band_across(q, path_line)) - path_half;
	// The path starts at the patch and runs off into the distance (-z).
	return path_through ? edge : max(edge, q.y - PATH_FROM_Z);
}

float patch_reach(vec2 p) {
	vec2 q = (p - PATCH_CENTRE) / PATCH_HALF;
	// Roughly the distance from the oval's edge, in metres (exact enough near it).
	return (length(q) - 1.0) * min(PATCH_HALF.x, PATCH_HALF.y);
}

float earth_reach(vec2 p) {
	return min(patch_reach(p), path_reach(p));
}

float water_reach(vec2 p) {
	if (water_half <= 0.0) {
		return 1000.0;
	}
	return abs(band_across(band_frame(p, water_turn), water_line)) - water_half;
}

float field_tint(vec2 p) {
	return smoothstep(0.28, 0.78, land_soft(p * 0.075) * 0.65 + land_soft(p * 0.32 + 3.1) * 0.35);
}
