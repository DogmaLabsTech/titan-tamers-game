shader_type canvas_item;
render_mode blend_premul_alpha;
// A titan's picture (a see-through SubViewport, or one taken from it) in a round-cornered window. Its soft edges come
// out already multiplied by their alpha and are put on the same way, so there is no dark fringe.
// dim: a worn-out titan, bluer and quieter.

// True when the view is drawn in linear light (TeamStudio.view: use_hdr_2d).
uniform bool linear_light = false;
uniform vec2 size = vec2(100.0, 100.0);
uniform float radius = 18.0;
uniform float dim : hint_range(0.0, 1.0) = 0.0;
// The air of the place: everything seen in it takes a little of its colour, more of it down by the ground.
uniform vec3 air = vec3(1.0);
uniform vec3 ground = vec3(1.0);
// How far down the ground is (0 top, 1 bottom).
uniform float feet = 1.2;
// How much of the air's colour lies over it (rgb: the colour).
uniform vec4 haze = vec4(0.0);
// The light behind it, along the edges that look that way (rim_way: from an edge towards the light, in shares of the
// picture): its colour, and how strong it is.
uniform vec4 rim = vec4(0.0);
uniform vec2 rim_way = vec2(0.0);
// 1: a square picture fills the window whatever its shape, its middle kept (a face).
uniform float cover : hint_range(0.0, 1.0) = 0.0;
// A hop: the picture moves inside its window, never out of it.
uniform vec2 hop = vec2(0.0);

varying vec4 tone;

void vertex() {
	tone = COLOR;
}

vec3 to_screen(vec3 c) {
	return mix(c * 12.92, 1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), c));
}

void fragment() {
	float wide = size.x / max(size.y, 1.0);
	vec2 at = mix(UV, (UV - 0.5) * vec2(min(wide, 1.0), min(1.0 / wide, 1.0)) + 0.5, cover) + hop;
	vec4 t = texture(TEXTURE, clamp(at, vec2(0.0), vec2(1.0, 0.995)));
	vec3 c = t.a > 0.002 ? t.rgb / t.a : vec3(0.0);
	if (linear_light) {
		c = to_screen(clamp(c, vec3(0.0), vec3(1.0)));
	}
	c *= air * mix(vec3(1.0), ground, smoothstep(feet - 0.42, feet, UV.y));
	if (rim.a > 0.0) {
		float open = 1.0 - (texture(TEXTURE, at + rim_way).a + texture(TEXTURE, at + rim_way * 0.5).a) * 0.5;
		c = mix(c, 1.0 - (1.0 - c) * (1.0 - rim.rgb), open * min(1.0, rim.a * 1.42));
	}
	c = mix(c, haze.rgb, haze.a * 0.60);
	float grey = dot(c, vec3(0.3, 0.55, 0.15));
	c = mix(c, mix(vec3(grey), c, 0.55) * vec3(0.66, 0.72, 0.94), dim);
	vec4 all = vec4(c * t.a, t.a);
	vec2 q = abs(UV * size - size * 0.5) - size * 0.5 + radius;
	float edge = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - radius;
	all *= 1.0 - smoothstep(-0.8, 0.8, edge);
	COLOR = vec4(all.rgb * tone.rgb * tone.a, all.a * tone.a);
}
