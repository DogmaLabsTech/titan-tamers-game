shader_type spatial;
// The toon shading (look_toon.gdshaderinc) for a prop drawn with a level of detail: a tree's trunk,
// which blends from its near to its far model by distance (look_lod.gdshaderinc, LookLod).
render_mode ambient_light_disabled;

#define LOOK_LOD
#include "res://assets/titans/look/look_toon.gdshaderinc"
