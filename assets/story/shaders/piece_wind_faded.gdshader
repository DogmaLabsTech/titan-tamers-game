shader_type spatial;
// The faded twin of piece_wind that SeeThrough swaps in while a swaying bush hides the tamer: the
// same sway, cut away as a building is (see_through.gdshaderinc).

#include "res://assets/story/shaders/piece_wind.gdshaderinc"
#include "res://assets/story/shaders/see_through.gdshaderinc"
#include "res://assets/titans/look/look_space.gdshaderinc"

varying vec3 see_at;

void vertex() {
	piece_colour = piece_srgb_to_linear(COLOR.rgb);
	piece_seen = piece_lay(VERTEX, MODEL_MATRIX);
	VERTEX = piece_sway(VERTEX, MODEL_MATRIX, TIME);
	see_at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	// The leaves first: their picture is read by pixel size, so before any discard.
	vec3 normal = NORMAL;
	vec3 colour = piece_paint(piece_colour, piece_seen, normal, VIEW_MATRIX);
	if (see_out(FRAGCOORD.xy, see_at, CAMERA_POSITION_WORLD, PROJECTION_MATRIX)) {
		discard;
	}
	NORMAL = normal;
	ALBEDO = LOOK_OUT(colour);
	ROUGHNESS = 0.85;
}
