shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// A slow river of lava across the cave (PushCrystals): bright seams between dark plates that drift along it, a black crust
// at its banks. Cold runs out from its crystal's seat: behind it the river is blue-grey stone in many-sided plates with
// frost in their cracks. Every motion loops with TIME.

#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/story/shaders/water_paint.gdshaderinc"

uniform vec3 hot : source_color = vec3(1.0, 0.72, 0.2);
uniform vec3 flow : source_color = vec3(1.0, 0.27, 0.05);
uniform vec3 plate : source_color = vec3(0.32, 0.05, 0.08);
uniform vec3 crust : source_color = vec3(0.1, 0.05, 0.11);
uniform vec3 stone : source_color = vec3(0.24, 0.27, 0.42);
uniform vec3 frost : source_color = vec3(0.5, 0.95, 1.0);
// The river's middle (z in the world), half its width (m), and the way it runs (1: east).
uniform float middle = 0.0;
uniform float wide = 1.5;
uniform float side = 1.0;
// Where the cold starts (x in the world) and how far it has run (m).
uniform float cold_from = 0.0;
uniform float cold = 0.0;

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

// Many-sided plates: how far to the nearest crack, and the plate's own number.
vec2 plates(vec2 p) {
	vec2 cell = floor(p);
	float near = 9.0;
	float next = 9.0;
	float own = 0.0;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 c = cell + vec2(float(x), float(y));
			vec2 to = c + 0.18 + 0.64 * town_hash2(c) - p;
			float d = dot(to, to);
			if (d < near) {
				next = near;
				near = d;
				own = town_hash(c + 3.7);
			} else if (d < next) {
				next = d;
			}
		}
	}
	return vec2(sqrt(next) - sqrt(near), own);
}

void fragment() {
	vec2 p = world_pos.xz;
	float bend = 0.32 * sin(p.x * 0.42 + middle) + 0.16 * sin(p.x * 1.13 + 2.0);
	float ragged = (town_noise(p * 2.3) - 0.5) * 0.4;
	float in_by = wide - abs(p.y - middle - bend) + ragged;
	// Hot: the plates ride the flow, faster in its middle.
	vec4 a = water_at(p * 0.8, vec2(-side * 150.0, 0.0), TIME);
	vec4 b = water_at(p.yx * 0.55 + (a.g - 0.5) * 0.5, vec2(0.0, -side * 110.0), TIME);
	float seam = smoothstep(0.12, 0.6, a.r * 0.8 + b.r * 0.7);
	float heat = clamp(seam * 0.95 + smoothstep(0.0, 1.2, in_by) * 0.35 + (b.g - 0.5) * 0.7, 0.0, 1.0);
	vec3 lava = mix(plate, flow, smoothstep(0.12, 0.5, heat));
	lava = mix(lava, hot, smoothstep(0.55, 1.0, heat));
	// Cold: stone.
	vec2 tile = plates(p * 0.95);
	float crack = 1.0 - smoothstep(0.03, 0.11, tile.x);
	vec3 firm = stone * (0.78 + 0.5 * tile.y) * (0.9 + 0.2 * town_noise(p * 5.0));
	float edge = cold - abs(p.x - cold_from) + (town_noise(p * 1.4) - 0.5) * 1.6;
	float is_cold = step(0.01, cold) * smoothstep(-0.5, 0.35, edge);
	float front = step(0.01, cold) * exp(-edge * edge * 0.9);
	float rim = smoothstep(0.32, 0.02, in_by);
	vec3 c = mix(lava, firm, is_cold);
	c = mix(c, mix(crust, stone * 0.55, is_cold), rim * 0.94);
	vec3 shine = lava * (0.95 + 0.35 * heat) * (1.0 - rim) * (1.0 - is_cold);
	shine += frost * crack * is_cold * (1.0 - rim) * 0.55;
	shine += frost * front * 0.8 * smoothstep(0.0, 0.3, in_by);
	ALBEDO = c * mix(0.35, 1.0, max(is_cold, rim));
	EMISSION = shine;
	ROUGHNESS = 0.85;
	SPECULAR = 0.2;
	// The banks: a crust that thins out over the ground.
	ALPHA = smoothstep(-0.55, -0.12, in_by + (town_noise(p * 4.0) - 0.5) * 0.25);
}
