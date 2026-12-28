shader_type spatial;
// The river's flowing water (scripts/story/river_water.gd makes the ribbon): UV is in metres, x
// across from the middle line, y along the river downstream; the vertex colour holds the way it
// flows (x, z). Painted from the pond's picture (water_paint.gdshaderinc), stretched along the flow:
// a web of light, long streaks and bunches of foam all drift downstream; foam runs along both
// edges, thicker where it breaks round the banks; clear shallows near the edges, deeper teal in the
// middle, the sky's light at a slant and small glints. Opaque, like the pond. The drift slides two copies of the pattern half a cycle apart, each
// fading out as its slide starts over (RiverWater.flow_offsets mirrors it), at a whole number of
// turns an hour (town_loop_rate), so the hourly TIME restart never shows.

#include "res://assets/titans/look/look_space.gdshaderinc"
#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/story/shaders/water_paint.gdshaderinc"

uniform vec3 deep : source_color = vec3(0.05, 0.32, 0.44);
uniform vec3 shallow : source_color = vec3(0.3, 0.7, 0.67);
uniform vec3 sky_tint : source_color = vec3(0.75, 0.87, 0.96);
uniform vec3 foam : source_color = vec3(0.94, 0.97, 0.96);
// The water's edge from the middle line (metres), how far the pattern slides before starting over,
// and the slide's turn rate (radians a second).
uniform float half_width = 1.5;
// How far along (metres) the river meets the pond: its edges' foam ends there (the pond has its own).
uniform float mouth_at = 100000.0;
uniform float flow_cycle = 6.0;
uniform float flow_rate = 0.733;
// How strongly the ripples tip the surface.
uniform float ripple_tilt = 0.35;

varying vec2 flow_uv;
varying vec2 flow_dir;

void vertex() {
	flow_uv = UV;
	flow_dir = COLOR.rg * 2.0 - 1.0;
}

// One copy of the moving pattern at q (across, along): long streaks, the web of light drawn out along
// the flow, bunches of foam, and glints.
vec4 pattern(vec2 q) {
	vec4 broad = texture(water_paint, vec2(q.x * 0.9, q.y * 0.22) / WATER_TILE);
	vec4 fine = texture(water_paint, vec2(q.x * 1.5 + (broad.g - 0.5) * 0.8, q.y * 0.62) / WATER_TILE + 0.37);
	return vec4(broad.g, fine.r, fine.b * smoothstep(0.35, 0.7, broad.g), fine.a);
}

void fragment() {
	vec2 q = flow_uv;
	float phase = fract(TIME * town_loop_rate(flow_rate) / TOWN_TAU);
	float other = fract(phase + 0.5);
	float weight = 1.0 - abs(phase * 2.0 - 1.0);
	vec4 a = pattern(vec2(q.x, q.y - phase * flow_cycle));
	vec4 b = pattern(vec2(q.x, q.y - other * flow_cycle + 37.0));
	vec4 w = mix(b, a, weight);
	// The ripples tip the surface along the flow; the streaks a little across it.
	vec2 along = normalize(flow_dir);
	vec2 across = vec2(-along.y, along.x);
	vec2 slope = along * (w.y - 0.2) * ripple_tilt * 0.4 + across * (w.x - 0.5) * ripple_tilt * 0.5;
	vec3 n = normalize(vec3(-slope.x, 1.0, -slope.y));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	float from_edge = half_width - abs(q.x);
	float depth = smoothstep(0.0, min(1.1, half_width * 0.75), from_edge + (w.x - 0.5) * 0.35);
	vec3 c = water_colour(LOOK_IN(shallow), LOOK_IN(deep), depth, w.x);
	c += (LOOK_IN(shallow) * 0.55 + vec3(0.12)) * w.y * mix(0.7, 0.3, depth);
	float facing = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	c = mix(c, LOOK_IN(sky_tint), water_sky(facing, w.x));
	// Foam: a ragged band along each edge that moves with the water, and bunches drifting by.
	float band = 0.17 + (w.x - 0.5) * 0.2 + w.z * 0.22;
	float froth = (1.0 - smoothstep(band * 0.7, band, from_edge)) * smoothstep(-0.25, 0.0, from_edge);
	froth *= 1.0 - smoothstep(mouth_at - 1.4, mouth_at - 0.3, q.y);
	froth = max(froth, w.z * 0.6 * smoothstep(0.15, 0.5, from_edge));
	c = mix(c, LOOK_IN(foam), froth * (0.39 + 0.58 * w.z));
	ALBEDO = LOOK_OUT(c + LOOK_IN(foam) * w.w * smoothstep(0.45, 0.7, w.x) * 1.22);
	ROUGHNESS = mix(0.14, 0.7, froth);
	SPECULAR = 0.5;
}
