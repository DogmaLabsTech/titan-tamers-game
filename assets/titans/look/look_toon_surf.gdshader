shader_type spatial;
// The water a titan stands in (Tsunamaw's wave: scripts/titans/titan_surf.gd), moving: a titan's own shading
// (look_toon_titan.gdshader) with its points and its paint from look_surf.gdshaderinc. LookToon puts it on;
// DayCycle.SHADE_SHADERS and BACK_SHADERS name it, so the hour lights it too.
render_mode ambient_light_disabled;

#define LOOK_TITAN
#define LOOK_SURF
#include "res://assets/titans/look/look_toon.gdshaderinc"
