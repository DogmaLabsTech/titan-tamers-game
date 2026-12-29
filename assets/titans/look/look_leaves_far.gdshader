shader_type spatial;
// The wood behind a battle field (FightStage._grove): look_leaves_tinted.gdshader without the sun's cast shadow, which the
// fight's shadow map doesn't reach there, and without the dissolves of Story Mode's crowns.
render_mode cull_disabled, ambient_light_disabled, shadows_disabled;

#define LEAF_TINTED
#define LEAF_STAYS
#include "res://assets/titans/look/look_leaves.gdshaderinc"
