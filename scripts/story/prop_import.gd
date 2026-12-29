@tool
extends EditorScenePostImport
## Runs when Godot imports one of the shared props (assets/story/props/ and wild/, set in each file's .import as
## import_script/path): turns their vertex colours on, read as linear light (as PropRows, which draws most of them in its own
## material), and dresses them in the towns' painted sheet (trim_dress.gd); what is not dressed is laid on the sheet's white
## corner, so that shared material leaves its colours alone.

const DRESS: GDScript = preload("res://scripts/story/trim_dress.gd")


func _post_import(scene: Node) -> Object:
	var file: String = get_source_file()
	for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var shown := found as MeshInstance3D
		if shown.mesh == null:
			continue
		for s: int in shown.mesh.get_surface_count():
			var material: BaseMaterial3D = shown.mesh.surface_get_material(s) as BaseMaterial3D
			if material != null:
				material.vertex_color_use_as_albedo = true
		shown.mesh = DRESS.dressed(shown.mesh, "", DRESS.stands(file), true, DRESS.rolls(file), DRESS.grew(file)) if DRESS.wears(file) else DRESS.bare(shown.mesh)
	return scene
