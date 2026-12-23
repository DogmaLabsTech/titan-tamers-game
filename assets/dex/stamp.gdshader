shader_type canvas_item;
// Rubber-stamp ink: whatever the node draws, worn through where the paper is rough.

uniform sampler2D grain : filter_linear_mipmap, repeat_enable;
varying vec2 at;

void vertex() {
	at = VERTEX;
}

void fragment() {
	float g = texture(grain, at / 300.0).r;
	float broad = texture(grain, at / 1100.0 + 0.2).r;
	COLOR.a *= smoothstep(0.24, 0.40, g * 0.7 + broad * 0.3 + 0.03) * mix(0.58, 1.05, smoothstep(0.30, 0.70, broad * 0.6 + g * 0.4));
}
