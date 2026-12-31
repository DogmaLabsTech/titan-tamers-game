// The colours of the hero's clothes. mask_a and mask_b (scripts/clothes/blender/build_outfit_mask.py) say which piece of cloth a spot
// is: the shirt, trousers, shoes; the backpack, its straps, the bedroll. The shirt's red stripes and grey ones are told apart by the paint itself. A dyed piece keeps its painted folds:
// its new colour gets as much lighter or darker as the paint is there against the piece's own tone.
const int CLOTHES = 7;
uniform sampler2D mask_a : hint_default_black, filter_linear_mipmap, repeat_enable;
uniform sampler2D mask_b : hint_default_black, filter_linear_mipmap, repeat_enable;
uniform vec4 dyed_a = vec4(0.0);
uniform vec4 dyed_b = vec4(0.0);
// Linear light: hero_clothes.gd turns them.
uniform vec3 dye[CLOTHES];
uniform float tone[CLOTHES];

// `colour` as light as the paint is against `usual`, the piece's own tone.
vec3 clothes_dyed(vec3 colour, float light, float usual) {
	// Deep folds stay soft, high lights do not burn out a pale cloth.
	float t = light / usual;
	t = t < 1.0 ? mix(t, 1.0, 0.12) : 1.0 + (t - 1.0) * 0.6;
	return min(colour * t, vec3(0.92));
}

vec3 clothes_paint(vec3 paint, vec2 uv) {
	vec4 a = texture(mask_a, uv) * dyed_a;
	vec4 b = texture(mask_b, uv) * dyed_b;
	float all = dot(a, vec4(1.0)) + dot(b.rgb, vec3(1.0));
	if (all < 0.004) {
		return paint;
	}
	float light = dot(paint, vec3(0.2126, 0.7152, 0.0722));
	float red = smoothstep(0.25, 0.75, (paint.r - max(paint.g, paint.b)) / max(max(paint.r, max(paint.g, paint.b)), 0.0001));
	vec3 made = a.r * clothes_dyed(mix(dye[1], dye[0], red), light, mix(tone[1], tone[0], red));
	made += a.b * clothes_dyed(dye[2], light, tone[2]) + a.a * clothes_dyed(dye[3], light, tone[3]);
	made += b.r * clothes_dyed(dye[4], light, tone[4]) + b.g * clothes_dyed(dye[5], light, tone[5]) + b.b * clothes_dyed(dye[6], light, tone[6]);
	return mix(paint, made / all, min(all, 1.0));
}
