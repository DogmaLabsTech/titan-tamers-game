shader_type spatial;
// The line round a fight (FightSet), an oval that holds both titans' spots: painted on the ground and worn
// through in places, with a light of the place's colour that runs round it and flares (`pulse`) at VERSUS.
// UV.y runs from our titan to the foe. `sign_kind` paints a gym's own sign in the middle.
render_mode blend_mix, depth_draw_never, cull_disabled, specular_disabled, shadows_disabled;

#include "res://assets/titans/look/look_space.gdshaderinc"
#include "res://assets/battle/arena/arena_signs.gdshaderinc"

uniform sampler2D land_noise_map : filter_linear_mipmap, repeat_enable;
uniform vec4 colour : source_color = vec4(1.0, 0.8, 0.3, 1.0);
uniform float pulse = 0.0;
// Half the oval's length and width (m), and how much of the line the ground has worn away.
uniform vec2 half_size = vec2(3.8, 2.75);
uniform float worn = 0.5;
uniform float glow = 0.55;
uniform int sign_kind = -1;
// The sign's turn, so it stands upright for the camera.
uniform float sign_turn = 0.0;

float soft(vec2 p) {
	return texture(land_noise_map, p / 32.0).r;
}

void fragment() {
	vec2 p = (UV * 2.0 - 1.0).yx * half_size.x * 1.08;
	vec2 q = p / half_size;
	float k = length(q);
	// About metres from the line: the oval's own value over its slope.
	float d = (k - 1.0) * k / max(length(q / half_size), 0.0001);
	float pixel = max(length(fwidth(p)) * 0.7, 0.001);
	float a = atan(q.y, q.x);
	float rough = (soft(p * 3.0) - 0.5) * 0.05;
	float across = abs(d + rough * worn);
	float line = 1.0 - smoothstep(0.045, 0.06 + pixel, across);
	float thin = 1.0 - smoothstep(0.014, 0.014 + pixel, abs(d + 0.17 + rough * worn));
	// Short marks across the line at the eight winds.
	float eighth = abs(fract(a / TAU * 8.0 + 0.5) - 0.5) / 8.0 * TAU * mix(half_size.y, half_size.x, abs(q.x));
	float mark = (1.0 - smoothstep(0.06, 0.06 + pixel, eighth)) * (1.0 - smoothstep(0.13, 0.13 + pixel, abs(d + 0.05)));
	float keep = mix(1.0, smoothstep(0.34, 0.56, soft(p * 1.9 + 3.0) * 0.7 + soft(p * 11.0) * 0.3), worn);
	float paint = max(max(line, mark), thin * 0.7) * keep;
	float sign_here = 0.0;
	if (sign_kind >= 0) {
		float c = cos(sign_turn);
		float s = sin(sign_turn);
		// The stage's own ways: x to the right, y away from the camera.
		vec2 m = vec2(s * p.x + c * p.y, s * p.y - c * p.x);
		float r = length(m);
		if (r < 1.1) {
			// Drawn long towards the camera, as signs on a road are, so it reads upright from its low view.
			float shape = sign_shape(sign_kind, vec2(m.x, m.y * 0.62) / 0.5);
			float soft_edge = max(fwidth(shape), 0.01);
			sign_here = 1.0 - smoothstep(-soft_edge, soft_edge, shape);
			sign_here = max(sign_here, 1.0 - smoothstep(0.03, 0.03 + pixel, abs(r - 0.86)));
			sign_here *= mix(1.0, keep, 0.35);
		}
	}
	float all = max(paint, sign_here);
	// The light that runs round: two soft combs chasing each other, and a halo either side of the line.
	float chase = pow(0.5 + 0.5 * cos(a * 2.0 - TIME * 0.9), 6.0);
	float halo = exp(-abs(d) * mix(7.0, 4.0, clamp(pulse, 0.0, 1.0)));
	float light_now = glow * (0.6 + 0.7 * chase) + pulse * 2.2;
	vec3 tone = LOOK_IN(colour.rgb);
	// The worn pigment gives the pale centre a coloured edge even on light stone.
	float core = (1.0 - smoothstep(0.008, 0.034 + pixel, across)) * keep;
	float alpha = clamp(all * 0.88 + halo * (0.15 + light_now * 0.28), 0.0, 1.0);
	ALBEDO = LOOK_OUT(tone * 0.46 + vec3(0.48, 0.44, 0.32) * (core + 0.45 * sign_here));
	EMISSION = LOOK_OUT(tone * (all * (0.36 + light_now) + halo * light_now * 0.65) + core * chase * 0.52);
	ALPHA = alpha;
}
