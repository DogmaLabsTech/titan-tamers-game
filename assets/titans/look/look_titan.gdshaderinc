// What the toon shading (look_toon.gdshaderinc) does more of on a titan (docs/art-style.md, "Titan skin"):
// a softer light-to-shade edge, a shade that still shows the form (sky above, warm ground below), a soft
// coat of light round the outline, wet gloss, eyes that shine and blink, and flames that glow and lick.
// Off (titan 0) on people, props and buildings, which draw with the plain toon shading. LookToon.titan_skin() sets
// it on every material of a titan's model.
uniform float titan : hint_range(0.0, 1.0) = 0.0;
// The shade's tone towards the ground and towards the sky (1 is the plain shade).
uniform vec3 shade_low = vec3(0.85, 0.79, 0.76);
uniform vec3 shade_high = vec3(1.16, 1.2, 1.34);
// The soft light the outline catches from the sky: how strong, and its colour.
uniform float coat = 0.42;
uniform vec3 coat_colour = vec3(0.62, 0.8, 1.0);
// Wet or polished skin (0 fur and stone, 1 glass): the sky mirrored at the outline, a soft sun sheen, and a crisp spot when polished.
uniform float gloss : hint_range(0.0, 1.0) = 0.0;
// An eye: lit softly with no hard shade across it, its catch lights bright by day and night.
uniform float eye : hint_range(0.0, 1.0) = 0.0;
// An eye painted by the kit (its UV is metres from its middle, 0.5 there; v runs down, as in every GLB):
// it closes for a moment now and then, `blink_phase` seconds apart from other kinds of titan.
uniform float blink : hint_range(0.0, 1.0) = 0.0;
uniform float blink_phase = 0.0;
// A flame painted by the kit (1 - v of its UV is how far up the flame): how much it glows and how far its tip licks (m).
uniform float flame : hint_range(0.0, 1.0) = 0.0;
uniform float flame_lick = 0.03;

// How far the eyes are closed (0 open, 1 shut) at `time`: a quick blink every few seconds, now and then two.
float titan_blink(float time) {
	float t = time + blink_phase;
	float turn = floor(t / 3.9);
	float at = t - turn * 3.9 - 1.2 * fract(sin(turn * 12.9898) * 43758.5453);
	float shut = 1.0 - smoothstep(0.03, 0.1, abs(at - 0.6));
	float twice = step(0.7, fract(sin(turn * 78.233) * 43758.5453));
	return max(shut, twice * (1.0 - smoothstep(0.03, 0.1, abs(at - 0.9))));
}

// Where a titan's vertex goes: an eye's towards its closing line, a flame's with the lick.
vec3 titan_move(vec3 at, vec3 up_eye, vec2 uv, float time) {
	if (blink > 0.0) {
		// down (and up) onto a line a little under its middle, its ends curving up: a contented closed eye
		float line = 3.0 * (uv.x - 0.5) * (uv.x - 0.5) - 0.012;
		at -= up_eye * (0.5 - uv.y - line) * 0.92 * titan_blink(time) * blink;
	}
	if (flame > 0.0) {
		float tip = (1.0 - uv.y) * (1.0 - uv.y) * flame_lick * flame;
		at += vec3(sin(time * 5.3 + at.y * 9.0 + at.x * 4.0), 0.5 * sin(time * 7.9 + at.x * 11.0 + at.z * 7.0),
			cos(time * 4.4 + at.y * 8.0 + at.z * 5.0)) * tip;
	}
	return at;
}

// How much of a flame burns at `v` along it: none at its root (v 1), which is lit like the fur it grows out of.
float titan_fire(float v) {
	return flame * (1.0 - smoothstep(0.42, 0.9, v));
}

// The painted colour as the light meets it: a flame's edges go deeper and more colourful and its middle paler,
// and an eye is only its dark line while it is shut.
vec3 titan_paint(vec3 paint, float outline, vec2 uv, float time) {
	if (blink > 0.0) {
		return mix(paint, vec3(0.03, 0.014, 0.012), smoothstep(0.55, 0.85, titan_blink(time) * blink));
	}
	if (flame > 0.0) {
		vec3 deep = paint * paint / max(max(paint.r, max(paint.g, paint.b)), 0.001);
		vec3 core = min(paint * vec3(1.0, 1.2, 1.3), vec3(1.0));
		float middle = (1.0 - outline) * (1.0 - outline);
		return mix(paint, mix(mix(paint, deep, clamp(outline * outline * 1.6, 0.0, 1.0)), core, middle * 0.5), titan_fire(uv.y));
	}
	return paint;
}

// A titan's shade tone and own light. `shade` is the style's shade (colour times level), `up` the way up
// in view space, `sky` the light the shade gets (shade_light).
vec3 titan_shade(vec3 paint, vec3 normal, vec3 view, vec3 up, vec3 shade, vec3 sky, vec2 uv) {
	float high = dot(normal, up) * 0.5 + 0.5;
	float outline = 1.0 - clamp(dot(normal, view), 0.0, 1.0);
	// In the shade a strong colour goes quieter, never hotter (a pure orange has no blue for the sky to light).
	vec3 quiet = mix(paint, vec3(dot(paint, vec3(0.3, 0.55, 0.15))), 0.1 * (1.0 - eye) * (1.0 - titan_fire(uv.y)));
	// The shade's own tint: near white paint (foam, a cream) goes cool, a colour stays warm and clean, not rosy.
	float top_tone = max(paint.r, max(paint.g, paint.b));
	float plain = 1.0 - (top_tone - min(paint.r, min(paint.g, paint.b))) / max(top_tone, 0.001);
	float level = dot(shade, vec3(0.3333)) * 1.12;
	shade = mix(shade * 1.08, level * mix(vec3(1.1, 0.97, 0.98), vec3(0.86, 0.98, 1.16), smoothstep(0.35, 0.8, plain)), 0.7);
	// At night the sky's blue may not take a colour away: part of it lights as plain light.
	float bright = dot(sky, vec3(0.3333));
	float ember = smoothstep(0.3, 0.8, (paint.r - paint.b) / max(top_tone, 0.001));  // a warm colour turns to brown first
	float day = smoothstep(0.55, 1.0, bright);
	sky = mix(sky, vec3(bright), 0.45);
	vec3 most = mix(vec3(0.88, 0.9, 0.95), vec3(0.98, 0.8, 0.62), ember);  // never as bright as at noon
	sky = max(sky, min(sky * mix(mix(1.25, 1.9, ember), 1.0, day), most));
	vec3 tone = quiet * mix(shade, vec3(0.8), eye) * sky * mix(mix(shade_low, shade_high, high), vec3(1.0), eye);
	float skyward = smoothstep(0.25, 0.95, high);
	float edge = outline * outline * outline;
	tone += mix(paint, vec3(0.5), 0.3) * coat_colour * sky * edge * skyward * coat * (1.0 - eye);
	if (gloss > 0.0) {
		// Light comes through wet jelly where it is thin: brighter and clearer towards the outline.
		tone += paint * sky * gloss * 0.3 * outline * (1.0 - eye);
		// The sky in a wet skin: a pale band where it looks up and away, a soft sheen on its shoulders.
		tone += coat_colour * sky * gloss * (0.55 * edge * outline * smoothstep(0.3, 0.7, high) + 0.1 * smoothstep(0.72, 0.98, high));
	}
	float white = smoothstep(0.82, 0.95, min(paint.r, min(paint.g, paint.b)));
	tone += paint * white * eye * 0.4;
	if (flame > 0.0) {
		tone = mix(tone, paint * (0.62 + 0.6 * (1.0 - uv.y)), titan_fire(uv.y));
	}
	return tone;
}

// How much of a light's tone the light-to-shade edge lets through: soft over an eye, faint on a flame. `reach` is
// how much of the light gets to an eye: never under half of the sun's in a cast shadow, a lamp's falloff as it is.
float titan_lit(float lit, float ndl, float reach, vec2 uv) {
	float soft_eye = smoothstep(-0.9, 0.7, ndl) * reach;
	return mix(lit, soft_eye * 0.9, eye) * (1.0 - 0.7 * titan_fire(uv.y));
}

// The rim: a soft falloff in from the outline in place of the plain toon's line.
float titan_rim(float outline, vec2 uv) {
	return smoothstep(0.52, 1.0, outline) * (1.0 - eye) * (1.0 - titan_fire(uv.y));
}

// The sun in a wet skin: a soft sheen, and on polished parts (a nose) a crisp spot in it. On a big soft
// body a crisp one breaks up into hard white chips wherever the skin bends.
float titan_spot(float nh) {
	return (smoothstep(0.994, 0.9985, nh) * 0.8 * smoothstep(0.5, 0.62, gloss) + pow(max(nh, 0.0), 40.0) * 0.2) * gloss;
}
