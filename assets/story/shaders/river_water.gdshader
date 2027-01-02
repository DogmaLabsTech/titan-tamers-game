shader_type spatial;
render_mode specular_disabled;
// The river's flowing water (scripts/story/river_water.gd makes the ribbon): UV is in metres, x
// across from the middle line, y along the river downstream; the vertex colour holds the way it
// flows (x, z). Painted from the pond's picture (water_paint.gdshaderinc), stretched along the flow:
// a web of light, long streaks and bunches of foam all drift downstream; foam runs along both
// edges, thicker where it breaks round the banks; clear shallows near the edges, deeper teal in the
// middle, the hour's sky mirrored in it and small glints towards the sun or the moon (water_sky.gdshaderinc). Opaque,
// like the pond. The drift slides two copies of the pattern half a cycle apart, each
// fading out as its slide starts over (RiverWater.flow_offsets mirrors it), at a whole number of
// turns an hour (town_loop_rate), so the hourly TIME restart never shows.

#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/story/shaders/water_paint.gdshaderinc"
#include "res://assets/story/shaders/water_sky.gdshaderinc"
#include "res://assets/story/shaders/weather_ground.gdshaderinc"

uniform vec3 deep : source_color = vec3(0.05, 0.32, 0.44);
uniform vec3 shallow : source_color = vec3(0.3, 0.7, 0.67);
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
varying vec2 ground;

void vertex() {
	flow_uv = UV;
	flow_dir = COLOR.rg * 2.0 - 1.0;
	ground = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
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
	vec2 web = along * (w.y - 0.2) * ripple_tilt * 0.4;
	vec2 streaks = across * (w.x - 0.5) * ripple_tilt * 0.5;
	vec3 n = normalize(vec3(-web.x - streaks.x, 1.0, -web.y - streaks.y));
	// The sky lies on the streaks alone: the web of light would draw dark cracks through the sun's path.
	vec2 rings = weather_rings(ground, max(length(dFdx(ground)), length(dFdy(ground))), TIME);
	vec3 smooth_n = normalize(vec3(-streaks.x - web.x * 0.15 + rings.x, 1.0, -streaks.y - web.y * 0.15 + rings.y));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	float from_edge = half_width - abs(q.x);
	float depth = smoothstep(0.0, min(1.1, half_width * 0.75), from_edge + (w.x - 0.5) * 0.35);
	vec3 c = mix(shallow, deep, depth);
	c *= 0.86 + 0.3 * smoothstep(0.2, 0.85, w.x);
	c += (shallow * 0.55 + vec3(0.12)) * w.y * mix(0.7, 0.3, depth);
	// Foam: a ragged band along each edge that moves with the water, and bunches drifting by.
	float band = 0.17 + (w.x - 0.5) * 0.2 + w.z * 0.22;
	float froth = (1.0 - smoothstep(band * 0.7, band, from_edge)) * smoothstep(-0.25, 0.0, from_edge);
	froth *= 1.0 - smoothstep(mouth_at - 1.4, mouth_at - 0.3, q.y);
	froth = max(froth, w.z * 0.6 * smoothstep(0.15, 0.5, from_edge));
	c = mix(c, foam, froth * 0.85);
	// Under a shower the water itself goes duller too.
	c *= 1.0 - 0.3 * weather_now.x;
	vec3 view = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz;
	float puff = water_at(water_clouds(ground, view, smooth_n), vec2(9.0, 5.0), TIME).g;
	vec4 sky = water_mirror(smooth_n, view, puff, w.w * smoothstep(0.45, 0.7, w.x), MIRROR_LEAST, 1.0 - froth * 0.85);
	ALBEDO = water_under(c, sky.a);
	EMISSION = LOOK_OUT(sky.rgb + weather_ring_light(rings));
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
