shader_type spatial;
// Two lights that become one (FusionShow): a ball where the left's colour and the right's chase each other, finer and finer
// as `mixed` goes from 0 to 1, until all of it is white.
render_mode unshaded, blend_premul_alpha, cull_back, shadows_disabled, fog_disabled, depth_draw_never;

uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform vec3 left : source_color = vec3(1.0, 0.6, 0.2);
uniform vec3 right : source_color = vec3(0.3, 0.7, 1.0);
uniform float mixed : hint_range(0.0, 1.0) = 0.0;
uniform float clock = 0.0;
varying vec3 at;

void vertex() {
	at = NORMAL;
	float swell = texture(noise, at.xy * 0.35 + vec2(clock * 0.25, at.z * 0.3)).r - 0.5;
	VERTEX += NORMAL * swell * 0.07;
}

void fragment() {
	float edge = 1.0 - clamp(dot(normalize(NORMAL), VIEW), 0.0, 1.0);
	float torn = texture(noise, at.xy * 0.6 + vec2(-clock * 0.3, clock * 0.45)).r - 0.5;
	float turn = atan(at.z, at.x) - clock * (2.0 + 4.0 * mixed) + at.y * (2.2 + 3.0 * mixed) + torn * 0.9;
	float side = smoothstep(-0.18, 0.18, sin(turn * (1.0 + floor(mixed * 2.99))));
	vec3 light = mix(right, left, side);
	float seam = smoothstep(0.35, 0.0, abs(sin(turn * (1.0 + floor(mixed * 2.99)))));
	light = mix(light, vec3(1.0, 0.98, 0.9), clamp(seam * 0.75 + 0.55 * pow(edge, 2.0) + mixed * mixed * 0.85, 0.0, 1.0));
	ALBEDO = light * (1.05 + 0.5 * mixed);
	ALPHA = 1.0;
}
