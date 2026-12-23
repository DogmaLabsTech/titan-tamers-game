shader_type spatial;
// The soft dark patch under a titan's feet (TitanFigure.stand_on_ground): where a body meets the ground little sky
// gets in, so it looks planted, not pasted on. A cool dark tone, deepest in the middle, gone at the rim; no
// light is read and no shadow pass is drawn, so it costs one small see-through quad.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

uniform vec3 dark : source_color = vec3(0.07, 0.1, 0.2);
uniform float strength : hint_range(0.0, 1.0) = 0.6;

void fragment() {
	float r = length(UV * 2.0 - 1.0);
	ALBEDO = dark;
	ALPHA = (1.0 - smoothstep(0.3, 1.0, r)) * strength;
}
