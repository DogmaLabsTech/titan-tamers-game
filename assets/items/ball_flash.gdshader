shader_type spatial;
// The Tamer Ball's flash (BallThrow): a card turned to the camera with a hot heart, a soft halo and uneven rays
// that lengthen as it swells. `strength` 0 to 1; with a `hole` (metres) it is a glory behind the ball instead.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "res://assets/titans/look/look_space.gdshaderinc"

uniform float strength : hint_range(0.0, 1.0) = 0.0;
uniform vec3 colour : source_color = vec3(0.42, 0.80, 1.0);
uniform float hole = 0.0;
uniform float ground = -100.0; // the height of the ground (m): the light fades out as it meets it

varying float size;
varying float height;

void vertex() {
	size = length(MODEL_MATRIX[0].xyz);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * size, INV_VIEW_MATRIX[1] * size, INV_VIEW_MATRIX[2] * size, MODEL_MATRIX[3]);
	// A little towards the eye, so the ground and the ball do not cut it.
	MODELVIEW_MATRIX[3].xyz += normalize(-MODELVIEW_MATRIX[3].xyz) * 0.35;
	height = (INV_VIEW_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).y;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float a = atan(p.y, p.x);
	float rays = 0.5 + 0.5 * sin(a * 9.0 + 0.7) * sin(a * 5.0 - 1.1);
	float reach = mix(0.45, 1.0, rays * rays);
	float ray = pow(clamp(1.0 - r / reach, 0.0, 1.0), 2.2);
	float halo = pow(clamp(1.0 - r, 0.0, 1.0), 2.6);
	float heart = pow(clamp(1.0 - r / 0.34, 0.0, 1.0), 1.5);
	vec3 light = LOOK_IN(colour) * (halo * 0.55 + ray * 0.9) + vec3(1.0, 0.98, 0.92) * heart * 1.2;
	float clear = hole > 0.0 ? smoothstep(hole * 0.72, hole * 1.02, r * size) : 1.0;
	ALBEDO = LOOK_OUT(light * strength * clear * smoothstep(0.0, 0.38, height - ground));
	ALPHA = 1.0;
}
