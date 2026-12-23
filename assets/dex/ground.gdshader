shader_type spatial;
render_mode unshaded, depth_draw_never, shadows_disabled;
// The shadow right under a titan's feet: `slice` is a small picture from below of the lowest part of it (DexGround),
// laid on the ground softly.

uniform sampler2D slice : filter_linear, repeat_disable;
uniform vec4 shade : source_color = vec4(0.10, 0.06, 0.14, 1.0);
uniform float much : hint_range(0.0, 1.0) = 0.62;
uniform float soft = 0.022;

void fragment() {
	// (Seen from below, left is right.)
	vec2 at = vec2(1.0 - UV.x, UV.y);
	float here = texture(slice, at).a * 0.16;
	for (int k = 0; k < 8; k++) {
		vec2 way = vec2(cos(float(k) * 0.7854), sin(float(k) * 0.7854));
		here += texture(slice, at + way * soft * 0.5).a * 0.06;
		here += texture(slice, at + way * soft).a * 0.045;
	}
	ALBEDO = shade.rgb;
	ALPHA = much * smoothstep(0.0, 0.85, here);
}
