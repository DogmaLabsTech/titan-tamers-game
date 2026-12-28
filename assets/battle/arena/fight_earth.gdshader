shader_type spatial;
// Worn bare earth in a field (FightArena.pad): where the titans stand and between them, the place's own earth as its
// path has it, thinning out into the turf at a soft broken rim, scuffed where paws turn, with a few pebbles.
render_mode blend_mix, depth_draw_never, cull_back;

#include "res://assets/titans/look/look_space.gdshaderinc"

uniform sampler2D land_noise_map : filter_linear_mipmap, repeat_enable;
uniform vec3 top_colour : source_color = vec3(0.62, 0.45, 0.31);
uniform vec3 rim_colour : source_color = vec3(0.44, 0.31, 0.22);
uniform float radius = 1.15;
uniform float seed = 0.0;

varying vec2 at;

float soft(vec2 p) {
	return texture(land_noise_map, p / 32.0).r;
}

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

void vertex() {
	at = VERTEX.xz;
}

vec2 pebbles(vec2 p, float size, float keep) {
	vec2 cell = floor(p / size);
	if (hash(cell + seed) > keep) {
		return vec2(0.0);
	}
	vec2 centre = vec2(0.3) + vec2(hash(cell + 7.1), hash(cell + 3.3)) * 0.4;
	vec2 d = (fract(p / size) - centre) / mix(0.12, 0.26, hash(cell + 1.9));
	return vec2(1.0 - smoothstep(0.75, 1.0, length(d)), clamp(0.5 - dot(d, vec2(0.6)) * 0.5, 0.0, 1.0));
}

void fragment() {
	float r = length(at);
	vec2 p = at + seed * 7.3;
	float broad = soft(p * 1.3);
	float fine = soft(p * 9.0 + 3.0);
	// How far inside its broken rim (m): big bays first, then tufts.
	float inside = radius * 1.08 + (soft(p * 1.5 + 4.0) - 0.5) * 0.8 * min(radius, 1.4) + (soft(p * 6.0) - 0.5) * 0.24 - r;
	vec3 c = mix(LOOK_IN(rim_colour), LOOK_IN(top_colour), clamp(0.35 + broad * 0.7 + (fine - 0.5) * 0.35, 0.0, 1.0));
	// Scuffs: short curved strokes round the middle, where paws and claws have turned.
	float a = atan(at.y, at.x);
	float scuff = soft(vec2(a * 5.0 + r * 1.5, r * 26.0) + seed * 5.0);
	float trodden = 1.0 - smoothstep(0.4, 1.05, r / radius);
	// A warm, dry crown. The rough edge stays cool and damp under the grass.
	c *= mix(vec3(0.7, 0.71, 0.81), vec3(1.15, 1.04, 0.97), smoothstep(0.06, 0.64, inside + (broad - 0.5) * 0.6));
	c *= 1.0 - 0.16 * smoothstep(0.58, 0.78, scuff) * trodden;
	c *= 1.0 + 0.1 * smoothstep(0.62, 0.8, soft(vec2(a * 4.0 - r, r * 21.0 + 7.0))) * trodden;
	vec2 big = pebbles(p, 0.27, 0.1);
	vec2 small = pebbles(p + 0.13, 0.1, 0.16);
	vec3 pebble = mix(LOOK_IN(top_colour), vec3(0.66, 0.62, 0.56), 0.55);
	c = mix(c, pebble * (0.7 + 0.5 * small.y), small.x * 0.5);
	c = mix(c, pebble * (0.46 + 1.02 * big.y), big.x * 0.8);
	ALBEDO = LOOK_OUT(c);
	ALPHA = smoothstep(0.0, 0.3, inside + (fine - 0.5) * 0.22);
	ROUGHNESS = 0.95;
	SPECULAR = 0.12;
}
