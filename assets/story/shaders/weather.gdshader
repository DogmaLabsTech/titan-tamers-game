shader_type spatial;
// A small card facing the camera. Let the nearest drops disappear before they fill the view.
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, cull_disabled;

#include "res://assets/story/shaders/town_noise.gdshaderinc"

uniform vec4 colour : source_color;
uniform vec2 centre;
uniform vec2 half_box;
uniform bool snow;
uniform bool splashes;
uniform float clock;

varying float fade;
varying float water;

void vertex() {
	water = 0.0;
	if (splashes) {
		// A dot on the path, a widening ring on the pond.
		float age = fract(clock - INSTANCE_CUSTOM.x);
		water = INSTANCE_CUSTOM.y;
		fade = 1.0 - age;
		float size = mix(0.055, mix(0.095, 0.52, water), age);
		POSITION = PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX * size, 1.0);
	} else {
		// The box follows the camera. Keep each drop in the world until it passes the edge,
		// then bring it round the other side, even when the bike outruns the snow.
		vec3 at = MODEL_MATRIX[3].xyz;
		vec2 offset = mod(at.xz - centre * 2.0 + half_box, half_box * 2.0) - half_box;
		at.xz = centre + offset;
		vec2 edge = half_box - abs(offset);
		fade = smoothstep(0.0, 1.4, min(edge.x, edge.y));
		vec2 p = VERTEX.xy * length(MODEL_MATRIX[0].xyz);
		if (snow) {
			at.x += 0.18 * town_wave(TIME, 1.9, float(INSTANCE_ID));
		} else {
			p.x -= p.y * 0.11 * VIEW_MATRIX[0].x;
		}
		vec3 eye = (VIEW_MATRIX * vec4(at, 1.0)).xyz;
		fade *= smoothstep(1.7, 3.8, -eye.z);
		POSITION = PROJECTION_MATRIX * vec4(eye + vec3(p, 0.0), 1.0);
	}
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float soft = 1.0 - smoothstep(0.16, 1.0, dot(p, p));
	if (water > 0.5) {
		soft = 1.0 - smoothstep(0.04, 0.22, abs(length(p) - 0.76));
	}
	ALBEDO = colour.rgb;
	ALPHA = colour.a * fade * soft;
}
