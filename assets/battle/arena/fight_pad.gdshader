shader_type spatial;
// Where a titan stands in a town and a gym (FightArena.pad): a low round of fitted stones with an inlaid ring, a little
// mound sunk into the land. (In a field: fight_earth.gdshader.)

#include "res://assets/titans/look/look_space.gdshaderinc"

uniform sampler2D land_noise_map : filter_linear_mipmap, repeat_enable;
uniform vec3 top_colour : source_color = vec3(0.62, 0.45, 0.31);
uniform vec3 rim_colour : source_color = vec3(0.44, 0.31, 0.22);
uniform vec3 inlay : source_color = vec3(0.94, 0.75, 0.2);
uniform float radius = 1.15;
uniform float seed = 0.0;

varying vec2 at;

float soft(vec2 p) {
	return texture(land_noise_map, p / 32.0).r;
}

#include "res://assets/battle/arena/arena_stones.gdshaderinc"

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void vertex() {
	at = VERTEX.xz;
}

void fragment() {
	float r = length(at);
	float a = atan(at.y, at.x);
	vec2 p = at + seed * 7.3;
	float broad = soft(p * 2.1);
	float fine = soft(p * 9.0 + 3.0);
	vec3 c;
	float pixel = max(length(fwidth(at)), 0.0008);
	// A middle round, then two rings of cut stones, then the inlay and the kerb.
	float ring = r < 0.3 * radius ? 0.0 : (r < 0.62 * radius ? 1.0 : (r < 0.86 * radius ? 2.0 : 3.0));
	float from = ring < 0.5 ? 0.0 : (ring < 1.5 ? 0.3 : (ring < 2.5 ? 0.62 : 0.86));
	float to = ring < 0.5 ? 0.3 : (ring < 1.5 ? 0.62 : (ring < 2.5 ? 0.86 : 1.1));
	float count = ring < 0.5 ? 1.0 : (ring < 1.5 ? 8.0 : (ring < 2.5 ? 14.0 : 22.0));
	float turn = (a / TAU + 0.5) * count + ring * 0.37;
	float across = min(fract(turn), 1.0 - fract(turn)) / count * TAU * max(r, 0.05);
	float gap = min(min(r - from * radius, to * radius - r), count < 1.5 ? 1.0 : across);
	float own = hash(vec2(floor(turn), ring * 3.0 + seed));
	vec3 stone = mix(LOOK_IN(top_colour), LOOK_IN(rim_colour), own * 0.55 + (broad - 0.5) * 0.35);
	stone *= 0.9 + 0.2 * fine;
	// Each stone's rim catches light at the top left and sinks into its joint.
	stone *= stone_lip(gap, 0.018, pixel);
	c = mix(LOOK_IN(rim_colour) * 0.45, stone, smoothstep(0.012 - pixel, 0.02 + pixel, gap));
	float line = 1.0 - smoothstep(0.022, 0.022 + pixel, abs(r - 0.86 * radius));
	c = mix(c, LOOK_IN(inlay) * (0.75 + 0.4 * fine), line * (0.82 + 0.18 * step(0.3, fine)));
	c *= mix(1.04, 0.58, smoothstep(0.88 * radius, 1.02 * radius, r));
	ALBEDO = LOOK_OUT(c);
	EMISSION = LOOK_OUT(LOOK_IN(inlay) * line * 0.28);
	ROUGHNESS = 0.95 - line * 0.38;
	SPECULAR = 0.12;
}
