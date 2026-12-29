shader_type canvas_item;
render_mode blend_premul_alpha;
// A 3D model's picture (a see-through SubViewport) on the menu's paper: its soft edges come out already
// multiplied by their alpha, so they are put on the same way (no dark fringe). shadow: a soft shadow on the
// ground under it. blades: so many blades of grass across the picture stand before its feet. empty: 1 pale and
// nearly without colour (none left). asleep: 1 dimmer and bluer (a worn-out titan). squash, slide and turn (round
// the middle of its lower edge) move the picture inside its window, so a hop never sticks out of it.

// True when the view is drawn in linear light (MenuIcon.make_view: use_hdr_2d, every renderer but Compatibility).
uniform bool linear_light = false;
uniform float empty : hint_range(0.0, 1.0) = 0.0;
uniform float asleep : hint_range(0.0, 1.0) = 0.0;
uniform vec2 squash = vec2(1.0, 1.0);
uniform float slide = 0.0;
uniform float turn = 0.0;
uniform float blades = 0.0;
uniform float shadow : hint_range(0.0, 1.0) = 0.34;
// The shadow's middle and half size, in shares of the picture.
uniform vec2 shadow_at = vec2(0.5, 0.90);
uniform vec2 shadow_size = vec2(0.3, 0.05);
// A picture that is cut off by its window (a titan's head and shoulders): the window's size and round corners.
uniform vec2 size = vec2(100.0, 100.0);
uniform float corner = 0.0;

varying vec4 tone;
varying vec2 at;

void vertex() {
	tone = COLOR;
	at = VERTEX;
}

vec3 to_screen(vec3 c) {
	return mix(c * 12.92, 1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), c));
}

float hash(vec2 p) {
	p = fract(p * vec2(0.3183, 0.3678) + 0.1);
	p *= 17.0;
	return fract(p.x * p.y * (p.x + p.y));
}

// The grass before the feet: rgb, and how much of it is here. Tufts of long and short blades, thinner to the sides.
vec4 grass(vec2 uv, float line) {
	vec4 all = vec4(0.0);
	float aside_from = abs(uv.x - shadow_at.x) / shadow_size.x;
	for (float row = 0.0; row < 4.0; row++) {
		float across = uv.x * blades * (0.72 + 0.16 * row) + row * 0.37;
		vec2 id = vec2(floor(across), row);
		float tuft = 0.5 + 0.5 * sin(id.x * 1.9 + row * 2.3);
		float tall = mix(0.022, 0.105, hash(id) * (0.35 + 0.65 * tuft));
		// Not every blade grows, fewer and fewer to the sides.
		tall *= step(aside_from * 0.95 - 0.25, hash(id + 13.0)) * smoothstep(1.35, 0.75, aside_from);
		float foot = line + 0.030 * (hash(id + 5.0) - 0.5) + 0.004 * row;
		float up = (foot - uv.y) / max(tall, 0.0001);
		float lean = (hash(id + 7.0) - 0.5) * 1.3 * up * up;
		float wide = 0.34 * (1.0 - up * up);
		float here = step(0.0, up) * step(up, 1.0) * smoothstep(wide, wide - 0.16, abs(fract(across) - 0.5 - lean * 0.5));
		here *= smoothstep(0.0, 0.45, up) * step(0.006, tall);
		vec3 c = mix(vec3(0.13, 0.38, 0.18), vec3(0.78, 0.91, 0.32), up * (0.55 + 0.6 * hash(id + 3.0)));
		all = mix(all, vec4(c, 1.0), here);
	}
	return all;
}

void fragment() {
	vec2 from = UV - vec2(0.5 + slide, 1.0);
	if (turn != 0.0) {
		vec2 far = from * size;
		from = vec2(far.x * cos(turn) + far.y * sin(turn), far.y * cos(turn) - far.x * sin(turn)) / size;
	}
	vec2 uv = from / squash + vec2(0.5, 1.0);
	if (corner > 0.0) {
		uv.y = min(uv.y, 0.995);  // Its shoulders go on below the window.
	}
	float here = step(0.0, uv.x) * step(uv.x, 1.0) * step(0.0, uv.y) * step(uv.y, 1.0);
	vec4 t = texture(TEXTURE, uv) * here;
	vec3 c = t.a > 0.002 ? t.rgb / t.a : vec3(0.0);
	if (linear_light) {
		c = to_screen(clamp(c, vec3(0.0), vec3(1.0)));
	}
	float light = dot(c, vec3(0.3, 0.55, 0.15));
	c = mix(c, mix(mix(vec3(light), c, 0.38), vec3(0.93, 0.92, 0.90), 0.30), empty);
	c = mix(c, mix(vec3(light), c, 0.55) * vec3(0.66, 0.72, 0.92), asleep);
	t.rgb = c * t.a;
	float under = min(0.82, shadow * 1.32) * smoothstep(1.0, 0.16, length((UV - vec2(slide, 0.0) - shadow_at) / shadow_size));
	vec4 all = vec4(t.rgb + vec3(0.05, 0.05, 0.12) * under * (1.0 - t.a), t.a + under * (1.0 - t.a));
	float line = shadow_at.y + shadow_size.y * 0.62;
	// (Only in the band the blades can reach.)
	if (blades > 0.0 && UV.y > line - 0.13 && UV.y < line + 0.04) {
		vec4 before = grass(UV - vec2(slide, 0.0), line);
		all = mix(all, vec4(before.rgb * (1.0 - 0.7 * empty) + 0.5 * empty, 1.0), before.a * (1.0 - 0.45 * empty));
	}
	if (corner > 0.0) {
		vec2 q = abs(at - size * 0.5) - size * 0.5 + corner;
		all *= 1.0 - smoothstep(-0.8, 0.8, length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - corner);
	}
	COLOR = vec4(all.rgb * tone.rgb * tone.a, all.a * tone.a);
}
