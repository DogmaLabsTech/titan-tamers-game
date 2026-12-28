shader_type spatial;
// The wild area's tall grass, drawn many clumps at once (MultiMesh).
// It sways like the town's tufts and bends away from the tamer: within bend_radius of the tamer's
// feet a blade's top is pushed outwards and down, the closer the more. TallGrass
// (scripts/story/tall_grass.gd) sets tamer_position every frame and mirrors the bend in bend_at(),
// so the tests can read it. Vertex colour alpha is how far up the blade a point is.
render_mode cull_disabled;

#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/titans/look/look_space.gdshaderinc"

uniform vec3 tamer_position = vec3(0.0, -100.0, 0.0);
uniform float bend_radius = 1.1;
uniform float bend_strength = 0.55;
uniform float sway = 0.09;

varying vec3 tint;
varying vec3 world_root;

void vertex() {
	world_root = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float height = COLOR.a;
	float wave = town_wave(TIME, 1.4, world_root.x * 0.3 + world_root.z * 0.2) + 0.35 * town_wave(TIME, 2.7, world_root.x * 1.1);
	vec2 away = world_root.xz - tamer_position.xz;
	float near = 1.0 - smoothstep(0.0, bend_radius, length(away));
	near *= 1.0 - smoothstep(0.5, 1.5, abs(world_root.y - tamer_position.y));
	vec2 push = normalize(away + vec2(0.0001, 0.0)) * near * bend_strength * height * height;
	float gust = town_grass_gust(world_root.xz, TIME);
	float lean = (wave * 0.75 + gust * 1.6) * sway * height * height;
	vec3 offset = vec3(push.x + lean, -near * 0.35 * height - gust * 0.05 * height * height, push.y + lean * 0.5);
	VERTEX += inverse(mat3(MODEL_MATRIX)) * offset;
	// A gust's crest silvers the tips; between, the field lies in slow swathes of deeper and lighter green.
	float swathe = 0.5 + 0.5 * sin(world_root.x * 0.9 + 1.2 * sin(world_root.z * 0.7)) * cos(world_root.z * 0.8 + 0.6);
	tint = COLOR.rgb * INSTANCE_CUSTOM.rgb * mix(vec3(0.8, 0.88, 0.86), vec3(1.12, 1.06, 1.0), swathe);
	tint *= mix(vec3(0.4, 0.64, 1.04), vec3(1.02, 1.04, 1.0), height * height);
	tint *= 1.0 + vec3(0.46, 0.32, 0.12) * gust * height;
}

void fragment() {
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	// The vertex colours are linear.
	ALBEDO = LOOK_OUT(tint * town_cloud_shade(world_root.xz, TIME));
	ROUGHNESS = 0.9;
	SPECULAR = 0.15;
}
