shader_type spatial;
// The hedge, in the style (docs/art-style.md: round, soft volumes, no hard box corners): the
// collision box's lightly divided mesh is pushed into a soft, lumpy hedge here, its top rounded over
// and its sides bulging in leafy clumps along its length, with smooth normals from that shape, so
// it costs a few hundred triangles. Painted with the leaves the bushes share (leaf_paint.gdshaderinc):
// round clusters, each lit like a little dome, deeper in the gaps between them and towards the
// ground, with the same drifting cloud shade as the grass.

#include "res://assets/titans/look/look_space.gdshaderinc"
#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/story/shaders/leaf_paint.gdshaderinc"

uniform vec3 leaf_dark : source_color = vec3(0.14, 0.3, 0.08);
uniform vec3 leaf_light : source_color = vec3(0.42, 0.62, 0.18);
uniform vec3 leaf_sun : source_color = vec3(0.66, 0.78, 0.26);
// The box's size (m); BuildStory sets it per hedge.
uniform vec3 size = vec3(1.0, 1.4, 10.0);
// How far the top's edges round over (share of the height) and the clumps bulge out (m).
uniform float round_over = 0.3;
uniform float bulge = 0.12;

varying vec3 world_pos;
varying float clump;
// The box face this point belongs to (the box's own flat normal, in the world): picks how the
// leaves are laid on it, so a side is painted as a side even where its rounded normal points up.
varying vec3 face;

void vertex() {
	vec3 half_size = size * 0.5;
	bool along_x = size.x > size.z;
	float across_half = along_x ? half_size.z : half_size.x;
	float across = (along_x ? VERTEX.z : VERTEX.x) / across_half;
	float along = along_x ? VERTEX.x : VERTEX.z;
	float up = clamp((VERTEX.y + half_size.y) / size.y, 0.0, 1.0);
	vec3 base = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float n = town_soft_noise(vec2(along * 0.9, base.x * 0.13 + base.z * 0.17));
	clump = n;
	// Rounded top: the edges fall and pull in towards the top; clumps bulge out and up.
	float top = up * up;
	float out_by = 1.0 - round_over * 0.6 * top * top + (n - 0.5) * 2.0 * bulge / across_half * smoothstep(0.05, 0.4, up);
	float drop = round_over * size.y * across * across * top * 0.6 - (n - 0.4) * bulge * up * up * 1.5;
	vec3 moved = VERTEX;
	if (along_x) {
		moved.z = VERTEX.z * out_by;
	} else {
		moved.x = VERTEX.x * out_by;
	}
	moved.y -= drop;
	VERTEX = moved;
	face = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	// A smooth normal from the rounded shape: out to the side low down, up on top. The two end faces
	// keep facing along the hedge, rounding up only towards the top.
	vec3 along_dir = along_x ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 0.0, 1.0);
	float end_face = abs(dot(NORMAL, along_dir));
	if (end_face > 0.5) {
		NORMAL = normalize(along_dir * sign(dot(NORMAL, along_dir)) * (1.0 - top * 0.5) + vec3(0.0, top * 1.4 + 0.15, 0.0));
	} else {
		float side = clamp(abs(across), 0.0, 1.0);
		vec3 across_dir = along_x ? vec3(0.0, 0.0, sign(across)) : vec3(sign(across), 0.0, 0.0);
		float upness = max(top * 1.4, 1.0 - side);
		NORMAL = normalize(across_dir * side * (1.0 - top * 0.5) + vec3(0.0, upness + 0.15, 0.0));
	}
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	// Laid by the box face, not the rounded NORMAL (lighting only): by world xz the rounded upper
	// sides would smear into streaks. On top the picture lies with its up to the north.
	vec3 n = abs(face);
	bool on_top = n.y > 0.5;
	bool on_side = !on_top && n.x > n.z;
	vec2 p = on_top ? vec2(world_pos.x, -world_pos.z) : (on_side ? world_pos.zy : world_pos.xy);
	vec4 leaf = leaves_at(p);
	vec3 c = leaf_colour(leaf, LOOK_IN(leaf_dark), mix(LOOK_IN(leaf_dark), LOOK_IN(leaf_light), 0.8), mix(LOOK_IN(leaf_light), LOOK_IN(leaf_sun), 0.45 + 0.55 * clump));
	// Deep towards the ground, where little light gets in; the top catches the sky.
	float up = clamp(world_pos.y / size.y, 0.0, 1.0);
	c *= mix(0.38, 1.0, smoothstep(0.0, 0.9, up));
	ALBEDO = LOOK_OUT(c * town_cloud_shade(world_pos.xz, TIME));
	// Each cluster bulges: its normal leans the way its leaves face, so the sun lights one side of it.
	vec3 across_u = on_side ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0);
	vec3 across_v = on_top ? vec3(0.0, 0.0, -1.0) : vec3(0.0, 1.0, 0.0);
	vec3 world_n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	world_n = normalize(world_n + (across_u * leaf.z + across_v * leaf.w) * 0.8);
	NORMAL = normalize((VIEW_MATRIX * vec4(world_n, 0.0)).xyz);
	ROUGHNESS = 0.95;
	SPECULAR = 0.15;
	BACKLIGHT = LOOK_OUT(c * 0.2);
}
