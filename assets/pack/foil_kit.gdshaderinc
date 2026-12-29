// Shared by the pack's and the cards' shaders: noise, a small studio to be mirrored in, and what each version of a
// card has printed in its foil. Places are in the card's own pixels (430 x 600); `lean` is how the card is held to the
// light (-1 to 1 each way), so every foil moves when a card is tilted, dragged or pointed at.

float hash1(vec2 p) {
	p = fract(p * vec2(0.3183099, 0.3678794) + 0.1);
	p *= 17.0;
	return fract(p.x * p.y * (p.x + p.y));
}

vec2 hash2(vec2 p) {
	return vec2(hash1(p), hash1(p + 41.7));
}

float noise2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash1(i), hash1(i + vec2(1.0, 0.0)), f.x), mix(hash1(i + vec2(0.0, 1.0)), hash1(i + vec2(1.0, 1.0)), f.x), f.y);
}

// The colours of a foil, soft like a soap bubble (no harsh primaries).
vec3 spectrum(float t) {
	return 0.56 + 0.44 * cos(6.2831853 * (t + vec3(0.0, 0.33, 0.67)));
}

// A window, a lamp and a bright table, seen in shiny metal: r is where the mirrored look goes.
float studio(vec2 r) {
	float glass = (1.0 - smoothstep(0.08, 0.34, abs(r.x + 0.42 + r.y * 0.25)));
	glass *= 1.0 - 0.45 * (1.0 - smoothstep(0.0, 0.05, abs(r.x + 0.40 + r.y * 0.25)));
	float lamp = (1.0 - smoothstep(0.02, 0.15, abs(r.x - 0.52 + r.y * 0.18)));
	float table = smoothstep(-0.1, 0.9, r.y) * 0.35;
	return glass + lamp * 0.7 + table;
}

// Distance to the edge of a rounded box (negative inside).
// Never pow() of a number that may be below zero: some chips give nothing at all for it.
// Names here must differ from the uniforms of the shaders that include this file: Godot mixes them up.
float round_box(vec2 p, vec2 middle, vec2 half_size, float corner) {
	vec2 q = abs(p - middle) - (half_size - vec2(corner));
	return length(max(q, vec2(0.0))) + min(max(q.x, q.y), 0.0) - corner;
}

// Broken ice: flat pieces, each mirrored its own way. xy the piece's lean, z how near its edge.
vec3 ice(vec2 p, float size) {
	vec2 cell = floor(p / size);
	vec2 at = fract(p / size);
	float best = 8.0;
	float next = 8.0;
	vec2 id = vec2(0.0);
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 o = vec2(float(x), float(y));
			vec2 seed = hash2(cell + o);
			float d = length(o + seed - at);
			if (d < best) {
				next = best;
				best = d;
				id = cell + o;
			} else if (d < next) {
				next = d;
			}
		}
	}
	return vec3(hash2(id + 7.3) * 2.0 - 1.0, smoothstep(0.0, 0.09, next - best));
}

// Star dust: x how bright a four-pointed twinkle is here, y its own turn in the blinking.
vec2 twinkle(vec2 p, float cell, float size) {
	vec2 id = floor(p / cell);
	vec2 seed = hash2(id);
	vec2 q = fract(p / cell) * cell - cell * (0.25 + 0.5 * seed);
	float big = size * (0.5 + 0.8 * hash1(id + 3.1));
	float d = sqrt(abs(q.x)) + sqrt(abs(q.y));
	float star = 1.0 - smoothstep(sqrt(big) * 0.55, sqrt(big) * 1.2, d);
	float halo = exp(-dot(q, q) / (big * big * 0.5)) * 0.35;
	return vec2(star + halo, hash1(id + 9.7));
}

// What a version's foil adds here (rgb) and how strongly it takes the picture's place (a).
// kind: 0 Normal, 1 Sparkle, 2 Shiny, 3 Full Art, 4 Rainbow, 5 Gold (PackPrints.VERSIONS).
vec4 card_foil(int kind, vec2 p, vec2 held, float time) {
	vec2 uv = p / vec2(430.0, 600.0);
	float slant = uv.x * 0.8 + uv.y * 0.6;
	if (kind == 1) {
		vec2 near = twinkle(p, 74.0, 15.0);
		vec2 far = twinkle(p + 31.0, 39.0, 7.0);
		float on = 0.5 + 0.5 * sin(time * 2.6 + near.y * 6.283 + (held.x + held.y) * 5.0);
		float on_far = 0.5 + 0.5 * sin(time * 3.4 + far.y * 6.283 - held.x * 6.0);
		vec3 dust = near.x * (0.25 + 0.95 * on) * mix(vec3(1.0), spectrum(near.y), 0.35) + far.x * on_far * 0.7 * vec3(0.92, 0.96, 1.0);
		// Under the stars a thin silver veil that wanders over the card.
		float veil = (1.0 - smoothstep(0.0, 0.3, abs(slant - 0.7 - held.x * 0.7 - 0.45 * sin(time * 0.5))));
		return vec4(dust + vec3(0.08, 0.14, 0.22) * veil * veil, 0.0);
	}
	if (kind == 2) {
		// Two sheets of long, thin shards, crossing.
		vec3 one = ice(vec2(p.x * 0.94 + p.y * 0.34, (p.y * 0.94 - p.x * 0.34) * 0.42), 25.0);
		vec3 two = ice(vec2(p.x * 0.90 - p.y * 0.44, (p.y * 0.90 + p.x * 0.44) * 0.36) + 200.0, 37.0);
		float turn = slant * 1.2 + (held.x + held.y) * 0.9 + time * 0.07;
		float bright = pow(0.5 + 0.5 * cos((dot(one.xy, vec2(0.7, 0.5)) + turn) * 6.283), 4.0);
		float below = pow(0.5 + 0.5 * cos((dot(two.xy, vec2(0.6, -0.6)) - turn * 0.8) * 6.283), 4.0);
		vec3 tone = spectrum(turn * 0.8 + one.x * 0.16);
		vec3 under = spectrum(turn * 0.8 + two.x * 0.16 + 0.35);
		// A few shards face the lamp just now and flash white.
		float flash = pow(bright, 7.0) * step(0.35, one.y) + pow(below, 7.0) * step(0.45, two.x);
		return vec4(tone * bright * 0.54 + under * below * 0.38 + vec3(1.0, 0.98, 0.94) * flash * 0.42 + vec3(0.05, 0.07, 0.11), 0.14 + 0.30 * bright);
	}
	if (kind == 3) {
		// Fine engraved waves that catch the light where it falls.
		float wave = sin((p.y + 16.0 * sin(p.x * 0.021 + 1.3) + 9.0 * sin(p.x * 0.047)) * 0.92);
		float off = (slant - 0.7 - held.x * 0.8 - held.y * 0.4 - 0.4 * sin(time * 0.45)) / 0.24;
		float where = exp(-off * off);
		return vec4(mix(vec3(1.0, 0.93, 0.78), spectrum(slant * 1.2 + held.x), 0.45) * (0.02 + 0.64 * where * where) * (0.5 + 0.5 * wave), 0.0);
	}
	if (kind == 4) {
		float swirl = noise2(p * 0.008 + 3.0) * 0.9 + slant * 1.05;
		vec3 tone = spectrum(swirl - time * 0.05 + (held.x + held.y) * 0.45);
		float rings = sin(length(p - vec2(215.0, 250.0)) * 0.42);
		float where = 0.65 + 0.35 * sin(slant * 6.0 + held.x * 4.0 + time * 0.6);
		tone = clamp((tone - 0.5) * 1.5 + 0.5, 0.0, 1.0);
		return vec4(tone * (0.55 + 0.075 * rings) * where, 0.56 * where);
	}
	return vec4(0.0);
}
