@tool
extends EditorScenePostImport
## Import step of the people models (import_script/path in assets/story/people/*.glb.import, the healer's and
## the gym leader's; scripts/story/blender/build_people.py): their texture is multiplied by the colours in the
## mesh, which Godot's glTF import leaves off. Godot writes a fresh .glb.import with no import script: set it
## for each new person (tests/story/test_people_models.gd fails on one without). A model that brings a slimmer copy to
## throw its shadow (its name ends in SHADOW: scripts/story/blender/build_folk.py) throws it with that alone.

const SHADOW: String = "_shadow"


func _post_import(scene: Node) -> Object:
	for node: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (node as MeshInstance3D).mesh
		for s: int in mesh.get_surface_count():
			var mat: BaseMaterial3D = mesh.surface_get_material(s) as BaseMaterial3D
			if mat != null:
				mat.vertex_color_use_as_albedo = true
	var copies: Array[Node] = scene.find_children("*" + SHADOW, "MeshInstance3D", true, false)
	for node: Node in scene.find_children("*", "MeshInstance3D", true, false):
		if not copies.is_empty():
			(node as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY if node in copies else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return scene
