// The toon shading itself (docs/art-style.md, "Toon shading"), shared by look_toon.gdshader (every person and
// prop), look_toon_titan.gdshader (a titan's own model: LOOK_TITAN, look_titan.gdshaderinc), look_toon_surf.gdshader (the moving
// water a titan stands in: LOOK_SURF, look_surf.gdshaderinc), look_toon_hero.gdshader (the player's tamer: LOOK_CLOTHES, look_clothes.gdshaderinc), look_toon_lod.gdshader (the trees' trunks, which also blend from their near
// to their far model by distance: LOOK_LOD, look_lod.gdshaderinc) and look_toon_faded.gdshader (a
// faded copy: LOOK_FADED, `alpha` the share of its pixels drawn; Story Mode's props fading out of the tamer's way).
#ifdef LOOK_FADED
#include "res://assets/titans/look/look_lod.gdshaderinc"
uniform float alpha : hint_range(0.0, 1.0) = 1.0;
#endif
#ifdef LOOK_LOD
#include "res://assets/titans/look/look_lod.gdshaderinc"
varying flat float lod_near_keep;
varying flat float lod_off;
varying flat float lod_fade;
#endif

#include "res://assets/titans/look/look_space.gdshaderinc"
#ifdef LOOK_TITAN
#include "res://assets/titans/look/look_titan.gdshaderinc"
#endif
#ifdef LOOK_SURF
#include "res://assets/titans/look/look_surf.gdshaderinc"
#endif
#ifdef LOOK_DUST
#include "res://assets/titans/look/look_dust.gdshaderinc"
#endif
#ifdef LOOK_PERSON
#include "res://assets/titans/look/look_person.gdshaderinc"
#endif
#ifdef LOOK_CLOTHES
#include "res://assets/titans/look/look_clothes.gdshaderinc"
#endif

uniform sampler2D albedo_texture : source_color, hint_default_white, filter_linear_mipmap, repeat_enable;
// The original material's UV scale and offset (StandardMaterial3D uv1_scale, uv1_offset), for tiling.
uniform vec3 uv_scale = vec3(1.0);
uniform vec3 uv_offset = vec3(0.0);
uniform vec4 albedo_colour : source_color = vec4(1.0);
// Vertex colours multiply the texture when set.
uniform bool use_vertex_colour = false;
// The vertex colours are sRGB (StandardMaterial3D's vertex_color_is_srgb): turned linear first.
uniform bool vertex_colour_srgb = false;
uniform sampler2D normal_texture : hint_normal, filter_linear_mipmap, repeat_enable;
uniform bool use_normal_map = false;
// Toned down: a toon light only needs the folds' hint, not every bump.
uniform float normal_depth : hint_range(0.0, 2.0) = 0.45;
uniform sampler2D emission_texture : source_color, hint_default_white, filter_linear_mipmap, repeat_enable;
uniform vec3 emission_colour : source_color = vec3(0.0);
uniform float emission_energy = 0.0;

// The shade: the painted colour times this (warm, a little rosy), then times shade_level.
uniform vec3 shade_colour : source_color = vec3(0.86, 0.66, 0.68);
uniform float shade_level : hint_range(0.0, 1.0) = 0.62;
// The light the shade gets (1 at the style's noon): Story Mode's time of day dims and tints it
// (scripts/story/day_cycle.gd), so a toon-shaded model's shade follows the evening and the night.
uniform vec3 shade_light = vec3(1.0);
// The shade is not one flat tone: what faces up takes the sky's cool light, what faces down the ground's
// warm bounce (each multiplies the shade).
#ifdef LOOK_PERSON
// A softer turn for people: deep shade under a chin or a brow makes a kind face stern.
uniform vec3 shade_sky = vec3(0.98, 1.05, 1.14);
uniform vec3 shade_bounce = vec3(1.0, 0.86, 0.74);
#else
uniform vec3 shade_sky = vec3(1.04, 1.18, 1.38);
uniform vec3 shade_bounce = vec3(0.86, 0.7, 0.64);
#endif
// The lit side: how strongly the sun's tone adds, and how much it still follows the form (0 is flat).
uniform float lit_level = 1.0;
uniform float form = 0.18;
// The light-to-shade edge: where it sits (n.l) and how soft it is.
uniform float band_at : hint_range(-0.5, 0.5) = 0.02;
uniform float band_soft : hint_range(0.0, 0.3) = 0.035;
// The warm band on the edge.
uniform vec3 edge_colour : source_color = vec3(1.0, 0.55, 0.42);
uniform float edge_amount : hint_range(0.0, 1.0) = 0.22;
// How much a shadow cast on the body counts (0: only the form's own shade). A fighter that throws a shadow would
// also catch its own, saw-toothed by the shadow map's few pixels (TitanFigure.stand_on_ground).
uniform float cast_share : hint_range(0.0, 1.0) = 1.0;
// The rim: how wide (share of the outline) and how bright.
uniform float rim_width : hint_range(0.0, 1.0) = 0.22;
uniform float rim_amount = 0.45;
// A back light drawn by the shader itself, for a scene without the style's rim light (Story Mode:
// a second directional light costs every pixel on screen, about 0.3 ms on the GTX 1060). Its colour
// times its energy (0, the default, draws none: the look test has its real RimLight), and the way to
// it in the world. It lights the side turned to it like the rim light does through light() (lit band
// and rim), without a cast shadow.
uniform vec3 back_light = vec3(0.0);
uniform vec3 back_way = vec3(0.0, 0.31, -0.95);
// A small crisp highlight for shiny parts (metal, gems; 0 for skin and cloth).
uniform float shine : hint_range(0.0, 1.0) = 0.0;

void vertex() {
#ifdef LOOK_TITAN
	// Only here: a shader that moves its points gets a shadow pass of its own, which every prop and person would pay for.
	spot = VERTEX;
	if (blink + flame > 0.0) {
		VERTEX = titan_move(VERTEX, BINORMAL, UV, TIME);
	}
#ifdef LOOK_SURF
	vec3 surf_seen;
	surf_move(VERTEX, NORMAL, UV, UV2.x, CUSTOM0, TIME, surf_seen);
	surf_at = surf_seen;
	spot = VERTEX;
#endif
#endif
	UV = UV * uv_scale.xy + uv_offset.xy;
#ifdef LOOK_LOD
	float share = lod_share((MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz, CAMERA_POSITION_WORLD);
	lod_near_keep = 1.0 - share;
	lod_off = lod_shadow_pass(PROJECTION_MATRIX) ? 1.0 : 0.0;
	lod_fade = lod_fade_of(INSTANCE_CUSTOM);
#endif
}

void fragment() {
#ifdef LOOK_FADED
	if (!lod_shadow_pass(PROJECTION_MATRIX) && lod_faded_out(FRAGCOORD.xy, 1.0 - alpha)) {
		discard;
	}
#endif
#ifdef LOOK_LOD
	if (lod_off < 0.5 && (lod_drop(FRAGCOORD.xy, lod_near_keep) || lod_faded_out(FRAGCOORD.xy, lod_fade))) {
		discard;
	}
#endif
	// Everything is worked out in linear light and handed over as the renderer wants it (look_space).
	vec4 paint = texture(albedo_texture, UV);
	paint.rgb = LOOK_IN(paint.rgb) * LOOK_IN(albedo_colour.rgb);
	paint.a *= albedo_colour.a;
	if (use_vertex_colour) {
		vec4 tint = COLOR;
#ifdef LOOK_TITAN
		// At a half covered pixel (MSAA) the paint is read beside its thin triangle, where it runs on past black or white.
		tint = clamp(tint, 0.0, 1.0);
#endif
		if (vertex_colour_srgb) {
			tint.rgb = mix(tint.rgb / 12.92, pow((tint.rgb + 0.055) / 1.055, vec3(2.4)), step(0.04045, tint.rgb));
		}
		paint *= tint;
	}
#ifdef LOOK_CLOTHES
	paint.rgb = clothes_paint(paint.rgb, UV);
#endif
#ifdef LOOK_SURF
	paint.rgb = surf_paint(surf_at, TIME) * LOOK_IN(albedo_colour.rgb);
#endif
#ifdef LOOK_TITAN
	made = titan_surface(UV);
	paint.rgb = titan_paint(paint.rgb, 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), UV, TIME);
#endif
#ifdef LOOK_DUST
	float dust_edge = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	float dust_up = clamp(dot(NORMAL, VIEW_MATRIX[1].xyz) * 0.5 + 0.5, 0.0, 1.0);
	made.y *= 0.25;  // the halo in light fur is grey: under the dust hardly any of it is left
	float drift = dust_drift(spot, UV, dust_up, TIME);
	vec3 dust_shine;
	if (eye > 0.5) {
		paint.rgb = dust_eye(paint.rgb);
		dust_shine = paint.rgb * dust_eye_light(TIME);
	} else {
		vec3 burning = dust_fire(paint.rgb, UV.y);
		paint.rgb = mix(dust_paint(paint.rgb, drift), burning, titan_fire(UV.y));
		dust_shine = dust_glow(UV, drift, dust_edge, dust_up, TIME);
	}
#endif
#ifdef LOOK_PERSON
	person = person_of(COLOR.a);
	person_warm = person_turn(COLOR.a, paint.rgb);
	person_round = NORMAL;
#endif
	ALBEDO = LOOK_OUT(paint.rgb);
	if (use_normal_map) {
		NORMAL_MAP = texture(normal_texture, UV).rgb;
		NORMAL_MAP_DEPTH = normal_depth;
	}
	// The shade tone, always there; the sun's tone is added over it in light(). The glow's picture
	// is read only by glowing parts (a uniform branch costs nothing).
	float up = clamp(dot(NORMAL, VIEW_MATRIX[1].xyz) * 0.5 + 0.5, 0.0, 1.0);
#ifdef LOOK_TITAN
	float depths = 0.0;
	if (made.z > 0.0) {
		vec3 to_eye = normalize((vec4((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz, 0.0) * MODEL_MATRIX).xyz);
		depths = titan_depths(spot, to_eye, clamp(dot(NORMAL, VIEW), 0.0, 1.0), TIME);
	}
	vec3 glow = titan_shade(paint.rgb, NORMAL, VIEW, (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz,
		LOOK_IN(shade_colour) * shade_level, shade_light, UV, made, depths);
#else
	vec3 glow = paint.rgb * LOOK_IN(shade_colour) * shade_level * shade_light;
#ifdef LOOK_PERSON
	float person_facing = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	glow = person_shade(glow * mix(shade_bounce, shade_sky, up), person_facing, up) + person_edge(COLOR.a, paint.rgb, person_facing, up) * shade_light;
#else
	glow *= mix(shade_bounce, shade_sky, smoothstep(0.12, 0.88, up));
#endif
	// Soft light reflected from below keeps warm paint readable by moonlight.
	glow += paint.rgb * vec3(0.17, 0.09, 0.04) * (1.0 - up) * max(1.0 - shade_light.r, 0.0);
#endif
	if (back_light.r + back_light.g + back_light.b > 0.0) {
		float back_ndl = dot(NORMAL, normalize((VIEW_MATRIX * vec4(back_way, 0.0)).xyz));
		float back_lit = smoothstep(band_at - band_soft, band_at + band_soft, back_ndl);
		float back_shape = mix(1.0, max(back_ndl, 0.0) * 1.3, form);
		float back_outline = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
		float back_rim = smoothstep(1.0 - rim_width, 1.0 - rim_width + 0.06, back_outline) * smoothstep(-0.2, 0.25, back_ndl);
#ifdef LOOK_TITAN
		back_lit = titan_lit(back_lit, back_ndl, 1.0, UV, made.y, 1.0);
		back_rim = titan_rim(back_outline, UV) * smoothstep(-0.2, 0.25, back_ndl);
#else
		// The sky catches dark hair too, even when the paint reflects little of it.
		glow += back_light * back_rim * up * 0.095;
#endif
		glow += paint.rgb * back_light / PI * (back_lit * back_shape * lit_level + back_rim * rim_amount);
	}
	if (emission_energy > 0.0) {
#ifdef LOOK_DUST
		dust_shine += eye > 0.5 ? vec3(0.0) : dust_burn(LOOK_IN(texture(emission_texture, UV).rgb) * LOOK_IN(emission_colour) * emission_energy);
#else
		glow += LOOK_IN(texture(emission_texture, UV).rgb) * LOOK_IN(emission_colour) * emission_energy;
#endif
	}
#ifdef LOOK_DUST
	glow += dust_shine;
#endif
	EMISSION = LOOK_OUT(glow);
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	// A cast shadow becomes the same crisp edge as the form's own shade.
	// The sun's cast shadow sharpened to the form's crisp edge; a lamp's (point or spot) attenuation
	// also holds its distance falloff, which must stay smooth.
	float shadow = LIGHT_IS_DIRECTIONAL ? mix(1.0, smoothstep(0.2, 0.8, ATTENUATION), cast_share) : ATTENUATION;
	float lit = smoothstep(band_at - band_soft, band_at + band_soft, ndl) * shadow;
#ifdef LOOK_TITAN
	// softer on a round body
	shadow = LIGHT_IS_DIRECTIONAL ? mix(1.0, smoothstep(0.12, 0.88, ATTENUATION), cast_share) : ATTENUATION;
	lit = titan_lit(smoothstep(band_at - band_soft, band_at + band_soft, ndl) * shadow, ndl,
		LIGHT_IS_DIRECTIONAL ? mix(0.55, 1.0, shadow) : shadow, UV, made.y, shadow);
#endif
	vec3 light_colour = LIGHT_COLOR / PI;
#ifdef LOOK_PERSON
	// The edge of the shade follows the limb's round form, hardly the threads on it: else it breaks into rags.
	float turn = dot(normalize(mix(person_round, NORMAL, 0.35)), LIGHT);
	lit = smoothstep(band_at - person.x, band_at + person.x, turn) * shadow;
	float shape = mix(1.0, clamp(ndl * 0.62 + 0.42, 0.0, 1.0), person.y);
	DIFFUSE_LIGHT += light_colour * person_warm * smoothstep(band_at - person.x * 1.6, band_at + person.x * 0.6, turn) * (1.0 - smoothstep(band_at + person.x * 0.6, band_at + person.x * 2.6, turn)) * mix(0.35, 1.0, shadow);
	if (person.z > 0.0) {
		vec3 way = normalize(LIGHT + VIEW);
		float gleam = person.w > 0.5 ? person_sheen(NORMAL, LIGHT, VIEW, (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz, dot(ALBEDO, vec3(0.34))) : pow(clamp(dot(NORMAL, way), 0.0, 1.0), 26.0);
		SPECULAR_LIGHT += light_colour * gleam * person.z * lit * mix(vec3(1.0), ALBEDO * 0.9 + 0.13, person.w);
	}
#else
	// Let the light fall away as the surface turns, without another band across the face.
	float shape = mix(1.0, max(ndl, 0.0) * 1.3, form);
#ifdef LOOK_TITAN
	shape = mix(shape, 1.0, eye);
#endif
#endif
	// The sun's tone, added over the shade tone.
	DIFFUSE_LIGHT += light_colour * lit * shape * lit_level;
	float edge = lit * (1.0 - smoothstep(band_at + band_soft, band_at + band_soft * 4.0, ndl));
	DIFFUSE_LIGHT += light_colour * LOOK_IN(edge_colour) * edge * edge_amount;
	float outline = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
#ifdef LOOK_TITAN
	float rim = titan_rim(outline, UV);
#else
	float rim = smoothstep(1.0 - rim_width, 1.0 - rim_width + 0.06, outline);
#endif
	DIFFUSE_LIGHT += light_colour * rim * smoothstep(-0.2, 0.25, ndl) * shadow * rim_amount;
#ifdef LOOK_TITAN
	if (made.x > 0.0) {
		SPECULAR_LIGHT += light_colour * titan_spot(dot(NORMAL, normalize(LIGHT + VIEW)), made.x) * lit;
	}
#endif
	if (shine > 0.0) {
		float nh = dot(NORMAL, normalize(LIGHT + VIEW));
		SPECULAR_LIGHT += light_colour * smoothstep(0.93, 0.96, nh) * lit * shine;
	}
}
