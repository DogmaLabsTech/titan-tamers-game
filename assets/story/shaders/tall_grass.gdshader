shader_type spatial;
// The wild area's tall grass, drawn many clumps at once (MultiMesh).
// It sways like the town's tufts and bends away from the tamer: within bend_radius of the tamer's
// feet a blade's top is pushed outwards and down, the closer the more. TallGrass
// (scripts/story/tall_grass.gd) sets tamer_position every frame and mirrors the bend in bend_at(),
// so the tests can read it. Vertex colour alpha is how far up the blade a point is; UV.x is across
// the blade for crisp individual-blade folds and UV.y is per-blade tone variety.
render_mode cull_disabled, diffuse_lambert, specular_disabled;

#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/titans/look/look_space.gdshaderinc"

uniform vec3 tamer_position = vec3(0.0, -100.0, 0.0);
uniform float bend_radius = 1.1;
uniform float bend_strength = 0.55;
// The weather (weather_ground.gdshaderinc): x how wet, z how much snow lies.
global uniform vec4 weather_now;
uniform float sway = 0.09;

varying vec3 tint;
varying vec3 world_root;
varying float blade_height;
varying float blade_across;
varying float blade_gust;

void vertex() {
	world_root = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	blade_height = COLOR.a;
	blade_across = UV.x;
	float h2 = blade_height * blade_height;
	float wave = town_wave(TIME, 1.4, world_root.x * 0.3 + world_root.z * 0.2) + 0.35 * town_wave(TIME, 2.7, world_root.x * 1.1);
	vec2 away = world_root.xz - tamer_position.xz;
	float near = 1.0 - smoothstep(0.0, bend_radius, length(away));
	near *= 1.0 - smoothstep(0.5, 1.5, abs(world_root.y - tamer_position.y));
	vec2 push = normalize(away + vec2(0.0001, 0.0)) * near * bend_strength * h2;
	float gust = town_grass_gust(world_root.xz, TIME);
	blade_gust = gust;
	float lean = (wave * 0.75 + gust * 1.6) * sway * h2;
	vec3 offset = vec3(push.x + lean, -near * 0.35 * blade_height - gust * 0.05 * h2, push.y + lean * 0.5);
	VERTEX += inverse(mat3(MODEL_MATRIX)) * offset;
	// Slow field swathes of deeper cool green and warmer sunny green, plus subtle per-blade tone.
	float swathe = 0.5 + 0.5 * sin(world_root.x * 0.55 + 1.1 * sin(world_root.z * 0.48)) * cos(world_root.z * 0.52 + 0.6);
	vec3 field = mix(vec3(0.76, 0.88, 0.88), vec3(1.16, 1.08, 0.94), swathe);
	tint = COLOR.rgb * INSTANCE_CUSTOM.rgb * field * UV.y;
	tint = mix(tint * (1.0 - 0.3 * weather_now.x), vec3(0.72, 0.79, 0.9), weather_now.z * smoothstep(0.35, 0.95, blade_height) * 0.7);
}

void fragment() {
	// Smooth root-to-tip depth shadow so the patch interior feels lush and deep, not flat.
	float root_ao = mix(0.52, 1.0, smoothstep(0.0, 0.58, blade_height));
	// Gentle folded-blade rib across each leaf so blades separate cleanly instead of merging into a slab.
	float fold = 0.88 + 0.2 * (1.0 - abs(blade_across * 2.0 - 1.0)) + 0.07 * (blade_across - 0.5);
	// Gust crests softly warm and brighten the bending tips.
	float tip_light = 1.0 + blade_gust * 0.24 * blade_height;
	vec3 colour = tint * root_ao * fold * tip_light;
	// Blend each curving blade's own normal toward straight up (like look_grass.gdshader) so the
	// patch reads as one soft meadow while curved blades still catch directional light.
	vec3 up_view = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	NORMAL = normalize(mix(NORMAL, up_view, 0.68));
	// The vertex colours are linear.
	ALBEDO = LOOK_OUT(colour * town_cloud_shade(world_root.xz, TIME));
	// Warm sunlight filtering through the upper tips (no extra draw call, matches look_grass.gdshader).
	BACKLIGHT = LOOK_OUT(colour * 0.34 * blade_height * blade_height);
}
