shader_type canvas_item;
// The catch game's hearts (CatchGame): a glossy heart-shaped frame round the wild titan, see-through in the middle so
// the titan shows, and the hearts closing in on it, one for each beat. Drawn in one square round the frame, in px.
#include "res://assets/battle/catch/heart_shape.gdshaderinc"

uniform float reach = 600.0; // half the square's side (px)
uniform float frame = 150.0; // the frame's size (px to each side)
uniform vec4 rings = vec4(0.0); // two closing hearts: size (px), how clear (0 to 1), and the same again
uniform vec4 pink : source_color = vec4(1.0, 0.36, 0.52, 1.0);
uniform vec4 gold : source_color = vec4(1.0, 0.80, 0.24, 1.0);
uniform vec4 calm : source_color = vec4(0.45, 0.85, 1.0, 1.0);
uniform float now : hint_range(0.0, 1.0) = 0.0; // a tap counts now: the frame turns gold
uniform float beat : hint_range(0.0, 1.0) = 0.0; // the heart's thump, fading
uniform float good : hint_range(0.0, 1.0) = 0.0; // a tap on the beat, fading: a wave runs out
uniform float calmed : hint_range(0.0, 1.0) = 0.0; // how calm it got: the wash inside goes from pink to blue
uniform float shown : hint_range(0.0, 1.0) = 1.0;

const vec3 INK = vec3(0.16, 0.05, 0.16);

vec4 over(vec4 under, vec3 colour, float a) {
	float all = a + under.a * (1.0 - a);
	return vec4(mix(under.rgb, colour, a / max(all, 0.0001)), all);
}

// A tube of light along the heart of `size` px: round, brighter on its upper left, dark edge outside it.
vec4 tube(vec4 under, vec2 p, float size, float half_width, vec3 colour, float clear, float ink) {
	float d = heart_distance(p / size) * size;
	float across = abs(d) / half_width;
	under = over(under, INK, clear * ink * (1.0 - smoothstep(half_width + ink * 4.0 - 1.0, half_width + ink * 4.0 + 1.0, abs(d))));
	vec3 body = colour * mix(vec3(1.0), vec3(0.86, 0.54, 0.7), smoothstep(0.35, 1.0, across));
	float lit = smoothstep(-0.9, 1.0, dot(normalize(p + 0.001), vec2(-0.55, 0.83)));
	body = mix(body, vec3(1.0, 0.97, 0.94), (1.0 - smoothstep(0.10, 0.42, abs(d + half_width * 0.25) / half_width)) * mix(0.25, 0.95, lit));
	// A softer return of light on the opposite side of the tube.
	body += vec3(0.22, 0.21, 0.29) * (1.0 - lit) * (1.0 - smoothstep(0.04, 0.32, abs(d / half_width - 0.48)));
	return over(under, body, clear * (1.0 - smoothstep(half_width - 1.0, half_width + 0.8, abs(d))));
}

void fragment() {
	vec2 p = (UV * 2.0 - 1.0) * reach;
	p.y = -p.y;
	float size = frame * (1.0 + 0.055 * beat);
	float d = heart_distance(p / size) * size;
	vec3 frame_colour = mix(pink.rgb, gold.rgb, now);
	vec4 made = vec4(0.0);
	// The glow round the frame, and the wash inside it: thick at the edge, clear in the middle.
	float outside = clamp(d / (frame * (0.42 + 0.35 * beat)), 0.0, 1.0);
	made = over(made, frame_colour, step(0.0, d) * pow(1.0 - outside, 2.0) * (0.64 + 0.18 * beat + 0.18 * now));
	float inside = clamp(-d / (frame * 0.55), 0.0, 1.0);
	made = over(made, mix(mix(pink.rgb, calm.rgb, calmed), gold.rgb, now * 0.7), step(d, 0.0) * mix(0.50 + 0.2 * beat, 0.05, sqrt(inside)));
	// A tap on the beat: a wave of gold runs out from the frame.
	if (good > 0.0) {
		float wave = frame * (1.05 + 0.75 * (1.0 - good));
		float w = abs(heart_distance(p / wave) * wave);
		made = over(made, gold.rgb, good * 0.9 * (1.0 - smoothstep(0.0, 16.0 * good + 4.0, w)));
	}
	for (int i = 0; i < 2; i++) {
		vec2 ring = i == 0 ? rings.xy : rings.zw;
		if (ring.y > 0.001) {
			float near = clamp((ring.x - frame) / 160.0, 0.0, 1.0);
			made = tube(made, p, ring.x, mix(9.0, 5.0, near), mix(mix(pink.rgb, vec3(1.0), 0.35), gold.rgb, 1.0 - near), ring.y, 0.8);
		}
	}
	made = tube(made, p, size, 11.0 + 2.0 * beat, frame_colour, 1.0, 1.0);
	COLOR = vec4(made.rgb, made.a * shown);
}
