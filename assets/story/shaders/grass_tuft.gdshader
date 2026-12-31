shader_type spatial;
// Grass tufts and little wild flowers, drawn many at once (MultiMesh). Each blade sways gently in
// the wind; the tip moves, the root stays put (the vertex colour's alpha is how far up the blade a
// point is). INSTANCE_CUSTOM carries each tuft's own tint, so neighbours differ a little; uv.x says
// how much of it applies (1 for grass and petals, 0 for a flower's stem and yellow middle).
// The tamer's feet, the bike's wheels and the wake behind them push the tufts aside (outwards and a
// little down, the closer the more); GrassPush (scripts/story/grass_push.gd) sets the pushers every
// frame and mirrors the sum in bend_at(), so the tests can read it. Keep the two the same.
render_mode cull_disabled;

#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/titans/look/look_space.gdshaderinc"

// The weather (weather_ground.gdshaderinc): x how wet, z how much snow lies.
global uniform vec4 weather_now;
uniform float sway = 0.06;
// [x, y, z, radius] per pusher, how hard each pushes (0 to 1), and the tip's push at full bend (m).
uniform vec4 pushers[4];
uniform float push_strength[4];
uniform float bend = 0.17;

varying vec3 tint;
varying vec3 world_root;

void vertex() {
	world_root = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float height = COLOR.a;
	float wave = town_wave(TIME, 1.7, world_root.x * 0.35 + world_root.z * 0.22) + 0.4 * town_wave(TIME, 3.1, world_root.x * 1.3);
	vec2 push = vec2(0.0);
	for (int i = 0; i < 4; i++) {
		vec2 away = world_root.xz - pushers[i].xz;
		float near = 1.0 - smoothstep(0.0, pushers[i].w, length(away));
		near *= 1.0 - smoothstep(0.5, 1.5, abs(world_root.y - pushers[i].y));
		push += normalize(away + vec2(0.0001, 0.0)) * near * push_strength[i];
	}
	float pressed = length(push);
	push /= max(pressed, 1.0);
	pressed = min(pressed, 1.0);
	float gust = town_grass_gust(world_root.xz, TIME);
	VERTEX.x += (wave * 0.8 + gust * 0.9) * sway * height * height;
	VERTEX.z += (wave * 0.8 + gust * 0.9) * sway * 0.5 * height * height;
	// The push is on the ground (world space), whichever way the tuft is turned and however big.
	// A tuft is only turned and evenly scaled: the transpose over the scale squared undoes that
	// (cheaper than a full inverse per vertex).
	mat3 turn_scale = mat3(MODEL_MATRIX);
	VERTEX += transpose(turn_scale) / dot(turn_scale[0], turn_scale[0]) * (vec3(push.x, -pressed * 0.45, push.y) * bend * height * height);
	tint = mix(COLOR.rgb, COLOR.rgb * INSTANCE_CUSTOM.rgb, UV.x) * (1.0 + 0.22 * gust * height);
	tint = mix(tint * (1.0 - 0.3 * weather_now.x), vec3(0.72, 0.79, 0.9), weather_now.z * smoothstep(0.1, 0.8, height) * 0.8);
}

void fragment() {
	// Lit like the ground under it from both sides (cull_disabled flips NORMAL on back faces).
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	// The same drifting cloud shade as the ground it stands on.
	// The vertex colours are linear.
	ALBEDO = LOOK_OUT(tint * town_cloud_shade(world_root.xz, TIME));
	ROUGHNESS = 0.9;
	SPECULAR = 0.15;
}
