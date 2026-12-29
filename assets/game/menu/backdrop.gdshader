shader_type canvas_item;
// Behind every page of the pause menu: the stopped world as a small still picture (MenuBackdrop, soften.gdshader), out of focus
// and in a late, warm light, a little darker at the edges and under the bottom line so pale words read on it, with
// a few drifting lights. Without a picture (no world): a soft blue-green. shown: 0 clear, 1 covering.

uniform sampler2D world : source_color, filter_linear, repeat_disable;
uniform float has_world : hint_range(0.0, 1.0) = 0.0;
uniform float shown : hint_range(0.0, 1.0) = 1.0;
uniform float wide = 1.334;
uniform vec4 top_colour : source_color = vec4(0.10, 0.27, 0.50, 1.0);
uniform vec4 low_colour : source_color = vec4(0.18, 0.50, 0.55, 1.0);

float hash(float n) {
	return fract(sin(n * 91.345) * 4758.545);
}

void fragment() {
	vec3 col = mix(top_colour.rgb, low_colour.rgb, smoothstep(0.0, 0.95, UV.y));
	if (has_world > 0.0) {
		col = mix(col, texture(world, UV).rgb * vec3(0.86, 0.84, 0.83) + vec3(0.01, 0.015, 0.06), 0.83 * has_world);
	}
	// The sun, low on the upper right.
	col += vec3(0.39, 0.25, 0.09) * smoothstep(1.1, 0.0, length((UV - vec2(0.86, 0.04)) * vec2(wide, 1.0))) * 0.50;
	// Under the page's name and the bottom line.
	col *= 1.0 - 0.36 * smoothstep(0.19, 0.0, UV.y);
	col = mix(col, col * vec3(0.40, 0.46, 0.52), smoothstep(0.87, 0.985, UV.y));
	// Drifting lights, like fireflies over the grass.
	for (int i = 0; i < 12; i++) {
		float n = float(i);
		vec2 at = vec2(fract(hash(n) + TIME * 0.004 * (0.4 + hash(n + 9.0))), fract(hash(n + 3.0) - TIME * 0.007 * (0.4 + hash(n + 5.0))));
		at.x += sin(TIME * 0.3 + n) * 0.012;
		float d = length((UV - at) * vec2(wide, 1.0));
		float beat = 0.5 + 0.5 * sin(TIME * (0.6 + hash(n + 1.0)) + n * 2.0);
		col += vec3(1.0, 0.86, 0.5) * smoothstep(0.012, 0.0, d) * 0.34 * beat;
	}
	col *= 1.0 - 0.20 * smoothstep(0.45, 1.05, length((UV - 0.5) * vec2(1.1, 1.0)));
	// A grain too fine to see, so the soft colours never show steps.
	col += (hash(UV.x * 71.0 + UV.y * 173.0) - 0.5) / 200.0;
	COLOR = vec4(col, shown);
}
