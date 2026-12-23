shader_type canvas_item;
// Makes the world's last frame small and soft on the graphics chip (MenuBackdrop): sixteen soft looks spread
// over the patch each new point stands for.

// One new point's patch, in shares of the picture.
uniform vec2 patch_size = vec2(0.01, 0.01);

void fragment() {
	vec3 sum = vec3(0.0);
	for (int y = 0; y < 4; y++) {
		for (int x = 0; x < 4; x++) {
			sum += texture(TEXTURE, UV + (vec2(float(x), float(y)) - 1.5) * 0.34 * patch_size).rgb;
		}
	}
	COLOR = vec4(sum / 16.0, 1.0);
}
