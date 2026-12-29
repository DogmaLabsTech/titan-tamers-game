shader_type spatial;
// A pod's glass in the Fusion Lab (FusionLab): clear in the middle, bright at its edges, two long highlights that stand
// still while the camera moves, and `fill`: how high the coloured light has risen in it (0 to 1), with a wavy top.
render_mode unshaded, blend_premul_alpha, cull_disabled, shadows_disabled, fog_disabled, depth_draw_never;

#include "res://assets/titans/look/look_space.gdshaderinc"

uniform vec3 colour : source_color = vec3(0.6, 0.9, 1.0);
uniform float fill : hint_range(0.0, 1.1) = 0.0;
uniform float clock = 0.0;
uniform float foot = 0.28;
uniform float tall = 2.3;
varying float up;
varying vec3 at;

void vertex() {
	up = (VERTEX.y - foot) / tall;
	at = VERTEX;
}

void fragment() {
	float edge = 1.0 - abs(dot(normalize(NORMAL), VIEW));
	float glass = 0.018 + 0.68 * pow(edge, 3.0);
	float side = normalize(NORMAL).x * (FRONT_FACING ? 1.0 : -1.0);
	float streak = smoothstep(0.05, 0.0, abs(side + 0.62)) * 0.38 + smoothstep(0.02, 0.0, abs(side + 0.50)) * 0.22;
	streak *= float(FRONT_FACING) * smoothstep(0.04, 0.14, up) * smoothstep(0.97, 0.86, up);
	float a = glass * 0.55 + streak;
	vec3 paint = mix(vec3(0.82, 0.95, 1.0), LOOK_IN(colour), 0.35);
	float top = fill + 0.018 * sin(at.x * 7.0 + clock * 5.0) + 0.014 * sin(at.z * 9.0 - clock * 6.3);
	float inside = step(0.001, fill) * smoothstep(0.012, -0.012, up - top);
	float line = step(0.001, fill) * smoothstep(0.035, 0.0, abs(up - top));
	float rays = 0.5 + 0.5 * sin(atan(at.z, at.x + sign(at.x) * -3.15) * 9.0 + clock * 1.7);
	float glow = inside * (0.035 + 0.45 * pow(edge, 1.6) + 0.048 * rays) + line * 0.55;
	// Premultiply after conversion. Brightening the small alpha along with the colour fogs the glass.
	vec3 liquid = mix(LOOK_IN(colour), vec3(1.0), 0.06 + 0.60 * line);
	ALBEDO = LOOK_OUT(paint) * a + LOOK_OUT(liquid) * glow * 1.25;
	ALPHA = clamp(a * 0.70 + glow * 0.50, 0.0, 1.0);
}
