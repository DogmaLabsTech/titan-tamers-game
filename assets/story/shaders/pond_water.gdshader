shader_type spatial;
render_mode specular_disabled;
// The pond's water, painted (water_paint.gdshaderinc): deep teal in the middle, clear turquoise where it is
// shallow near the shore with a web of light moving over the bed, soft broad swells of lighter and darker water,
// foam where it meets the shore that breathes in and out with one thin wave line after another running in to it,
// the hour's sky mirrored in it, more the flatter the eye looks along it, and sparkles that wink towards the sun or
// the moon (water_sky.gdshaderinc). Opaque: cheaper on the iPad than a see-through
// surface, and the pond bed is dark mud anyway. Every motion loops with TIME (whole turns or whole pictures an
// hour), so the hourly restart of TIME never shows. GroundPaint.water() hands it its picture.

#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/story/shaders/water_paint.gdshaderinc"
#include "res://assets/story/shaders/water_sky.gdshaderinc"
#include "res://assets/story/shaders/weather_ground.gdshaderinc"

uniform vec3 deep : source_color = vec3(0.05, 0.33, 0.45);
uniform vec3 shallow : source_color = vec3(0.3, 0.71, 0.68);
uniform vec3 foam : source_color = vec3(0.94, 0.97, 0.96);
uniform vec2 pond_middle;
uniform float shore_radius = 4.3;
// How strongly the ripples tip the surface.
uniform float ripple_tilt = 0.35;
// Where a river runs in: the way to its mouth from the pond's middle (x, z, unit length) and its half width there
// (0: no river). No foam line crosses it, and the river's deep middle goes on into the pond.
uniform vec3 river_mouth = vec3(0.0);

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = world_pos.xz;
	// Two copies of the picture slide over each other, and bend each other's lines, so the web ripples.
	vec4 a = water_at(p, vec2(44.0, 27.0), TIME);
	vec4 b = water_at(p.yx * 1.27 + (a.g - 0.5) * 0.9, vec2(-31.0, 38.0), TIME);
	float from_edge = shore_radius - length(p - pond_middle);
	// The shore wanders a little, and the shallows with it.
	float in_by = from_edge + (a.g - 0.5) * 0.5;
	float depth = smoothstep(0.0, min(2.6, shore_radius * 0.75), in_by);
	vec2 out_from = p - pond_middle;
	float beside = abs(out_from.x * river_mouth.y - out_from.y * river_mouth.x) + (a.g - 0.5) * 0.3;
	float mouth = step(0.01, river_mouth.z) * smoothstep(0.0, 1.0, dot(out_from, river_mouth.xy));
	depth = max(depth, mouth * smoothstep(0.0, 1.1, river_mouth.z - beside));
	float still = 1.0 - mouth * (1.0 - smoothstep(river_mouth.z * 0.9, river_mouth.z * 1.15 + 0.01, beside));
	vec3 c = mix(shallow, deep, depth);
	// Broad soft swells.
	c *= 0.9 + 0.22 * b.g;
	// The web of light: bright over the shallows, only a hint over the deep.
	float web = max(a.r * b.r * 2.2, (a.r + b.r) * 0.3);
	c += (shallow * 0.55 + vec3(0.12)) * web * mix(0.75, 0.16, depth);
	// Rings where the rain falls on it.
	vec2 rings = weather_rings(p, max(length(dFdx(p)), length(dFdy(p))), TIME);
	vec3 n = normalize(vec3((a.g - b.g) * ripple_tilt + rings.x, 1.0, (a.r - b.r) * ripple_tilt * 0.4 + rings.y));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	// Foam: a ragged band along the shore, and thin wave lines that run in to it one after another.
	float band = max(0.1 + 0.04 * town_wave(TIME, 0.5, p.x * 0.9 + p.y * 0.6) + (b.g - 0.5) * 0.2 + (a.b - 0.3) * 0.14, 0.02);
	float froth = (1.0 - smoothstep(band * 0.75, band, from_edge)) * smoothstep(-0.2, 0.0, from_edge);
	float run = fract(TIME * town_loop_rate(0.9) / TOWN_TAU + (a.g - 0.5) * 0.35);
	float line_at = mix(1.15, 0.12, run);
	float line = (1.0 - smoothstep(0.02, 0.055, abs(from_edge + (b.g - 0.5) * 0.3 - line_at))) * smoothstep(0.0, 0.3, run) * (1.0 - smoothstep(0.8, 1.0, run));
	froth = max(froth, line * 0.55 * smoothstep(0.25, 0.6, b.g + a.b * 0.4)) * still;
	c = mix(c, foam, froth * 0.85);
	// Under a shower the water itself goes duller too.
	c *= 1.0 - 0.3 * weather_now.x;
	vec3 view = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz;
	float puff = water_at(water_clouds(p, view, n), vec2(9.0, 5.0), TIME).g;
	vec4 sky = water_mirror(n, view, puff, water_glints(a, b), MIRROR_LEAST, 1.0 - froth * 0.85);
	ALBEDO = water_under(c, sky.a);
	EMISSION = LOOK_OUT(sky.rgb + weather_ring_light(rings));
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
