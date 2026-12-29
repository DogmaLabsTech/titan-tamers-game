shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
// The wind that blows from a woken wind stone to the next rock (WindStones): ribbons along its way (UV.x: 0 at the stone, 1
// where it lands; UV.y across), pale streaks that run along them and fade at their ends.

#include "res://assets/story/shaders/town_noise.gdshaderinc"

uniform vec3 colour : source_color = vec3(0.55, 1.0, 0.92);
uniform float strength = 0.0;
// The road's length (m).
uniform float long = 8.0;

void fragment() {
	float run = TIME * town_loop_rate(3.2) * 0.62;
	float across = 1.0 - abs(UV.y * 2.0 - 1.0);
	float streak = town_noise(vec2(UV.x * long * 0.55 - fract(run / 64.0) * 64.0, UV.y * 5.0));
	float fine = town_noise(vec2(UV.x * long * 1.3 - fract(run / 32.0) * 64.0, UV.y * 9.0 + 7.0));
	float a = smoothstep(0.42, 0.85, streak * 0.7 + fine * 0.4) * across * smoothstep(0.0, 0.12, UV.x) * (1.0 - smoothstep(0.86, 1.0, UV.x));
	ALBEDO = colour;
	ALPHA = (a * 0.75 + across * 0.07) * strength;
}
