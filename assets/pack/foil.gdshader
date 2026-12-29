// The sealed pack's foil: its printed picture bent by foil.png (scripts/pack/art/paint_foil.py), mirroring a small
// studio. Silver print mirrors fully, painted print shines through its colour. `lean` turns the pack to the light.
shader_type canvas_item;

#include "res://assets/pack/foil_kit.gdshaderinc"

uniform sampler2D foil : filter_linear_mipmap;
uniform vec2 lean = vec2(0.0);

varying vec3 shade;

void vertex() {
	// How the torn strip and the open mouth bend: a darker or lighter tint.
	shade = COLOR.rgb;
}

void fragment() {
	vec4 print = texture(TEXTURE, UV);
	vec3 f = texture(foil, UV).rgb;
	vec2 n = (f.rg - 0.5) * 2.0;
	vec2 spot = UV - 0.5;
	// Shading: open light from the upper left, folds and the pillow's far side darker.
	float lit = 0.91 + dot(n, vec2(-0.55, 0.62)) * 0.87;
	lit *= mix(0.62, 1.06, smoothstep(0.35, 0.95, f.b));
	vec2 look = n * vec2(1.55, -1.2) + spot * vec2(0.5, 0.45) + lean * vec2(0.7, 0.5);
	float mirror = studio(look);
	float most = max(print.r, max(print.g, print.b));
	float least = min(print.r, min(print.g, print.b));
	float silver = (1.0 - smoothstep(0.08, 0.28, (most - least) / max(most, 0.05))) * smoothstep(0.42, 0.78, most);
	vec3 colour = print.rgb * clamp(lit, 0.25, 1.35);
	// Painted print: a coloured shine, with a breath of rainbow where it bends.
	vec3 rainbow = spectrum(look.x * 0.9 + look.y * 0.7 + UV.y * 0.6);
	colour += (print.rgb * 0.55 + rainbow * 0.20) * mirror * (1.0 - silver) * 0.75;
	// Silver print: dark where it mirrors nothing, white where it mirrors the window.
	vec3 metal = mix(vec3(0.41, 0.54, 0.75), vec3(1.08), clamp(mirror * 1.1, 0.0, 1.0)) * mix(0.8, 1.05, print.r);
	metal = mix(metal, metal * (0.7 + 0.5 * rainbow), 0.35);
	colour = mix(colour, metal * clamp(lit + 0.1, 0.4, 1.2), silver * 0.86);
	// Now and then a light runs over it.
	float at = mix(-0.5, 2.0, clamp(fract(TIME / 5.0) / 0.45, 0.0, 1.0));
	float sweep = (1.0 - smoothstep(0.0, 0.16, abs(UV.x + UV.y * 0.5 + n.x * 0.5 - at)));
	// Only the crest of the reflection goes white. Its shoulders pick up the foil.
	colour += mix(rainbow, vec3(1.0, 0.98, 0.88), sweep) * sweep * (0.19 + 0.27 * sweep);
	colour *= 1.0 - vec3(0.26, 0.20, 0.08) * smoothstep(0.30, 0.50, abs(spot.x));
	// COLOR comes in as the print times the drawing's own tint and fade.
	COLOR = vec4(colour * shade, COLOR.a);
}
