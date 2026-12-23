shader_type spatial;
// The paving of a fight's square (FightStage, FightPlaces' "town"): one disc, five kinds, so each town's
// square is its own: cut slabs, brick in herringbone, river cobbles, asphalt with painted lines (the state
// line down Line Street), or uneven flags. The kerb runs round its edge. Joints widen to a pixel and then fade,
// so nothing shimmers at the far side.

uniform int kind = 0;
uniform vec3 stone : source_color = vec3(0.78, 0.72, 0.62);
uniform vec3 stone_two : source_color = vec3(0.72, 0.66, 0.56);
uniform vec3 joint : source_color = vec3(0.55, 0.5, 0.44);
uniform float radius = 7.5;

varying vec2 ground;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

float soft(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	ground = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

// How far (0 to 1) a spot `gap` m from its piece's edge is out of the joint of `width` m.
float face(float gap, float width, float pixel) {
	float shown = smoothstep(width - pixel, width + pixel, gap);
	return mix(shown, 0.85, smoothstep(0.03, 0.12, pixel));
}

// Running pieces `size` m: .x the distance to the piece's edge (m), .y its own number.
vec2 rows(vec2 p, vec2 size, float shift) {
	float row = floor(p.y / size.y);
	float x = p.x / size.x + row * shift;
	vec2 f = vec2(fract(x), fract(p.y / size.y));
	return vec2(min(min(f.x, 1.0 - f.x) * size.x, min(f.y, 1.0 - f.y) * size.y), hash(vec2(floor(x), row)));
}

// Herringbone: bricks two squares long, `size` m a square, laid in steps.
vec2 herringbone(vec2 p, float size) {
	vec2 g = p / size;
	vec2 i = floor(g);
	vec2 f = fract(g);
	float step_at = mod(i.x - i.y, 4.0);
	vec2 at = i;
	vec4 edge = vec4(f.x, 1.0 - f.x, f.y, 1.0 - f.y);
	if (step_at < 0.5) { edge.y = 1.0; }
	else if (step_at < 1.5) { edge.x = 1.0; at.x -= 1.0; }
	else if (step_at < 2.5) { edge.z = 1.0; at.y -= 1.0; }
	else { edge.w = 1.0; }
	return vec2(min(min(edge.x, edge.y), min(edge.z, edge.w)) * size, hash(at));
}

// Rounded stones: the same two numbers.
vec2 cobbles(vec2 p, float size) {
	vec2 g = p / size;
	vec2 i = floor(g);
	float near = 8.0;
	float next = 8.0;
	float own = 0.0;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 c = i + vec2(float(x), float(y));
			float d = length(c + 0.5 + (vec2(hash(c), hash(c + 17.0)) - 0.5) * 0.7 - g);
			if (d < near) {
				next = near;
				near = d;
				own = hash(c + 5.0);
			} else {
				next = min(next, d);
			}
		}
	}
	return vec2((next - near) * 0.5 * size, own);
}

void fragment() {
	float pixel = max(length(fwidth(ground)) * 0.5, 0.0005);
	float r = length(ground);
	float wear = soft(ground * 0.9) * 0.6 + soft(ground * 2.3 + 4.0) * 0.4;
	vec3 c;
	if (kind == 3) {
		// Asphalt: patched and worn, a ring of white round the fight and the line across it.
		c = stone * (0.88 + 0.2 * wear + 0.1 * (soft(ground * 14.0) - 0.5) * (1.0 - smoothstep(0.02, 0.06, pixel)));
		float paint = 0.7 + 0.3 * smoothstep(0.25, 0.5, soft(ground * 5.0));
		float ring = 1.0 - smoothstep(0.06, 0.06 + pixel, abs(r - (radius - 1.5)));
		float twin = 1.0 - smoothstep(0.05, 0.05 + pixel, abs(abs(ground.x) - 0.12));
		c = mix(c, joint, ring * paint);
		c = mix(c, stone_two, twin * paint * step(r, radius - 1.5));
	} else {
		vec2 piece;
		float width = 0.025;
		if (kind == 1) {
			piece = herringbone(mat2(vec2(0.7071, 0.7071), vec2(-0.7071, 0.7071)) * ground, 0.3);
			width = 0.018;
		} else if (kind == 2) {
			piece = cobbles(ground, 0.52);
			width = 0.03;
		} else if (kind == 4) {
			float row = floor(ground.y / 0.8);
			piece = rows(ground, vec2(0.9 + 0.6 * hash(vec2(row, 3.0)), 0.8), 0.37);
			width = 0.035;
		} else {
			piece = rows(ground, vec2(0.625, 0.625), 0.5);
			width = 0.02;
		}
		c = mix(stone, stone_two, smoothstep(0.35, 0.75, piece.y * 0.75 + wear * 0.25)) * (0.94 + 0.12 * piece.y);
		c = mix(joint, c, face(piece.x, width, pixel));
	}
	c *= (0.92 + 0.12 * wear) * mix(1.0, 0.87, smoothstep(radius - 3.0, radius, r));
	float border = smoothstep(radius - 0.5 - pixel, radius - 0.5 + pixel, r);
	// The kerb, cut in blocks.
	float along = atan(ground.y, ground.x) * radius;
	float cut = min(fract(along / 0.9), 1.0 - fract(along / 0.9)) * 0.9;
	vec3 kerb = mix(joint, vec3(0.72, 0.69, 0.64) * dot(joint, vec3(0.6)) * 1.5, 0.5) * (0.9 + 0.15 * hash(vec2(floor(along / 0.9), 2.0)));
	c = mix(c, kerb * mix(0.7, 1.0, face(cut, 0.02, pixel)), border);
	ALBEDO = c;
	ROUGHNESS = 0.95;
	SPECULAR = 0.2;
}
