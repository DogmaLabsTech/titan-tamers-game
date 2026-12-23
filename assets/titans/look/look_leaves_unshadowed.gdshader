shader_type spatial;
// A far crown that takes no cast shadow (Story Mode: LookProps.trees with crown_shadows); otherwise
// the same leaves (look_leaves.gdshaderinc).
render_mode cull_disabled, ambient_light_disabled, shadows_disabled;

#include "res://assets/titans/look/look_leaves.gdshaderinc"
