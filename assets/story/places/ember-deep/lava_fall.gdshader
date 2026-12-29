shader_type spatial;
render_mode blend_mix, unshaded, cull_disabled, shadows_disabled;
// Lava that runs slowly down the cave's wall into a river (PushCrystals): bright streams between darker ones, ragged at its
// sides. The model's colours say where: red across, green up. It loops with TIME.

#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/story/shaders/water_paint.gdshaderinc"

uniform vec3 hot : source_color = vec3(1.0, 0.7, 0.2);
uniform vec3 flow : source_color = vec3(0.98, 0.26, 0.05);
uniform vec3 dark : source_color = vec3(0.36, 0.06, 0.09);

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = vec2(world_pos.z, world_pos.y);
	float side = 1.0 - abs(COLOR.r * 2.0 - 1.0);
	vec4 a = water_at(vec2(p.x * 1.1, p.y * 0.22), vec2(0.0, 420.0), TIME);
	vec4 b = water_at(vec2(p.x * 1.9 + 1.7, p.y * 0.34), vec2(0.0, 560.0), TIME);
	float edge = side + (a.g - 0.5) * 0.7 + (b.g - 0.5) * 0.3 - smoothstep(0.7, 1.0, COLOR.g) * 0.5;
	if (edge < 0.2) {
		discard;
	}
	float heat = clamp(a.g * 0.75 + b.r * 0.55 + smoothstep(0.2, 0.9, edge) * 0.35 - 0.2, 0.0, 1.0);
	vec3 c = mix(dark, flow, smoothstep(0.1, 0.45, heat));
	c = mix(c, hot, smoothstep(0.55, 0.95, heat));
	ALBEDO = c * mix(0.4, 1.0, smoothstep(0.2, 0.34, edge));
}
