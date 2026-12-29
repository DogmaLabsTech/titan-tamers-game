shader_type canvas_item;
// A painted place (scripts/game/paint_team_art.py) in a round-cornered window, never stretched: `focus` is the point
// of the painting that stands at `anchor` in the window, `seen` how much of the painting's height is in it. The back
// and the front picture (what grows before a titan's feet) use the same numbers but for `slide`, so they move apart a
// little and the place looks deep. dim: a worn-out titan's place, bluer and quieter.

const float SHAPE = 1.5;

uniform vec2 size = vec2(300.0, 200.0);
uniform float radius = 18.0;
uniform vec2 focus = vec2(0.5, 0.84);
uniform vec2 anchor = vec2(0.5, 0.86);
uniform float seen = 1.0;
uniform float slide = 0.0;
uniform float dim : hint_range(0.0, 1.0) = 0.0;
// 1: light drifts through it (the big picture's back).
uniform float alive : hint_range(0.0, 1.0) = 0.0;
// The front picture bends in the wind by this much at its tips.
uniform float sway = 0.0;
uniform vec4 motes : source_color = vec4(1.0, 0.97, 0.8, 1.0);

// The specks of light: where each starts (x, y) and how fast it rises.
const vec3 MOTES[8] = vec3[8](vec3(0.07, 0.31, 0.016), vec3(0.19, 0.82, 0.022), vec3(0.33, 0.12, 0.019), vec3(0.46, 0.58, 0.025),
	vec3(0.58, 0.93, 0.015), vec3(0.71, 0.24, 0.023), vec3(0.83, 0.67, 0.018), vec3(0.94, 0.45, 0.021));

varying vec4 tone;

void vertex() {
	tone = COLOR;  // In fragment() COLOR holds the picture already, at the plain UV.
}

void fragment() {
	float wide = size.x / max(size.y, 1.0);
	float share = min(seen, 0.97 * SHAPE / wide);
	vec2 at = focus + (UV - anchor) * vec2(wide / SHAPE, 1.0) * share;
	at.x += slide;
	at.x += sway * sin(TIME * 1.3 + at.x * 9.0) * smoothstep(1.0, 0.84, at.y);
	// Past its side the painting goes on mirrored (a slide may look there for a moment).
	at = clamp(vec2(1.0 - abs(1.0 - abs(at.x)), at.y), vec2(0.002), vec2(0.998));
	vec4 paint = texture(TEXTURE, at);
	vec3 c = paint.rgb;
	// Frame the titan with cool shade under the grass and at the sides of the window.
	float shade = smoothstep(0.15, 0.56, abs(UV.x - 0.5)) + smoothstep(0.64, 1.0, UV.y);
	c *= 1.0 - vec3(0.20, 0.15, 0.075) * shade;
	if (alive > 0.0) {
		// The light behind it takes the colour of this place.
		c = mix(c, motes.rgb, 0.15 * alive * (1.0 - smoothstep(0.08, 0.49, length(UV - vec2(0.5, 0.46)))));
		// Specks of light rising slowly.
		for (int k = 0; k < 8; k++) {
			float n = float(k);
			vec2 q = vec2(MOTES[k].x + 0.02 * sin(TIME * 0.4 + n), fract(MOTES[k].y - TIME * MOTES[k].z));
			float d = length((UV - q) * vec2(wide, 1.0));
			float glow = smoothstep(0.012, 0.003, d) + 0.35 * smoothstep(0.035, 0.0, d);
			c = mix(c, motes.rgb, glow * (0.45 + 0.35 * sin(TIME * 1.2 + n * 2.0)) * alive);
		}
	}
	float grey = dot(c, vec3(0.3, 0.55, 0.15));
	c = mix(c, mix(vec3(grey), c, 0.45) * vec3(0.62, 0.68, 0.90), dim);
	vec2 p = UV * size;
	vec2 q = abs(p - size * 0.5) - size * 0.5 + radius;
	float edge = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - radius;
	// A thin shade inside the window, deeper above: the picture lies a little under the paper.
	c *= 1.0 - (0.14 + 0.16 * smoothstep(0.16, 0.0, UV.y)) * smoothstep(-6.0, 0.0, edge);
	COLOR = vec4(c * tone.rgb, paint.a * tone.a * (1.0 - smoothstep(-0.8, 0.8, edge)));
}
