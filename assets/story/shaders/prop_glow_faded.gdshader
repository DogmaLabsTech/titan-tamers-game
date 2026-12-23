shader_type spatial;
// The faded copy of prop_glow that PropRows draws while SeeThrough fades one lamp: the same glow, with
// all but `alpha` of its pixels left out in the trees' fine pattern (look_lod), so no see-through sheet.

#include "res://assets/story/shaders/prop_glow.gdshaderinc"
#include "res://assets/titans/look/look_lod.gdshaderinc"

uniform float alpha : hint_range(0.0, 1.0) = 1.0;

void fragment() {
	if (!lod_shadow_pass(PROJECTION_MATRIX) && lod_faded_out(FRAGCOORD.xy, 1.0 - alpha)) {
		discard;
	}
	prop_glow_fragment(COLOR.rgb, ALBEDO, EMISSION, ROUGHNESS);
}
