shader_type spatial;
// The Tamer Ball (scripts/items/blender/build_tamer_ball.py makes it, BallLook puts this on): one material for its
// crystal, gold, enamel, bright inside and the star of light, told apart by the second UV (the builder's KIND).
// The paint is the texture's; what this adds moves with the eye and the light, so the ball gleams as it turns:
// - crystal: each facet bends the view into the ball, where the cut of its far side shows as deep and bright pieces
//   that shift as it turns; a facet's own tone, a crisp glint as it catches the sun;
// - gold: a painted band of light and a warm deep shade that slide over the form, the sky in its upper side;
// - `glow`: the light inside, seen through the crystal and out of the open ball. The throw plays it (BallThrow).
// It is lit by the scene's own lights, so it follows day and night; the gold keeps a little of its own colour in a
// coloured night.

#include "res://assets/titans/look/look_space.gdshaderinc"

uniform sampler2D albedo_texture : source_color, hint_default_white, filter_linear_mipmap_anisotropic;
// The light inside: how strong (0 none), and its colour (light blue at rest, gold when it holds a titan for good).
uniform float glow : hint_range(0.0, 4.0) = 0.0;
uniform vec3 glow_colour : source_color = vec3(0.42, 0.80, 1.0);
// The clasp's own light: the horned T lights up as the ball rocks and clicks shut.
uniform float mark : hint_range(0.0, 4.0) = 0.0;
uniform vec3 mark_colour : source_color = vec3(1.0, 0.86, 0.42);
// White-hot all over for a blink (the click, the burst).
uniform float flash : hint_range(0.0, 1.0) = 0.0;

// The ball's radius and its middle in the lower half's and the lid's own space (the builder's R, MID and HINGE).
const float R = 0.066;
const vec3 MIDDLE = vec3(0.0, 0.076, 0.0);
const vec3 LID_MIDDLE = vec3(0.0, 0.0, 0.071);
// How light each of the far side's facets is (written out: a hash of sines differs between graphics chips).
const float TONES[24] = float[](
	0.56, 0.44, 0.85, 0.90, 0.73, 0.48, 0.06, 0.98,
	0.77, 0.81, 0.31, 0.35, 0.65, 0.52, 0.60, 0.15,
	0.94, 0.23, 0.27, 0.69, 0.02, 0.40, 0.19, 0.10
);
// The cut of the crystal's far side: twelve facets, two to each of these.
const vec3 FAR_SIDE[6] = vec3[](vec3(0.0, 0.526, 0.851), vec3(0.0, 0.526, -0.851), vec3(0.526, 0.851, 0.0), vec3(-0.526, 0.851, 0.0), vec3(0.851, 0.0, 0.526), vec3(-0.851, 0.0, 0.526));

varying vec2 kind;
varying vec3 at; // on the ball, from its middle, in radii
varying vec3 eye; // the camera, the same way
varying flat vec3 facet; // the facet's own direction

void vertex() {
	// Second UV: what it is made of; the facet's tone, 2 more on the lid.
	kind = UV2;
	vec3 middle = UV2.y > 1.5 ? LID_MIDDLE : MIDDLE;
	if (kind.y > 1.5) {
		kind.y -= 2.0;
	}
	at = (VERTEX - middle) / R;
	// (the way back into the ball's space without inverse(): its scale is the same all round, but for a squash's blink)
	vec3 away = CAMERA_POSITION_WORLD - MODEL_MATRIX[3].xyz;
	eye = (away * mat3(MODEL_MATRIX) / dot(MODEL_MATRIX[1].xyz, MODEL_MATRIX[1].xyz) - middle) / R;
	facet = NORMAL;
}

float is_kind(float k) {
	return step(abs(kind.x - k), 0.05);
}

void fragment() {
	vec3 paint = LOOK_IN(texture(albedo_texture, UV).rgb);
	float enamel = is_kind(0.0);
	float plain = is_kind(0.1);
	float inside = is_kind(0.3);
	float gold = is_kind(0.5);
	float gem = is_kind(0.7);
	float core = is_kind(0.9);
	float facing = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	vec3 up = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	float high = dot(NORMAL, up);
	vec3 glow_c = LOOK_IN(glow_colour);
	vec3 light = vec3(0.0);

	// Crystal. The view bends into the ball at this facet and meets the far side's cut there.
	float tone = kind.y;
	float cut = step(0.95, tone);
	vec3 mirror = reflect(-VIEW, NORMAL);
	vec3 into = refract(normalize(at - eye), normalize(facet), 0.70);
	float b = dot(at, into);
	// (the bowl inside shows its own cut, right here)
	vec3 far_point = inside > 0.5 ? normalize(at) : at - into * (b - sqrt(max(b * b - dot(at, at) + 1.0, 0.0)));
	float best = -1.0;
	float next = -1.0;
	float id = 0.0;
	for (int i = 0; i < 6; i++) {
		float d = dot(far_point, FAR_SIDE[i]);
		float a = abs(d);
		if (a > best) {
			next = best;
			best = a;
			id = float(i) * 2.0 + step(0.0, d);
		} else if (a > next) {
			next = a;
		}
	}
	float piece = TONES[int(id + 0.5)];
	float seam = 1.0 - smoothstep(0.0, 0.07, best - next);
	vec3 crystal = mix(vec3(0.006, 0.018, 0.15), vec3(0.025, 0.26, 0.86), piece * piece);
	crystal = mix(crystal, vec3(0.10, 0.50, 0.96), seam * 0.52);
	crystal = mix(crystal, paint, 0.10) * mix(0.42, 1.55, tone * (1.0 - cut) + 0.5 * cut);
	// The light that went in on the sun's side comes out opposite: low and to the side, in the lower facets.
	float through = pow(clamp(dot(mirror, normalize(vec3(-0.35, -0.75, 0.35))) * 0.5 + 0.5, 0.0, 1.0), 4.0);
	crystal = mix(crystal, vec3(0.05, 0.50, 0.90), through * 0.35 * mix(0.3, 1.0, piece));
	crystal = mix(crystal, vec3(0.16, 0.50, 0.95), pow(1.0 - facing, 2.6) * 0.35);
	// The sky's window, one soft patch high on the ball, broken by the facets.
	float window = smoothstep(0.80, 0.94, dot(mirror, normalize(up + vec3(-0.35, 0.0, 0.55))));
	crystal = mix(crystal, vec3(0.50, 0.78, 1.0), window * (0.15 + 0.45 * tone) * (1.0 - cut));
	// The cuts between the facets: fine lines, bright where they look up.
	crystal = mix(crystal, vec3(0.42, 0.74, 1.0), cut * mix(0.03, 0.26, smoothstep(0.0, 0.95, high)));
	// How close the bent view passes by the light in the middle.
	// A darker belly under the window, with sky light coming through the lower cuts.
	crystal *= mix(vec3(0.46, 0.60, 0.86), vec3(1.0), smoothstep(-0.46, 0.66, high));
	crystal += vec3(0.01, 0.20, 0.24) * through * piece;
	float heart = exp(-(dot(at, at) - b * b) * 7.0);
	// A light inside takes the daylight's colour off the crystal, so its own shows.
	crystal *= 1.0 - 0.25 * clamp(glow, 0.0, 1.0) * (1.0 - cut);

	// The bowl inside: deep blue at its sides, bright where it looks at you.
	vec3 hollow = mix(vec3(0.02, 0.13, 0.46), vec3(0.34, 0.72, 1.0), smoothstep(0.25, 1.0, facing));
	hollow = hollow * mix(0.55, 1.15, piece) + vec3(0.16, 0.42, 0.62) * seam * 0.5;
	// Light turning slowly in it, towards the middle.
	float round_it = length(at.xz);
	float swirl = 0.5 + 0.5 * sin(atan(at.z, at.x + 0.0001) * 3.0 + round_it * 8.0 - TIME * 2.2);
	float swirling = swirl * swirl * swirl * smoothstep(0.05, 0.35, round_it) * (1.0 - smoothstep(0.55, 0.88, round_it));
	hollow += vec3(0.20, 0.50, 0.66) * swirling * 0.7;

	// Gold: a deep warm low side, a clear band of light across the form, a breath of sky in what looks up.
	float band = dot(mirror, up);
	vec3 metal = paint * mix(vec3(0.46, 0.21, 0.09), vec3(0.86, 0.62, 0.31), smoothstep(-0.75, 0.25, band));
	metal = mix(metal, vec3(1.0, 0.76, 0.26), smoothstep(0.25, 0.40, band) * (1.0 - smoothstep(0.58, 0.78, band)) * 0.60);
	metal = mix(metal, vec3(0.62, 0.62, 0.56), smoothstep(0.86, 1.0, band) * 0.22);
	// What the sunny ground sends back up into its low side.
	metal = mix(metal, vec3(1.0, 0.70, 0.24), smoothstep(-0.85, -0.60, band) * (1.0 - smoothstep(-0.40, -0.15, band)) * 0.45);
	metal *= 1.0 - 0.30 * pow(1.0 - facing, 3.0);
	// A groove round the flat lip where the halves meet.
	float lip = 1.0 - smoothstep(0.010, 0.022, abs(at.y));
	metal *= 1.0 - 0.55 * lip * (1.0 - smoothstep(0.010, 0.024, abs(length(at.xz) - 0.965)));

	vec3 colour = paint * (plain + enamel) * 0.85 + hollow * inside + paint * core * 0.35 + crystal * gem + metal * gold;
	// The light inside: through the crystal, strongest where you look deepest in; all of the bowl and the star.
	light += gem * glow_c * glow * (0.015 + 0.05 * piece + 0.85 * heart * heart) * mix(0.55, 1.1, tone);
	light += inside * mix(glow_c, hollow, 0.4) * glow * mix(0.06, 0.34, facing * facing);
	// The star: gold-white, each of its facets a tone of its own.
	float cut_star = smoothstep(0.35, 1.0, dot(NORMAL, normalize(vec3(0.55, 0.45, 0.70))));
	light += core * mix(vec3(0.95, 0.52, 0.10), vec3(1.0, 0.95, 0.74), cut_star) * (0.35 + glow * 0.45);
	light += plain * LOOK_IN(mark_colour) * mark;
	light += gold * (glow_c * glow * 0.03 + metal * 0.19);
	light += vec3(1.0, 0.97, 0.88) * flash;
	ALBEDO = LOOK_OUT(clamp(colour, vec3(0.0), vec3(1.0)));
	EMISSION = LOOK_OUT(light);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	METALLIC = 0.0;
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	// Small and round: its own shadow only softens it (a hard one shows its grain on the thin belt).
	float shadow = LIGHT_IS_DIRECTIONAL ? mix(0.45, 1.0, ATTENUATION) : ATTENUATION;
	float gem = is_kind(0.7);
	float gold = is_kind(0.5);
	vec3 from = mix(LIGHT_COLOR, vec3(dot(LIGHT_COLOR, vec3(0.30, 0.59, 0.11))), 0.45 * gold);
	// Two soft tones like the titans'; crystal lets light through, so its shade is lighter.
	float lit = smoothstep(-0.10, 0.22, ndl);
	lit = mix(lit, 0.45 + 0.55 * lit, gem);
	DIFFUSE_LIGHT += from / PI * lit * shadow * mix(0.82, 1.08, clamp(ndl, 0.0, 1.0));
	float nh = clamp(dot(NORMAL, normalize(LIGHT + VIEW)), 0.0, 1.0);
	// Crystal: a whole facet flashes as it turns through the light. Gold: a small crisp sun with a soft halo.
	float glint = gem * (smoothstep(0.974, 0.994, nh) * 0.48 + pow(nh, 24.0) * 0.08);
	glint += gold * (smoothstep(0.970, 0.990, nh) * 0.80 + pow(nh, 18.0) * 0.12);
	SPECULAR_LIGHT += LIGHT_COLOR / PI * glint * shadow * smoothstep(0.0, 0.1, ndl);
}
