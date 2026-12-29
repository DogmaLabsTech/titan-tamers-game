shader_type canvas_item;
// A mode card's face and picture: full colour at grey 0 (the card in front), washed out and a little
// darker at grey 1 (the cards beside it), so they stay readable but clearly not chosen.

uniform float grey : hint_range(0.0, 1.0) = 0.0;
// How dark a fully grey card is (1 = as bright as the colour one).
uniform float dim : hint_range(0.0, 1.0) = 0.72;

void fragment() {
	// COLOR already holds the picture times the node's colour (Godot 4): multiplying by the texture
	// again would draw it darker than it is.
	vec4 c = COLOR;
	float light = dot(c.rgb, vec3(0.299, 0.587, 0.114));
	c.rgb = mix(c.rgb, vec3(light) * dim + vec3(0.035, 0.024, 0.085) * (1.0 - light), grey);
	COLOR = c;
}
