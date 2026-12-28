shader_type canvas_item;
// The catch game's hush: the field dims to a soft plum away from the wild titan, which stays in the light.
uniform vec2 box = vec2(1366.0, 1024.0);
uniform vec2 at = vec2(960.0, 420.0);
uniform vec4 dark : source_color = vec4(0.13, 0.05, 0.20, 0.66);
uniform float clear = 210.0;
uniform float beat : hint_range(0.0, 1.0) = 0.0;
uniform float shown : hint_range(0.0, 1.0) = 1.0;

void fragment() {
	float d = distance(UV * box, at);
	float veil = smoothstep(clear * (1.0 + 0.10 * beat), clear + 620.0, d);
	vec3 plum = mix(vec3(0.34, 0.065, 0.25), dark.rgb, veil);
	COLOR = vec4(plum, dark.a * veil * shown);
}
