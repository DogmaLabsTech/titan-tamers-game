// The effects' solid pieces, shared by fx_shape (leaves, stones, stars, droplets) and fx_vine (a tube
// that grows: VINE is set). The model's painted tone picks from the three colours, a soft light from
// above rounds it and its outline catches the light. Solid, so many of them cost little.
#include "res://assets/battle/fx/fx_ramp.gdshaderinc"

#ifdef VINE
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform float head = 1.0;
uniform float tail = 0.0;
uniform float bark = 0.0;
// Light that runs up it to its tip and stays there while it reaches out.
uniform float runs = 0.0;

void vertex() {
	float narrow = (1.0 - smoothstep(head - 0.22, head + 0.001, UV.y)) * smoothstep(tail - 0.001, tail + 0.10, UV.y);
	VERTEX -= NORMAL * UV2.x * (1.0 - narrow);
}
#else
// 1: a piece among many (FxKit.puffs) tumbles end over end by its own angle.
uniform float tumble = 0.0;

void vertex() {
	float a = INSTANCE_CUSTOM.x * tumble;
	float b = a * 0.6;
	mat3 over = mat3(vec3(1.0, 0.0, 0.0), vec3(0.0, cos(a), sin(a)), vec3(0.0, -sin(a), cos(a)));
	mat3 round_it = mat3(vec3(cos(b), 0.0, -sin(b)), vec3(0.0, 1.0, 0.0), vec3(sin(b), 0.0, cos(b)));
	VERTEX = over * round_it * VERTEX;
	NORMAL = over * round_it * NORMAL;
}
#endif

void fragment() {
#ifdef VINE
	if (UV.y > head || UV.y < tail) {
		discard;
	}
#endif
	vec3 n = FRONT_FACING ? NORMAL : -NORMAL;
	vec3 up = normalize((VIEW_MATRIX * vec4(-0.35, 0.85, 0.40, 0.0)).xyz);
	float lit = smoothstep(-0.25, 0.75, dot(n, up));
	float tone = COLOR.g * (0.30 + 0.55 * lit);
#ifdef VINE
	tone += (texture(noise, UV * vec2(2.0, 9.0) + vec2(UV.y * 3.0, 0.0)).b - 0.5) * bark;
#endif
	float outline = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 3.0);
	ALBEDO = fx_ramp(clamp(tone + outline * 0.35, 0.0, 1.0)) * fade;
#ifdef VINE
	float back = head - UV.y;
	float run = (1.0 - smoothstep(0.02, 0.24, back)) + 0.7 * pow(0.5 + 0.5 * cos(back * 26.0), 4.0) * smoothstep(0.1, 0.3, back);
	ALBEDO += mix(mid, core, 0.6) * run * runs * (0.55 + 0.45 * lit);
#endif
}
