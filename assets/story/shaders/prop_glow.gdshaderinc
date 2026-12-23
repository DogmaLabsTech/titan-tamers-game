// The lamp posts' glass glowing at night (PropRows draws every lamp in one MultiMesh, so the glow is
// one material setting for the whole row, not a light per lamp; DayCycle sets `glow`). The glass is
// found by its vertex colour (build_props.py's LAMP_GLASS, warm yellow); everything else is drawn like
// PropRows' plain prop material. PropRows.is_glass() is the same rule for tests: keep both the same.

#include "res://assets/titans/look/look_space.gdshaderinc"

uniform float glow = 0.0;
uniform vec3 glow_colour : source_color = vec3(1.0, 0.677, 0.243);

float prop_glass(vec3 c) {
	return step(0.9, c.r) * step(0.7, c.g) * step(c.b, 0.6);
}

void prop_glow_fragment(vec3 c, inout vec3 albedo, inout vec3 emission, inout float roughness) {
	albedo = LOOK_OUT(c);
	roughness = 0.85;
	emission = LOOK_OUT(LOOK_IN(glow_colour) * glow * prop_glass(c));
}
