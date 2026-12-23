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
	COLOR = texture(TEXTURE, at) * tint;
}
