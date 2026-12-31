shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, specular_disabled;
// Shallow water painted on the ground (a place's "marks" with "water": puddles, the shoals; PlaceKit.marks): the mark's
// own picture, with the hour's sky lying on it where the picture is water (its cover is over WET_FROM; the wet rim round
// it is thinner paint). There is hardly any water over the dark ground, so it mirrors more than a pond does.

#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/story/shaders/water_paint.gdshaderinc"
#include "res://assets/story/shaders/water_sky.gdshaderinc"
#include "res://assets/story/shaders/weather_ground.gdshaderinc"

uniform vec4 colour : source_color = vec4(1.0);
uniform sampler2D picture : source_color, filter_linear_mipmap, repeat_disable;
// The least share of the sky it gives back, straight down.
uniform float still : hint_range(0.0, 1.0) = 0.3;

const float WET_FROM = 0.44;
const float WET_FULL = 0.7;

varying vec2 ground;

void vertex() {
	ground = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	vec4 paint = texture(picture, UV) * colour;
	float water = smoothstep(WET_FROM, WET_FULL, paint.a);
	// Barely a ripple: a breath of wind on it.
	vec4 a = water_at(ground * 0.8, vec2(22.0, 13.0), TIME);
	vec2 rings = weather_rings(ground, max(length(dFdx(ground)), length(dFdy(ground))), TIME);
	vec3 n = normalize(vec3((a.g - 0.5) * 0.08 + rings.x, 1.0, (a.r - 0.2) * 0.05 + rings.y));
	vec3 view = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz;
	float puff = water_at(water_clouds(ground, view, n), vec2(9.0, 5.0), TIME).g;
	vec4 sky = water_mirror(n, view, puff, a.a * 0.5, still, water);
	ALBEDO = water_under(paint.rgb, sky.a);
	EMISSION = LOOK_OUT(sky.rgb + weather_ring_light(rings) * water);
	ALPHA = max(paint.a, sky.a);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
