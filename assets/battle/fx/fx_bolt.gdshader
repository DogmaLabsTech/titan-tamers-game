shader_type spatial;
// Lightning: one painted ribbon turned to the camera (FightFx._ribbon). UV.x runs across it: a hot
// core with a brushed edge, and its glow falling softly away to nothing at the ribbon's border.
render_mode unshaded, blend_premul_alpha, cull_disabled, shadows_disabled, fog_disabled, depth_draw_never;

#include "res://assets/battle/fx/fx_ramp.gdshaderinc"

uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform float clock = 0.0;
uniform float thick = 0.17;

void fragment() {
	float n = texture(noise, vec2(UV.x * 0.6, UV.y * 2.5 - clock * 3.0)).b;
	float off = abs(UV.x - 0.5) * 2.0;
	float heart = 1.0 - smoothstep(thick * 0.55, thick, off * (0.80 + 0.45 * n));
	float skin = 1.0 - smoothstep(thick * 1.0, thick * 1.9, off * (0.80 + 0.45 * n));
	// The glow is gone before the point is, and starts softly.
	float glow = pow(max(1.0 - off, 0.0), 2.6) * 0.50 * (1.0 - smoothstep(0.45, 0.95, UV.y)) * smoothstep(0.0, 0.08, UV.y);
	vec3 paint = mix(LOOK_IN(edge), LOOK_IN(core) * (1.0 + gain), heart);
	ALBEDO = (LOOK_OUT(paint) * skin + mid * glow * (1.0 - skin) * 1.4) * fade;
	ALPHA = (skin * 0.92 + glow * 0.12 * (1.0 - skin)) * fade;
}
