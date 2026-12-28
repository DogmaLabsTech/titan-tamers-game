shader_type spatial;
// Light on a titan itself, drawn over its own paint (GeometryInstance3D.material_overlay): a flash as
// it is hit, a rim of its move's colour as it charges, and the light that climbs up it (`climb`, a
// share of its height, with a bright brushed front) until it is a shape of pure light.
render_mode unshaded, blend_premul_alpha, cull_back, shadows_disabled, fog_disabled, depth_draw_never;
#include "res://assets/titans/look/look_space.gdshaderinc"

uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform vec3 colour : source_color = vec3(1.0);
uniform vec3 heart : source_color = vec3(1.0);
uniform float level : hint_range(0.0, 1.0) = 0.0;
uniform float rim : hint_range(0.0, 1.0) = 0.0;
uniform float climb = 2.0;
uniform float foot = 0.0;
// Where it stands (x, z).
uniform vec2 middle = vec2(0.0);
uniform float tall = 1.0;
uniform float clock = 0.0;
varying vec3 world;

void vertex() {
	VERTEX += NORMAL * 0.004;
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float up = (world.y - foot) / max(tall, 0.01);
	float n = texture(noise, vec2(world.x + world.z, world.y - clock * 0.5) * 0.55).r;
	float front = up + (n - 0.5) * 0.22;
	float lit = 1.0 - smoothstep(climb - 0.05, climb + 0.03, front);
	float band = (1.0 - smoothstep(0.0, 0.14, abs(front - climb))) * step(0.001, level);
	float outline = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.0);
	// As a shape of light it is lit as one round body: its face and folds drown in the glow.
	vec3 from_heart = (VIEW_MATRIX * vec4(world - vec3(middle.x, foot + tall * 0.5, middle.y), 0.0)).xyz;
	vec3 whole = normalize(from_heart * vec3(1.0, 0.75, 1.0) + VIEW * tall * 0.10);
	vec3 round_normal = normalize(mix(NORMAL, whole, 0.60));
	float edge = pow(1.0 - clamp(dot(round_normal, VIEW), 0.0, 1.0), 1.5);
	// Up to full light it only tints and brightens the titan's own paint; near 1 it becomes the shape.
	float solid = lit * smoothstep(0.62, 1.0, level);
	float tint = lit * level * (1.0 - solid);
	float glow = clamp(max(rim * outline, band * 0.9), 0.0, 1.0);
	// A shape of light is soft and warm all over: a little deeper below, a glowing rim, light drifting
	// up through it. No carved bands: it is light, not stone.
	vec3 above = normalize((VIEW_MATRIX * vec4(-0.35, 0.80, 0.45, 0.0)).xyz);
	float form = dot(mix(NORMAL, round_normal, solid), above) * 0.5 + 0.5;
	float drift = texture(noise, vec2(world.x + world.z, world.y * 0.5 - clock * 0.7) * 0.5).r;
	float tone = smoothstep(0.10, 1.05, form * 0.60 + up * 0.25 + (drift - 0.5) * 0.30);
	// White-hot in the middle, its own colour (a warm light: gold) where it turns away: the eye reads
	// that as light. A cool light (the ball's) stays blue.
	vec3 paint = LOOK_IN(colour);
	float gold = smoothstep(0.0, 0.3, paint.r - paint.b);
	vec3 c = mix(paint * mix(vec3(1.05), vec3(1.35, 0.88, 0.45), gold), LOOK_IN(heart) * mix(vec3(1.40), vec3(1.22, 1.26, 0.86), gold), tone);
	c = mix(c, paint * mix(vec3(0.65, 1.0, 1.45), vec3(1.45, 0.78, 0.13), gold), smoothstep(0.08, 0.65, edge) * 0.95);
	// A little of its own shape stays: warm (or deep blue) soft shade under its folds.
	float own_form = smoothstep(0.12, 0.72, dot(NORMAL, above) * 0.5 + 0.5);
	c *= mix(vec3(1.0), mix(mix(vec3(0.42, 0.66, 0.95), vec3(0.96, 0.66, 0.34), gold), vec3(1.04), own_form), 0.62);
	vec3 veil = paint * (tint * (0.12 + 0.24 * form) + glow * 1.25);
	ALBEDO = LOOK_OUT(c * solid + veil * (1.0 - solid));
	ALPHA = solid + (tint * 0.12 + glow * 0.35) * (1.0 - solid);
}
