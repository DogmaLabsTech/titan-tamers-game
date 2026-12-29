shader_type canvas_item;
// The Titan-dex's paper: one page, or two with the fold between them (fold > 0: where, as a share of the width). The
// sheet's edge is cut by hand, more sheets lie under it, and `wash` is a stain of watercolour in its corners. The node is
// `room` pixels bigger than the paper on every side, for the shadow. rim: only the strips along the paper's upper and
// lower edge are drawn, this deep and fading out, over cards that scroll under them.

uniform sampler2D grain : filter_linear_mipmap, repeat_enable;
uniform sampler2D leaves : filter_linear_mipmap, repeat_enable;
uniform vec2 size = vec2(1200.0, 800.0);
uniform float room = 28.0;
uniform float fold = 0.0;
uniform vec4 paper : source_color = vec4(0.985, 0.949, 0.858, 1.0);
uniform vec4 wash : source_color = vec4(0.40, 0.66, 0.64, 1.0);
uniform float wash_much : hint_range(0.0, 1.0) = 0.22;
uniform float rim = 0.0;

varying vec2 at;

void vertex() {
	at = UV * size;
}

float sheet(vec2 p, vec2 off, float r) {
	vec2 half_size = size * 0.5 - room;
	vec2 q = abs(p - size * 0.5 - off) - half_size + r;
	return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

void fragment() {
	vec2 p = at;
	float strip = 1.0;
	if (rim > 0.0) {
		float into = min(p.y, size.y - p.y) - room;
		if (into < 0.0 || into > rim + 8.0) {
			discard;
		}
		strip = 1.0 - smoothstep(8.0, rim + 8.0, into);
	}
	vec3 g = texture(grain, p / 512.0).rgb;
	float broad = texture(grain, p / 1900.0 + 0.4).r;
	float rough = (texture(grain, p / 170.0).r - 0.5) * 3.4;
	float top = sheet(p, vec2(0.0), 20.0) + rough;
	// Shadow, then the sheets underneath, each a little further out.
	float dark = 0.50 * (1.0 - smoothstep(-8.0, room - 3.0, sheet(p, vec2(0.0, 7.0), 26.0)));
	vec4 all = vec4(vec3(0.02, 0.07, 0.10), dark);
	for (int k = 3; k >= 1; k--) {
		float n = float(k);
		float under = sheet(p, vec2(n * 0.6, n * 3.1), 20.0) + rough * 0.7 * cos(n * 2.0);
		vec3 tone = paper.rgb * (0.70 + 0.05 * (3.0 - n)) * vec3(1.0, 0.95, 0.84);
		tone *= 0.88 + 0.16 * smoothstep(-3.0, 0.0, under);
		all = mix(all, vec4(tone, 1.0), (1.0 - smoothstep(-0.7, 0.7, under)));
	}
	vec3 c = paper.rgb * (0.945 + 0.11 * g.r) * (0.975 + 0.05 * broad);
	// Watercolour in two corners: darker where it dried, broken by the paper.
	vec2 u = (p - room) / (size - 2.0 * room);
	float wide = size.x / size.y;
	float n1 = texture(grain, p / 760.0 + 0.15).r + 0.35 * (g.r - 0.5);
	float blot = min(length((u - vec2(1.02, -0.04)) * vec2(wide, 1.0)), length((u - vec2(-0.02, 1.05)) * vec2(wide, 1.0)) * 1.12) + (n1 - 0.5) * 0.34;
	float wet = (1.0 - smoothstep(0.10, 0.52, blot));
	float dried = (1.0 - smoothstep(0.0, 0.035, abs(blot - 0.42)));
	c = mix(c, c * mix(vec3(1.0), wash.rgb * 1.25, 0.85), wash_much * (wet * 0.9 + dried * 0.35));
	// The sheet's lit upper edge, and age along the others.
	c = mix(c, vec3(1.0, 0.99, 0.94), 0.7 * smoothstep(-4.0, -0.5, top) * (1.0 - smoothstep(0.0, 0.5, u.y)));
	c *= 1.0 - 0.10 * smoothstep(-34.0, 0.0, top) - 0.10 * smoothstep(-5.0, 0.0, top) * smoothstep(0.4, 1.0, u.y);
	if (fold > 0.0) {
		float d = (u.x - fold) * (size.x - 2.0 * room);
		c *= 1.0 - vec3(0.30, 0.36, 0.39) * exp(-abs(d) / 16.0) - vec3(0.10, 0.15, 0.20) * exp(-abs(d) / 74.0);
		// (Squared by hand: pow() of a number under 0 is undefined, and black on some machines.)
		float left = (d + 105.0) / 60.0;
		float right = (d - 70.0) / 50.0;
		c *= 1.0 + 0.045 * exp(-left * left) - 0.03 * exp(-right * right);
		c *= 1.0 - 0.35 * (1.0 - smoothstep(0.2, 1.6, abs(d)));
	}
	float open_sky = texture(leaves, p / 1000.0 + vec2(sin(TIME * 0.50), cos(TIME * 0.37)) * 0.009 + 0.31).r;
	c *= mix(vec3(0.915, 0.917, 0.952), vec3(1.022, 1.012, 0.99), open_sky);
	all = mix(all, vec4(c, 1.0), (1.0 - smoothstep(-0.7, 0.7, top)));
	COLOR = vec4(all.rgb, all.a * strip * COLOR.a);
}
