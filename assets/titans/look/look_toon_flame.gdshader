shader_type spatial;
// A titan's fire (scripts/titans/blender/fire_kit.py, material M_BurningFire...): the model is only its hull. Noise that rises
// through it eats its edges and points into moving tongues, and says how hot each spot burns: a pale heart, the paint's
// own colour round it, a deep rim. At the root it is the coat, lit as the coat is, eaten into by the same noise, so no
// line shows where fur ends and fire begins. Spots are cut out whole, never see-through: nothing to sort, no order to
// get wrong. Far away the cutting fades out, or it would shimmer. DayCycle.SHADE_SHADERS and BACK_SHADERS name it (the root's light).
// Its mesh: vertex colour is the paint; the whole part of UV.x is how wide one lick is (half centimetres), 1 - UV.y how far up its lick a spot is.
render_mode ambient_light_disabled;

#include "res://assets/titans/look/look_space.gdshaderinc"

uniform vec3 heart_colour : source_color = vec3(1.0, 0.81, 0.35);
// How bright it burns, and how fast it rises (licks a second).
uniform float burn = 1.12;
uniform float speed = 1.5;
// How much of the edge the noise eats (0 none), and how far a point sways (shares of a lick's width).
uniform float ragged : hint_range(0.0, 1.0) = 0.62;
uniform float sway = 0.22;
uniform vec3 shade_colour : source_color = vec3(0.86, 0.66, 0.68);
uniform float shade_level : hint_range(0.0, 1.0) = 0.62;
uniform vec3 shade_light = vec3(1.0);
// How much a cast shadow counts on the root, the light from behind (both as look_toon.gdshaderinc has them), and what the
// root's paint is multiplied by (a night fight dims it).
uniform float cast_share : hint_range(0.0, 1.0) = 1.0;
uniform vec3 back_light = vec3(0.0);
uniform vec3 back_way = vec3(0.0, 0.31, -0.95);
uniform vec4 albedo_colour : source_color = vec4(1.0);
// Nightdust (night_dust.gd): its fire burns purple on black. 0 on every other titan.
uniform float dust : hint_range(0.0, 1.0) = 0.0;

varying vec3 at;
varying float coat_share;

float spark(vec3 cell) {
	cell = fract(cell * vec3(0.1031, 0.1030, 0.0973));
	cell += dot(cell, cell.yxz + 33.33);
	return fract((cell.x + cell.y) * cell.z);
}

float smoke(vec3 p) {
	vec3 cell = floor(p);
	vec3 f = p - cell;
	f = f * f * (3.0 - 2.0 * f);
	vec4 low = vec4(spark(cell), spark(cell + vec3(1.0, 0.0, 0.0)), spark(cell + vec3(0.0, 1.0, 0.0)), spark(cell + vec3(1.0, 1.0, 0.0)));
	vec4 high = vec4(spark(cell + vec3(0.0, 0.0, 1.0)), spark(cell + vec3(1.0, 0.0, 1.0)), spark(cell + vec3(0.0, 1.0, 1.0)), spark(cell + vec3(1.0)));
	vec4 mid = mix(low, high, f.z);
	return mix(mix(mid.x, mid.y, f.x), mix(mid.z, mid.w, f.x), f.y);
}

void vertex() {
	at = VERTEX;
	float far_up = 1.0 - UV.y;
	float wide = max(floor(UV.x) * 0.005, 0.01);
	vec3 p = VERTEX / wide;
	VERTEX += vec3(sin(TIME * 5.3 + p.y * 0.9 + p.x * 0.4), 0.4 * sin(TIME * 7.9 + p.x + p.z * 0.7), cos(TIME * 4.4 + p.y * 0.8 + p.z * 0.5))
		* (far_up * far_up * wide * sway);
}

void fragment() {
	vec3 paint = clamp(COLOR.rgb, 0.0, 1.0);
	if (dust > 0.0) {
		paint = mix(paint, mix(vec3(0.05, 0.003, 0.13), vec3(0.42, 0.04, 0.85), smoothstep(0.1, 0.9, max(paint.r, max(paint.g, paint.b)))), dust);
	}
	float far_up = 1.0 - UV.y;
	vec3 p = at / max(floor(UV.x) * 0.005, 0.01);
	float grain = length(fwidth(p));
	vec3 rise = vec3(p.x, p.y * 0.5, p.z);
	float flicker = smoke(rise * 1.9 - vec3(0.0, TIME * speed, 0.0)) * 0.62 + smoke(rise * 4.3 - vec3(0.3, TIME * speed * 1.9, 0.0)) * 0.38;
	float facing = clamp(dot(NORMAL, VIEW), 0.0, 1.0);

	float eaten = ragged * smoothstep(0.14, 0.55, far_up) * (0.55 + 0.75 * far_up) * (1.0 - smoothstep(0.12, 0.4, grain));
	// Seen from the sun the edge lies elsewhere: its shadow is the whole hull's. (Not by the projection: the Titan-dex's camera is flat too.)
	if (!IN_SHADOW_PASS && facing < (flicker - 0.22) * eaten * 1.35) {
		discard;
	}

	// Hottest low in the middle, coolest at the points: with more of the noise in it, fire is blotchy by day.
	float heat = facing * 0.68 + (0.55 - far_up) * 0.8 + (flicker - 0.5) * 0.7;
	// Three clear layers, as on the cards: a deep edge, the paint's own colour, a pale heart. Melted together they are ochre by day.
	vec3 deep = paint * paint * 0.95 / max(max(paint.r, max(paint.g, paint.b)), 0.001);
	vec3 fire = mix(deep, mix(paint, deep, 0.3), smoothstep(0.3, 0.42, heat));
	fire = mix(fire, paint, smoothstep(0.5, 0.66, heat));
	fire = mix(fire, LOOK_IN(heart_colour), smoothstep(0.78, 0.96, heat));
	fire *= burn * (0.9 + 0.25 * smoothstep(0.7, 1.0, heat));

	coat_share = 1.0 - smoothstep(0.1, 0.3, far_up + (flicker - 0.5) * 0.34);
	float up = clamp(dot(NORMAL, (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz) * 0.5 + 0.5, 0.0, 1.0);
	vec3 fur = paint * LOOK_IN(albedo_colour.rgb);
	vec3 coat = fur * LOOK_IN(shade_colour) * shade_level * shade_light * mix(0.8, 1.2, up);
	coat += fur * back_light / PI * smoothstep(-0.08, 0.24, dot(NORMAL, normalize((VIEW_MATRIX * vec4(back_way, 0.0)).xyz)));
	ALBEDO = LOOK_OUT(fur);
	EMISSION = LOOK_OUT(mix(fire, coat, coat_share));
}

void light() {
	// Only the root is lit: fire has no shady side.
	float shadow = LIGHT_IS_DIRECTIONAL ? mix(1.0, smoothstep(0.12, 0.88, ATTENUATION), cast_share) : ATTENUATION;
	float lit = smoothstep(-0.08, 0.24, dot(NORMAL, LIGHT)) * shadow;
	DIFFUSE_LIGHT += LIGHT_COLOR / PI * lit * coat_share;
}
