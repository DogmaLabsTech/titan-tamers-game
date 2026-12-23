shader_type spatial;
// Glass fading out of the tamer's way (see_through_look.gdshaderinc), its own alpha kept.
render_mode blend_mix, cull_disabled;
#define SEE_GLASS
#include "res://assets/story/shaders/see_through_look.gdshaderinc"
