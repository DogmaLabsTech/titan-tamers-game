shader_type spatial;
// The toon shading (look_toon.gdshaderinc) of a titan's own model, with everything a titan has more of
// (look_titan.gdshaderinc; docs/art-style.md, "Titan skin"). LookToon puts it on; DayCycle.SHADE_SHADERS and
// BACK_SHADERS name it, so the hour lights it too.
render_mode ambient_light_disabled;

#define LOOK_TITAN
#include "res://assets/titans/look/look_toon.gdshaderinc"
