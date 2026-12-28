shader_type spatial;
// The painted pieces round a fight (gym posts and rails, a field's old stones; scripts/battle/blender/build_gym_arenas.py
// and build_field_marks.py): their vertex colours in the style's two toon tones (look_toon.gdshaderinc), with
// brush strokes of one size laid over (UV is in metres) and the crevices' soft shade kept in COLOR.a.
render_mode ambient_light_disabled;

#include "res://assets/titans/look/look_space.gdshaderinc"

uniform sampler2D land_noise_map : filter_linear_mipmap, repeat_enable;
uniform vec3 shade_colour : source_color = vec3(0.86, 0.68, 0.72);
uniform float shade_level = 0.62;
uniform vec3 shade_light = vec3(1.0);
uniform vec3 shade_sky = vec3(0.96, 1.05, 1.18);
uniform vec3 shade_bounce = vec3(1.0, 0.86, 0.74);

varying float open;

float brush(vec2 p) {
	return texture(land_noise_map, p / 32.0).r;
}

void fragment() {
	open = clamp(COLOR.a, 0.0, 1.0);
	vec2 turned = mat2(vec2(0.91, 0.41), vec2(-0.41, 0.91)) * UV;
	float broad = brush(turned * 3.2 + 1.3);
	float stroke = brush(turned * vec2(26.0, 7.0) + 9.1);
	vec3 paint = COLOR.rgb;
	float grey = dot(paint, vec3(0.3, 0.6, 0.1));
	paint = mix(paint, vec3(grey), (0.5 - broad) * 0.25);
	paint *= 0.77 + 0.42 * broad + 0.18 * (stroke - 0.5);
	// A worn, sun-bleached touch on what faces up and out.
	float up = clamp(dot(NORMAL, VIEW_MATRIX[1].xyz) * 0.5 + 0.5, 0.0, 1.0);
	paint = mix(paint, paint * 1.22 + 0.012, smoothstep(0.8, 1.0, up) * smoothstep(0.4, 0.7, broad) * open);
	paint *= mix(vec3(0.71, 0.75, 0.88), vec3(1.12, 1.04, 0.98), up);
	ALBEDO = LOOK_OUT(paint * mix(0.61, 1.0, open));
	EMISSION = LOOK_OUT(paint * LOOK_IN(shade_colour) * shade_level * shade_light * mix(shade_bounce, shade_sky, up) * mix(0.42, 1.0, open));
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	float shadow = LIGHT_IS_DIRECTIONAL ? smoothstep(0.15, 0.85, ATTENUATION) : ATTENUATION;
	float lit = smoothstep(-0.05, 0.13, ndl) * shadow;
	float form = mix(1.0, clamp(ndl * 0.5 + 0.5, 0.0, 1.0) * 1.3, 0.3);
	DIFFUSE_LIGHT += LIGHT_COLOR / PI * lit * form;
	float rim = smoothstep(0.74, 0.84, 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0));
	DIFFUSE_LIGHT += LIGHT_COLOR / PI * rim * smoothstep(-0.2, 0.25, ndl) * shadow * 0.35;
}
