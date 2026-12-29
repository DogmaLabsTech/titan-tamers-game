shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
// The garden's constellation (StarSky): its stars (COLOR.r 1, COLOR.g its turn) and its lines (COLOR.g where the line
// begins in the whole run, COLOR.b how much of it the line is). Faint, then drawn line by line (awake: 0 to 1).

#include "res://assets/story/shaders/town_noise.gdshaderinc"

uniform vec3 gold : source_color = vec3(1.0, 0.85, 0.5);
uniform vec3 pale : source_color = vec3(0.6, 0.75, 1.0);
uniform float awake = 0.0;

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float run = awake * 1.25;
	if (COLOR.r > 0.5) {
		float lit = smoothstep(COLOR.g, COLOR.g + 0.12, run);
		float far = dot(p, p);
		float ray = max(0.0, 1.0 - (abs(p.x * p.y) * 90.0 + far * 1.5));
		float dot_ = exp(-far * 26.0);
		float beat = 0.85 + 0.15 * town_wave(TIME, 1.4, COLOR.g * 40.0);
		ALBEDO = mix(pale * dot_ * 0.6, gold * (dot_ * 1.6 + ray * 0.9) * beat, lit);
	} else {
		float done = smoothstep(0.0, 0.02, run - (COLOR.g + UV.x * COLOR.b));
		float soft = exp(-p.y * p.y * 5.0);
		ALBEDO = (gold * done * 1.3 + pale * 0.06) * soft * smoothstep(0.0, 0.06, UV.x) * smoothstep(1.0, 0.94, UV.x);
	}
	ALPHA = 1.0;
}
