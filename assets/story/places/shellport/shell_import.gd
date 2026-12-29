@tool
extends "res://assets/story/places/shellport/shell_piece_import.gd"
## Runs when Godot imports one of Shellport's landmarks (landmarks/*.glb, set in each file's
## .import as import_script/path). It does what the props' import does (shell_piece_import.gd: the
## vertex colours under the painted sheet, the Glow material's light), then gives the landmark a cheap
## shadow: the model holds a coarse copy named "...ShadowCaster" (blender/shell_kit.py,
## shadow_caster; none when it is all light or mist) that only casts the shadow, and the detailed meshes cast none. The world kit
## draws a landmark's meshes into every shadow pass; at full detail Shellport's landmarks alone
## come to 88k of a view's 132k triangle budget.

## The end of a shadow caster's name (shell_kit.CASTER).
const CASTER: String = "ShadowCaster"
## The running water's surface (shell_kit.py's BROOK) and the shader it is drawn with.
const BROOK: String = "Brook"
const BROOK_SHADER: String = "res://assets/story/places/shellport/brook.gdshader"
## The falls' and the white water's surface (shell_kit.py's FALLS), its shader and its painted streaks.
const FALLS: String = "Falls"
const FALLS_SHADER: String = "res://assets/story/places/shellport/falls.gdshader"
const FALLS_PICTURE: String = "res://assets/story/places/shellport/paint/falls.png"
## The landmarks made of the gorge's rock wear a picture of their own in place of the trim sheet (build_stone_paint.py; laid on by
## scripts/story/blender/rock_kit.py), and what lifts the colours by what it takes away (rock_import.gd's LIFT).
const ROCKS: Array[String] = ["gorge-cliffs"]
const ROCK_PAINT: String = "res://assets/story/paint/stone/gorge.png"
const ROCK_LIFT: float = 2.09


func _post_import(scene: Node) -> Object:
	super(scene)
	var meshes: Array[Node] = scene.find_children("*", "MeshInstance3D", true, false)
	for found: Node in meshes:
		_finish_surfaces((found as MeshInstance3D).mesh)
	# The builder gives every landmark a caster but those all of light or mist, which cast nothing.
	for found: Node in meshes:
		var mesh_node := found as MeshInstance3D
		if String(mesh_node.name).ends_with(CASTER):
			mesh_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		else:
			mesh_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return scene


## Running water gets its own shader, and night light ("Beam") takes no haze: added to what is behind it,
## the haze's own colour would fill the beam's clear parts (the falls' moonbeam would look like a white slab from far).
func _finish_surfaces(mesh: Mesh) -> void:
	if mesh == null:
		return
	for i: int in mesh.get_surface_count():
		var material: BaseMaterial3D = mesh.surface_get_material(i) as BaseMaterial3D
		if material == null:
			continue
		if material.resource_name in [BROOK, FALLS]:
			var water := ShaderMaterial.new()
			water.resource_name = material.resource_name
			water.shader = load(BROOK_SHADER if material.resource_name == BROOK else FALLS_SHADER) as Shader
			if material.resource_name == FALLS:
				var picture: Texture2D = load(FALLS_PICTURE) as Texture2D
				if picture == null:
					push_error("%s is missing: run blender/build_paint.py, then import again" % FALLS_PICTURE)
				water.set_shader_parameter(&"streaks", picture)
			mesh.surface_set_material(i, water)
		elif material.resource_name == PALETTE and get_source_file().get_file().get_basename() in ROCKS:
			material.albedo_texture = load(ROCK_PAINT) as Texture2D
			material.albedo_color = Color(ROCK_LIFT, ROCK_LIFT, ROCK_LIFT).linear_to_srgb()
			if material.albedo_texture == null:
				push_error("%s is missing: run scripts/story/blender/build_stone_paint.py, then import again" % ROCK_PAINT)
		elif material.resource_name == BEAM_NAME:
			material.disable_fog = true
