// The boxes the words stand on, drawn by CardView._draw_plates(): a fine paper (or, for the ribbon and a Gold card,
// brushed metal) laid over the flat colours. The words themselves are drawn over this and stay plain and sharp.
shader_type canvas_item;

#include "res://assets/pack/foil_kit.gdshaderinc"

uniform bool metal = false;
uniform vec2 lean = vec2(0.0);

varying vec2 spot;

void vertex() {
	spot = VERTEX;
}

void fragment() {
	float fibre = noise2(spot * vec2(0.09, 0.5)) * 0.5 + noise2(spot * 0.045 + 5.0) * 0.5 - 0.5;
	COLOR.rgb *= 1.0 + fibre * 0.055;
	if (metal) {
		float mirror = studio(vec2(spot.x / 300.0 - 0.8 + lean.x + spot.y / 700.0, lean.y));
		COLOR.rgb *= 1.0 + (0.29 * mirror - 0.10) * step(0.4, COLOR.r);
	}
}
