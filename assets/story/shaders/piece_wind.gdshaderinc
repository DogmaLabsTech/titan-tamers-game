// What a swaying town piece (a tree or a bush) shares between its solid shader (piece_wind) and its
// see-through one (piece_wind_faded, for SeeThrough). The piece's colours are its vertex colours,
// drawn the way piece_import.gd sets up the other pieces (read as sRGB, rough, no textures).
// Only what is above `sway_from` moves, more the higher it is, so a trunk stands still and the
// crown leans and rocks with the wind.

#include "res://assets/story/shaders/town_wind.gdshaderinc"
#include "res://assets/story/shaders/leaf_paint.gdshaderinc"

// Height (m, from the piece's foot) where bending starts and where it is full.
uniform float sway_from = 1.4;
uniform float sway_to = 4.0;
// How far (m) the top leans in a full gust.
uniform float bend = 0.1;

varying vec3 piece_colour;
// Where the point is from the piece's foot, along the ways the game's camera sees it: right, and up the screen.
varying vec2 piece_seen;

// Up the screen for Story Mode's camera, which never turns (FollowCamera.OFFSET: 14 m up, 8 m back).
const vec3 PIECE_UP_SCREEN = vec3(0.0, 0.496, -0.868);

vec3 piece_srgb_to_linear(vec3 c) {
	return mix(pow((c + vec3(0.055)) * (1.0 / 1.055), vec3(2.4)), c * (1.0 / 12.92), lessThan(c, vec3(0.04045)));
}

// Moves one point of the piece (model space) with the wind at `time`.
vec3 piece_sway(vec3 v, mat4 model, float time) {
	float up = clamp((v.y - sway_from) / max(sway_to - sway_from, 0.01), 0.0, 1.0);
	up *= up;
	vec3 root = model[3].xyz;
	// Neighbours rock a little out of step.
	float phase = root.x * 0.37 + root.z * 0.23;
	float gust = town_gust(time - root.x * 0.05);
	float lean = 0.35 + 0.65 * gust;
	float rock = sin(time * TOWN_WIND_HOUR * 745.0 + phase) * 0.45 + sin(time * TOWN_WIND_HOUR * 1203.0 + phase * 1.7) * 0.2;
	float push = (lean + rock * (0.6 + gust)) * bend * up;
	// The wind blows in the world; turn it into the piece's own space (turned and scaled).
	mat3 m = mat3(model);
	vec3 world = vec3(TOWN_WIND_DIR.x, 0.0, TOWN_WIND_DIR.y) * push;
	vec3 local = transpose(m) * world / dot(m[0], m[0]);
	// A small flutter of the leaves, different for every clump.
	float flutter = sin(time * TOWN_WIND_HOUR * 2120.0 + dot(v, vec3(4.1, 3.3, 5.7)) + phase) * 0.015 * up * (1.0 + gust);
	return v + local + vec3(flutter, flutter * 0.5, -flutter * 0.7);
}

// Where `v` is for piece_seen. Call it before piece_sway(): the leaves are laid on the piece at rest, so they move
// with it.
vec2 piece_lay(vec3 v, mat4 model) {
	vec3 at = mat3(model) * v;
	// Neighbours show other leaves of the picture.
	return vec2(at.x, dot(at, PIECE_UP_SCREEN)) + model[3].xz * 0.77;
}

// The piece's colour here, its green parts painted in the hedges' overlapping leaves (leaf_paint.gdshaderinc), seen
// from the game's camera; flowers and wood keep their own colour. `normal` (view space) leans the way each leaf faces.
vec3 piece_paint(vec3 colour, vec2 seen, inout vec3 normal, mat4 view) {
	vec4 leaf = leaves_at(seen * 1.35);
	float green = smoothstep(0.0, 0.04, colour.g - max(colour.r, colour.b));
	vec3 painted = leaf_colour(leaf, colour * 0.55, colour * 1.1, colour * vec3(1.85, 1.6, 1.4) + vec3(0.02, 0.025, 0.0));
	vec3 lean = vec3(1.0, 0.0, 0.0) * leaf.z + PIECE_UP_SCREEN * leaf.w;
	normal = normalize(normal + (view * vec4(lean, 0.0)).xyz * 0.7 * green);
	return mix(colour, painted, green);
}
