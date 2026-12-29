shader_type spatial;
// A soft ring of light or dust running out over the ground from the Tamer Ball (BallThrow), painted, a little uneven.
// `share` 0 (at the ball) to 1 (gone).
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "res://assets/titans/look/look_space.gdshaderinc"

uniform float share : hint_range(0.0, 1.0) = 0.0;
uniform float strength : hint_range(0.0, 1.0) = 0.0;
uniform vec3 colour : source_color = vec3(1.0, 0.80, 0.36);

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float a = atan(p.y, p.x);
	float uneven = 0.5 + 0.25 * sin(a * 7.0 + 1.3) + 0.25 * sin(a * 11.0 - share * 4.0);
	float out_to = mix(0.30, 0.94, 1.0 - (1.0 - share) * (1.0 - share));
	float wide = mix(0.20, 0.07, share) * mix(0.7, 1.15, uneven);
	float d = (r - out_to) / wide;
	// A crisp outer edge, a tail that thins inwards.
	float band = d > 0.0 ? 1.0 - smoothstep(0.0, 0.35, d) : exp(d * 1.6);
	float core = exp(-d * d * 6.0);
	ALBEDO = LOOK_OUT(mix(LOOK_IN(colour), vec3(1.0, 0.98, 0.92), core * 0.80));
	ALPHA = clamp((band + 0.32 * core) * strength * (1.0 - share * share), 0.0, 1.0);
}
