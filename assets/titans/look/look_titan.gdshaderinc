// What the toon shading (look_toon.gdshaderinc) does more of on a titan (docs/art-style.md, "Titan skin"):
// a softer light-to-shade edge, a shade that still shows the form (sky above, warm ground below), a soft
// coat of light round the outline, wet gloss, eyes that shine and blink, and flames that glow and lick.
// Only look_toon_titan.gdshader has it: people, props and buildings draw without any of this. LookToon.titan_skin()
// sets it up on every material of a titan's model.
// The shade's tone towards the ground and towards the sky (1 is the plain shade).
uniform vec3 shade_low = vec3(0.71, 0.64, 0.62);
uniform vec3 shade_high = vec3(1.18, 1.26, 1.46);
// The soft light the outline catches from the sky: how strong, and its colour.
uniform float coat = 0.55;
uniform vec3 coat_colour = vec3(0.62, 0.8, 1.0);
// Wet or polished skin (0 fur and stone, 1 glass): the sky mirrored at the outline, a soft sun sheen, and a crisp spot when polished.
uniform float gloss : hint_range(0.0, 1.0) = 0.0;
// The surface picture of a titan whose builder asks for one (titan_kit.py: Shader.rough, fuzz, clear), spot by spot:
// red what it is made of (0 clear as water, 0.5 plain skin, 1 fuzz), green how rough it is. Then `gloss` is not read.
uniform bool use_surface = false;
uniform sampler2D surface_texture : hint_default_white, filter_linear_mipmap, repeat_enable;
// What the skin is at this spot (titan_surface): x how wet, y how fuzzy, z how clear. fragment() finds it, light() reads it.
varying vec3 made;
// Where this spot is on the model (m), for what lies in clear water (titan_depths).
varying vec3 spot;
// How big the titan is beside Driplet (LookToon.apply): the light in its water is drawn that much bigger, or on a whale it is a web of cracks.
uniform float water_size = 1.0;
// An eye: lit softly with no hard shade across it, its catch lights bright by day and night.
uniform float eye : hint_range(0.0, 1.0) = 0.0;
// An eye painted by the kit (its UV is metres from its middle, 0.5 there; v runs down, as in every GLB):
// it closes for a moment now and then, `blink_phase` seconds apart from other kinds of titan.
uniform float blink : hint_range(0.0, 1.0) = 0.0;
uniform float blink_phase = 0.0;
// How far this one titan holds its eyes open (1: no blink), told by TitanModel while it attacks or is hit. Two of a kind share the material.
// Under 0: how far it holds them shut (-1: it sleeps).
instance uniform float eyes_held : hint_range(-1.0, 1.0) = 0.0;
// A flame painted by the kit (1 - v of its UV is how far up the flame): how much it glows and how far its tip licks (m).
uniform float flame : hint_range(0.0, 1.0) = 0.0;
uniform float flame_lick = 0.03;

vec3 titan_surface(vec2 uv) {
	if (!use_surface) {
		return vec3(gloss, 0.0, 0.0);
	}
	vec2 seen = texture(surface_texture, uv).rg;
	return vec3(clamp((0.55 - seen.g) * 2.5, 0.0, 1.0), smoothstep(0.56, 1.0, seen.r), 1.0 - smoothstep(0.0, 0.44, seen.r));
}

// The light at play inside clear water, a hand's breadth under its skin: broad soft ribbons, as the sun draws on the
// bottom of a pool, that wander and slide against the skin as the camera goes round (`at` and `view` in the model's own
// space). 0 dark, 1 in the middle of one. Never thin: fine lines on a face read as scratches and veins. Strongest where the skin faces down (titan_shade).
float titan_depths(vec3 at, vec3 view, float facing, float time) {
	vec3 p = (at / water_size - view * (0.05 + 0.09 * facing)) * 24.0;
	p += 0.75 * sin(p.yzx * 0.7 + vec3(0.6, -0.45, 0.35) * time);
	p += 0.35 * sin(p.zxy * 1.7 + vec3(-0.5, 0.7, 0.4) * time);
	float cells = dot(sin(p), cos(p.yzx));  // round cells that meet in curling lines, where it is near 0
	return exp(-cells * cells * 5.0) * smoothstep(-0.9, 0.9, sin(p.x * 0.31 + time * 0.2) + sin(p.y * 0.37 - p.z * 0.29));  // broken here and there
}

// How far the eyes are closed (0 open, 1 shut) at `time`: a quick blink every few seconds, now and then two.
float titan_blink(float time) {
	float t = time + blink_phase;
	float turn = floor(t / 3.9);
	float at = t - turn * 3.9 - 1.2 * fract(sin(turn * 12.9898) * 43758.5453);
	float shut = 1.0 - smoothstep(0.03, 0.1, abs(at - 0.6));
	float twice = step(0.7, fract(sin(turn * 78.233) * 43758.5453));
	return max(max(shut, twice * (1.0 - smoothstep(0.03, 0.1, abs(at - 0.9)))) * (1.0 - max(eyes_held, 0.0)), -eyes_held);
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
vec3 titan_shade(vec3 paint, vec3 normal, vec3 view, vec3 up, vec3 shade, vec3 sky, vec2 uv, vec3 skin, float depths) {
	float wet = skin.x;
	float fuzz = skin.y;
	// The sky a little from the left: locks that hang straight down have no up side, and would vanish in the shade.
	float high = dot(normal, normalize(up + vec3(-0.5, 0.0, 0.2))) * 0.5 + 0.5;
	float outline = 1.0 - clamp(dot(normal, view), 0.0, 1.0);
	// In the shade a strong colour goes quieter, never hotter (a pure orange has no blue for the sky to light).
	vec3 quiet = mix(paint, vec3(dot(paint, vec3(0.3, 0.55, 0.15))), 0.1 * (1.0 - eye) * (1.0 - titan_fire(uv.y)));
	// The shade's own tint: near white paint (foam, a cream) goes cool, a colour stays warm and clean, not rosy.
	float top_tone = max(paint.r, max(paint.g, paint.b));
	float plain = 1.0 - (top_tone - min(paint.r, min(paint.g, paint.b))) / max(top_tone, 0.001);
	float level = dot(shade, vec3(0.3333)) * 1.12;
	shade = mix(shade * 1.08, level * mix(vec3(1.1, 0.97, 0.98), vec3(0.86, 0.98, 1.16), smoothstep(0.35, 0.8, plain)), 0.7);
	// In low light a titan gets darker, but keeps its colour: a red stays red and a green green under the night's blue
	// sky. The light on a strong colour loses its tint (grey, black and white fur still turn with the hour) and falls
	// less far, most of all on a warm one, which turns to brown first.
	float bright = dot(sky, vec3(0.3333));
	float ember = smoothstep(0.3, 0.8, (paint.r - paint.b) / max(top_tone, 0.001));
	float strong = smoothstep(0.2, 0.65, 1.0 - plain);
	float day = smoothstep(0.55, 1.0, bright);
	sky = mix(sky, vec3(bright), mix(0.45, mix(0.45, 0.9, strong), 1.0 - day));
	vec3 most = mix(vec3(0.88, 0.9, 0.95), vec3(0.98, 0.8, 0.62), ember);  // never as bright as at noon
	sky = max(sky, min(sky * mix(mix(1.25, 1.9, max(ember, strong * 0.65)), 1.0, day), most));
	vec3 tone = quiet * mix(shade, vec3(0.8), eye) * sky * mix(mix(shade_low, shade_high, high), vec3(1.0), eye);
	float skyward = smoothstep(0.2, 0.86, high);
	float edge = outline * outline * outline;
	tone += mix(paint, vec3(0.5), 0.3) * coat_colour * sky * edge * skyward * coat * (1.0 - eye);
	if (wet > 0.0) {
		// Light comes through wet jelly where it is thin: brighter and clearer towards the outline.
		tone += paint * sky * wet * 0.3 * outline * (1.0 - eye);
		// The sky in a wet skin: a pale band where it looks up and away, a soft sheen on its shoulders.
		tone += coat_colour * sky * wet * (0.55 * edge * outline * smoothstep(0.3, 0.7, high) + 0.1 * smoothstep(0.72, 0.98, high));
		if (use_surface) {
			// And the bright sky over the camera mirrored in it, a soft-edged window that slides over the form as either turns.
			float mirrored = dot(reflect(-view, normal), up);
			tone += coat_colour * sky * wet * wet * (0.1 + 0.9 * outline) * mix(0.55, 0.38, skin.z) * smoothstep(mix(0.5, 0.55, skin.z), mix(0.72, 0.68, skin.z), mirrored) * (1.0 - 0.6 * smoothstep(0.86, 0.97, mirrored));
		}
	}
	if (use_surface) {
		// Black fur and rock take almost no light, so their shaded side would be one flat patch: the sky on their shoulders and
		// outline shows the form (only on skin with a surface picture: a mouth or a brow line stays black).
		float dark = 1.0 - smoothstep(0.02, 0.09, top_tone);
		tone += coat_colour * sky * dark * (0.02 * smoothstep(0.35, 0.95, high) + 0.09 * outline * outline * high);
	}
	if (fuzz > 0.0) {
		// Light caught in the tips of the fur: a halo inside the outline, all the way round, strongest from above.
		tone += mix(paint, vec3(dot(paint, vec3(0.3333)) + 0.12), 0.25) * sky * fuzz * outline * outline * mix(0.3, 0.85, high);
	}
	if (skin.z > 0.0) {
		// Clear water: you look into it, so its middle is deep and its thin edge bright, with the light moving inside.
		float facing = 1.0 - outline;
		vec3 deep = paint * paint / max(top_tone, 0.001);
		vec3 water = tone * mix(vec3(1.0), deep / max(paint, vec3(0.02)), 0.8 * facing) * mix(1.2, 0.7, facing * (1.0 - high * 0.5));
		water += mix(paint, coat_colour, 0.35) * sky * (depths * 0.42 * smoothstep(0.15, 0.7, facing) * mix(1.0, 0.3, high) + 0.32 * outline * outline);
		tone = mix(tone, water, skin.z);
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
// `open` is how much of it gets to the skin.
float titan_lit(float lit, float ndl, float reach, vec2 uv, float fuzz, float open) {
	float soft_eye = smoothstep(-0.9, 0.7, ndl) * reach;
	lit = mix(lit, smoothstep(-0.3, 0.6, ndl) * open, fuzz * 0.55);  // light creeps round into fur
	return mix(lit, soft_eye * 0.9, eye) * (1.0 - 0.7 * titan_fire(uv.y));
}

// The rim: a soft falloff in from the outline in place of the plain toon's line.
float titan_rim(float outline, vec2 uv) {
	return smoothstep(0.52, 1.0, outline) * (1.0 - eye) * (1.0 - titan_fire(uv.y));
}

// The sun in a wet skin: a soft sheen, and on polished parts (a nose) a crisp spot in it. On a big soft
// body a crisp one breaks up into hard white chips wherever the skin bends.
float titan_spot(float nh, float wet) {
	float far = max(nh, 0.0);
	if (use_surface) {
		return (smoothstep(0.0, 1.0, (far - mix(0.955, 0.985, wet)) * mix(28.0, 95.0, wet)) * wet * 0.75 + pow(far, 24.0) * 0.12) * smoothstep(0.02, 0.3, wet);
	}
	return (smoothstep(0.994, 0.9985, nh) * 0.8 * smoothstep(0.5, 0.62, wet) + pow(far, 40.0) * 0.2) * wet;
}
