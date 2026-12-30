shader_type spatial;
// The dark patch under a fighter (TitanFigure.stand_on_ground, as look_contact.gdshader's under a wild titan), and
// under each foot a smaller, darker one that goes where the foot goes and fades as it lifts: its weight is on the
// ground, foot by foot.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
#include "res://assets/titans/look/look_space.gdshaderinc"

uniform vec3 dark : source_color = vec3(0.07, 0.08, 0.16);
uniform float strength : hint_range(0.0, 1.0) = 0.6;
// The card's size (m), and each foot: x, z (m from the card's middle), its reach (m) and how firmly it stands (0 to 1).
uniform vec2 size = vec2(1.0);
uniform vec4 feet[4];

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float under = (1.0 - smoothstep(0.08, 1.0, r)) * 0.95;
	if (feet[0].z <= 0.0) {
		// Nothing that stands on feet: all of it sits (or hangs low) there, darkest right under it.
		under = max(under, (1.0 - smoothstep(0.4, 0.82, r)) * 1.3);
	}
	vec2 m = p * size * 0.5;
	float foot = 0.0;
	for (int i = 0; i < 4; i++) {
		if (feet[i].w > 0.0) {
			float d = length(m - feet[i].xy) / max(feet[i].z, 0.001);
			foot = max(foot, (1.0 - smoothstep(0.25, 1.0, d)) * feet[i].w);
		}
	}
	// Cool sky at the soft edge, deepest just under a sole.
	ALBEDO = LOOK_OUT(mix(vec3(0.028, 0.018, 0.085), LOOK_IN(dark), clamp(under + foot, 0.0, 1.0)));
	ALPHA = clamp(1.0 - (1.0 - under * strength) * (1.0 - foot * strength * 1.35), 0.0, 0.86);
}
