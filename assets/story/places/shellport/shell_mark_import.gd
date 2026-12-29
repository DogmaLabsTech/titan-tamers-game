@tool
extends "res://scripts/story/house_import.gd"
## Runs when Godot imports one of Shellport's landmarks that is built like a house (landmarks/covered-bridge.glb,
## covered-bridge-roof.glb, bandstand.glb; blender/build_house_marks.py; set in each file's .import as import_script/path): what a
## painted house's import does, then the landmark casts its shadow from its coarse copy only, as the others do (shell_import.gd).

## The end of a shadow caster's name (shell_kit.CASTER).
const CASTER: String = "ShadowCaster"


func _post_import(scene: Node) -> Object:
	super(scene)
	for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := found as MeshInstance3D
		mesh_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY if String(mesh_node.name).ends_with(CASTER) \
				else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return scene
