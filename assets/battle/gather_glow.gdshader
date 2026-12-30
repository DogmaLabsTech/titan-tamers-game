shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
#include "res://assets/titans/look/look_space.gdshaderinc"
// The glow behind a foe that gathers power (FightActs): painted rays that turn slowly round a soft
// halo, in its type's colour. Mixed, not added, so it also shows on day grass. It thins out toward
// the ground, so the quad never shows a hard edge where it meets it.
uniform vec4 tint : source_color = vec4(1.0);
uniform float power : hint_range(0.0, 1.5) = 1.0;
uniform float clock = 0.0;
uniform sampler2D brush : repeat_enable, filter_linear_mipmap;

void fragment() {
	vec2 p = vec2(UV.x * 2.0 - 1.0, 1.0 - UV.y * 2.0);
	float r = length(p);
	float a = atan(p.y, p.x);
	float stroke = texture(brush, vec2(a * 0.9549, r * 0.5 - clock * 0.12)).r;
	float rays = 0.5 + 0.5 * sin(a * 9.0 + clock * 0.5 + 0.6 * sin(a * 2.0));
	rays = smoothstep(0.35, 0.75, rays + (stroke - 0.5) * 0.7);
	float reach = 0.78 + 0.2 * sin(a * 4.0 - clock * 0.3);
	float fade = 1.0 - smoothstep(reach * 0.35, reach, r);
	float halo = 1.0 - smoothstep(0.1, 0.72, r);
	float ground = smoothstep(-0.46, 0.0, p.y);
	ALBEDO = LOOK_OUT(mix(LOOK_IN(tint.rgb) * (0.67 + 0.5 * rays), vec3(1.4, 1.32, 1.1), halo * (0.16 + 0.5 * rays * stroke)));
	ALPHA = clamp((halo * 0.72 + rays * fade * 0.75) * power * ground, 0.0, 0.9);
}
