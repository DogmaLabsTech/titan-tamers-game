shader_type spatial;
// The soft dark patch under a titan's feet (TitanFigure.stand_on_ground): where a body meets the ground little sky
// gets in, so it looks planted, not pasted on. A cool dark tone, deepest in the middle, gone at the rim; no
// light is read and no shadow pass is drawn, so it costs one small see-through quad. Everything else that moves in Story
// Mode has it too, all in one MultiMesh (SoftPatches), where the instance colour's alpha is each one's strength.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, world_vertex_coords;

// Darker than any ground at night, or the patch would be gone (or a glow) by moonlight.
uniform vec3 dark : source_color = vec3(0.02, 0.03, 0.08);
uniform float strength : hint_range(0.0, 1.0) = 0.6;

// The card is flat and the land under it is not: its rim is drawn as if this much (a share of the way out from the middle)
// nearer to the eye, at the same spot on the screen, so a rise in the ground does not cut it. In the middle, where the
// feet are, it lies where it lies: nearer, it would dye the toes.
uniform float over = 0.25;

void vertex() {
	vec3 to_eye = CAMERA_POSITION_WORLD - VERTEX;
	float far = length(to_eye);
	VERTEX += to_eye / far * min(length(VERTEX - MODEL_MATRIX[3].xyz) * over, far * 0.5);
}

void fragment() {
	float r = length(UV * 2.0 - 1.0);
	ALBEDO = dark;
	ALPHA = (1.0 - smoothstep(0.3, 1.0, r)) * strength * COLOR.a;
#if CURRENT_RENDERER != RENDERER_COMPATIBILITY
	// These mix colours as light, where the same share of dark hides far less than on the screen OpenGL mixes for.
	ALPHA = 1.0 - pow(1.0 - ALPHA, 1.7);
#endif
}
