shader_type spatial;
render_mode cull_disabled;
// The gorge's falls (the "Falls" surface of landmarks/gorge-cliffs.glb; shell_import.gd sets it) and all
// white water (kit.Model.foam: the weirs, the shoals' riffles, the wheel's pit): painted streaks that slide
// down the falls, and foam that churns where water breaks. paint/falls.png holds the streaks (red broad, green
// fine) and the foam's lace (blue). The vertex colour, for falling water: how far across (red, 0 to 1), the
// width over 8 m (green), how far down over 16 m (alpha); for foam: 1 in blue, its cover in the alpha.

#include "res://assets/titans/look/look_space.gdshaderinc"
#include "res://assets/story/shaders/town_noise.gdshaderinc"

uniform sampler2D streaks : filter_linear_mipmap, repeat_enable, hint_default_white;
uniform vec3 deep : source_color = vec3(0.2, 0.52, 0.58);
uniform vec3 pale : source_color = vec3(0.6, 0.83, 0.85);
uniform vec3 foam : source_color = vec3(0.95, 0.98, 0.98);

varying vec4 place;
varying vec2 ground;

// How far a picture has slid (0 to 1) at `speed` pictures a second: a whole number of them an hour, so
// TIME's restart never shows (town_noise.gdshaderinc).
float slid(float speed) {
	return fract(TIME * max(round(speed * TOWN_LOOP), 1.0) / TOWN_LOOP);
}

void vertex() {
	place = COLOR;
	ground = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	if (place.b < 0.5) {
		float x = (place.r - 0.5) * place.g * 8.0;
		float down = place.a * 16.0;
		// Two sheets, the near one faster; the water bends a little on its way.
		float bend = 0.05 * sin(down * 0.9 + x * 1.3);
		vec3 far_sheet = texture(streaks, vec2(x / 3.4 + bend, down / 9.0 - slid(0.32))).rgb;
		vec3 near_sheet = texture(streaks, vec2(x / 2.3 - bend + 0.37, down / 7.0 - slid(0.55))).rgb;
		vec3 c = mix(LOOK_IN(deep) * vec3(0.54, 0.74, 0.93), LOOK_IN(pale), smoothstep(0.38, 0.79, far_sheet.r * 0.55 + near_sheet.r * 0.45));
		// White threads; more of them as it falls, a burst off the ledge, all white at the foot.
		float burst = smoothstep(4.2, 5.2, down) * (1.0 - smoothstep(5.2, 7.6, down));
		float foot = smoothstep(7.4, 10.4, down);
		float white = smoothstep(0.64 - 0.12 * down / 10.0, 0.86, near_sheet.g * 0.7 + far_sheet.g * 0.42);
		white += burst * (0.25 + 0.6 * near_sheet.b) + foot * (0.12 + 1.1 * near_sheet.b);
		ALBEDO = LOOK_OUT(mix(c, LOOK_IN(foam), clamp(white, 0.0, 1.0)));
		// The sides thin out in threads.
		float side = (0.5 - abs(place.r - 0.5)) * place.g * 8.0;
		ALPHA = smoothstep(0.02, 0.6, side + (near_sheet.g - 0.5) * 0.55) * smoothstep(0.0, 0.5, down);
	} else {
		// Two laces that drift past each other: holes open and close.
		float one = texture(streaks, ground * vec2(0.62, 0.31) + vec2(slid(0.03), slid(0.045))).b;
		float two = texture(streaks, ground.yx * vec2(0.47, 0.235) - vec2(slid(0.035), slid(0.025))).b;
		float cover = place.a * 1.25 + (one + two) * 0.5 - 0.78;
		ALPHA = smoothstep(0.0, 0.3, cover) * 0.95;
		// Even thick foam keeps its lace: paler and greener between the threads.
		ALBEDO = LOOK_OUT(mix(LOOK_IN(pale), LOOK_IN(foam), smoothstep(0.1, 0.5, cover) * clamp(0.3 + 1.1 * max(one, two), 0.0, 1.0)));
	}
	ROUGHNESS = 0.6;
	SPECULAR = 0.3;
}
