shader_type canvas_item;
// Wind in a painted layer: the picture is pushed sideways by slow waves, most far from the edge it
// is held by. Leaves hanging into the top corner are held at the top; grass and a bush growing up
// from the bottom are held at the bottom.

uniform float amount = 0.004; // the biggest push, as a share of the layer's width
uniform float speed = 0.9;
uniform float waves = 6.0; // how many waves run down the layer
uniform bool held_at_top = false;

// The node's own colour (its modulate), without the picture: in fragment() COLOR already holds the
// picture at UV (Godot 4), and the picture is read again at the pushed spot.
varying vec4 tint;

void vertex() {
	tint = COLOR;
}

void fragment() {
	float free_end = held_at_top ? UV.y : 1.0 - UV.y;
	float push = sin(TIME * speed + UV.y * waves) + 0.4 * sin(TIME * speed * 2.3 + UV.x * waves * 1.7);
	vec2 at = UV + vec2(push * amount * free_end, 0.0);
	// Last light grazes the tips. The low grass and the path stay in the blue of evening.
	vec4 c = texture(TEXTURE, at);
	float tips = free_end * free_end * (0.86 + 0.10 * push);
	c.rgb = c.rgb * (vec3(0.90, 1.16, 1.15) + vec3(0.96, 0.79, 0.14) * tips)
			+ vec3(0.032, 0.045, 0.085) + vec3(0.065, 0.029, 0.0) * tips;
	COLOR = c * tint;
}
