shader_type spatial;
// The glowing parts of a fight's posts and stones: their own painted colour, breathing softly (a fire's quicker),
// brightest where they face you. No light of their own: a lamp each would shade the whole ground on every pixel.
render_mode unshaded, shadows_disabled;

#include "res://assets/titans/look/look_space.gdshaderinc"

uniform float strength = 1.5;
uniform float flicker = 0.12;
uniform float speed = 1.6;

void fragment() {
	vec3 at = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float beat = sin(TIME * speed + at.x * 1.7 + at.z) * 0.6 + sin(TIME * speed * 2.7 + at.y * 3.0 + at.x) * 0.4;
	float facing = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	vec3 c = mix(COLOR.rgb, COLOR.rgb * 0.6 + 0.4 * max(COLOR.r, max(COLOR.g, COLOR.b)), facing * facing * 0.35);
	ALBEDO = LOOK_OUT(c * strength * (0.8 + 0.3 * facing) * (1.0 + beat * flicker));
}
