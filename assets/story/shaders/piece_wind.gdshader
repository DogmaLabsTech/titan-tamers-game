shader_type spatial;
// Trees and bushes in the wind: the crown sways, the trunk stands still (piece_wind.gdshaderinc).
// TownPieces.sway_material() sets how high each kind starts to bend.

#include "res://assets/story/shaders/piece_wind.gdshaderinc"
#include "res://assets/titans/look/look_space.gdshaderinc"

void vertex() {
	piece_colour = piece_srgb_to_linear(COLOR.rgb);
	piece_seen = piece_lay(VERTEX, MODEL_MATRIX);
	VERTEX = piece_sway(VERTEX, MODEL_MATRIX, TIME);
}

void fragment() {
	vec3 normal = NORMAL;
	// Linear (piece_srgb_to_linear), handed over as the renderer wants it: without it crowns are near black on opengl3.
	ALBEDO = LOOK_OUT(piece_paint(piece_colour, piece_seen, normal, VIEW_MATRIX));
	NORMAL = normal;
	ROUGHNESS = 0.85;
}
