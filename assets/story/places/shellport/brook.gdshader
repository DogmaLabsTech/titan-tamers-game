shader_type spatial;
render_mode cull_disabled, specular_disabled;
// Shellport's little running waters (the "Brook" surface of the spring brook and the mill's flume; shell_import.gd sets it): the
// river's look (river_water.gdshader) on a ribbon with no UVs. The vertex colour holds how far across
// (red, 0 to 1), the width over 4 m (green), how near its end (blue, over its last stretch: it breaks up into the
// water it meets) and how far along over 32 m (alpha: shell_kit.py, brook()).
// The hour's sky lies on it (water_sky.gdshaderinc). Streaks and foam drift downstream, the edge is ragged, the bed's gravel shows through near the banks.

#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/story/shaders/water_sky.gdshaderinc"
#include "res://assets/story/shaders/weather_ground.gdshaderinc"

uniform vec3 deep : source_color = vec3(0.12, 0.4, 0.44);
uniform vec3 shallow : source_color = vec3(0.42, 0.68, 0.62);
uniform vec3 bed : source_color = vec3(0.56, 0.5, 0.38);
uniform vec3 foam : source_color = vec3(0.94, 0.97, 0.96);
// How far the pattern slides before starting over (m), and its turn rate (radians a second).
uniform float flow_cycle = 4.0;
uniform float flow_rate = 0.9;

varying vec4 place;
varying vec2 ground;

void vertex() {
	place = COLOR;
	ground = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

// One copy of the moving pattern at q (across, along): long streaks, and foam flecks.
vec2 pattern(vec2 q) {
	// Bent and turned off the noise's own grid, whose square cells show as chopped white boxes.
	q += (vec2(town_noise(q * 2.3 + 5.0), town_noise(q * 2.3 + 41.0)) - 0.5) * 0.22;
	float streak = town_noise(vec2(q.x * 5.0, q.y * 1.1)) * 0.6 + town_noise(vec2(q.x * 10.0, q.y * 2.6) + 11.0) * 0.4;
	vec2 turned = vec2(q.x * 0.82 - q.y * 0.35, q.x * 0.57 + q.y * 0.5);
	float flecks = smoothstep(0.66, 0.84, town_noise(turned * 6.5 + 23.0) * 0.6 + town_noise(turned.yx * 14.0 + 3.0) * 0.4);
	return vec2(streak, flecks);
}

void fragment() {
	float width = place.g * 4.0;
	vec2 q = vec2((place.r - 0.5) * width, place.a * 32.0);
	float phase = fract(TIME * town_loop_rate(flow_rate) / TOWN_TAU);
	float other = fract(phase + 0.5);
	float weight = 1.0 - abs(phase * 2.0 - 1.0);
	vec2 w = mix(pattern(q - vec2(0.0, other * flow_cycle) + vec2(0.0, 37.0)), pattern(q - vec2(0.0, phase * flow_cycle)), weight);
	float from_edge = width * 0.5 - abs(q.x) - 0.12 * town_noise(q * 3.0);
	if (from_edge < 0.0 || place.b > 0.45 + 0.55 * town_noise(q * vec2(4.0, 2.2) + 7.0)) {
		discard;
	}
	float gravel = town_hash(floor(q * 11.0));
	vec3 c = mix(bed * (0.8 + 0.4 * gravel), shallow, smoothstep(0.02, 0.18, from_edge));
	c = mix(c, deep, smoothstep(0.15, 0.5, from_edge) * 0.8);
	c *= 0.9 + 0.35 * smoothstep(0.45, 0.8, w.x);
	float froth = (1.0 - smoothstep(0.03, 0.09, from_edge + (w.x - 0.5) * 0.12)) * 0.7 * (1.0 - smoothstep(0.0, 0.5, place.b)) + w.y * 0.6;
	froth = clamp(froth, 0.0, 1.0);
	vec3 view = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz;
	vec2 rings = weather_rings(ground, max(length(dFdx(ground)), length(dFdy(ground))), TIME);
	vec3 n = normalize(vec3((w.x - 0.5) * 0.3 + rings.x, 1.0, (w.y - 0.2) * 0.1 + rings.y));
	float puff = town_soft_noise(ground * 0.5 - view.xz / (abs(view.y) + 0.3) * 3.0 + n.xz * 2.0);
	vec4 sky = water_mirror(n, view, puff, smoothstep(0.74, 0.86, w.x) * 0.6, MIRROR_LEAST, (1.0 - froth * 0.85) * smoothstep(0.0, 0.12, from_edge));
	ALBEDO = water_under(mix(c, foam, froth * 0.85), sky.a);
	EMISSION = LOOK_OUT(sky.rgb + weather_ring_light(rings));
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
