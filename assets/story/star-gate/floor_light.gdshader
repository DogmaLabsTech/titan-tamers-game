shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, fog_disabled;
// A soft round pool of light on the ground (a star gate's, a lit lantern flower's): added over what lies there,
// fading to nothing at the quad's edge.

#include "res://assets/titans/look/look_space.gdshaderinc"
uniform vec3 colour : source_color = vec3(0.4, 0.6, 1.0);
uniform float strength = 0.5;

void fragment() {
	float far = length(UV * 2.0 - vec2(1.0));
	float soft = max(1.0 - far, 0.0);
	float pool = strength * soft * soft * (2.4 - 1.4 * soft);
	// As at the gate, keep the additive glow soft on Compatibility.
	ALBEDO = LOOK_OUT(LOOK_IN(colour) * pool) * (OUTPUT_IS_SRGB ? 0.52 : 1.0);
}
