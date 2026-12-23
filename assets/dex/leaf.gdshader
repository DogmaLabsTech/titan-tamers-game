shader_type canvas_item;
// A page of the Titan-dex being turned, over the whole open book. Its front is `old`, a copy of what was on the screen
// when it began; its back is the page it uncovers on the other side, read from the screen under it (that page is there
// already and alive). Where the leaf has not come down yet the old page still lies; where it lifted off, the new one.
// turn: 1 flat where it was, 0 upright, -1 flat on the other side. way: 1 from right to left, -1 from left to right.

uniform sampler2D old : filter_linear;
uniform sampler2D screen : hint_screen_texture, filter_linear, repeat_disable;
uniform sampler2D grain : filter_linear_mipmap, repeat_enable;
uniform bool has_old = false;
uniform vec4 paper : source_color = vec4(0.985, 0.949, 0.858, 1.0);
uniform vec2 size = vec2(1200.0, 800.0);
// How much of the screen one of the node's pixels is.
uniform vec2 per_pixel = vec2(0.001);
uniform float room = 28.0;
uniform float turn : hint_range(-1.0, 1.0) = 1.0;
uniform float way = 1.0;

const float CORNER = 20.0;

void fragment() {
	vec2 p = UV * size;
	float fold = size.x * 0.5;
	float wide = size.x * 0.5 - room;
	float high = size.y * 0.5;
	// Across from the fold: more than 0 on the side the leaf came from.
	float x = (p.x - fold) * way;
	float up = sqrt(max(0.0, 1.0 - turn * turn));
	float flat_part = max(abs(turn), 0.0001);
	bool on_leaf_side = x * turn > 0.0;
	// Where on the leaf this is: it bends (its free edge lags), and what is nearer to us is a little bigger.
	float share = abs(x) / (wide * flat_part);
	bool over_edge = share > 1.0;  // (Past the free edge the bend would fold back in.)
	float along = share + 0.42 * up * share * (1.0 - share);
	float nearer = 1.0 + 0.045 * up * sin(min(along, 1.0) * 1.5708);
	vec2 q = vec2(along * wide, high + (p.y - high) / nearer);
	vec2 inside = vec2(wide - 3.0, high - room - 2.0);
	float edge = max(q.x - inside.x, abs(q.y - high) - inside.y);
	vec2 corner = vec2(q.x - inside.x, abs(q.y - high) - inside.y) + CORNER;
	if (corner.x > 0.0 && corner.y > 0.0) {
		edge = length(corner) - CORNER;
	}
	float leaf = on_leaf_side && !over_edge ? (1.0 - smoothstep(-0.7, 0.7, edge)) : 0.0;
	vec4 under = vec4(0.0);
	bool within = p.y > room - 6.0 && p.y < size.y - room + 16.0;
	if (x < 0.0 && within) {
		under = vec4(has_old ? texture(old, SCREEN_UV).rgb : paper.rgb, 1.0);
	}
	// The leaf's shadow on the pages, ahead of its free edge and all over when it is low.
	float reach = wide * flat_part;
	float dark = 0.0;
	if (within && abs(x) < wide) {
		float ahead = abs(x) - (on_leaf_side ? reach : 0.0);
		dark = 0.42 * exp(-max(ahead, 0.0) / (18.0 + 150.0 * up)) * smoothstep(0.0, 0.25, up);
		dark *= on_leaf_side ? 1.0 : 0.6 * up;
	}
	under = vec4(under.rgb * (1.0 - dark), max(under.a, dark));
	vec3 c = paper.rgb;
	if (leaf > 0.0) {
		vec2 there = vec2(fold + q.x * way * sign(turn), q.y);
		vec2 uv = SCREEN_UV + (there - p) * per_pixel;
		if (turn > 0.0) {
			c = has_old ? texture(old, uv).rgb : paper.rgb;
		} else {
			c = texture(screen, uv).rgb;
		}
		float g = texture(grain, q / 420.0).r;
		// Light runs over the bend; the side turned away from the sun is darker.
		float facing = turn > 0.0 ? 1.0 - 0.34 * up : 1.0 - 0.20 * up;
		float bend = 0.16 * up * sin(share * 3.1416) - 0.20 * up * exp(-share * 7.0);
		c *= facing + bend + 0.05 * up * (g - 0.5);
		c = mix(c, vec3(1.0, 0.985, 0.94), 0.55 * smoothstep(-3.5, -0.8, edge) * smoothstep(0.02, 0.2, up));
	}
	COLOR = vec4(mix(under.rgb, c, leaf), max(under.a, leaf)) * vec4(1.0, 1.0, 1.0, COLOR.a);
}
