shader_type spatial;
// What drifts through a fight's air (FightSet's particles): petals and leaves that tumble, bubbles with a bright rim,
// embers, and stars that twinkle. Each a small card turned to the camera, its shape painted here.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
#include "res://assets/titans/look/look_space.gdshaderinc"

// 0 petal, 1 leaf, 2 bubble, 3 ember, 4 star
uniform int kind = 0;
uniform float bright = 1.0;

varying float own;

void vertex() {
	// Its own number, the same all its life (its angle turns: times TIME that would jump about).
	own = fract(float(INSTANCE_ID) * 0.618);
	float turn = INSTANCE_CUSTOM.x;
	mat4 world = mat4(vec4(normalize(INV_VIEW_MATRIX[0].xyz), 0.0), vec4(normalize(INV_VIEW_MATRIX[1].xyz), 0.0),
		vec4(normalize(INV_VIEW_MATRIX[2].xyz), 0.0), MODEL_MATRIX[3]);
	float size = length(MODEL_MATRIX[0].xyz);
	vec2 p = VERTEX.xy * size;
	if (kind < 2) {
		// A tumbling petal shows its edge as it turns over.
		p.y *= 0.3 + 0.7 * abs(cos(TIME * (1.4 + own * 1.8) + own * 40.0));
	}
	if (kind != 2 && kind != 4) {
		p = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * p;
	}
	MODELVIEW_MATRIX = VIEW_MATRIX * world;
	VERTEX = vec3(p, 0.0);
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float shape;
	vec3 c = COLOR.rgb;
	if (kind == 0) {
		// A petal, notched at its broad end.
		float w = 0.72 * sqrt(clamp(p.x * 0.5 + 0.5, 0.0, 1.0)) * sqrt(clamp(1.0 - p.x, 0.0, 1.0));
		shape = 1.0 - smoothstep(-0.08, 0.04, abs(p.y) - w);
		shape *= smoothstep(-0.02, 0.1, length(p - vec2(1.05, 0.0)) - 0.28);
		c *= 0.86 + 0.2 * smoothstep(-1.0, 0.6, p.x) - 0.32 * p.y;
	} else if (kind == 1) {
		float w = 0.5 * (1.0 - p.x * p.x) * (1.0 - 0.25 * p.x);
		shape = 1.0 - smoothstep(-0.08, 0.04, abs(p.y) - w);
		c *= 0.75 + 0.25 * smoothstep(0.03, 0.1, abs(p.y)) + 0.12 * sign(p.y);
	} else if (kind == 2) {
		float rim = smoothstep(0.62, 0.9, r) * (1.0 - smoothstep(0.9, 1.0, r));
		float glint = 1.0 - smoothstep(0.1, 0.24, length(p - vec2(-0.36, -0.4)));
		c = mix(c * vec3(0.45, 0.84, 1.0), vec3(1.5, 1.45, 1.3), max(glint, rim * max(-p.y, 0.0)));
		shape = max(rim * 0.75, max(glint, 0.1 * (1.0 - smoothstep(0.85, 0.95, r))));
	} else if (kind == 3) {
		shape = pow(clamp(1.0 - r, 0.0, 1.0), 1.6) * (0.7 + 0.3 * sin(TIME * 9.0 + own * 60.0));
		c = mix(c, vec3(1.0, 0.9, 0.6), 1.0 - smoothstep(0.0, 0.45, r));
	} else {
		float cross_light = max(1.0 - abs(p.x) * 9.0 * (0.35 + abs(p.y)) - abs(p.y), 1.0 - abs(p.y) * 9.0 * (0.35 + abs(p.x)) - abs(p.x));
		float twinkle = 0.35 + 0.65 * pow(0.5 + 0.5 * sin(TIME * (1.5 + own * 2.0) + own * 50.0), 2.0);
		shape = clamp(max(cross_light, 0.8 * (1.0 - smoothstep(0.0, 0.35, r))), 0.0, 1.0) * twinkle;
	}
	ALBEDO = LOOK_OUT(c * bright);
	ALPHA = clamp(shape, 0.0, 1.0) * COLOR.a;
}
