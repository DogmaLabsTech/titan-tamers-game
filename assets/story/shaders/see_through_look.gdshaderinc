// The faded twin of a model's own StandardMaterial3D (SeeThrough copies its colour, picture, vertex
// colours, roughness, metal and glow), cut away as see_through.gdshaderinc says. Three shaders use it:
// see_through (one-sided), see_through_two_sided, and see_through_glass (SEE_GLASS: the material's own
// alpha too).

#include "res://assets/story/shaders/see_through.gdshaderinc"

uniform vec4 albedo_colour : source_color = vec4(1.0);
uniform sampler2D albedo_texture : source_color, hint_default_white, filter_linear_mipmap, repeat_enable;
uniform vec3 uv_scale = vec3(1.0);
uniform vec3 uv_offset = vec3(0.0);
uniform bool use_vertex_colour = false;
uniform bool vertex_colour_srgb = false;
uniform float roughness = 1.0;
uniform float metallic = 0.0;
uniform float specular = 0.5;
uniform vec3 emission_colour : source_color = vec3(0.0);
uniform float emission_energy = 0.0;
uniform sampler2D emission_texture : source_color, hint_default_white, filter_linear_mipmap, repeat_enable;
uniform bool emission_on_uv2 = false;
// A building's baked soft shade, on its second UV (house_import.gd).
uniform sampler2D soft_shade : source_color, hint_default_white, filter_linear_mipmap, repeat_enable;
// An alpha-cut picture (leaf cards): pixels under this are never drawn.
uniform float alpha_cut = 0.0;

varying vec3 see_at;

void vertex() {
	UV = UV * uv_scale.xy + uv_offset.xy;
	see_at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 paint = texture(albedo_texture, UV) * albedo_colour;
	if (use_vertex_colour) {
		vec4 tint = COLOR;
		// As Godot's own material: the Compatibility renderer turns the whole paint linear itself, later.
		if (vertex_colour_srgb && !OUTPUT_IS_SRGB) {
			tint.rgb = mix(tint.rgb / 12.92, pow((tint.rgb + 0.055) / 1.055, vec3(2.4)), step(0.04045, tint.rgb));
		}
		paint *= tint;
	}
	if (paint.a < alpha_cut || see_out(FRAGCOORD.xy, see_at, CAMERA_POSITION_WORLD, PROJECTION_MATRIX)) {
		discard;
	}
	ALBEDO = paint.rgb * texture(soft_shade, UV2).rgb;
	ROUGHNESS = roughness;
	METALLIC = metallic;
	SPECULAR = specular;
	EMISSION = emission_colour * emission_energy * texture(emission_texture, emission_on_uv2 ? UV2 : UV).rgb;
#ifdef SEE_GLASS
	ALPHA = paint.a;
#endif
}
