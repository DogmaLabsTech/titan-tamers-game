shader_type spatial;
// Hearthfield's flags and bunting (HearthLife): cloth that waves in the wind. The vertex colour's
// alpha is how free the point is (0 at the pole or the string, 1 at the cloth's free edge); UV.x is
// along the cloth (the wave runs out along it), UV.y the flag's own beat, so neighbours differ.
render_mode cull_disabled, shadows_disabled;

#include "res://assets/titans/look/look_space.gdshaderinc"
#include "res://assets/story/shaders/town_noise.gdshaderinc"

uniform float wave = 0.16;

varying vec3 cloth;

void vertex() {
	float free = COLOR.a;
	float along = UV.y - UV.x * 5.0;
	VERTEX.z += town_wave(TIME, 5.0, along) * wave * free;
	VERTEX.y += town_wave(TIME, 3.5, along * 0.7 + 1.0) * wave * 0.3 * free;
	// The folds: lighter where the cloth turns to the sun, darker in its hollows.
	cloth = COLOR.rgb * (1.0 + 0.22 * town_wave(TIME, 5.0, along + 1.57) * free);
}

void fragment() {
	// Lit as if it faced up, from both sides.
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 0.8, 0.6, 0.0)).xyz);
	ALBEDO = LOOK_OUT(cloth);
	ROUGHNESS = 0.9;
	SPECULAR = 0.1;
}
