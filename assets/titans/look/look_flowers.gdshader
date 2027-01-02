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

// The flower's height in look_props.glb (m): the sway grows towards it.
uniform float height = 0.36;
// 0 no level of detail, 1 the near copy (every flower), 2 the far copy (the share far_keep of them).
uniform int lod_role = 0;
uniform float lod_from = 16.0;
uniform float lod_to = 24.0;
uniform float far_keep = 0.35;

// Seen from a titan's knee the heads would be dots on black sticks: they are drawn this much wider, and the stems in the grass's
// green.
uniform float head = 1.75;
uniform vec3 stem_colour : source_color = vec3(0.34, 0.56, 0.2);

varying vec3 petal_colour;
varying float stem;
varying float petal;

void vertex() {
	vec3 root = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float up = clamp(VERTEX.y / height, 0.0, 1.2);
	petal_colour = INSTANCE_CUSTOM.rgb;
	petal = step(0.5, UV.x);
	stem = 1.0 - step(0.5, max(COLOR.r, COLOR.b));
	if (stem < 0.5) {
		VERTEX.xz *= head;
		VERTEX.y += (VERTEX.y - height) * (head - 1.0) * 0.6;
	}
	float wave = wind_wave(root.xz, TIME);
	VERTEX += wind_local(wind_sway(wave, INSTANCE_CUSTOM.a * 6.28318530718, TIME) * (up * up), MODEL_MATRIX);
	if (lod_role == 1 && INSTANCE_CUSTOM.a >= far_keep) {
		VERTEX *= 1.0 - smoothstep(lod_from, lod_to, distance(root, CAMERA_POSITION_WORLD));
	}
}

void fragment() {
	ALBEDO = mix(mix(COLOR.rgb, COLOR.rgb * petal_colour, petal), stem_colour, stem);
	NORMAL = normalize(mix(NORMAL, (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz, 0.7));
	BACKLIGHT = ALBEDO * 0.3;
}
