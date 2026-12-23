shader_type spatial;
// A vine (FxKit.tube): it grows to `head` and is gone below `tail`. See fx_solid.gdshaderinc.
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled;

#define VINE
#include "res://assets/battle/fx/fx_solid.gdshaderinc"
