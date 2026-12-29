shader_type spatial;
render_mode cull_disabled, shadows_disabled, ambient_light_disabled, specular_disabled;
// The storm round Thunder Shelf (StormClouds): the sea of cloud below (a flat grid: `sea`), heaped into slow billows, and
// the banks that stand round it. Both are painted, not lit: plum in the folds, lilac on the heads, a warm rim where the
// low sun finds them, and now and then lightning glows softly from inside (`flash`, 0 to 1, at `flash_at`). Every
// motion loops with TIME (whole turns an hour).

#include "res://assets/story/shaders/town_noise.gdshaderinc"

uniform bool sea = false;
uniform vec3 fold : source_color = vec3(0.13, 0.1, 0.25);
uniform vec3 body : source_color = vec3(0.33, 0.27, 0.5);
uniform vec3 head : source_color = vec3(0.68, 0.6, 0.82);
uniform vec3 warm : source_color = vec3(1.0, 0.66, 0.4);
uniform vec3 spark : source_color = vec3(1.0, 0.93, 0.66);
uniform vec3 far_colour : source_color = vec3(0.5, 0.42, 0.66);
// The way to the low sun, and the middle of the place (x, z).
uniform vec3 sun_way = vec3(-0.5, 0.25, -0.83);
uniform vec2 middle = vec2(0.0);
uniform float flash = 0.0;
uniform vec3 flash_at = vec3(0.0);

varying vec3 world_pos;
varying vec3 world_normal;
varying float high;

float billow(vec2 p, float t) {
	vec2 drift = vec2(town_wave(t, 0.021, 0.0), town_wave(t, 0.017, 1.3)) * 3.0;
	float a = town_soft_noise(p * 0.11 + drift * 0.12);
	float b = town_soft_noise(p * 0.27 - drift * 0.2 + a);
	return abs(a * 2.0 - 1.0) * 0.55 + abs(b * 2.0 - 1.0) * 0.45;
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	if (sea) {
		high = 1.0 - billow(world_pos.xz, TIME);
		float e = 0.9;
		float hx = 1.0 - billow(world_pos.xz + vec2(e, 0.0), TIME);
		float hz = 1.0 - billow(world_pos.xz + vec2(0.0, e), TIME);
		world_normal = normalize(vec3((high - hx) * 2.6, e, (high - hz) * 2.6));
		VERTEX.y += high * high * 2.9;
		world_pos.y += high * high * 2.9;
	} else {
		float own = MODEL_MATRIX[3].x * 0.7 + MODEL_MATRIX[3].z * 0.4;
		float breath = town_wave(TIME, 0.35, own + VERTEX.x * 0.8 + VERTEX.y * 0.6) * 0.12;
		VERTEX += NORMAL * breath;
		high = clamp((VERTEX.y + 1.4) / 6.2, 0.0, 1.0);
	}
}

void fragment() {
	vec3 n = normalize(world_normal);
	float grain = town_soft_noise(world_pos.xz * 0.55 + world_pos.y * 0.7) * 0.5 + town_soft_noise(world_pos.zy * 1.1 + world_pos.x * 0.3) * 0.5;
	float lift = sea ? clamp(n.y * 0.3 + high * 0.62 + (grain - 0.5) * 0.2, 0.0, 1.0) : clamp(n.y * 0.36 + 0.12 + high * 0.55 + (grain - 0.5) * 0.12, 0.0, 1.0);
	// Painted in soft steps, as brush strokes lie over each other.
	float steps = lift * 4.0;
	lift = mix(lift, (floor(steps) + smoothstep(0.2, 0.8, fract(steps))) / 4.0, 0.6);
	vec3 c = mix(fold, body, smoothstep(0.08, 0.5, lift));
	c = mix(c, head, smoothstep(0.5, 1.0, lift));
	float sun = pow(clamp(dot(n, normalize(sun_way)) * 0.6 + 0.4, 0.0, 1.0), 3.0);
	c = mix(c, warm, sun * smoothstep(0.35, 0.9, lift) * 0.55);
	if (!sea) {
		// Light comes through a cloud's thin edges: they never end in a hard line.
		float rim = pow(1.0 - clamp(dot(normalize(NORMAL), VIEW), 0.0, 1.0), 2.2);
		c = mix(c, mix(head, warm, 0.25), rim * (0.25 + 0.6 * high));
	}
	float away = length(world_pos.xz - middle);
	c = mix(c, far_colour, smoothstep(34.0, 78.0, away) * 0.8);
	float near = exp(-pow(length(world_pos - flash_at) / 13.0, 2.0));
	c += spark * flash * near * (0.35 + 0.75 * (1.0 - lift));
	ALBEDO = vec3(0.0);
	EMISSION = c;
	ROUGHNESS = 1.0;
}
