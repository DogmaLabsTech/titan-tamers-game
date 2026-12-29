@tool
extends "res://scripts/story/piece_import.gd"
## Runs when Godot imports a model with plants of the towns' tree picture (scripts/story/blender/build_trees.py; set in each
## file's .import as import_script/path): its "Plants" surfaces are drawn by the leaf shader (two tones, swaying;
## DayCycle.SHADE_SHADERS sets its shade through the day), its other surfaces as piece_import.gd does.

const SHADOW: GDScript = preload("res://scripts/story/leaf_shadow.gd")
const PLANTS_NAME: String = "Plants"
const LEAF_SHADER: String = "res://assets/titans/look/look_leaves_tinted.gdshader"
const PICTURE: String = "res://assets/story/plants/trees.png"
## What a leaf's colour is times deep in a crown, and on its sunny tops.
const INNER: Color = Color(0.8, 0.8, 0.86)
const OUTER: Color = Color(1.12, 1.1, 1.0)
## The shade tone's strength (the style's one green has 0.7): red, white and deep green leaves need more to stay coloured
## in the shade.
const SHADE: float = 1.0
## The shade tone's colour: the style's own is a cool green, which would turn yellow leaves olive and pink blossom grey.
const SHADE_COLOUR: Color = Color(0.6, 0.56, 0.6)


func _post_import(scene: Node) -> Object:
	var look := ShaderMaterial.new()
	look.resource_name = PLANTS_NAME
	look.shader = load(LEAF_SHADER) as Shader
	look.set_shader_parameter(&"leaves", load(PICTURE) as Texture2D)
	look.set_shader_parameter(&"inner_tint", INNER)
	look.set_shader_parameter(&"outer_tint", OUTER)
	look.set_shader_parameter(&"shade_level", SHADE)
	look.set_shader_parameter(&"shade_colour", SHADE_COLOUR)
	if look.get_shader_parameter(&"leaves") == null:
		push_error("plant_import: %s is missing (build_tree_picture.py paints it), so %s will draw white" % [PICTURE, get_source_file()])
	var pieces: bool = false
	for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = SHADOW.thinned((found as MeshInstance3D).mesh, PLANTS_NAME)
		(found as MeshInstance3D).mesh = mesh
		for i: int in mesh.get_surface_count():
			var material: Material = mesh.surface_get_material(i)
			if material != null and _named(material, PLANTS_NAME):
				mesh.surface_set_material(i, look)
			else:
				pieces = true
	return super(scene) if pieces else scene
