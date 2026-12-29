shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, specular_disabled;
// The cave's sea (TideShells): one sheet over the sand north of `line`, clear turquoise at its edge and deep moonlit
// blue further out, with the painted web of light, foam that breathes at its line and a wave that runs in to it, and
// wet sand it leaves behind. Far out it gives back the night over the cave (water_sky.gdshaderinc); its moon hangs at the
// place's own end, so its path of glints is the place's too, not the hour's light. It lies on the sand at its line and stands a little higher further out, so what is in it
// stands in water. Every motion loops with TIME (whole turns or whole pictures an hour).

#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/story/shaders/water_paint.gdshaderinc"
#include "res://assets/story/shaders/water_sky.gdshaderinc"

uniform vec3 deep : source_color = vec3(0.02, 0.17, 0.34);
uniform vec3 shallow : source_color = vec3(0.14, 0.72, 0.72);
uniform vec3 moon : source_color = vec3(0.8, 0.92, 1.0);
uniform vec3 foam : source_color = vec3(0.86, 0.96, 1.0);
uniform vec3 wet : source_color = vec3(0.1, 0.12, 0.26);
// The water's line (z in the world) and the place's middle (x): the moon's path lies along it.
uniform float line = 0.0;
uniform float middle_x = 0.0;
// How high the sheet stands far out (m).
uniform float rise = 0.42;

varying vec3 world_pos;

void vertex() {
	vec3 at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	VERTEX.y += rise * smoothstep(0.5, 6.0, line - at.z);
	world_pos = at;
}

void fragment() {
	vec2 p = world_pos.xz;
	vec4 a = water_at(p, vec2(44.0, 27.0), TIME);
	vec4 b = water_at(p.yx * 1.27 + (a.g - 0.5) * 0.9, vec2(-31.0, 38.0), TIME);
	float x = p.x - middle_x;
	// How far out into the water (m): its line bends and breathes.
	float still = line - p.y + 0.55 * sin(x * 0.42 + 0.8) + 0.3 * sin(x * 1.1 + 2.0) + (a.g - 0.5) * 0.35;
	float out_by = still + 0.18 * town_wave(TIME, 0.8, x * 0.25);
	float depth = smoothstep(0.0, 7.0, out_by);
	vec3 c = mix(shallow, deep, depth);
	c *= 0.94 + 0.12 * b.g;
	float web = max(a.r * b.r * 2.2, (a.r + b.r) * 0.3);
	c += (shallow * 0.6 + vec3(0.1)) * web * mix(0.85, 0.22, depth);
	// The moon's path: broken bright glints down the middle.
	float path = exp(-x * x * 0.05);
	float glint = water_glints(a, b) * (0.5 + 1.8 * path);
	c += moon * (glint * 0.8 + path * 0.07 * b.g);
	// Foam: a ragged band at the line, and one thin wave after another running in.
	float band = 0.16 + 0.06 * town_wave(TIME, 0.6, x * 0.9) + (b.g - 0.5) * 0.24 + (a.b - 0.3) * 0.16;
	float froth = 1.0 - smoothstep(band * 0.7, band + 0.03, out_by);
	float run = fract(TIME * town_loop_rate(0.8) / TOWN_TAU + (a.g - 0.5) * 0.3);
	float wave_at = mix(2.6, 0.2, run);
	float wave = (1.0 - smoothstep(0.03, 0.1, abs(out_by + (b.g - 0.5) * 0.4 - wave_at))) * smoothstep(0.0, 0.3, run) * (1.0 - smoothstep(0.85, 1.0, run));
	froth = max(froth, wave * 0.6 * smoothstep(0.2, 0.6, b.g + a.b * 0.4));
	c = mix(c, foam, froth * 0.9);
	float in_water = smoothstep(0.0, 0.05, out_by);
	float water_alpha = max(mix(0.58, 0.9, smoothstep(0.0, 4.5, out_by)), froth);
	// The sand it left is dark and wet, drier the further from the line.
	float damp = smoothstep(-2.4, -0.1, still) * 0.42;
	vec3 view = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz;
	vec3 n = normalize(vec3((a.g - b.g) * 0.16, 1.0, (a.r - b.r) * 0.06));
	// Rock hides most of the sky here, so the water keeps more of its own turquoise than out in the open.
	float share = look_mirror_share(dot(n, view), 0.0) * 0.6 * (1.0 - froth * 0.85) * in_water;
	vec3 sky = look_mirror_sky(abs(reflect(-view, n)), 0.0, water_sky_top, water_sky_horizon, water_sky_clouds);
	// The moon's path lies along the sky on the water, too, so it is not hidden behind it.
	sky += LOOK_IN(moon) * path * (0.03 + 0.25 * b.g * b.g);
	ALBEDO = water_under(mix(wet, c, in_water), share);
	EMISSION = LOOK_OUT(LOOK_IN(c * in_water * 0.3) * (1.0 - share) + sky * share);
	ALPHA = max(mix(damp, water_alpha, in_water), share);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
