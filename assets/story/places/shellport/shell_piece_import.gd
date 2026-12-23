@tool
extends "res://scripts/story/piece_import.gd"
## Runs when Godot imports one of Shellport's buildings or props (set in each file's .import as
## import_script/path): what every town piece's import does (piece_import.gd), and the painted sheet
## over the plain colours: brushwork, boards, shingles, stone (paint/trim.png, blender/build_paint.py;
## shell_kit.py lays each part on its band). Its light parts are near white, so it only shades the colours.

const PALETTE: String = "Palette"
const TRIM: String = "res://assets/story/places/shellport/paint/trim.png"
## Lifts the colours by what the sheet takes away (its mean is about 0.85).
const LIFT: Color = Color(1.1, 1.1, 1.1)


func _post_import(scene: Node) -> Object:
	super(scene)
	var trim: Texture2D = load(TRIM) as Texture2D
	if trim == null:
		push_error("shell_piece_import: %s is missing (blender/build_paint.py paints it), so %s stays plain" % [TRIM, get_source_file()])
	for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (found as MeshInstance3D).mesh
		if mesh == null:
			continue
		for i: int in mesh.get_surface_count():
			var material: BaseMaterial3D = mesh.surface_get_material(i) as BaseMaterial3D
			if material != null and _named(material, PALETTE) and mesh.surface_get_format(i) & Mesh.ARRAY_FORMAT_TEX_UV:
				material.albedo_texture = trim
				material.albedo_color = LIFT
				material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return scene
