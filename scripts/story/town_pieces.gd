class_name TownPieces
extends RefCounted
## Which model each kind of town piece uses (all made by scripts/story/blender/build_town_pieces.py)
## and how trees and bushes sway in the wind. Where the houses and trees stand is TownLayout's job.

const FOLDER: String = "res://assets/story/%s.glb"
const GATE: String = "town-gate"
## A free-standing bush (the houses carry their own smaller ones in their model).
const BUSH: String = "bush"
## Where the bushes stand: [foot, size (1 = the model's own, 1.36 m wide and 0.78 m tall)]. By the
## garden fences, at the corners where paths meet, near the market and the benches.
## tests/story/test_town_pieces.gd checks each is clear of paths, door steps, props, houses and trees.
## (TownLayout belongs to the layout; the bushes are listed here.)
const BUSHES: Array[Array] = [
	[Vector3(-13.4, 0.0, -4.85), 1.0],
	[Vector3(14.5, 0.0, -2.2), 0.9],
	[Vector3(2.75, 0.0, -5.5), 0.85],
	[Vector3(-2.7, 0.0, 2.9), 0.9],
	[Vector3(2.6, 0.0, 6.3), 0.8],
	[Vector3(-4.0, 0.0, 5.6), 0.9],
	[Vector3(-10.9, 0.0, 2.4), 1.0],
]
## The bush model's reach from its middle and its height, at size 1 (build_town_pieces.py).
const BUSH_RADIUS: float = 0.75
const BUSH_HEIGHT: float = 0.78
## A bush taller than this blocks the tamer (the tamer could step over a smaller one); its blocking
## circle is a little inside the leaves, so the tamer brushes them.
const KNEE: float = 0.45
const BUSH_BLOCK: float = 0.85
## The tree kinds: round leafy, tall pine, fruit. INNER_TREES and OUTER_TREES use only these
## (tests/story/test_town_pieces.gd checks it).
const TREE_KINDS: Array[String] = ["tree", "tree-pine", "tree-fruit"]
## The trees inside the hedge take turns through all three kinds; the ones outside are mostly
## pines, a forest round the town.
const INNER_TREES: Array[String] = ["tree", "tree-fruit", "tree-pine"]
const OUTER_TREES: Array[String] = ["tree-pine", "tree", "tree-pine"]

const WIND_SHADER: String = "res://assets/story/shaders/piece_wind.gdshader"
## How each swaying kind bends: [height where bending starts, height where it is full, how far the
## top leans in a full gust], in metres. (Story Mode draws StoryTrees' trees, whose
## crowns sway in their own shader; the tree models here are not drawn.)
const SWAY: Dictionary[String, Array] = {
	"bush": [0.05, 0.8, 0.05],
}

static var _sway_materials: Dictionary[String, ShaderMaterial] = {}


## The file of a piece's model.
static func path(model: String) -> String:
	return FOLDER % model


## The tree kind for tree spot `index` in TownLayout.TREES (or OUTER_TREES when `outer`).
static func tree_kind(index: int, outer: bool) -> String:
	var kinds: Array[String] = OUTER_TREES if outer else INNER_TREES
	return kinds[index % kinds.size()]


## The wind material for a tree or bush model (one per kind, shared by every copy, so the town
## still draws each kind with one material); null for a model that does not sway.
static func sway_material(model: String) -> ShaderMaterial:
	if not SWAY.has(model):
		return null
	if not _sway_materials.has(model):
		var m := ShaderMaterial.new()
		m.shader = load(WIND_SHADER) as Shader
		GroundPaint.leaves(m)
		var sway: Array = SWAY[model]
		m.set_shader_parameter("sway_from", sway[0])
		m.set_shader_parameter("sway_to", sway[1])
		m.set_shader_parameter("bend", sway[2])
		_sway_materials[model] = m
	return _sway_materials[model]


## Gives every tree and bush model under `root` its wind material (StoryScreen calls this once when
## it opens; a saved scene cannot keep a material set inside an instanced model).
static func apply_wind(root: Node) -> void:
	var kinds: Dictionary[String, String] = {}
	for model: String in SWAY:
		kinds[path(model)] = model
	for node: Node in root.find_children("*", "Node3D", true, false):
		if not kinds.has(node.scene_file_path):
			continue
		var sway: ShaderMaterial = sway_material(kinds[node.scene_file_path])
		for found: Node in node.find_children("*", "MeshInstance3D", true, false):
			var mesh: MeshInstance3D = found as MeshInstance3D
			for i: int in mesh.mesh.get_surface_count():
				mesh.set_surface_override_material(i, sway)
