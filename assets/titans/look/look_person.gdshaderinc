// A person's side of the toon shading (look_toon_person.gdshader): each part of a person takes the light in its own
// way. Which part a spot is lies in the mesh colour's alpha (PeoplePaint.PARTS, its place over 255). Skin turns into
// shade softly, with warm blood in the turn; hair has a band of light that slides over it as the head or the camera
// moves; cloth keeps the form of its folds and its weave, with a soft nap at the outline; shoes and buttons gleam a
// little. No texture is read for it, only what the plain toon reads too.

const float PART_SKIN = 1.0;
const float PART_HAIR = 2.0;
const float PART_SHOES = 6.0;
const float PART_BROW = 10.0;

// How softly each turns from light to shade, how much its form shows in the light, how strong its gleam is.
varying vec4 person;  // soft edge, form, gleam, 1 for hair
varying vec3 person_warm;  // what the turn into the shade is tinted
varying vec3 person_round;  // the way the form faces, without the threads and folds of the normal map

vec4 person_of(float alpha) {
	float part = floor(alpha * 255.0 + 0.5);
	float skin = float(part == PART_SKIN);
	float hair = float(part == PART_HAIR);
	float shoes = float(part == PART_SHOES);
	return vec4(mix(mix(0.115, 0.215, skin), 0.13, hair), mix(mix(0.44, 0.62, skin), 0.52, hair), mix(0.14 * shoes + 0.05 * skin, 0.85, hair), hair);
}

// Light skin glows red in the turn, dark skin a deep warm brown; cloth only a breath of its own colour.
vec3 person_turn(float alpha, vec3 paint) {
	float skin = float(floor(alpha * 255.0 + 0.5) == PART_SKIN);
	return mix(vec3(0.05), vec3(0.46, 0.13, 0.07) * mix(0.35, 1.0, clamp(dot(paint, vec3(0.3, 0.6, 0.1)) * 1.6, 0.0, 1.0)), skin);
}

// Light that has gone through skin comes out warm where it turns from the eye: a soft edge on cheeks, ears, arms and
// legs, strongest towards the sky, and none on anything else.
vec3 person_edge(float alpha, vec3 paint, float facing, float up) {
	float skin = float(floor(alpha * 255.0 + 0.5) == PART_SKIN);
	float edge = 1.0 - facing;
	edge *= edge * (0.4 + edge);
	return (paint * vec3(1.9, 0.92, 0.55) + vec3(0.11, 0.034, 0.014)) * edge * mix(0.10, 1.0, up) * skin;
}

// The shade keeps the form: what turns away from the eye and down lies deeper.
vec3 person_shade(vec3 glow, float facing, float up) {
	return glow * mix(0.80, 1.10, facing) * mix(0.90, 1.06, up);
}

// The band of light on hair (it lies across the locks, highest where they turn between the light and the eye), broken
// by the painted strands (bright: the paint's own light).
float person_sheen(vec3 normal, vec3 light, vec3 view, vec3 up, float bright) {
	vec3 across = normalize(up - normal * dot(up, normal) + vec3(0.0001));
	float th = dot(across, normalize(light + view));
	float band = sqrt(max(1.0 - th * th, 0.0));
	return pow(band, 30.0) * smoothstep(0.10, 0.75, dot(normal, view)) * smoothstep(0.0, 0.16, bright);
}
