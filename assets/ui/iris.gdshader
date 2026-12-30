shader_type canvas_item;
render_mode unshaded, blend_premul_alpha;

// The veil's colour is the ink. Its alpha tells how far the circle has closed.
uniform vec4 sky : source_color;
uniform vec4 sun : source_color;

void fragment() {
	// Measure both ways in screen heights, right out to the corners.
	vec2 size = vec2(SCREEN_PIXEL_SIZE.y / SCREEN_PIXEL_SIZE.x, 1.0);
	vec2 p = (UV - 0.5) * size;
	float d = length(p);
	float closed = COLOR.a;
	float ball = smoothstep(0.75, 0.89, closed);
	float radius = mix(length(size) * 0.5 + 0.03, 0.065, smoothstep(0.0, 0.89, closed));
	float edge = d - radius;
	float soft = mix(0.025, 0.002, ball);
	float cover = smoothstep(-soft, soft, edge);
	vec3 ink = COLOR.rgb;
	float rim = 1.0 - smoothstep(0.0, 0.048, abs(edge));
	vec3 paint = mix(ink, sky.rgb, 0.36 * rim);
	paint = mix(paint, sun.rgb, 0.7 * (1.0 - smoothstep(0.001, 0.008, abs(edge - 0.005))));
	paint *= cover;

	// The little circle fills with the Tamer Ball's blue glass, gold belt and star.
	if (ball > 0.0 && edge < soft) {
		vec2 q = p / radius;
		float light = 1.0 - smoothstep(0.0, 1.6, length(q + vec2(0.32, 0.5)));
		vec3 glass = mix(ink, sky.rgb, 0.2 + 0.8 * light);
		float gleam = length((q + vec2(0.35, 0.58)) * vec2(0.7, 1.4));
		glass = mix(glass, vec3(1.0), 0.7 * (1.0 - smoothstep(0.07, 0.15, gleam)));
		q.y -= 0.08;
		float belt = abs(q.y + 0.11 * q.x * q.x);
		float gold = min(belt - 0.06, 0.92 - d / radius);
		glass = mix(sun.rgb, glass, smoothstep(-0.016, 0.016, gold));
		glass = mix(ink, glass, smoothstep(0.32, 0.36, length(q)));
		float star = max(abs(q.x), abs(q.y)) + 1.7 * min(abs(q.x), abs(q.y));
		glass = mix(sun.rgb, glass, smoothstep(0.43, 0.48, star));
		paint += glass * ball * (1.0 - cover);
	}
	COLOR = vec4(paint, mix(cover, 1.0, ball));
}
