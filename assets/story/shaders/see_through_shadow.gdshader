shader_type spatial;
// Hearthfield's merged shadow meshes (HearthScenery's TownShadows, shadow-only) while a building or
// landmark is cut away (SeeThrough): over that model's own ground, what stands above the cut throws no
// shadow, so a hidden roof does not leave the tamer in the dark. Every other model's shadow stays whole.
render_mode cull_back;
#include "res://assets/story/shaders/see_through.gdshaderinc"

// The ground under each cut-away model (from x, from z, to x, to z) and how faded it is (0 to 1; 0 for
// a spare place). As many as SeeThrough.SHADOW_CUTS.
uniform vec4 cut_ground[4];
uniform float cut_share[4];

varying vec3 at;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float share = 0.0;
	for (int i = 0; i < 4; i++) {
		vec4 ground = cut_ground[i];
		if (at.x > ground.x && at.z > ground.y && at.x < ground.z && at.z < ground.w) {
			share = max(share, cut_share[i]);
		}
	}
	if (lod_pattern(FRAGCOORD.xy) < share * see_high(at)) {
		discard;
	}
}
