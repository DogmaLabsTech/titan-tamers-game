shader_type spatial;
// The whirl of light in the Fusion Lab's great ring (FusionLab): two colours that chase each other round a dark middle.
render_mode unshaded, blend_premul_alpha, cull_back, shadows_disabled, fog_disabled, depth_draw_never;

#include "res://assets/titans/look/look_space.gdshaderinc"

uniform vec3 left : source_color = vec3(1.0, 0.6, 0.2);
uniform vec3 right : source_color = vec3(0.3, 0.7, 1.0);
uniform float strength : hint_range(0.0, 1.5) = 0.3;
uniform float clock = 0.0;

void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float r = length(p);
	float a = atan(p.y, p.x);
	float turn = a + 2.6 * log(max(r, 0.04)) - clock * 0.8;
	float arms = 0.5 + 0.5 * sin(turn * 2.0 + 0.5 * sin(r * 11.0 - clock));
	float fine = 0.5 + 0.5 * sin(turn * 7.0 + r * 16.0 + clock * 0.6);
	float side = 0.5 + 0.5 * sin(turn);
	vec3 light = mix(LOOK_IN(right), LOOK_IN(left), smoothstep(0.25, 0.75, side));
	float body = smoothstep(1.0, 0.86, r) * smoothstep(0.02, 0.75, r);
	float glow = body * (0.14 + 0.74 * smoothstep(0.35, 1.0, arms) + 0.16 * smoothstep(0.7, 1.0, fine)) * strength;
	ALBEDO = LOOK_OUT(mix(light, vec3(1.0), 0.15 * glow) * glow);
	ALPHA = clamp(smoothstep(1.0, 0.98, r) * 0.25 + glow * 0.3, 0.0, 1.0);
}
