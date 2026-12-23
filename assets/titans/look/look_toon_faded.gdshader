shader_type spatial;
// The toon shading (look_toon.gdshaderinc) with all but `alpha` of its pixels left out in the trees' fine
// pattern (look_lod): Story Mode's PropRows draws a prop's faded copy with it while the prop stands
// between the camera and the tamer. Cut out, not blended: it keeps its depth and shows no inside faces.
render_mode ambient_light_disabled;

#define LOOK_FADED
#include "res://assets/titans/look/look_toon.gdshaderinc"
