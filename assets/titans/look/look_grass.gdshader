shader_type spatial;
// The look test's grass (docs/art-style.md, "Grass and ground"), drawn many clumps at once
// (MultiMesh, LookGrass in scripts/titans/look_grass.gd). Each clump stands on the land and takes
// its colour from the same light and dark patches the ground is painted with (LookLand works both
// out once per clump), so blades and ground read as one soft field. UV.y is how far up a blade a point is
// (0 at the root, 1 at the tip): dark at the root, light and a little yellow at the tip.
// Wind (look_wind.gdshaderinc, shared with the flowers): gusts roll across the field in waves (the
// blades bend with them and their tips catch the light, so a lighter band moves over the grass),
// plus each clump's own quick flutter.
// INSTANCE_CUSTOM: r how dry this clump is (0 to 1), g its own phase in the wind, a the field's tint
// at its root (LookLand.field_tint). Each clump's root is already on the land (LookGrass).
// Plain diffuse light and no shine: grass is matte, and it is the cheapest light for this many blades.
render_mode cull_disabled, diffuse_lambert, specular_disabled;

uniform vec3 root_deep : source_color = vec3(0.08, 0.24, 0.04);
uniform vec3 root_light : source_color = vec3(0.26, 0.46, 0.06);
uniform vec3 tip_deep : source_color = vec3(0.34, 0.6, 0.1);
uniform vec3 tip_light : source_color = vec3(0.8, 0.88, 0.22);
uniform vec3 dry_colour : source_color = vec3(0.92, 0.82, 0.32);
#include "res://assets/titans/look/look_wind.gdshaderinc"
#include "res://assets/titans/look/look_space.gdshaderinc"

varying float up;
varying float dry;
varying float tint;
varying float gusting;

void vertex() {
	vec3 root = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	up = UV.y;
	dry = INSTANCE_CUSTOM.r;
	tint = INSTANCE_CUSTOM.a;
	float phase = INSTANCE_CUSTOM.g * 6.28318530718;
	float wave = wind_wave(root.xz, TIME);
	gusting = wave;
	VERTEX += wind_local(wind_sway(wave, phase, TIME) * (up * up), MODEL_MATRIX);
}

void fragment() {
	vec3 root_colour = mix(LOOK_IN(root_deep), LOOK_IN(root_light), tint);
	vec3 tip_colour = mix(LOOK_IN(tip_deep), LOOK_IN(tip_light), tint);
	vec3 colour = mix(root_colour, tip_colour, smoothstep(0.0, 0.9, up));
	colour = mix(colour, LOOK_IN(dry_colour), dry * smoothstep(0.25, 1.0, up) * 0.8);
	// A bending tip shows its lighter back to the sky: the gust's band brightens as it passes.
	// Cool roots, a wash of gold on the blades as they bend.
	colour *= mix(vec3(0.78, 0.92, 1.14), vec3(1.12, 1.02, 0.92), up) + gusting * up * vec3(0.46, 0.3, 0.16);
	ALBEDO = LOOK_OUT(colour);
	// Lit like the ground it grows from (cull_disabled flips NORMAL on back faces), so the field
	// reads as one soft surface rather than a mess of blades.
	NORMAL = normalize(mix(NORMAL, (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz, 0.75));
	BACKLIGHT = colour * 0.4 * up;
}
