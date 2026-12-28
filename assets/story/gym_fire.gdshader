shader_type spatial;
// The gyms' fires (GymLife): drawn as light, with no shading, so no face of the flame shows. Pale at
// its heart, its own colour round that and a deeper one at its tips and edges; it sways more the
// higher up, each fire in its own time (from where it stands).
render_mode unshaded, shadows_disabled;

#include "res://assets/titans/look/look_space.gdshaderinc"
uniform vec3 heart : source_color = vec3(1.0, 0.95, 0.7);
uniform vec3 flame : source_color = vec3(1.0, 0.65, 0.2);
uniform vec3 edge : source_color = vec3(0.95, 0.4, 0.12);
// How tall the model's flame is (gym_crown.py, flame).
uniform float height = 0.62;
uniform float speed = 5.0;

varying float up;

void vertex() {
	up = clamp(VERTEX.y / height, 0.0, 1.0);
	float beat = TIME * speed + MODEL_MATRIX[3].x * 3.1 + MODEL_MATRIX[3].z * 1.7;
	float sway = up * up * height;
	VERTEX.x += sin(beat + up * 2.5) * 0.2 * sway;
	VERTEX.z += cos(beat * 0.8 + up * 2.0) * 0.12 * sway;
	VERTEX.y *= 1.0 + 0.09 * sin(beat * 1.7);
}

void fragment() {
	// How deep one looks through the flame: most in its middle, none at its rim.
	float deep = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
	float heat = deep * 0.8 + (1.0 - up) * 0.5 - 0.35;
	vec3 colour = mix(LOOK_IN(edge), LOOK_IN(flame), smoothstep(0.15, 0.38, heat));
	ALBEDO = LOOK_OUT(mix(colour, LOOK_IN(heart) * 1.36, smoothstep(0.5, 0.74, heat)));
}
