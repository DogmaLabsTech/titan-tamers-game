shader_type spatial;
// The style's character shading for the player's own tamer (LookToon puts it on the model whose material is M_Tamer): the plain
// toon light, with the shirt, trousers, shoes and backpack in the colours the player bought (look_clothes.gdshaderinc;
// scripts/clothes/hero_clothes.gd sets them). With none it draws him exactly as painted.
render_mode ambient_light_disabled;

#define LOOK_CLOTHES
#include "res://assets/titans/look/look_toon.gdshaderinc"
