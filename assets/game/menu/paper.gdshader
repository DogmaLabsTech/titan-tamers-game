shader_type canvas_item;
// Painted paper: puts a soft brush grain and a little light from above on whatever flat box the node draws
// (a StyleBoxFlat: its points are in pixels of the node). MenuLook.painted().

// How strong the brush strokes are, and how much the top is lighter than the bottom.
uniform float strength : hint_range(0.0, 0.3) = 0.05;
uniform float light : hint_range(0.0, 0.3) = 0.05;
uniform float tall = 200.0;
varying vec2 at;

float hash(vec2 p) {
	p = fract(p * vec2(0.3183, 0.3678) + 0.1);
	p *= 17.0;
	return fract(p.x * p.y * (p.x + p.y));
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	at = VERTEX;
}

void fragment() {
	// Long strokes a little off level, a second set across them, and broad soft patches.
	vec2 along = vec2(at.x * 0.96 + at.y * 0.28, at.y * 0.96 - at.x * 0.28);
	float strokes = noise(along * vec2(0.018, 0.16)) * 0.55 + noise(along.yx * vec2(0.022, 0.12) + 31.0) * 0.45;
	float patches = noise(at * 0.011 + 7.0);
	float tone = (strokes - 0.5) * strength + (patches - 0.5) * strength * 1.4;
	tone += light * (0.5 - clamp(at.y / max(tall, 1.0), 0.0, 1.0));
	COLOR.rgb = clamp(COLOR.rgb * (1.0 + tone), 0.0, 1.0);
}
