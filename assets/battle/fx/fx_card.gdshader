shader_type spatial;
// A painted card that faces the camera: a particle (FxKit.puffs) or one card on its own (FxKit.card).
// It takes its shape from a cell of the painted sheet, its colours from the ramp, cools as it ages
// and breaks up in brushy bits instead of fading like glass.
render_mode unshaded, blend_premul_alpha, cull_disabled, shadows_disabled, fog_disabled, depth_draw_never;

#include "res://assets/battle/fx/fx_ramp.gdshaderinc"

uniform sampler2D sheet : filter_linear_mipmap, repeat_disable;
uniform int cell = 0;
uniform int cells = 1;
// How strongly the painted light shades it (smoke), how fast it cools, when it starts to break up.
uniform float shade = 0.0;
uniform float cool = 0.4;
uniform float break_from = 0.4;
// How much of its end is a soft melting away (smoke, mist) rather than breaking up in bits.
uniform float melt = 0.0;
// It melts away into the ground (the pads and the grass lie at this height), never cut off by it.
uniform float ground = 0.04;
uniform float ground_soft = 0.26;
// Its up follows the particle's way (streaks, licks of flame) instead of the screen's.
uniform bool along = false;
// A card on its own: its age (0..1) and turn (radians); below 0 the particle's own are used.
uniform float own_age = -1.0;
uniform float own_turn = 0.0;

varying flat float age;
varying flat vec2 at_cell;
varying flat float flip;
varying float height;
varying flat float beat;

void vertex() {
	bool own = own_age >= 0.0;
	age = own ? own_age : INSTANCE_CUSTOM.y;
	float pick = own ? 0.0 : fract(INSTANCE_CUSTOM.z * 0.999);
	int which = cell + int(floor(pick * float(cells)));
	at_cell = vec2(float(which % 4), float(which / 4)) * 0.25;
	// Each particle swells twice in its life, each at a time of its own.
	beat = fx_beat(age * 12.566 + pick * 40.0);
	flip = fract(pick * float(cells) * 7.0) > 0.5 ? -1.0 : 1.0;
	vec3 at = MODEL_MATRIX[3].xyz;
	float wide = length(MODEL_MATRIX[0].xyz);
	float tall = length(MODEL_MATRIX[1].xyz);
	vec3 right = normalize(INV_VIEW_MATRIX[0].xyz);
	vec3 up = normalize(INV_VIEW_MATRIX[1].xyz);
	if (along) {
		vec3 way = MODEL_MATRIX[1].xyz / max(tall, 0.0001);
		vec3 side = cross(way, normalize(CAMERA_POSITION_WORLD - at));
		if (length(side) > 0.05) {
			up = way;
			right = normalize(side);
		}
	} else {
		float turn = own ? own_turn : INSTANCE_CUSTOM.x;
		vec3 r = right * cos(turn) + up * sin(turn);
		up = up * cos(turn) - right * sin(turn);
		right = r;
	}
	height = (at + right * wide * VERTEX.x + up * tall * VERTEX.y).y;
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(right * wide, 0.0), vec4(up * tall, 0.0), vec4(normalize(cross(right, up)), 0.0), vec4(at, 1.0));
}

void fragment() {
	vec2 uv = vec2((UV.x - 0.5) * flip + 0.5, UV.y);
	vec4 t = texture(sheet, at_cell + clamp(uv, 0.004, 0.996) * 0.25);
	float gone = clamp((age - break_from) / max(1.0 - break_from, 0.001), 0.0, 1.0);
	float bits = smoothstep(gone * 1.12 - 0.12, gone * 1.12, t.b);
	float a = t.a * mix(bits, (1.0 - gone) * (1.0 - gone) * smoothstep(gone - 0.25, gone + 0.15, t.a * (0.55 + 0.45 * t.r)), melt) * COLOR.a * fade;
	a *= smoothstep(ground, ground + ground_soft, height);
	float heat = clamp(t.r - age * cool, 0.0, 1.0);
	vec3 c = fx_ramp(heat) * beat * COLOR.rgb * mix(1.0, t.g * 1.35, shade);
	ALBEDO = c * a;
	ALPHA = a * (1.0 - additive);
}
