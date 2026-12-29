shader_type spatial;
// Glass on the menu's pictures: nearly clear in the middle, pale and bright towards its outline, so a
// bottle's neck and shoulders read on paper (the items' own see-through glass is made for the world's light).
render_mode blend_mix, depth_draw_never, cull_back, unshaded, shadows_disabled;

#include "res://assets/titans/look/look_space.gdshaderinc"

uniform vec4 colour : source_color = vec4(0.86, 0.96, 1.0, 1.0);
uniform vec4 line : source_color = vec4(0.42, 0.66, 0.82, 1.0);

void fragment() {
	float edge = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 1.5);
	// A window's light, high on the left.
	float shine = smoothstep(0.955, 0.985, dot(NORMAL, normalize(vec3(-0.5, 0.42, 0.76))));
	// Thick glass is deeper where it turns away, with a bright line at the very edge.
	vec3 c = mix(LOOK_IN(colour.rgb) * 0.80, LOOK_IN(line.rgb), smoothstep(0.12, 0.62, edge));
	c = mix(c, vec3(0.95, 0.99, 1.0), 0.8 * smoothstep(0.72, 0.95, edge));
	ALBEDO = LOOK_OUT(mix(c, vec3(1.0), shine));
	ALPHA = clamp(0.065 + edge * 0.88 + shine * 0.7, 0.0, 0.95);
}
