shader_type spatial;
// Paint that flows along a shape: a jet of water, a bolt, a trail, a column of light, a splash, a
// shield's skin. v (UV.y) runs from its start (0) to its tip (1): `head` is how far it has come and
// `tail` how far it has already gone, both with a torn, brushy end. UV2.x is a tube's radius
// (FxKit.tube), so its ends draw to a point.
render_mode unshaded, blend_premul_alpha, cull_back, shadows_disabled, fog_disabled, depth_draw_never;

#include "res://assets/battle/fx/fx_ramp.gdshaderinc"

uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform float clock = 0.0;
uniform vec2 tile = vec2(1.0, 2.0);
uniform vec2 flow = vec2(0.0, 2.0);
uniform float head = 1.0;
uniform float tail = 0.0;
uniform float tear = 0.14;
// How much of it is solid (0: only its strands), how soft its outline is, how much its outline glows.
uniform float body = 0.6;
uniform float strands_show = 1.0;
uniform float soft = 0.5;
uniform float rim = 0.0;
// Cells (water's bright net, a shield's scales) over the strands.
uniform float net = 0.0;
uniform float wobble = 0.0;
// A ball: its paint is laid on as it is seen, so no pole or seam shows.
uniform bool ball = false;
// A tube's ends draw to a point.
uniform bool taper = false;

void vertex() {
	if (taper) {
		float narrow = (1.0 - smoothstep(head - 0.16, head + 0.001, UV.y)) * smoothstep(tail - 0.001, tail + 0.12, UV.y);
		VERTEX -= NORMAL * UV2.x * (1.0 - narrow);
	}
	VERTEX += NORMAL * sin(UV.y * 22.0 - clock * 26.0 + UV.x * 6.28318) * wobble;
}

void fragment() {
	vec2 uv = ball ? vec2(NORMAL.y, NORMAL.x) * 0.42 * (1.6 - 0.6 * NORMAL.z) - vec2(0.0, clock * 0.9) : UV * tile - flow * clock;
	float strands = texture(noise, uv).b * 0.6 + texture(noise, uv * vec2(1.0, 0.45) + 0.37).r * 0.4;
	float cell = texture(noise, uv * vec2(1.0, 0.7) + vec2(0.11, -clock * 0.3)).g;
	float facing = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	float torn = (strands - 0.5) * tear * 2.0;
	float cut = (1.0 - smoothstep(head - 0.05, head + 0.01, UV.y + torn)) * smoothstep(tail - 0.01, tail + 0.05, UV.y + torn);
	float outline = 1.0 - facing;
	float heat = mix(strands, facing, 0.45);
	heat = mix(heat, smoothstep(0.52, 0.93, cell) * 0.8 + 0.2 * strands, net);
	// Split the brush strokes into deep strands and narrow glints running with the flow.
	heat += (strands - 0.5) * 0.38 + net * 0.25 * smoothstep(0.76, 1.0, cell);
	heat = max(heat, rim * smoothstep(0.35, 0.95, outline));
	float a = cut * mix(smoothstep(0.35, 0.75, strands) * strands_show, 1.0, body);
	a *= mix(smoothstep(0.0, max(soft, 0.001), facing), 1.0, step(soft, 0.001));
	a = max(a, cut * rim * smoothstep(0.35, 0.95, outline) * (0.6 + 0.4 * strands));
	a = max(a, cut * net * smoothstep(0.75, 1.0, cell)) * fade;
	ALBEDO = LOOK_OUT(fx_ramp(clamp(heat, 0.0, 1.0)) * COLOR.rgb) * a;
	ALPHA = a * (1.0 - additive);
}
