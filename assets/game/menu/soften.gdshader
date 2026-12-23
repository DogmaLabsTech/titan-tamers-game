shader_type canvas_item;
// Puts the small picture of the world out of focus (MenuBackdrop): a round spot of looks, the bright things
// weighing a little more, as through a camera; then its colours are cleared and its brightest parts brought down,
// so pale words read on it. Drawn once each time the menu opens.

// One point of the picture, in shares of it (its shape is taken from this).
uniform vec2 patch_size = vec2(0.004, 0.005);

const int LOOKS = 72;
// The spot's radius, a share of the height.
const float SPOT = 0.046;

void fragment() {
	vec2 reach = SPOT * vec2(patch_size.x / patch_size.y, 1.0);
	vec3 sum = vec3(0.0);
	float all = 0.0;
	for (int i = 0; i < LOOKS; i++) {
		float a = float(i) * 2.39996;
		vec2 at = UV + vec2(cos(a), sin(a)) * reach * sqrt((float(i) + 0.5) / float(LOOKS));
		vec3 c = texture(TEXTURE, clamp(at, vec2(0.0), vec2(1.0))).rgb;
		float weight = 0.5 + 1.4 * dot(c, vec3(0.3, 0.55, 0.15));
		sum += c * weight;
		all += weight;
	}
	vec3 town = sum / all;
	float light = dot(town, vec3(0.3, 0.55, 0.15));
	town = max(mix(vec3(light), town, 1.22), vec3(0.0)) + 0.05;
	town *= 0.56 / max(0.56, light + 0.12);
	COLOR = vec4(town, 1.0);
}
