shader_type spatial;
// Where the drops land round the tamer (scripts/story/weather.gd): a little crown of water that jumps up and falls,
// and a ring that runs out flat under it. One card each, turned to the camera, all in one draw. INSTANCE_CUSTOM.x says
// when in the round of `clock` a splash is born; Weather moves it to a new spot just then, while it is not to be seen.
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, cull_disabled, fog_disabled;

uniform vec4 colour : source_color = vec4(0.9, 0.95, 1.0, 0.8);
uniform float clock = 0.0;
// How wide one is (m).
uniform float size = 0.24;

varying float age;
varying float squash;

void vertex() {
	age = fract(clock - INSTANCE_CUSTOM.x);
	vec3 foot = MODEL_MATRIX[3].xyz;
	vec3 to_eye = CAMERA_POSITION_WORLD - foot;
	// A ring lying on the ground looks as flat as the eye is low.
	squash = clamp(to_eye.y / max(length(to_eye), 0.01), 0.12, 1.0);
	float wide = size * mix(0.75, 1.25, INSTANCE_CUSTOM.y);
	vec3 at = foot + INV_VIEW_MATRIX[0].xyz * VERTEX.x * wide + INV_VIEW_MATRIX[1].xyz * (VERTEX.y + 0.3) * wide;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(at, 1.0);
}

float spot(vec2 p, vec2 at, float r) {
	return 1.0 - smoothstep(r * 0.4, r, length(p - at));
}

void fragment() {
	// x -1 to 1, y 0 at the foot.
	vec2 p = vec2(UV.x * 2.0 - 1.0, (1.0 - UV.y) * 2.0 - 0.4);
	float r = length(vec2(p.x, p.y / squash));
	float ring = (1.0 - smoothstep(0.0, 0.13, abs(r - 0.15 - 0.75 * sqrt(age)))) * (1.0 - age) * 0.8;
	// The crown: three beads thrown up and out.
	float up = 4.0 * age * (1.0 - age);
	float beads = max(spot(p, vec2(-0.5 * age - 0.05, up * 0.75), 0.13), max(spot(p, vec2(0.45 * age + 0.03, up * 0.95), 0.14), spot(p, vec2(0.08, up * 1.2), 0.11)));
	ALBEDO = colour.rgb;
	ALPHA = colour.a * max(ring, beads * (1.0 - age * age));
}
