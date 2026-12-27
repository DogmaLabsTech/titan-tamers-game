shader_type spatial;
// look_toon_titan.gdshader with nightdust on the titan (look_dust.gdshaderinc): a dark titan's own look. NightDust puts
// it on in place of the plain one; DayCycle.SHADE_SHADERS and BACK_SHADERS name it, so the hour lights it too.
render_mode ambient_light_disabled;

#define LOOK_TITAN
#define LOOK_DUST
#include "res://assets/titans/look/look_toon.gdshaderinc"
