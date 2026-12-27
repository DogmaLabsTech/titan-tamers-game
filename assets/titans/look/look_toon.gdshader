shader_type spatial;
// The style's character shading (docs/art-style.md, "Toon shading"; LookToon puts it on every
// person and prop; a titan has look_toon_titan.gdshader): the painted texture underneath, lit in two soft tones. Where
// the sun reaches, the full painted colour; past a crisp but slightly soft edge (band_soft), a warm
// shade (shade_colour, never grey). A thin warm band sits on that edge (blush on skin, a glow in
// cloth), and a thin rim light rings the outline where a light reaches round it. The sky's blue
// ambient is off: the shade is this warm colour, so faces never go grey or cold. Only shiny parts
// (metal, gems: `shine`) get a small crisp highlight.
// Shadow shapes stay simple: a shadow cast on the body (the cap on the face) is sharpened to the same
// edge, and the faces have smoothed normals from the model (tamer_body.py), so the shade falls in
// one clean shape across a face like a drawn one.
render_mode ambient_light_disabled;

#include "res://assets/titans/look/look_toon.gdshaderinc"
