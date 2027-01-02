// How Story Mode fades what stands between the camera and the tamer (SeeThrough): a cutaway, never a
// see-through sheet. Pixels are left out in the trees' fine screen pattern (look_lod's lod_pattern), so
// what is drawn stays solid, writes its depth and needs no sorting: no inside faces show through
// outside ones (faded roofs would look like big ghost sheets).
// - Above cut_height over the tamer's feet (roofs, upper floors, a bridge's roof) all of it goes.
// - Below it (walls, posts) it stays solid, but for a soft round hole on the line from the camera to
//   the tamer, so a wall never hides the tamer either.
// In the sun's shadow pass the cut part throws no shadow either (a hidden roof must not leave the
// tamer in the dark), but the walls keep theirs whole, without the hole.
// Call see_out(...) in fragment() and discard when it is true.

#include "res://assets/titans/look/look_lod.gdshaderinc"

// 0 solid, 1 faded.
uniform float fade : hint_range(0.0, 1.0) = 0.0;
// The tamer's feet in the world (SeeThrough keeps it up to date while something is faded).
uniform vec3 tamer_at = vec3(0.0);
// The walls this far over the tamer's feet and lower stay (m), and how soft the cut is (m).
uniform float cut_height = 2.2;
uniform float cut_soft = 0.35;
// The hole round the tamer (m from the line to its middle): open to HOLE_FROM, closed from HOLE_TO.
const float HOLE_FROM = 0.8;
const float HOLE_TO = 1.2;
const float TAMER_MIDDLE = 0.85;
// What hangs over the tamer's head (m over the feet) right before the lens is out of the picture up to HOLE_NEAR m
// from it and whole from HOLE_FAR: a banner over the street must not lie across the screen like a sheet.
const float HOLE_HIGH = 1.9;
const float HOLE_NEAR = 2.2;
const float HOLE_FAR = 3.2;

// How much of the part over the walls is left out at `at` (world).
float see_high(vec3 at) {
	return smoothstep(cut_height - cut_soft, cut_height + cut_soft, at.y - tamer_at.y);
}

// How much of the model is left out at `at` (world), seen from `eye` (0 none, 1 all).
float see_share(vec3 at, vec3 hole_eye) {
	vec3 middle = tamer_at + vec3(0.0, TAMER_MIDDLE, 0.0);
	vec3 way = normalize(middle - hole_eye);
	float along = dot(at - hole_eye, way);
	float off = length(at - hole_eye - way * along);
	float hole = (1.0 - smoothstep(HOLE_FROM, HOLE_TO, off)) * step(along, length(middle - hole_eye));
	// Never the floor the tamer stands on.
	hole *= smoothstep(0.1, 0.4, at.y - tamer_at.y);
	// And what is right before the lens.
	float near = length(at - hole_eye);
	hole = max(hole, 1.0 - smoothstep(0.35, 0.7, near));
	hole = max(hole, (1.0 - smoothstep(HOLE_NEAR, HOLE_FAR, near)) * smoothstep(HOLE_HIGH - 0.2, HOLE_HIGH + 0.2, at.y - tamer_at.y));
	return fade * max(see_high(at), hole);
}

// True when this pixel is left out (in the sun's shadow pass: only the cut part).
bool see_out(vec2 frag, vec3 at, vec3 hole_eye, mat4 projection) {
	float share = lod_shadow_pass(projection) ? fade * see_high(at) : see_share(at, hole_eye);
	return lod_pattern(frag) < share;
}
