// A titan not found yet (CardBinder): only its shape, in one colour, a little lighter at the top.
shader_type canvas_item;

varying vec4 tint;

void vertex() {
	tint = COLOR;
}

void fragment() {
	COLOR = vec4(tint.rgb * mix(1.15, 0.80, UV.y), texture(TEXTURE, UV).a * tint.a);
}
