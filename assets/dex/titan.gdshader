shader_type canvas_item;
render_mode blend_premul_alpha;
// A titan on the ground of its painted home: the page's living picture (a see-through view in linear light) or its photo
// on a card (a file). The brightest light is rounded off, so pale fur and foam keep their shape; a wide soft shadow lies
// round its feet (the dark ones right under them are in the picture: DexGround), and blades of grass before them.
// squash: it stretches and squashes on its feet.

// A SubViewport's picture: linear light (use_hdr_2d), its colours multiplied by their alpha. A file is neither.
uniform bool living = false;
uniform bool linear_light = false;
uniform float exposure = 1.22;
uniform vec2 squash = vec2(1.0, 1.0);
uniform float shadow : hint_range(0.0, 1.0) = 0.30;
uniform vec4 shade : source_color = vec4(0.10, 0.06, 0.14, 1.0);
// The wide shadow's middle and half size, in shares of the picture.
uniform vec2 shadow_at = vec2(0.5, 0.90);
uniform vec2 shadow_size = vec2(0.3, 0.05);
uniform float blades = 0.0;
uniform vec4 blade_low : source_color = vec4(0.24, 0.55, 0.16, 1.0);
uniform vec4 blade_high : source_color = vec4(0.62, 0.84, 0.32, 1.0);

varying vec4 tone;

void vertex() {
	tone = COLOR;
}

vec3 to_screen(vec3 c) {
	return mix(c * 12.92, 1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), c));
}

// Rounds off the light over KNEE: half all three colours alike (a bright colour keeps its hue), half each by itself (it
// grows paler, as in a photo).
const float KNEE = 0.42;
const float REACH = 2.6;

vec3 curve(vec3 c) {
	vec3 over = clamp((c - KNEE) / (REACH - KNEE), vec3(0.0), vec3(1.0));
	return min(c, vec3(KNEE)) + (0.97 - KNEE) * (vec3(1.0) - pow(vec3(1.0) - over, vec3(2.6)));
}

vec3 roll(vec3 c) {
	c = max(c, vec3(0.0));
	float most = max(max(c.r, c.g), max(c.b, 0.0001));
	return mix(c * curve(vec3(most)).r / most, curve(c), 0.55);
}

// What the picture `t` has at `uv`: colour (times alpha, as the screen wants it) and alpha. (TEXTURE itself cannot be handed to
// a function: the headless compiler refuses it.)
vec4 titan(vec4 t, vec2 uv) {
	if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) {
		return vec4(0.0);
	}
	if (!living) {
		return vec4(t.rgb * t.a, t.a);
	}
	if (t.a < 0.002) {
		return vec4(0.0);
	}
	vec3 c = t.rgb / t.a;
	if (linear_light) {
		c = to_screen(roll(c * exposure));
	}
	return vec4(clamp(c, vec3(0.0), vec3(1.0)) * t.a, t.a);
}

float hash(vec2 p) {
	p = fract(p * vec2(0.3183, 0.3678) + 0.1);
	p *= 17.0;
	return fract(p.x * p.y * (p.x + p.y));
}

// Tufts of long and short blades, thinner to the sides: rgb, and how much of it is here.
vec4 grass(vec2 uv, float line) {
	vec4 all = vec4(0.0);
	float aside = abs(uv.x - shadow_at.x) / shadow_size.x;
	for (float row = 0.0; row < 4.0; row++) {
		float across = uv.x * blades * (0.72 + 0.16 * row) + row * 0.37;
		vec2 id = vec2(floor(across), row);
		float tuft = 0.5 + 0.5 * sin(id.x * 1.9 + row * 2.3);
		float tall = mix(0.022, 0.095, hash(id) * (0.35 + 0.65 * tuft));
		tall *= step(aside * 0.95 - 0.25, hash(id + 13.0)) * (1.0 - smoothstep(0.75, 1.35, aside));
		float foot = line + 0.030 * (hash(id + 5.0) - 0.5) + 0.004 * row;
		float up = (foot - uv.y) / max(tall, 0.0001);
		float sway = 0.10 * sin(TIME * 1.3 + id.x * 0.7 + row);
		float lean = ((hash(id + 7.0) - 0.5) * 1.3 + sway) * up * up;
		float wide = 0.34 * (1.0 - up * up);
		float here = step(0.0, up) * step(up, 1.0) * (1.0 - smoothstep(wide - 0.16, wide, abs(fract(across) - 0.5 - lean * 0.5)));
		here *= smoothstep(0.0, 0.45, up) * step(0.006, tall);
		vec3 c = mix(blade_low.rgb, blade_high.rgb, up * (0.55 + 0.6 * hash(id + 3.0)));
		all = mix(all, vec4(c, 1.0), here);
	}
	return all;
}

void fragment() {
	vec2 uv = (UV - vec2(0.5, shadow_at.y)) / squash + vec2(0.5, shadow_at.y);
	// The living picture is drawn finer than the screen: four looks a pixel make its edges soft.
	vec4 t;
	if (living) {
		vec2 dx = dFdx(uv) * 0.25;
		vec2 dy = dFdy(uv) * 0.25;
		t = 0.25 * (titan(texture(TEXTURE, uv + dx + dy), uv + dx + dy) + titan(texture(TEXTURE, uv + dx - dy), uv + dx - dy) + titan(texture(TEXTURE, uv - dx + dy), uv - dx + dy) + titan(texture(TEXTURE, uv - dx - dy), uv - dx - dy));
	} else {
		t = titan(texture(TEXTURE, uv), uv);
	}
	float under = shadow * (1.0 - smoothstep(0.0, 1.0, length((UV - shadow_at) / shadow_size)));
	vec4 all = vec4(t.rgb + shade.rgb * under * (1.0 - t.a), t.a + under * (1.0 - t.a));
	float line = shadow_at.y + shadow_size.y * 0.62;
	if (blades > 0.0 && UV.y > line - 0.13 && UV.y < line + 0.04) {
		vec4 before = grass(UV, line);
		all = mix(all, vec4(before.rgb, 1.0), before.a);
	}
	COLOR = vec4(all.rgb * tone.rgb * tone.a, all.a * tone.a);
}
