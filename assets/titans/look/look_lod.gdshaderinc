// Level of detail by distance (docs/art-style.md, "Trees, rocks and flowers"; LookLod in
// scripts/titans/look_lod.gd). A kind of prop is drawn twice, a near copy (the full model) and a far
// copy (a cheap one, or fewer of them); each patch of copies is culled whole by its visibility range,
// and inside the band between lod_from and lod_to (m from the camera) the two blend copy by copy:
// a tree's near and far models dissolve into each other in a fine screen pattern that hands every
// pixel to exactly one of them (lod_keep), so no tree pops or shows twice. Off (lod_role 0) the
// shader draws every pixel.
// In the sun's shadow pass (an orthographic view) nothing dissolves: only near copies cast shadows.

// 0 no level of detail, 1 the near copy, 2 the far copy.
uniform int lod_role = 0;
uniform float lod_from = 24.0;
uniform float lod_to = 30.0;

// How far into the band the copy at `at` (world) is: 0 nearer than lod_from, 1 past lod_to.
float lod_share(vec3 at, vec3 eye) {
	return smoothstep(lod_from, lod_to, distance(at, eye));
}

// True for the sun's shadow pass (an orthographic projection; the game's cameras are perspective).
bool lod_shadow_pass(mat4 projection) {
	return projection[3][3] > 0.5;
}

// See-through by copy (SeeThrough in Story Mode fades a tree that hides the tamer): when
// fade_by_instance is on, INSTANCE_CUSTOM.r is how faded the copy is (0 solid, 1 gone), drawn as the
// same fine pattern with that share of its pixels left out (the Mobile renderer draws cut-out pixels
// without sorting, so a faded tree costs nothing extra).
uniform bool fade_by_instance = false;

// How faded the copy is (INSTANCE_CUSTOM, read in vertex()).
float lod_fade_of(vec4 custom) {
	return fade_by_instance ? custom.r : 0.0;
}

// The 4x4 ordered (Bayer) pattern: every step from 0 to 15 once, so each share of pixels kept is
// spread evenly over the block.
const int LOD_BAYER[16] = int[](0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5);

// The 4x4 ordered pattern's threshold at a pixel (0 to 1).
float lod_pattern(vec2 frag) {
	ivec2 p = ivec2(mod(frag, 4.0));
	return (float(LOD_BAYER[p.x + p.y * 4]) + 0.5) / 16.0;
}

// True when this pixel of a copy faded `fade` is left out.
bool lod_faded_out(vec2 frag, float fade) {
	return fade > 0.0 && lod_pattern(frag) < fade;
}

// True when this pixel of a copy whose near share is `near_keep` belongs to the other copy. A 4x4
// ordered pattern: the near copy keeps the pixels under near_keep, the far copy the rest.
bool lod_drop(vec2 frag, float near_keep) {
	if (lod_role == 0) {
		return false;
	}
	float t = lod_pattern(frag);
	return lod_role == 1 ? t >= near_keep : t < near_keep;
}
