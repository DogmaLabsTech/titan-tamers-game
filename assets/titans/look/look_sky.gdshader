shader_type sky;
// The style's painted sky (docs/art-style.md, "Light and shadow"; LookLight uses it): a deep clear blue easing
// through turquoise to a pale horizon, a warm glow round the sun, and heaped painted clouds (look_clouds). Below the
// horizon it is the haze colour, so far land fades into it. The clouds stand still (no TIME), so Godot works out the sky's light once, not every frame.

uniform vec3 top_colour : source_color = vec3(0.09, 0.36, 0.72);
uniform vec3 middle_colour : source_color = vec3(0.27, 0.6, 0.84);
uniform vec3 horizon_colour : source_color = vec3(0.62, 0.84, 0.9);
uniform vec3 haze_colour : source_color = vec3(0.72, 0.86, 0.9);
uniform vec3 glow_colour : source_color = vec3(1.0, 0.9, 0.7);
// Clouds are a little brighter than white, so the tonemap keeps them white.
uniform vec3 cloud_lit : source_color = vec3(1.0, 0.985, 0.95);
uniform float cloud_bright = 1.45;
uniform vec3 cloud_shade : source_color = vec3(0.6, 0.7, 0.84);
// How much of the way round has clouds (0 to 1).
uniform float cover = 0.55;
// How far round the clouds are turned (radians): each place's fights see other ones (LookLight.paint_sky).
uniform float turned = 0.0;

#include "res://assets/titans/look/look_clouds.gdshaderinc"

void sky() {
	vec3 d = EYEDIR;
	float h = max(d.y, 0.0);
	vec3 colour = mix(horizon_colour, middle_colour, smoothstep(0.0, 0.26, h));
	colour = mix(colour, top_colour, smoothstep(0.16, 0.95, h));
	vec3 sun = LIGHT0_ENABLED ? LIGHT0_DIRECTION : vec3(0.0, 1.0, 0.0);
	// The sun's warm glow: broad and faint, then a small bright core.
	if (LIGHT0_ENABLED) {
		float to_sun = max(dot(d, sun), 0.0);
		colour += glow_colour * (pow(to_sun, 5.0) * 0.14 + pow(to_sun, 48.0) * 0.32);
		colour += glow_colour * smoothstep(0.9990, 0.9997, to_sun) * 3.0;
	}
	mat2 way_round = mat2(vec2(cos(turned), sin(turned)), vec2(-sin(turned), cos(turned)));
	d.xz = way_round * d.xz;
	sun.xz = way_round * sun.xz;
	colour = painted_clouds(d, colour, sun, cloud_lit * cloud_bright, cloud_shade, cover);
	// Below the horizon (and just above it) the haze, which the far hills fade into.
	COLOR = mix(colour, haze_colour, 1.0 - smoothstep(-0.02, 0.1, d.y));
}
