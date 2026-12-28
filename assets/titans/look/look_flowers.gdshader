shader_type spatial;
// The field's flowers (docs/art-style.md, "Trees, rocks and flowers"; LookProps plants them, one
// MultiMesh, one draw call): a stem and five petals from look_props.glb. Petals (UV.x over 0.5) take
// each flower's colour (INSTANCE_CUSTOM.rgb: pink, white or yellow; .a is its phase in the wind);
// the stem and the centre keep their own (vertex colours). They bend in the same wind as the grass (look_wind.gdshaderinc), more
// towards the head. Lit like the grass: plain diffuse, no shine, normals leaning to the sky so a
// patch reads as one soft spread of colour.
// Far off fewer are drawn (LookLod): in the near copy (lod_role 1) the flowers the far copy leaves
// out (wind phase, INSTANCE_CUSTOM.a, at or over far_keep) shrink away over the band, so when the
// far copy takes over the same flowers stand.
render_mode cull_disabled, diffuse_lambert, specular_disabled;

#include "res://assets/titans/look/look_wind.gdshaderinc"
#include "res://assets/titans/look/look_space.gdshaderinc"

// The flower's height in look_props.glb (m): the sway grows towards it.
uniform float height = 0.36;
// 0 no level of detail, 1 the near copy (every flower), 2 the far copy (the share far_keep of them).
uniform int lod_role = 0;
uniform float lod_from = 16.0;
uniform float lod_to = 24.0;
uniform float far_keep = 0.35;

varying vec3 petal_colour;
varying float flower_up;

void vertex() {
	vec3 root = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float up = clamp(VERTEX.y / height, 0.0, 1.2);
	petal_colour = INSTANCE_CUSTOM.rgb;
	flower_up = up;
	float wave = wind_wave(root.xz, TIME);
	VERTEX += wind_local(wind_sway(wave, INSTANCE_CUSTOM.a * 6.28318530718, TIME) * (up * up), MODEL_MATRIX);
	if (lod_role == 1 && INSTANCE_CUSTOM.a >= far_keep) {
		VERTEX *= 1.0 - smoothstep(lod_from, lod_to, distance(root, CAMERA_POSITION_WORLD));
	}
}

void fragment() {
	// On some OpenGL cards this MultiMesh gives us black vertex paint. The petal tint
	// still arrives. Use the stem and centre colours from look_props.py in linear light.
	vec3 paint = COLOR.rgb;
	if (OUTPUT_IS_SRGB && dot(paint, paint) < 0.0001) {
		paint = mix(vec3(0.04, 0.13, 0.01), vec3(1.0, 0.48, 0.024), step(0.99, flower_up));
	}
	paint = mix(paint, petal_colour, step(0.5, UV.x));
	ALBEDO = LOOK_OUT(paint);
	NORMAL = normalize(mix(NORMAL, (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz, 0.7));
	BACKLIGHT = paint * 0.3;
}
