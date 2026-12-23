shader_type spatial;
// The paving of a fight's square (FightStage, FightPlaces' "town"): one disc, five kinds, so each town's
// square is its own: cut slabs, brick in herringbone, river cobbles, asphalt with painted lines (the state
// line down Line Street), or uneven flags. Painted by hand, not tiled: every piece its own tone and its own brush
// strokes, a lit upper edge and a shaded lower one, the middle paler where feet have worn it, moss creeping
// into the joints from the kerb. Joints widen to a pixel and then fade, so nothing shimmers at the far side.

uniform int kind = 0;
uniform vec3 stone : source_color = vec3(0.78, 0.72, 0.62);
uniform vec3 stone_two : source_color = vec3(0.72, 0.66, 0.56);
uniform vec3 joint : source_color = vec3(0.55, 0.5, 0.44);
uniform vec3 moss : source_color = vec3(0.36, 0.45, 0.2);
uniform float radius = 7.5;
// The leaves lying about: their two colours, and in how many of the 0.8 m squares one lies.
uniform vec3 leaf : source_color = vec3(0.83, 0.42, 0.16);
uniform vec3 leaf_two : source_color = vec3(0.9, 0.72, 0.25);
uniform float leaves = 0.2;
#include "res://assets/titans/look/look_space.gdshaderinc"

uniform sampler2D land_noise_map : hint_default_white, filter_linear_mipmap, repeat_enable;

// (The stones and leaves use it.)
float soft(vec2 p) {
	return texture(land_noise_map, p / 32.0).r;
}

#include "res://assets/battle/arena/arena_stones.gdshaderinc"

varying vec2 ground;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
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

void fragment() {
	float pixel = max(length(fwidth(ground)) * 0.5, 0.0005);
	float r = length(ground);
	float wear = soft(ground * 0.9) * 0.6 + soft(ground * 2.3 + 4.0) * 0.4;
	float near = 1.0 - smoothstep(0.012, 0.05, pixel);
	vec3 c;
	if (kind == 3) {
		// Asphalt: patched and worn, a ring of white round the fight and the line across it.
		vec2 face_of = asphalt(ground, pixel);
		c = LOOK_IN(stone) * (0.8 + 0.36 * wear) * face_of.x;
		// Patches laid later: darker, their seams sealed with tar.
		for (int i = 0; i < 3; i++) {
			vec4 patch = i == 0 ? vec4(3.1, 2.3, 0.62, 0.95) : (i == 1 ? vec4(-2.9, 3.7, 0.9, 0.5) : vec4(-4.1, -1.6, 0.5, 0.8));
			vec2 off = abs(ground - patch.xy + (soft(ground * 4.0) - 0.5) * 0.12) - patch.zw;
			float edge = max(off.x, off.y);
			c *= mix(1.0, 0.8, 1.0 - smoothstep(-pixel, pixel, edge));
			c *= mix(1.0, 0.62, 1.0 - smoothstep(0.018, 0.026 + pixel, abs(edge)));
		}
		c *= mix(1.0, 0.5, face_of.y);
		// The pale tracks wheels leave.
		c *= 1.0 + 0.1 * smoothstep(0.35, 0.0, abs(abs(ground.x) - 1.5)) * wear;
		// The paint lies on the grit, chipped off it and gone in the cracks.
		float paint = (0.45 + 0.5 * smoothstep(0.36, 0.5, soft(ground * 5.0))) * (1.0 - 0.7 * face_of.y) * mix(1.0, clamp(face_of.x * 1.15 - 0.2, 0.0, 1.0), 0.6);
		float ring = 1.0 - smoothstep(0.06, 0.06 + pixel, abs(r - (radius - 1.5)));
		float twin = 1.0 - smoothstep(0.05, 0.05 + pixel, abs(abs(ground.x) - 0.12));
		c = mix(c, LOOK_IN(joint), ring * paint);
		c = mix(c, LOOK_IN(stone_two), twin * paint * step(r, radius - 1.5));
	} else {
		vec2 piece;
		float width = 0.025;
		if (kind == 1) {
			piece = herringbone(mat2(vec2(0.7071, 0.7071), vec2(-0.7071, 0.7071)) * ground, 0.24);
			width = 0.013;
		} else if (kind == 2) {
			piece = fitted_stones(ground, 0.5);
			width = 0.026;
		} else if (kind == 4) {
			float row = floor(ground.y / 0.8);
			piece = rows(ground, vec2(0.9 + 0.6 * hash(vec2(row, 3.0)), 0.8), 0.37);
			width = 0.035;
		} else {
			piece = rows(ground, vec2(0.625, 0.625), 0.5);
			width = 0.02;
		}
		c = mix(LOOK_IN(stone), LOOK_IN(stone_two), smoothstep(0.3, 0.8, piece.y * 0.7 + wear * 0.3)) * (0.86 + 0.24 * hash(vec2(piece.y, 7.0)));
		// Its own brush strokes, each piece's in its own direction.
		float turn = piece.y * 6.2831853;
		vec2 stroke = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * ground;
		c *= 1.0 + 0.15 * (soft(stroke * vec2(3.0, 15.0) + piece.y * 9.0) - 0.5) * near;
		// Here and there a piece from another batch: paler, darker or redder; small chips and pits near the camera.
		float batch = hash(vec2(piece.y, 31.0));
		c *= batch > 0.86 ? 1.14 : (batch < 0.12 ? 0.8 : 1.0);
		c *= mix(vec3(1.0), vec3(1.06, 0.97, 0.9), step(0.6, hash(vec2(piece.y, 17.0))));
		c *= mix(1.0, asphalt(ground * 0.7, pixel * 0.7).x, 0.35);
		// Lit on the edge towards the light, shaded into the joint on the other.
		float edge = smoothstep(width + 0.045, width, piece.x) * near;
		vec2 slope = vec2(dFdx(piece.x), dFdy(piece.x));
		c *= 1.0 + edge * clamp(-slope.y / max(length(slope), 0.00001), -1.0, 1.0) * 0.17;
		float grown = smoothstep(0.42, 0.72, soft(ground * 1.7 + 8.0) * 0.6 + smoothstep(radius - 3.4, radius - 0.4, r) * 0.42);
		vec3 gap = mix(LOOK_IN(joint), LOOK_IN(moss) * (0.75 + 0.5 * soft(ground * 9.0)), grown * 0.8);
		c = mix(c, mix(c, LOOK_IN(moss), 0.5), grown * smoothstep(0.09, 0.0, piece.x) * 0.55);
		c = mix(gap, c, face(piece.x + (soft(ground * 11.0) - 0.5) * (kind == 1 ? 0.012 : 0.022) * near, width, pixel));
	}
	// Paler where feet have worn it, deeper towards the kerb.
	c *= (0.88 + 0.2 * wear) * mix(1.05, 0.84, smoothstep(radius - 4.5, radius, r));
	// A little deeper towards the one who looks, so the eye rests on the titans.
	c *= mix(1.0, 0.72, smoothstep(2.0, 6.5, ground.y));
	vec3 lying = fallen_leaves(ground, 0.8, leaves * smoothstep(1.6, 5.0, r), pixel);
	vec3 dropped = fallen_leaves(ground + vec2(0.012, -0.018), 0.8, leaves * smoothstep(1.6, 5.0, r), pixel * 2.0);
	c *= 1.0 - 0.4 * dropped.x;
	c = mix(c, mix(LOOK_IN(leaf), LOOK_IN(leaf_two), fract(lying.y * 5.0)) * lying.z, lying.x);
	float border = smoothstep(radius - 0.5 - pixel, radius - 0.5 + pixel, r);
	// The kerb, cut in blocks.
	float along = atan(ground.y, ground.x) * radius;
	float cut = min(fract(along / 0.9), 1.0 - fract(along / 0.9)) * 0.9;
	vec3 kerb = mix(LOOK_IN(joint), vec3(0.72, 0.69, 0.64) * dot(LOOK_IN(joint), vec3(0.6)) * 1.5, 0.5) * (0.9 + 0.15 * hash(vec2(floor(along / 0.9), 2.0)));
	c = mix(c, kerb * mix(0.7, 1.0, face(cut, 0.02, pixel)), border);
	ALBEDO = LOOK_OUT(c);
	ROUGHNESS = 0.95;
	SPECULAR = 0.2;
}
