shader_type canvas_item;
// The cues' flat shapes and words get a light wash of brushwork, so they sit in the painted world.
uniform sampler2D brush : repeat_enable, filter_linear_mipmap;
uniform float strength = 0.17;
varying vec2 at;

void vertex() {
	at = VERTEX;
}

void fragment() {
	float broad = texture(brush, at / vec2(1500.0, 420.0)).r;
	float fine = texture(brush, at / vec2(900.0, 160.0) + 0.37).r;
	COLOR.rgb *= 1.0 + (broad * 0.6 + fine * 0.4 - 0.5) * strength;
}
