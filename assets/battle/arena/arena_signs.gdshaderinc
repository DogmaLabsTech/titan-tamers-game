// The five gyms' signs as painted shapes (0 leaf, 1 drop, 2 flame, 3 bolt, 4 star): below 0 inside, above outside,
// about 1 unit from the middle to the rim. Shared by the gym's floor and the ring round a fight.

float sign_drop(vec2 p) {
	float t = clamp((p.y + 0.8) / 1.75, 0.0, 1.0);
	return abs(p.x) - 1.5 * sqrt(t) * (1.0 - t) + step(p.y, -0.8) + step(0.95, p.y);
}

float sign_star(vec2 p, float r, float inner) {
	const vec2 k1 = vec2(0.809016994, -0.587785252);
	const vec2 k2 = vec2(-0.809016994, -0.587785252);
	p.x = abs(p.x);
	p -= 2.0 * max(dot(k1, p), 0.0) * k1;
	p -= 2.0 * max(dot(k2, p), 0.0) * k2;
	p.x = abs(p.x);
	p.y -= r;
	vec2 ba = inner * vec2(-k1.y, k1.x) - vec2(0.0, 1.0);
	float h = clamp(dot(p, ba) / dot(ba, ba), 0.0, r);
	return length(p - ba * h) * sign(p.y * ba.x - p.x * ba.y);
}

// One slanted bar of the bolt: its middle, half width and half height, leaning `lean`.
float sign_bar(vec2 p, vec2 at, vec2 half_size, float lean) {
	p -= at;
	p.x -= p.y * lean;
	vec2 d = abs(p) - half_size;
	return max(d.x, d.y);
}

float sign_shape(int kind, vec2 p) {
	if (kind == 0) {
		vec2 q = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * p;
		float leaf = max(length(q - vec2(0.62, 0.0)), length(q + vec2(0.62, 0.0))) - 1.12;
		float rib = 0.035 + 0.03 * (0.9 - q.y);
		float veins = abs(fract((q.y - abs(q.x) * 0.9) * 2.6) - 0.5) * 0.38;
		float stem = max(abs(q.x + 0.12 * (q.y + 0.9)) - 0.055, max(q.y + 0.85, -1.2 - q.y));
		return min(max(leaf, max(rib - abs(q.x), -(veins - 0.03) - step(0.6, abs(q.x)))), stem);
	}
	if (kind == 1) {
		float shine = length((p - vec2(-0.22, -0.28)) * vec2(1.5, 1.0)) - 0.17;
		return max(sign_drop(p), -shine);
	}
	if (kind == 2) {
		float sway = sin(p.y * 2.6 + 0.6) * 0.16 * (p.y + 0.8);
		float outer = sign_drop(vec2(p.x + sway, p.y));
		float inner = sign_drop(vec2(p.x - sway * 0.6, p.y + 0.38) * 1.75);
		float side = sign_drop(vec2(p.x - 0.42 - sway * 0.5, p.y + 0.22) * 1.55);
		return min(max(outer, -inner), max(side, -outer + 0.09));
	}
	if (kind == 3) {
		return min(sign_bar(p, vec2(0.14, 0.44), vec2(0.27, 0.5), 0.55), sign_bar(p, vec2(-0.14, -0.44), vec2(0.2, 0.52), 0.55));
	}
	return sign_star(p, 0.95, 0.46) - 0.05;
}
