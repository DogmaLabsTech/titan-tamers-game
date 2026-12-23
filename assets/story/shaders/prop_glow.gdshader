shader_type spatial;
// A prop row whose glass glows at night (the lamp posts; prop_glow.gdshaderinc).

#include "res://assets/story/shaders/prop_glow.gdshaderinc"

void fragment() {
	prop_glow_fragment(COLOR.rgb, ALBEDO, EMISSION, ROUGHNESS);
}
