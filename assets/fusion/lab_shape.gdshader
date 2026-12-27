shader_type spatial;
// A titan as a shape of light in the Fusion Lab (FusionLab): one that is not there yet. Dark inside, bright at its
// outline, with thin lines running up it; `left` and `right` meet in the middle of it (a mix wears both its parents' colours).
render_mode unshaded, blend_mix, cull_back, shadows_disabled, fog_disabled, depth_draw_always;

uniform vec3 left : source_color = vec3(0.45, 0.75, 1.0);
uniform vec3 right : source_color = vec3(0.45, 0.75, 1.0);
uniform vec3 inside : source_color = vec3(0.05, 0.09, 0.24);
uniform float middle = 0.0;
uniform float clock = 0.0;
uniform float show : hint_range(0.0, 1.0) = 1.0;
varying vec3 at;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float edge = 1.0 - clamp(dot(normalize(NORMAL), VIEW), 0.0, 1.0);
	vec3 light = mix(left, right, smoothstep(-0.28, 0.28, at.x - middle + 0.08 * sin(at.y * 5.0 + clock)));
	float lines = smoothstep(0.55, 1.0, sin(at.y * 62.0 - clock * 3.0) * 0.5 + 0.5);
	float rim = pow(edge, 1.7);
	ALBEDO = mix(mix(inside, light, 0.22), light * 1.25, clamp(rim * 1.5 + lines * 0.16, 0.0, 1.0));
	ALPHA = show * clamp(0.80 + 0.30 * rim, 0.0, 1.0);
}
