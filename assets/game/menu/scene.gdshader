shader_type canvas_item;
// The painted place behind a menu picture, in a rounded window (MenuScene). The painting (scripts/game/
// paint_menu_art.py) is 4:3 with the ground's edge at HORIZON; however wide the window is, that edge stands at
// `hill` and nothing is stretched. The painting's alpha says how much the card's own colour dyes it (a curtain
// wholly, a meadow hardly). step_on: a gym's stage gets a round step for the thing to stand on. big: the
// large picture, with flowers in the grass, slow beams of light and drifting dust. grey: nothing here.

const float SHAPE = 1.3333;
const float HORIZON = 0.70;

uniform sampler2D painting : source_color, filter_linear_mipmap, repeat_disable;
uniform vec2 size = vec2(200.0, 160.0);
uniform float radius = 22.0;
uniform vec4 tint : source_color = vec4(0.35, 0.66, 0.95, 1.0);
// Flowers and the step's trim.
uniform vec4 accent : source_color = vec4(1.0, 0.84, 0.42, 1.0);
uniform bool step_on = false;
uniform bool flowers = false;
uniform float big : hint_range(0.0, 1.0) = 0.0;
uniform float grey : hint_range(0.0, 1.0) = 0.0;
// Where the ground starts, and where the thing's feet are (0 top, 1 bottom).
uniform float hill = 0.68;
uniform float feet = 0.88;
// Which part of the painting is seen (-0.5 left to 0.5 right), so no two cards look alike.
uniform float shift = 0.0;

float hash(vec2 p) {
	p = fract(p * vec2(0.3183, 0.3678) + 0.1);
	p *= 17.0;
	return fract(p.x * p.y * (p.x + p.y));
}

float window_edge(vec2 p) {
	vec2 q = abs(p - size * 0.5) - size * 0.5 + radius;
	return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - radius;
}

void fragment() {
	vec2 p = UV * size;
	float wide = size.x / max(size.y, 1.0);
	float soft = 1.4 / max(size.y, 1.0);
	// As much of the painting as fits.
	float share = min(min(SHAPE / wide, (1.0 - HORIZON) / (1.0 - hill)), HORIZON / hill) * 0.985;
	float across = wide * share / SHAPE;
	vec2 at = vec2(0.5 + (UV.x - 0.5) * across + (1.0 - across) * shift, HORIZON + (UV.y - hill) * share);
	vec4 paint = texture(painting, at);
	// The brightest paint keeps its own white, so a cloud in a blue sky is a cloud.
	float light = dot(paint.rgb, vec3(0.3, 0.55, 0.15));
	vec3 col = paint.rgb * mix(vec3(1.0), mix(tint.rgb * 1.12, vec3(1.0), 0.72 * smoothstep(0.84, 0.99, light)), paint.a);
	vec2 g = (UV - vec2(0.5, 0.5)) * vec2(wide, 1.0);
	float far = length(g);
	// A little light behind the thing, so it stands out.
	if (step_on) {
		// One warm spotlight from above, widening down to the step; outside it the stage is dimmer.
		float down_it = UV.y / max(feet, 0.01);
		float reach = mix(0.10, 0.50, down_it);
		float cone = smoothstep(reach, reach - 0.09, abs(g.x));
		float pool = 1.0 - smoothstep(0.80, 1.05, length(vec2(g.x / 0.52, (UV.y - feet - 0.03) / 0.17)));
		float lit = max(cone * smoothstep(feet + 0.05, feet - 0.05, UV.y), pool);
		col *= mix(vec3(0.66, 0.64, 0.74), vec3(1.30, 1.20, 1.04), lit);
		col += vec3(0.10, 0.07, 0.02) * lit;
	} else {
		col = mix(col, vec3(1.0, 0.97, 0.86), smoothstep(0.56, 0.06, far) * 0.20 * smoothstep(hill + 0.16, hill - 0.12, UV.y));
	}
	// The grass in front is in shade. Leave a patch of sun under the picture.
	float shade = smoothstep(0.24, 0.76, far) + 0.60 * smoothstep(hill, 1.0, UV.y);
	col *= 1.0 - vec3(0.19, 0.13, 0.045) * shade;
	if (big > 0.0) {
		float beam = smoothstep(0.1, 0.9, 0.5 + 0.5 * sin(atan(g.y, g.x) * 9.0 + TIME * 0.22)) * smoothstep(0.95, 0.12, far);
		col = mix(col, vec3(1.0, 0.97, 0.84), beam * 0.16 * big * (1.0 - float(step_on)) * smoothstep(hill + 0.05, hill - 0.08, UV.y));
		if (flowers) {
			// Five-petalled flowers here and there in the near grass, each with its shade under it.
			vec2 cell = vec2(UV.x * wide * 5.2 + 3.0, (UV.y - hill) * 7.5);
			vec2 id = floor(cell);
			vec2 f = (fract(cell) - 0.5 - (vec2(hash(id), hash(id + 5.0)) - 0.5) * 0.35) * vec2(1.0, 0.86);
			float grows = step(hill + 0.10, UV.y) * step(0.66, hash(id + 11.0));
			float turn = atan(f.y, f.x) * 5.0 + hash(id) * 6.0;
			float petal = length(f) - 0.150 * (0.70 + 0.30 * cos(turn));
			float under = length((f - vec2(0.02, 0.07)) * vec2(1.0, 1.7)) - 0.13;
			col = mix(col, col * 0.62, grows * smoothstep(0.05, -0.05, under) * 0.7);
			vec3 bloom = mix(accent.rgb, vec3(1.0, 0.98, 0.94), step(0.5, hash(id + 2.0)));
			bloom *= mix(0.80, 1.06, smoothstep(0.15, -0.12, f.y)) * mix(0.86, 1.0, smoothstep(0.02, 0.10, length(f)));
			col = mix(col, bloom, grows * smoothstep(0.012, -0.012, petal));
			col = mix(col, vec3(0.98, 0.66, 0.16), grows * smoothstep(0.052, 0.036, length(f)));
		}
		// Dust in the light, rising slowly.
		for (int k = 0; k < 7; k++) {
			float n = float(k);
			vec2 q = vec2(fract(hash(vec2(n, 1.0)) + 0.03 * sin(TIME * 0.4 + n)), fract(hash(vec2(n, 2.0)) - TIME * (0.012 + 0.010 * hash(vec2(n, 3.0)))));
			float d = length((UV - q) * vec2(wide, 1.0));
			col = mix(col, vec3(1.0, 0.98, 0.86), smoothstep(0.010, 0.002, d) * (0.35 + 0.35 * sin(TIME + n * 2.0)) * big);
		}
	}
	if (step_on) {
		float x = (UV.x - 0.5) * wide;
		float half_wide = min(0.47, wide * 0.46);
		vec2 top = vec2(x / half_wide, (UV.y - feet) / 0.075);
		vec2 low = vec2(x / half_wide, (UV.y - feet - 0.06) / 0.075);
		vec2 dark = vec2(x / (half_wide * 1.10), (UV.y - feet - 0.075) / 0.085);
		col = mix(col, col * 0.62, smoothstep(1.05, 0.80, length(dark)));
		float side = max(step(abs(x), half_wide) * step(feet, UV.y) * step(UV.y, feet + 0.06), 1.0 - smoothstep(0.985, 1.0, length(low)));
		vec3 gold = mix(vec3(0.78, 0.45, 0.13), vec3(1.0, 0.86, 0.48), smoothstep(-0.9, 0.35, -x / half_wide) * smoothstep(1.1, 0.2, abs(x / half_wide + 0.45)));
		// Turned wood under gold leaf: flutes round its side, a plain edge above and below them.
		float round_it = asin(clamp(x / half_wide, -0.999, 0.999));
		float down = UV.y - feet - 0.075 * sqrt(max(0.0, 1.0 - top.x * top.x));
		float fluted = smoothstep(0.012, 0.018, down) * smoothstep(0.052, 0.046, down);
		float flute = sin(round_it * 34.0);
		gold *= mix(1.0, mix(0.90, 1.05, smoothstep(-0.9, 0.9, flute)), fluted);
		gold *= 1.0 - 0.45 * smoothstep(0.004, 0.0, abs(down - 0.014)) - 0.35 * smoothstep(0.004, 0.0, abs(down - 0.050));
		col = mix(col, gold, side);
		vec3 cream = mix(vec3(0.93, 0.82, 0.62), vec3(1.0, 0.97, 0.87), smoothstep(1.0, -0.6, top.x * 0.6 + top.y * 0.5));
		// The step's top is painted too: it borrows the painting's own strokes.
		cream *= 0.94 + 0.12 * light;
		col = mix(col, cream, 1.0 - smoothstep(0.985, 1.0, length(top)));
		col = mix(col, accent.rgb * 0.94, (1.0 - smoothstep(0.02, 0.035, abs(length(top) - 0.86))) * 0.8);
		col = mix(col, vec3(1.0, 0.98, 0.9), (1.0 - smoothstep(0.0, 0.03, abs(length(top) - 0.985))) * step(top.y, 0.2) * 0.6);
	}
	float even = dot(col, vec3(0.3, 0.55, 0.15));
	col = mix(col, mix(vec3(even), vec3(0.80, 0.78, 0.74), 0.45), grey * 0.72);
	float edge = window_edge(p);
	// A thin darker rim inside the window, darker above, so it sits in the paper.
	col *= 1.0 - (0.16 + 0.14 * smoothstep(0.2, 0.0, UV.y)) * smoothstep(-6.0, 0.0, edge);
	COLOR = vec4(col, COLOR.a * (1.0 - smoothstep(-0.8, 0.8, edge)));
}
