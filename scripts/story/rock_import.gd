@tool
extends "res://scripts/story/piece_import.gd"
## Runs when Godot imports a model with rock in it (set in each file's .import as import_script/path: the places behind the
## star gates, Shellport's cliffs): what every town piece's import does (piece_import.gd), and the place's painted stone
## (assets/story/paint/stone/, build_stone_paint.py) over the vertex colours. scripts/story/blender/rock_kit.py lays every
## face on it; what is no stone lies on its plain corner and keeps its colours.

const PALETTE: String = "Palette"
const PAINT: String = "res://assets/story/paint/stone/%s.png"
## Which stone each place is made of.
const STONES: Dictionary[String, String] = {"ember-deep": "basalt", "thunder-shelf": "slate", "moonwater-cove": "tide", "star-garden": "night",
	"lantern-hollow": "old", "shellport": "gorge"}
## Lifts the colours by what the picture takes away (build_stone_paint.py's PLAIN, in linear light).
const LIFT: float = 2.09


func _post_import(scene: Node) -> Object:
	super(scene)
	var file: String = get_source_file()
	var stone: String = STONES.get(file.trim_prefix("res://assets/story/places/").get_slice("/", 0), "")
	var paint: Texture2D = load(PAINT % stone) as Texture2D if not stone.is_empty() else null
	if paint == null:
		push_error("rock_import: no painted stone for %s (build_stone_paint.py paints it), so it stays plain" % file)
		return scene
	for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (found as MeshInstance3D).mesh
		if mesh == null:
			continue
		for i: int in mesh.get_surface_count():
			var material: BaseMaterial3D = mesh.surface_get_material(i) as BaseMaterial3D
			if material != null and _named(material, PALETTE):
				material.albedo_texture = paint
				material.albedo_color = Color(LIFT, LIFT, LIFT).linear_to_srgb()
	return scene
