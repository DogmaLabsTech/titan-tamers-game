@tool
extends EditorScenePostImport
## Import step for the titans (set as import_script/path in assets/titans/<id>.glb.import).
## A titan's body is painted by a baked colour texture (and a normal map) that comes
## in with the GLB. A body painted by vertex colours alone needs its vertex colours switched
## on, since Godot's glTF import leaves them off: this does that for every body, so no titan shows a
## white body in any scene. On a textured body it changes nothing: its colours are white (or it has none,
## which Godot reads as white), so the texture shows as it is.
## A titan's hard parts (eyes, flames, claws, plates) can carry vertex colours too,
## times their material's colour (titan_kit.py, PART_PAINT): switched on wherever a surface has them.
## The painted flames and the fires are unshaded, so they glow in any scene that shows a titan without the toon shader;
## LookToon gives them their own glow.
## Godot writes a fresh .glb.import with no import script: set it for each new titan (the titan test
## fails on an unpainted body).

const BODY_MATERIAL: String = "M_Body"
const FLAME_MATERIAL: String = "M_FlamePaint"
const FIRE_MATERIAL: String = "M_BurningFire"  # the start of it (fire_kit.py: FIRE)


func _post_import(scene: Node) -> Object:
	var painted: int = 0
	for node: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (node as MeshInstance3D).mesh
		if mesh == null:
			continue
		for s: int in mesh.get_surface_count():
			var mat: BaseMaterial3D = mesh.surface_get_material(s) as BaseMaterial3D
			if mat == null:
				continue
			if mat.resource_name == BODY_MATERIAL:
				mat.vertex_color_use_as_albedo = true
				painted += 1
			elif mesh is ArrayMesh and (mesh as ArrayMesh).surface_get_format(s) & Mesh.ARRAY_FORMAT_COLOR:
				mat.vertex_color_use_as_albedo = true
			if mat.resource_name == FLAME_MATERIAL or mat.resource_name.begins_with(FIRE_MATERIAL):
				mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	if painted == 0:
		push_warning("titan_import: %s has no %s material to paint" % [get_source_file(), BODY_MATERIAL])
	return scene
