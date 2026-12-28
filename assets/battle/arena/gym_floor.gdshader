shader_type spatial;
// The floor of a gym's own arena (FightArena, on the square's disc before the gym's door): five made floors in the
// gym's colours, each with its own border (0 garden: cream flags with clover between; 1 tide: glazed river mosaic with
// a plank walk; 2 ember: riveted iron plates over glowing seams; 3 gale: asphalt with a checker border; 4 star: dark
// slate with inlaid gold stars). Joints widen to a pixel and then fade, so nothing shimmers at the far side.
#include "res://assets/titans/look/look_space.gdshaderinc"
#include "res://assets/battle/arena/arena_signs.gdshaderinc"
uniform sampler2D land_noise_map : filter_linear_mipmap, repeat_enable;

// (The stones and leaves use it.)
float soft(vec2 p) {
	return texture(land_noise_map, p / 32.0).r;
}

#include "res://assets/battle/arena/arena_stones.gdshaderinc"

uniform int kind = 0;
uniform vec3 base_one : source_color = vec3(0.86, 0.8, 0.68);
uniform vec3 base_two : source_color = vec3(0.76, 0.69, 0.57);
uniform vec3 joint : source_color = vec3(0.36, 0.52, 0.24);
uniform vec3 band : source_color = vec3(0.3, 0.5, 0.28);
uniform vec3 trim : source_color = vec3(0.95, 0.9, 0.78);
uniform vec3 seam_glow : source_color = vec3(0.0);
uniform float radius = 7.5;

varying vec2 ground;

const float BAND_FROM = 5.55;
const float BAND_TO = 6.75;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void vertex() {
	ground = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

// Stones laid in rings `deep` m deep and about `wide` m long: .x metres to the stone's edge, .y its own number,
// .z how far up its ring (0 to 1).
vec3 ring_stones(float r, float a, float deep, float wide) {
	float row = floor(r / deep);
	float count = max(floor(TAU * (row + 0.5) * deep / wide), 3.0);
	float turn = (a / TAU + 0.5) * count + hash(vec2(row, 5.0));
	float side = min(fract(turn), 1.0 - fract(turn)) / count * TAU * r;
	float up = fract(r / deep);
	return vec3(min(side, min(up, 1.0 - up) * deep), hash(vec2(mod(floor(turn), count), row)), up);
}

void fragment() {
	float pixel = max(length(fwidth(ground)) * 0.6, 0.0006);
	float r = length(ground);
	float a = atan(ground.y, ground.x);
	float broad = soft(ground * 0.9);
	float mid = soft(ground * 3.1 + 4.0);
	float fine = soft(ground * 13.0 + 9.0) * (1.0 - smoothstep(0.02, 0.07, pixel)) + 0.5 * smoothstep(0.02, 0.07, pixel);
	vec3 c;
	float heat = 0.0;
	float gloss = 0.0;
	// The field of the floor.
	if (kind == 1) {
		vec2 tile = fitted_stones(ground, 0.52);
		c = mix(LOOK_IN(base_one), LOOK_IN(base_two), smoothstep(0.25, 0.85, tile.y));
		c = mix(c, LOOK_IN(trim), step(0.92, tile.y) * 0.35);
		c *= 0.86 + 0.24 * mid + 0.12 * smoothstep(0.02, 0.12, tile.x);
		c = mix(mix(LOOK_IN(joint), c, 0.8), mix(LOOK_IN(joint), c, smoothstep(0.02 - pixel, 0.035 + pixel, tile.x)), 1.0 - smoothstep(0.05, 0.14, pixel));
		c *= stone_lip(tile.x, 0.028, pixel);
		gloss = 0.65;
	} else if (kind == 2) {
		vec3 plate = ring_stones(r + 0.35, a, 1.02, 1.5);
		c = mix(LOOK_IN(base_one), LOOK_IN(base_two), plate.y * 0.7 + mid * 0.3) * (0.85 + 0.22 * fine);
		// Scorched towards the seams, rubbed bright in the middle of each plate.
		c *= mix(0.74, 1.12, smoothstep(0.03, 0.3, plate.x + (mid - 0.5) * 0.1));
		float open = 1.0 - smoothstep(0.022 - pixel, 0.022 + pixel, plate.x);
		c *= mix(1.0, 1.35, smoothstep(0.07, 0.045, plate.x) * (1.0 - open));
		c = mix(c, LOOK_IN(joint), open);
		heat = open * (0.45 + 0.55 * soft(ground * 0.5 + TIME * 0.06)) * (0.8 + 0.2 * sin(TIME * 1.3 + a * 3.0));
		gloss = 0.25;
	} else if (kind == 3) {
		vec2 face_of = asphalt(ground, pixel);
		c = LOOK_IN(base_one) * (0.86 + 0.24 * broad + 0.12 * (mid - 0.5)) * face_of.x * mix(1.0, 0.55, face_of.y);
		float rubber = smoothstep(0.35, 0.0, abs(r - 4.75 - 0.25 * sin(a * 2.0))) * smoothstep(0.35, 0.7, soft(vec2(a * 9.0, r * 5.0)));
		c *= 1.0 - 0.35 * rubber;
		float lane = min(abs(r - 5.3), abs(r - 5.1));
		c = mix(c, LOOK_IN(band), (1.0 - smoothstep(0.03, 0.03 + pixel, lane)) * (0.65 + 0.35 * smoothstep(0.3, 0.5, mid)));
	} else if (kind == 4) {
		vec3 slab = ring_stones(r + 0.2, a, 0.95, 1.25);
		c = mix(LOOK_IN(base_one), LOOK_IN(base_two), slab.y * 0.6 + broad * 0.4) * (0.86 + 0.24 * mid);
		c = mix(c, LOOK_IN(joint), 1.0 - smoothstep(0.012 - pixel, 0.018 + pixel, slab.x));
		// Gold stars let into some of the slabs, small sparks into others.
		vec2 g = ground / 1.15;
		vec2 cell = floor(g);
		float pick = hash(cell + 2.0);
		vec2 m = (fract(g) - 0.5 - (vec2(hash(cell), hash(cell + 9.0)) - 0.5) * 0.4) * 1.15;
		float size = mix(0.05, 0.13, hash(cell + 4.0));
		float shape = sign_shape(4, m / size);
		c = mix(c, LOOK_IN(trim), (1.0 - smoothstep(-0.05, 0.05 + pixel / size, shape)) * step(pick, 0.5));
		heat = (1.0 - smoothstep(0.0, 0.5 + pixel / size, shape)) * step(pick, 0.5) * (0.35 + 0.65 * pow(0.5 + 0.5 * sin(TIME * 0.9 + pick * 40.0), 3.0)) * 0.5;
		c *= stone_lip(slab.x, 0.018, pixel);
		gloss = 0.55;
	} else {
		vec3 flag = ring_stones(r + 0.3, a, 0.86, 1.15);
		c = mix(LOOK_IN(base_one), LOOK_IN(base_two), flag.y * 0.75 + mid * 0.25) * (0.88 + 0.2 * mid);
		// The clover creeps in here and has been trodden back there.
		float ragged = flag.x + (soft(ground * 3.7 + 2.0) - 0.5) * 0.1 + (soft(ground * 11.0) - 0.5) * 0.045 + (broad - 0.5) * 0.07;
		vec3 clover = LOOK_IN(joint) * (0.7 + 0.6 * fine);
		c = mix(clover, c, smoothstep(0.035 - pixel, 0.055 + pixel, ragged));
		c *= mix(0.81, 1.0, smoothstep(0.05, 0.14, ragged)) * stone_lip(flag.x, 0.05, pixel);
	}
	// The border: the gym's sign, over and over, between two lines.
	float in_band = smoothstep(BAND_FROM - pixel, BAND_FROM + pixel, r) * (1.0 - smoothstep(BAND_TO - pixel, BAND_TO + pixel, r));
	if (in_band > 0.0) {
		vec3 b = LOOK_IN(band) * (0.84 + 0.26 * mid);
		float middle = (BAND_FROM + BAND_TO) * 0.5;
		if (kind == 3) {
			float across = floor((r - BAND_FROM) / (BAND_TO - BAND_FROM) * 3.0);
			float along = floor((a / TAU + 0.5) * 96.0);
			b = mix(LOOK_IN(trim), vec3(0.05, 0.05, 0.07), mod(across + along, 2.0)) * (0.85 + 0.2 * mid);
		} else {
			float count = 30.0;
			float turn = (a / TAU + 0.5) * count;
			vec2 m = vec2((fract(turn) - 0.5) / count * TAU * r, middle - r);
			float shape = sign_shape(kind, m / 0.36);
			float edge = pixel / 0.36;
			b = mix(b, LOOK_IN(trim) * (0.88 + 0.2 * fine), 1.0 - smoothstep(-edge, edge, shape));
		}
		float line = min(r - BAND_FROM, BAND_TO - r);
		b = mix(LOOK_IN(trim) * 0.92, b, smoothstep(0.06 - pixel, 0.06 + pixel, line));
		c = mix(c, b, in_band);
		heat *= 1.0 - in_band;
	}
	// The kerb, cut in blocks.
	float border = smoothstep(radius - 0.42 - pixel, radius - 0.42 + pixel, r);
	float along = (a / TAU + 0.5) * 52.0;
	float cut = min(fract(along), 1.0 - fract(along)) * TAU * radius / 52.0;
	vec3 kerb = mix(LOOK_IN(base_two), LOOK_IN(trim), 0.35 + 0.35 * hash(vec2(floor(along), 2.0))) * (0.85 + 0.2 * mid);
	kerb = mix(kerb * 0.5, kerb, smoothstep(0.02 - pixel, 0.03 + pixel, min(cut, abs(r - radius + 0.42))));
	c = mix(c, kerb, border);
	heat *= 1.0 - border;
	// Worn paler where the titans have fought, dusty towards the kerb.
	c *= (0.83 + 0.3 * broad) * mix(vec3(1.12, 1.06, 1.0), vec3(0.6, 0.68, 0.82), smoothstep(1.8, radius, r));
	// A little deeper towards the one who looks, so the eye rests on the titans.
	c *= mix(1.0, 0.82, smoothstep(2.0, 6.5, ground.y));
	ALBEDO = LOOK_OUT(c);
	EMISSION = LOOK_OUT(LOOK_IN(seam_glow) * heat);
	ROUGHNESS = mix(0.95, 0.62, gloss);
	SPECULAR = mix(0.12, 0.4, gloss);
}
