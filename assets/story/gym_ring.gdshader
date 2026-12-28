shader_type spatial;
// The ring round the mat to go to next (GymLife): a steady line along its edge and a ripple running
// out from it, on a flat square whose half width is 1 / EDGE times the mat's radius.
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, cull_disabled;

const float EDGE = 0.74;

#include "res://assets/titans/look/look_space.gdshaderinc"
uniform vec3 colour : source_color = vec3(1.0, 0.85, 0.35);
uniform float strength = 1.0;

void fragment() {
	float far = length(UV - vec2(0.5)) * 2.0;
	float beat = fract(TIME * 0.6);
	float line = smoothstep(0.035, 0.012, abs(far - EDGE)) * (0.7 + 0.3 * sin(TIME * 3.8));
	float ripple = smoothstep(0.055, 0.0, abs(far - mix(EDGE, 0.95, beat))) * (1.0 - beat);
	// A thin bright centre keeps the line separate from the moving ripple.
	float core = 1.0 - smoothstep(0.0, 0.018, abs(far - EDGE));
	ALBEDO = LOOK_OUT(mix(LOOK_IN(colour), vec3(1.55, 1.29, 0.69), core));
	ALPHA = clamp(line + core * 0.28 + ripple * 0.65, 0.0, 1.0) * strength;
}
