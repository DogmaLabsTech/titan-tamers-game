@tool
extends EditorScenePostImport
## Runs when Godot imports one of Shellport's trees or plants (plants/*.glb, set in each file's
## .import as import_script/path), or of its two landmarks of many plants (bank-plants, valley-forest:
## scenery, so they cast no shadow; a view's triangle budget cannot carry it): the whole plant is drawn by the game's leaf shader (the style's
## two-tone crowns that sway, look_leaves.gdshader; DayCycle knows it and sets its shade through the
## day) with this town's own picture of leaves and bark (paint/plants.png, blender/build_paint.py).

const SHADER: String = "res://assets/titans/look/look_leaves.gdshader"
const PICTURE: String = "res://assets/story/places/shellport/paint/plants.png"
## The picture times the inner tint deep in a crown, and times the outer one on its sunny tops.
const INNER: Color = Color(0.56, 0.68, 0.72)
const OUTER: Color = Color(1.08, 1.06, 0.92)


func _post_import(scene: Node) -> Object:
	var look := ShaderMaterial.new()
	look.resource_name = "Plants"
	look.shader = load(SHADER) as Shader
	look.set_shader_parameter(&"leaves", load(PICTURE) as Texture2D)
	look.set_shader_parameter(&"inner_tint", INNER)
	look.set_shader_parameter(&"outer_tint", OUTER)
	if look.get_shader_parameter(&"leaves") == null:
		push_error("shell_plant_import: %s is missing (blender/build_paint.py paints it), so %s will draw white" % [PICTURE, get_source_file()])
	for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (found as MeshInstance3D).mesh
		if get_source_file().get_base_dir().ends_with("landmarks"):
			(found as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for i: int in mesh.get_surface_count():
			mesh.surface_set_material(i, look)
	return scene
