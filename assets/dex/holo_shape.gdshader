shader_type canvas_item;
render_mode blend_premul_alpha;
// A titan not caught yet in Glim's light: only its outline and its eyes are told, as a dark blue shape with a bright edge.
// TEXTURE (take_photos.gd): alpha the shape, red its eyes, green how far inside its outline a spot is.

uniform vec4 beam : source_color = vec4(0.42, 0.93, 1.0, 1.0);
uniform float tall = 600.0;
varying vec4 tone;

void vertex() {
	tone = COLOR;
}

void fragment() {
	float waver = 0.0016 * sin(UV.y * 80.0 + TIME * 2.0);
	vec4 t = texture(TEXTURE, UV + vec2(waver, 0.0));
	float far = 0.0;
	for (int k = 0; k < 8; k++) {
		vec2 way = vec2(cos(float(k) * 0.7854), sin(float(k) * 0.7854));
		far += texture(TEXTURE, UV + way * 0.030).a * 0.125;
	}
	float shape = smoothstep(0.35, 0.65, t.a);
	float edge = shape * (1.0 - smoothstep(0.02, 0.16, t.g));
	float eyes = smoothstep(0.35, 0.65, t.r) * shape;
	float lines = 0.5 + 0.5 * sin((UV.y * tall / 5.0 + TIME * 1.6) * 6.2832);
	vec3 all = tone.rgb + beam.rgb * (0.045 + 0.055 * lines + 0.24 * UV.y * UV.y);
	all = all * shape + beam.rgb * (edge * 0.92 + eyes * 0.85 + far * (1.0 - shape) * 0.28);
	COLOR = vec4(all * tone.a, shape * 0.94 * tone.a);
}
