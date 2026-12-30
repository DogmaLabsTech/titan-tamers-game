// The leaves' shading itself, shared by look_leaves.gdshader (every crown) and
// look_leaves_unshadowed.gdshader (Story Mode's far crowns, which take no cast shadow: from its high
// camera the two tones carry the crown's shape, and the shadow lookup over their overlapping cards
// cost about 0.1 ms a frame).
// A tree's leafy crown (docs/art-style.md, "Trees, rocks and flowers"; LookProps): leaf cards from
// look_props.glb showing painted leaf clusters (look_leaves.png), cut out where the picture is
// see-through. The cards' normals point out from the crown's middle, so the crown is lit like one
// soft rounded shape in the style's two tones: a sunny yellow-green where the sun reaches and a
// cool deep green in the shade (the sky's ambient is off, as for the characters). Crowns cast no
// shadow (LookProps turns it off for speed), so only other things' shadows fall on them; inner
// cards are darkened by their vertex colour instead. Vertex colour red is how far out a card is: inner and
// lower cards are darker. The crown sways a little in the wind, more at the top.
// Far off it blends into the cheap far crown (look_lod.gdshaderinc; off unless LookLod sets lod_role).

#include "res://assets/titans/look/look_lod.gdshaderinc"
#include "res://assets/titans/look/look_space.gdshaderinc"

uniform sampler2D leaves : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
// With LEAF_TINTED (look_leaves_tinted.gdshader: scripts/story/blender/plant_kit.py's `tint`) the vertex colour is the leaf's own
// colour (linear) times a nearly white picture, and its alpha how far out it is.
uniform vec3 inner_tint : source_color = vec3(0.55, 0.7, 0.62);
uniform vec3 outer_tint : source_color = vec3(1.05, 1.05, 0.8);
// The shade tone (times the leaf colour) and the lit tone's strength.
uniform vec3 shade_colour : source_color = vec3(0.42, 0.56, 0.6);
uniform float shade_level = 0.7;
// The light the shade gets (1 at the style's noon; Story Mode's time of day sets it, as for the toon shading).
uniform vec3 shade_light = vec3(1.0);
// The shade's two ends: the undersides stay deep, the top takes the sky's light (each multiplies the shade).
uniform vec3 shade_low = vec3(0.66, 0.74, 0.87);
uniform vec3 shade_high = vec3(1.18, 1.34, 1.5);
uniform float lit_level = 1.15;
uniform float band_soft = 0.12;
// Sway (m at the crown's top) and how fast (whole turns an hour, so TIME's hourly restart never jumps).
uniform float sway = 0.05;
uniform float sway_turns = 1800.0;

const float HOUR_TURN = 6.28318530718 / 3600.0;

varying flat float lod_near_keep;
varying flat float lod_fade;
// 1 in the sun's shadow pass, where nothing dissolves (as in the toon shading).
varying flat float lod_off;

void vertex() {
	vec3 base = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	lod_near_keep = 1.0 - lod_share(base, CAMERA_POSITION_WORLD);
	lod_fade = lod_fade_of(INSTANCE_CUSTOM);
	lod_off = lod_shadow_pass(PROJECTION_MATRIX) ? 1.0 : 0.0;
	float lift = clamp(VERTEX.y / 5.0, 0.0, 1.2);
	float t = TIME * HOUR_TURN * sway_turns;
	vec3 move = vec3(sin(t + base.x * 0.3), 0.0, sin(t * 1.3 + base.z * 0.3 + 1.0) * 0.6) * sway * lift * lift;
	move += vec3(sin(t * 4.0 + VERTEX.x * 3.0 + VERTEX.z * 2.0), 0.0, cos(t * 4.0 + VERTEX.y * 3.0)) * 0.012;
	VERTEX += move;
#ifdef LEAF_TINTED
	// Leaf cards behind enough others (UV2.x 1: scripts/story/leaf_shadow.gd) are left out of the sun's shadow pass: what
	// they cover is covered already, and cut-out cards over one another cost that pass the most.
	if (lod_off > 0.5 && UV2.x > 0.5) {
		VERTEX = vec3(0.0);
	}
#endif
}

void fragment() {
#ifndef LEAF_STAYS
	if (lod_off < 0.5 && (lod_drop(FRAGCOORD.xy, lod_near_keep) || lod_faded_out(FRAGCOORD.xy, lod_fade))) {
		discard;
	}
#endif
	vec4 leaf = texture(leaves, UV);
#ifdef LEAF_TINTED
	vec3 paint = LOOK_IN(leaf.rgb) * COLOR.rgb * mix(LOOK_IN(inner_tint), LOOK_IN(outer_tint), COLOR.a);
#else
	vec3 paint = LOOK_IN(leaf.rgb) * mix(LOOK_IN(inner_tint), LOOK_IN(outer_tint), COLOR.r);
#endif
	ALBEDO = LOOK_OUT(paint);
	ALPHA = leaf.a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
	float up = clamp(dot(NORMAL, VIEW_MATRIX[1].xyz) * 0.5 + 0.5, 0.0, 1.0);
#ifdef LEAF_TINTED
	// Gold and red leaves would lose their colour at night: their shade dims less than the green crowns' does (1 stays 1 at noon).
	vec3 shade_now = sqrt(shade_light);
#else
	vec3 shade_now = shade_light;
#endif
	EMISSION = LOOK_OUT(paint * LOOK_IN(shade_colour) * shade_level * shade_now * mix(shade_low, shade_high, up));
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	// Other things' sun shadows, sharpened; a lamp's falloff stays smooth.
	float shadow = LIGHT_IS_DIRECTIONAL ? smoothstep(0.3, 0.7, ATTENUATION) : ATTENUATION;
	float lit = smoothstep(-band_soft, band_soft, ndl) * shadow;
	DIFFUSE_LIGHT += LIGHT_COLOR / PI * lit * lit_level * mix(vec3(0.78, 0.86, 0.98), vec3(1.18, 1.08, 0.9), max(ndl, 0.0));
}
