shader_type spatial;
// Light and marks lying on the ground: a ring racing out with a brushed trail behind it, and a
// patch inside it (a glow, a scorch, a ripple). Drawn on a flat square, round its middle.
render_mode unshaded, blend_premul_alpha, cull_disabled, shadows_disabled, fog_disabled, depth_draw_never;

#include "res://assets/battle/fx/fx_ramp.gdshaderinc"

uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform float clock = 0.0;
// The ring's radius and width (1: the square's edge), its strength and the patch's.
uniform float radius = 0.5;
uniform float width = 0.3;
uniform float ring = 1.0;
uniform float patch = 0.0;
uniform float ripples = 0.0;
// Turns the patch into petals round the middle (a spell's mark).
uniform float petals = 0.0;

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float turn = atan(p.y, p.x) / 6.28318;
	float brush = texture(noise, vec2(turn * 3.0, r * 0.35 - clock * 0.25)).b;
	float cloud = texture(noise, p * 0.45 + clock * 0.03).r;
	float behind = radius - r;
	float torn = behind + (brush - 0.5) * width * 0.35;
	float band = smoothstep(-0.012, 0.012, behind) * (1.0 - smoothstep(0.0, width, torn));
	float line = 1.0 - smoothstep(0.0, 0.035, abs(behind - 0.012));
	float a = max(band * (0.25 + 0.75 * smoothstep(0.25, 0.75, brush)), line) * ring;
	float heat = max(line, band * 0.75 * brush + 0.2 * band);
	float wave = 0.5 + 0.5 * sin((r - clock * 0.9) * 42.0);
	float inside = (1.0 - smoothstep(radius * 0.25, radius, r)) * patch;
	float spot = inside * mix(0.55 + 0.45 * cloud, smoothstep(0.55, 0.95, wave), ripples);
	if (petals > 0.0) {
		float arc = abs(fract(turn * petals + clock * 0.12) - 0.5) * 2.0;
		float leaf = 1.0 - smoothstep(0.0, 0.05, abs(r - radius * (0.55 + 0.32 * sqrt(max(1.0 - arc * arc, 0.0)))) - 0.012);
		float hoop = 1.0 - smoothstep(0.0, 0.02, abs(r - radius * 0.52) - 0.006);
		spot = max(spot, max(leaf, hoop) * patch);
	}
	a = max(a, spot);
	heat = max(heat, spot * 0.8);
	a *= (1.0 - smoothstep(0.94, 1.0, r)) * fade;
	ALBEDO = fx_ramp(clamp(heat, 0.0, 1.0)) * fx_beat(clock * FX_BEAT) * a;
	ALPHA = a * (1.0 - additive);
}
