shader_type canvas_item;
// A bar painted with a flat brush (MenuMeter's shapes, in their own colours): streaks along it, thicker paint at its
// lower edge, and the paper just showing through.

uniform sampler2D grain : filter_linear_mipmap, repeat_enable;
uniform vec2 size = vec2(300.0, 22.0);
// Another part of the paint for every bar.
uniform float seed = 0.0;

varying vec2 at;

void vertex() {
	at = VERTEX;
}

void fragment() {
	float streak = texture(grain, vec2(at.x / 1700.0 + seed, at.y / 95.0 + seed)).r;
	float fine = texture(grain, at / 210.0 + seed).r;
	float down = clamp(at.y / size.y, 0.0, 1.0);
	COLOR.rgb *= 0.80 + 0.46 * streak + 0.12 * (fine - 0.5);
	COLOR.rgb *= 1.07 - 0.22 * smoothstep(0.55, 1.0, down);
	COLOR.a *= 1.0 - 0.32 * smoothstep(0.56, 0.78, 1.0 - streak + 0.3 * (fine - 0.5));
}
