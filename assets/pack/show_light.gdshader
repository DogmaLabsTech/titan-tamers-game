// The light behind the pack and the cards (FxLayer): a dark, soft-edged room round the focus, turning beams of light with dust in
// them, a glow in the card's shape and a ring that runs outward. Premultiplied: alpha darkens, rgb adds light.
shader_type canvas_item;
render_mode blend_premul_alpha;

#include "res://assets/pack/foil_kit.gdshaderinc"

uniform vec2 area = vec2(1366.0, 1024.0);
uniform vec2 focus = vec2(683.0, 512.0);
uniform float dim = 0.0;
uniform float rays = 0.0;
uniform vec4 rays_colour : source_color = vec4(1.0);
uniform float aura = 0.0;
uniform vec4 aura_colour : source_color = vec4(1.0);
uniform vec2 aura_size = vec2(560.0, 860.0);
uniform float ring = 0.0;
uniform vec4 ring_colour : source_color = vec4(1.0);
uniform float spin = 0.0;

float beams(float turn, float count, float seed) {
	float a = turn / 6.2831853 * count;
	float id = mod(floor(a), count);
	float at = abs(fract(a) - 0.5) * 2.0;
	float wide = 0.35 + 0.6 * hash1(vec2(id, seed));
	return smoothstep(wide, 0.0, at) * (0.35 + 0.65 * hash1(vec2(id + 5.0, seed)));
}

void fragment() {
	vec2 p = UV * area;
	vec2 from = p - focus;
	float far = length(from);
	float dark = dim * mix(0.30, 0.86, smoothstep(120.0, 900.0, far));
	vec3 add = vec3(0.0);
	if (rays > 0.0) {
		float a = atan(from.y, from.x) + 3.14159265;
		float beam = beams(mod(a + spin * 0.35, 6.2831853), 13.0, 1.0) + 0.7 * beams(mod(a - spin * 0.22 + 6.2831853, 6.2831853), 9.0, 7.0);
		beam *= 0.8 + 0.4 * noise2(vec2(a * 9.0, far * 0.006 - spin * 1.6));
		add += mix(rays_colour.rgb, vec3(1.0, 0.98, 0.92), 0.10) * beam * exp(-far / 620.0) * smoothstep(60.0, 260.0, far) * 0.75 * rays;
	}
	if (aura > 0.0) {
		vec2 half_size = aura_size * 0.5 * 0.68;
		float d = max(round_box(p, focus, half_size, 40.0), 0.0) / (aura_size.x * 0.32);
		add += aura_colour.rgb * (exp(-d * d * 7.0) * 0.55 + exp(-d * 2.2) * 0.45) * aura * 0.72;
	}
	if (ring > 0.0 && ring < 1.0) {
		float r = 120.0 + ring * 760.0;
		float soft = 14.0 + 46.0 * ring;
		add += mix(ring_colour.rgb, vec3(1.0), 0.35) * exp(-(far - r) * (far - r) / (soft * soft)) * (1.0 - ring) * 0.95;
	}
	COLOR = vec4(add + vec3(0.05, 0.045, 0.12) * dark, clamp(dark, 0.0, 1.0)) * COLOR.a;
}
