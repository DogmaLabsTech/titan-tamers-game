shader_type canvas_item;
// A titan not caught yet, as a shape brushed in ink on the page: only its outline and its eyes are told, nothing of its
// colours. The ink (the node's self_modulate) was wet: it ran to the edge and dried dark there, stayed pale in the
// middle, and the brush left streaks. TEXTURE (take_photos.gd): alpha the shape, red its eyes (left as bare paper), green
// how far inside its outline a spot is (1: DEEP of the width, or more).

const float DEEP = 0.09;

uniform sampler2D grain : filter_linear_mipmap, repeat_enable;
varying vec4 ink;

void vertex() {
	ink = COLOR;
}

void fragment() {
	// The outline a little rounded, wavering as a brush does.
	float g = texture(grain, UV * 0.55 + 0.2).r;
	float wave = texture(grain, UV * 0.23 + 0.7).r;
	vec4 t = texture(TEXTURE, UV);
	float here = t.a * 0.36;
	for (int k = 0; k < 4; k++) {
		vec2 way = vec2(cos(float(k) * 1.5708 + 0.4), sin(float(k) * 1.5708 + 0.4));
		here += texture(TEXTURE, UV + way * 0.008).a * 0.16;
	}
	float cut = 0.5 + (wave - 0.5) * 0.30;
	float sharp = clamp(fwidth(here) * 0.75, 0.02, 0.35);
	float shape = smoothstep(cut - sharp, cut + sharp, here);
	float deep = t.g * DEEP;
	float line = 1.0 - smoothstep(0.002, 0.014, deep + (wave - 0.5) * 0.010);
	float edge = 1.0 - smoothstep(0.004, 0.036, deep);
	float rim = 1.0 - smoothstep(0.0, 0.085, deep);
	float pool = texture(grain, UV * 0.15 + 0.6).r;
	// Streaks along the brush, slanting.
	float streak = texture(grain, vec2(dot(UV, vec2(0.90, 0.44)) * 0.22, dot(UV, vec2(-0.44, 0.90)) * 0.60)).r;
	float much = 0.56 + 0.32 * line + 0.14 * edge + 0.14 * rim;
	much += (g - 0.5) * 0.16 + (pool - 0.5) * 0.55 + (streak - 0.5) * 0.18 + 0.06 * UV.y;
	vec3 tone = mix(vec3(0.13, 0.16, 0.30), ink.rgb, clamp(0.35 + line + 0.5 * edge + (pool - 0.45) * 0.8, 0.0, 1.0));
	float eyes = smoothstep(0.35, 0.65, t.r);
	COLOR = vec4(tone, ink.a * shape * clamp(much, 0.42, 0.97) * (1.0 - 0.93 * eyes));
}
