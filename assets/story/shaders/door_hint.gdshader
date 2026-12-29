shader_type spatial;
// The arrow before a door that can be gone into (DoorHint, scripts/story/door_hint.gd): a round-cornered arrowhead that
// always faces the camera and bobs, cream with a dark rim like the town's floating words. Unlit: it shows at any hour.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "res://assets/story/shaders/town_noise.gdshaderinc"

uniform float shown = 0.0;
uniform vec3 light : source_color = vec3(1.0, 0.95, 0.76);
uniform vec3 edge : source_color = vec3(0.16, 0.12, 0.2);

const float BOB = 0.07;
const float ROUND = 0.13;
const float EDGE = 0.13;

void vertex() {
	vec3 middle = vec3(0.0, BOB * town_wave(TIME, 4.2, 0.0), 0.0);
	vec2 corner = VERTEX.xy * mix(0.6, 1.0, shown);
	mat3 back = transpose(mat3(normalize(MODEL_MATRIX[0].xyz), normalize(MODEL_MATRIX[1].xyz), normalize(MODEL_MATRIX[2].xyz)));
	VERTEX = middle + back * (INV_VIEW_MATRIX[0].xyz * corner.x + INV_VIEW_MATRIX[1].xyz * corner.y);
}

// How far `p` is from the triangle a, b, c (negative inside).
float from_triangle(vec2 p, vec2 a, vec2 b, vec2 c) {
	vec2 e0 = b - a, e1 = c - b, e2 = a - c;
	vec2 v0 = p - a, v1 = p - b, v2 = p - c;
	vec2 q0 = v0 - e0 * clamp(dot(v0, e0) / dot(e0, e0), 0.0, 1.0);
	vec2 q1 = v1 - e1 * clamp(dot(v1, e1) / dot(e1, e1), 0.0, 1.0);
	vec2 q2 = v2 - e2 * clamp(dot(v2, e2) / dot(e2, e2), 0.0, 1.0);
	float s = sign(e0.x * e2.y - e0.y * e2.x);
	vec2 d = min(min(vec2(dot(q0, q0), s * (v0.x * e0.y - v0.y * e0.x)), vec2(dot(q1, q1), s * (v1.x * e1.y - v1.y * e1.x))),
			vec2(dot(q2, q2), s * (v2.x * e2.y - v2.y * e2.x)));
	return -sqrt(d.x) * sign(d.y);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float d = from_triangle(p, vec2(-0.58, -0.36), vec2(0.58, -0.36), vec2(0.0, 0.46)) - ROUND;
	float soft = max(fwidth(d), 0.001);
	float inner = 1.0 - smoothstep(-soft, soft, d);
	float outer = 1.0 - smoothstep(-soft, soft, d - EDGE);
	ALBEDO = mix(edge, light, inner);
	ALPHA = outer * shown;
}
