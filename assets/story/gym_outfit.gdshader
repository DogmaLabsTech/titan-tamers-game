shader_type spatial;
// Gym clothes (GymOutfit): a member or leader wears one of the story's people models (the tamer's,
// the healer's, Hazel's) in clothes of their own colours. Drawn as a second pass over the model: it
// reads the model's own paint, finds the clothes in it by their colour (the top, and the shorts or
// skirt with a cap or cross in the same red), and paints those anew with the paint's own folds.
// Skin, hair, eyes, socks, shoes and gold trims are left as they are. Lit in the two soft tones and
// the warm shade of the toon shading under it (assets/titans/look/look_toon.gdshaderinc), without
// that one's rim and back light.
render_mode ambient_light_disabled, depth_draw_never;

#include "res://assets/titans/look/look_space.gdshaderinc"

uniform sampler2D paint : source_color, hint_default_white, filter_linear_mipmap, repeat_enable;
uniform vec3 top_colour : source_color = vec3(1.0);
uniform vec3 bottom_colour : source_color = vec3(0.2);
// Heights on the model (m): above `neck` only a cap or a raised arm is cloth, below `knee` nothing is.
uniform float neck = 1.25;
uniform float knee = 0.5;
uniform vec3 shade_colour : source_color = vec3(0.86, 0.66, 0.68);
uniform float shade_level = 0.62;
// The sky's cool light from above and the ground's warm bounce, as look_toon.gdshaderinc has them.
uniform vec3 shade_sky = vec3(0.98, 1.05, 1.14);
uniform vec3 shade_bounce = vec3(1.0, 0.86, 0.74);

varying float up;
varying float side;

void vertex() {
	up = VERTEX.y;
	side = abs(VERTEX.x);
}

float between(float low, float x, float high, float soft) {
	return smoothstep(low - soft, low + soft, x) * (1.0 - smoothstep(high - soft, high + soft, x));
}

void fragment() {
	// The paint as painted: the Compatibility renderer hands it over so, the others as linear light.
	// Two steps sharper than usual: from afar the blurred paint mixes cloth with what lies beside it.
	vec3 c = texture(paint, UV, -2.0).rgb;
	if (!OUTPUT_IS_SRGB) {
		c = pow(c, vec3(1.0 / 2.2));
	}
	float most = max(c.r, max(c.g, c.b));
	float spread = most - min(c.r, min(c.g, c.b));
	float vivid = spread / max(most, 0.001);
	// The hue, 0 to 6: red 0, yellow 1, green 2, blue 4.
	float hue = 0.0;
	if (spread > 0.001) {
		if (most == c.r) {
			hue = mod((c.g - c.b) / spread, 6.0);
		} else if (most == c.g) {
			hue = 2.0 + (c.b - c.r) / spread;
		} else {
			hue = 4.0 + (c.r - c.g) / spread;
		}
	}
	// Over the neck, only a raised arm beside the head wears cloth.
	float beside = 0.16 + min(0.4 * max(up - neck, 0.0), 0.09);
	float body = max(between(knee, up, neck, 0.01), step(knee, up) * smoothstep(beside - 0.01, beside + 0.01, side));
	// The tamer's orange top with its red-brown yoke, Hazel's green one, the healer's white one. The
	// straps' leather has the orange's hue but is darker.
	float leather = 0.1 * smoothstep(0.27, 0.32, hue);
	float orange = between(0.13, hue, 0.52, 0.03) * smoothstep(0.62, 0.68, vivid) * smoothstep(0.42 + leather, 0.5 + leather, most);
	float green = between(1.45, hue, 2.6, 0.1) * smoothstep(0.38, 0.48, vivid);
	float white = (1.0 - smoothstep(0.1, 0.16, vivid)) * smoothstep(0.55, 0.65, most);
	// Red (a cap, the healer's skirt and cross; the tamer's lips are a little more orange), the tamer's
	// navy shorts (not the greener shirt or the brighter ball on the belt), Hazel's dark ones.
	float red = max(smoothstep(5.4, 5.5, hue), 1.0 - smoothstep(0.1, 0.14, hue)) * smoothstep(0.58, 0.66, vivid) * smoothstep(0.38, 0.46, most);
	float navy = between(3.5, hue, 4.0, 0.05) * smoothstep(0.32, 0.4, vivid) * (1.0 - smoothstep(0.54, 0.62, vivid));
	float dark = (1.0 - smoothstep(0.55, 0.63, vivid)) * (1.0 - smoothstep(0.36, 0.42, most)) * step(hue, 1.2);
	// Only Hazel's jacket is green: no hair or cap is, so it needs no such care, only clear of the eyes.
	float jacket = max(body, step(knee, up) * smoothstep(0.09, 0.11, side));
	float top = max(max(orange, white) * body, green * jacket);
	float bottom = max(red * step(knee, up), max(navy, dark) * body);
	float full = orange * 0.65 + green * 0.42 + white * 0.95 + red * 0.62 + navy * 0.34 + dark * 0.29;
	float fold = clamp(most / max(full, 0.2), 0.72, 1.08);
	// Worked out in linear light and handed over as the renderer wants it (look_space).
	vec3 cloth = LOOK_IN(top >= bottom ? top_colour : bottom_colour) * fold * fold;
	ALBEDO = LOOK_OUT(cloth);
	float faces_up = clamp(dot(NORMAL, VIEW_MATRIX[1].xyz) * 0.5 + 0.5, 0.0, 1.0);
	EMISSION = LOOK_OUT(cloth * LOOK_IN(shade_colour) * shade_level * mix(shade_bounce, shade_sky, faces_up));
	ALPHA = clamp(max(top, bottom), 0.0, 1.0);
}

void light() {
	float lit = smoothstep(-0.015, 0.055, dot(NORMAL, LIGHT)) * (LIGHT_IS_DIRECTIONAL ? smoothstep(0.35, 0.65, ATTENUATION) : ATTENUATION);
	float shape = mix(1.0, clamp(dot(NORMAL, LIGHT) * 0.5 + 0.5, 0.0, 1.0) * 1.3, 0.18);
	DIFFUSE_LIGHT += LIGHT_COLOR / PI * lit * shape;
}
