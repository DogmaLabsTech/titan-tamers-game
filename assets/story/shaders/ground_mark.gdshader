shader_type spatial;
// Footprints and tyre tracks pressed into the ground, all drawn at once (one MultiMesh, GroundMarks:
// scripts/story/ground_marks.gd). Each mark is a flat square lying on the ground; this paints the
// shape inside it and lets the ground show round it. INSTANCE_CUSTOM: r = shape (0 a shoe, 1 a piece
// of tyre track), g = how strong (fades to 0 with age), b = the ground (0 dirt, 0.5 grass, 1 mud).
// A left shoe is the right one mirrored (GroundMarks flips its square). No shadows, no textures.
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

#include "res://assets/titans/look/look_space.gdshaderinc"
#include "res://assets/story/shaders/town_noise.gdshaderinc"

uniform vec3 dirt_print : source_color = vec3(0.36, 0.25, 0.15);
uniform vec3 grass_print : source_color = vec3(0.2, 0.36, 0.12);
uniform vec3 mud_print : source_color = vec3(0.17, 0.13, 0.09);

varying vec4 mark;
varying vec2 world_xz;
varying vec3 world_up;

void vertex() {
	mark = INSTANCE_CUSTOM;
	world_xz = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
	world_up = normalize((MODEL_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
}

// A soft-edged ellipse round `middle` with half sizes `size` (1 inside, 0 outside).
float blob(vec2 p, vec2 middle, vec2 size) {
	float d = length((p - middle) / size);
	return 1.0 - smoothstep(0.8, 1.0, d);
}

void fragment() {
	// -0.5 to 0.5 across (x) and along (y, the toe at -0.5).
	// Lit as the ground it lies on, from either side: a left shoe is a mirrored square, which the
	// renderer draws as its back face (its normal would point down).
	NORMAL = normalize((VIEW_MATRIX * vec4(world_up, 0.0)).xyz);
	vec2 p = UV - 0.5;
	float shape;
	if (mark.r < 0.5) {
		// The sole (toes wider, the arch narrow) and the heel, with tread lines across them.
		float sole = max(blob(p, vec2(0.02, -0.2), vec2(0.36, 0.27)), blob(p, vec2(-0.02, 0.06), vec2(0.26, 0.2)));
		float heel = blob(p, vec2(-0.03, 0.31), vec2(0.3, 0.17));
		float tread = 0.75 + 0.25 * step(0.5, fract(p.y * 9.0));
		shape = max(sole, heel) * tread;
	} else {
		// A band along the square with the tyre's tread, fading at both ends so pieces overlap smoothly.
		float band = 1.0 - smoothstep(0.32, 0.5, abs(p.x));
		float ends = 1.0 - smoothstep(0.3, 0.5, abs(p.y));
		float tread = 0.7 + 0.3 * step(0.5, fract(p.y * 6.0 + step(0.0, p.x) * 0.5));
		shape = band * ends * tread;
	}
	vec3 colour = mix(LOOK_IN(dirt_print), LOOK_IN(grass_print), step(0.25, mark.b) * (1.0 - step(0.75, mark.b)));
	colour = mix(colour, LOOK_IN(mud_print), step(0.75, mark.b));
	ALBEDO = LOOK_OUT(colour * town_cloud_shade(world_xz, TIME));
	ALPHA = shape * mark.g * 0.78;
	ROUGHNESS = mix(0.95, 0.45, step(0.75, mark.b));
	SPECULAR = 0.2;
}
