shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, fog_disabled;
// The full moon, in the sky and lying on still water (MoonPool): a round pale face with soft grey seas on it and a ring
// of light round it; on the water its rim is broken by the ripples (`ripple`).

#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/story/shaders/water_paint.gdshaderinc"

uniform float ripple = 0.12;
uniform float strength = 1.0;
uniform vec3 face : source_color = vec3(0.95, 0.97, 0.9);
uniform vec3 halo : source_color = vec3(0.35, 0.6, 1.0);

float sea(vec2 at, vec2 middle, float size) {
	return 1.0 - smoothstep(size * 0.55, size, length(at - middle));
}

void fragment() {
	vec2 at = UV * 2.0 - 1.0;
	vec4 a = water_at(at * 2.2, vec2(30.0, 18.0), TIME);
	vec4 b = water_at(at.yx * 2.9, vec2(-22.0, 26.0), TIME);
	vec2 bent = at + (vec2(a.g, b.g) - 0.5) * ripple;
	float far = length(bent);
	float disc = 1.0 - smoothstep(0.6, 0.66, far);
	float grey = max(max(sea(bent, vec2(-0.2, -0.18), 0.28), sea(bent, vec2(0.16, 0.05), 0.2)), max(sea(bent, vec2(-0.12, 0.3), 0.17), sea(bent, vec2(0.33, -0.28), 0.12)));
	vec3 c = face * disc * (0.86 - 0.3 * grey + 1.6 * ripple * (a.r + b.r));
	c += halo * pow(max(1.0 - far, 0.0), 1.4) * 0.8;
	ALBEDO = c * strength;
}
