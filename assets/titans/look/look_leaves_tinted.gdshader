shader_type spatial;
// The towns' trees and bushes (scripts/story/blender/build_trees.py): look_leaves.gdshaderinc with each leaf's colour in the
// vertex colours, so Cinder Hollow's maples, Galecrest's oaks and Starfall Summit's firs share one picture and one material.
render_mode cull_disabled, ambient_light_disabled;

#define LEAF_TINTED
#include "res://assets/titans/look/look_leaves.gdshaderinc"
