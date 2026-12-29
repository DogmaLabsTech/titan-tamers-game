shader_type canvas_item;
// The painted board of the pause menu's map (MapView): the sea, the island over it, and where a place is not
// open yet the bare paper with its pencil drawing. Opening a place washes the paint over it (`opened`, 0 to 1).
// Pictures: scripts/game/map/paint_map.py says what is in each.

uniform sampler2D island : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D lines : filter_linear_mipmap, repeat_disable;
uniform sampler2D sea : filter_linear_mipmap, repeat_enable;
// The board's size, and the map: which spot (across * 1.5, down) is in its middle and how many pixels one map is tall.
uniform vec2 board = vec2(1200.0, 780.0);
uniform vec2 middle = vec2(0.75, 0.5);
uniform float tall = 700.0;
// Each place: its spot (across * 1.5, down) and how far its paint has dried.
uniform vec2 spots[5];
uniform float opened[5];
uniform float corner = 26.0;
// How far inside the board's own edge the painting ends: under the paper frame, whose edge is torn.
uniform float inset = 9.0;

const float MARGIN = 0.07;
const vec3 DEEP = vec3(0.095, 0.295, 0.565);
const vec3 WATER = vec3(0.095, 0.570, 0.745);
const vec3 SHOAL = vec3(0.405, 0.885, 0.810);
const vec3 FOAM = vec3(0.985, 0.985, 0.940);
const vec3 PAPER = vec3(0.965, 0.905, 0.765);
const vec3 LEAD = vec3(0.360, 0.270, 0.250);

float dice(vec2 cell) {
	cell = fract(cell * vec2(0.1031, 0.1030));
	cell += dot(cell, cell.yx + 33.33);
	return fract((cell.x + cell.y) * cell.x);
}

// Slow soft patches, 0 to 1.
float patches(vec2 at) {
	vec2 cell = floor(at);
	vec2 part = fract(at);
	part = part * part * (3.0 - 2.0 * part);
	return mix(mix(dice(cell), dice(cell + vec2(1.0, 0.0)), part.x),
			mix(dice(cell + vec2(0.0, 1.0)), dice(cell + vec2(1.0, 1.0)), part.x), part.y);
}

vec3 land_colour(vec2 at, vec2 uv, vec4 paint, vec3 marks, float grain) {
	// How much of this spot belongs to the open places: the nearest ones count, unevenly like a washed edge.
	float all = 0.0;
	float open = 0.0;
	for (int i = 0; i < 5; i++) {
		vec2 off = at - spots[i];
		float pull = exp(-length(off * vec2(1.0, 1.12)) * 17.0);
		all += pull;
		open += pull * opened[i];
	}
	open = open / max(all, 1e-9);
	float wash = open + (marks.b - 0.5) * 0.36 * (1.0 - abs(open - 0.5) * 2.0) + (grain - 0.5) * 0.03;
	float wet = smoothstep(0.42, 0.56, wash);
	// Paint gathers where a wash ends.
	float rim = smoothstep(0.12, 0.0, abs(wash - 0.555)) * step(0.005, open) * step(open, 0.995);
	vec3 paper = PAPER * (0.955 + 0.09 * grain);
	paper = mix(paper, paper * vec3(0.93, 0.86, 0.74), smoothstep(0.55, 0.95, marks.b) * 0.35);
	paper = mix(paper, LEAD, min(marks.r * 1.15, 1.0) * 0.80);
	vec3 painted = paint.rgb * (1.0 - rim * vec3(0.34, 0.30, 0.20));
	return mix(paper, painted, wet);
}

void fragment() {
	vec2 px = UV * board;
	vec2 at = middle + (px - board * 0.5) / tall;
	vec2 uv = (vec2(at.x / 1.5, at.y) + MARGIN) / (1.0 + 2.0 * MARGIN);
	vec2 near = clamp(uv, vec2(0.006), vec2(0.994));
	float past = length((uv - near) * vec2(1.71, 1.14));
	vec3 marks = texture(lines, near).rgb;
	float far = marks.g + past * 6.0;

	// The sea: two coats of the same brushwork drifting over one another.
	vec2 flow = at * 1.55;
	vec3 coat = texture(sea, flow + vec2(TIME * 0.0045, TIME * 0.0012)).rgb;
	vec3 over = texture(sea, flow * 1.7 + vec2(0.37 - TIME * 0.0060, 0.11 + TIME * 0.0016)).rgb;
	float brush = coat.r * 0.6 + over.r * 0.4 - 0.5;
	float grain = texture(sea, at * 2.6).b;
	vec3 water = mix(SHOAL, WATER, smoothstep(0.02, 0.34, far + brush * 0.22));
	water = mix(water, DEEP, smoothstep(0.30, 1.10, far + brush * 0.30));
	water *= 1.0 + brush * 0.48 + (coat.g - 0.5) * 0.38;
	// Two broken rings of foam that walk to the coast, brushed on, and fade out at sea.
	float ring = fract(far * 4.6 + TIME * 0.10 + brush * 1.1);
	float broken = smoothstep(0.36, 0.60, texture(sea, at * 0.62 + vec2(TIME * 0.004, 0.0)).g + brush * 0.35);
	float foam = smoothstep(0.70, 0.93, ring) * smoothstep(1.0, 0.955, ring) * smoothstep(0.52, 0.06, far) * broken;
	foam = max(foam, smoothstep(0.050, 0.012, far + brush * 0.05 + 0.010 * sin(TIME * 0.7 + at.x * 9.0)) * 0.85);
	water = mix(water, FOAM, clamp(foam, 0.0, 1.0) * 0.72);
	// Small glints on the open water.
	water += vec3(0.30, 0.34, 0.30) * smoothstep(0.66, 0.78, over.r) * smoothstep(0.52, 0.65, coat.r) * smoothstep(0.10, 0.36, far);

	vec4 paint = texture(island, near);
	paint.a *= step(past, 0.0001);
	// Clouds cool the shaded hills and sea. Leave the paper and pencil their own colour.
	vec2 high = at * 3.1 + vec2(40.0 - TIME * 0.045, 40.0 - TIME * 0.016);
	float shade = patches(high) * 0.68 + patches(high * 2.7 + 9.0) * 0.32;
	vec3 sun = mix(vec3(1.055, 1.025, 0.99), vec3(0.78, 0.85, 0.96), smoothstep(0.36, 0.78, shade));
	paint.rgb *= sun;
	vec3 ground = land_colour(at, near, paint, marks, grain);
	vec3 all = mix(water * sun, ground, paint.a);
	all *= 0.985 + 0.05 * (grain - 0.4);

	// A soft shade inside the edge, and round corners.
	vec2 q = abs(px - board * 0.5) - board * 0.5 + inset + corner;
	float edge = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - corner;
	all *= 1.0 - 0.28 * smoothstep(-70.0, 0.0, edge);
	COLOR = vec4(all, smoothstep(0.7, -0.7, edge));
}
