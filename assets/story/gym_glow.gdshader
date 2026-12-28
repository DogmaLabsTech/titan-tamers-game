shader_type spatial;
// The light round a gym's fire (GymLife), a soft round spot on a flat square: facing the camera
// behind the flame, or lying on the floor under it.
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, cull_disabled;

uniform vec3 colour : source_color = vec3(1.0, 0.7, 0.3);
uniform float strength = 0.4;
uniform bool faces_camera = false;

void vertex() {
	if (faces_camera) {
		MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * length(MODEL_MATRIX[0]),
				INV_VIEW_MATRIX[1] * length(MODEL_MATRIX[1]), INV_VIEW_MATRIX[2] * length(MODEL_MATRIX[2]), MODEL_MATRIX[3]);
	}
}

void fragment() {
	float near = clamp(1.0 - length(UV - vec2(0.5)) * 2.0, 0.0, 1.0);
	ALBEDO = colour;
	ALPHA = near * near * (1.94 - 0.94 * near) * strength;
}
