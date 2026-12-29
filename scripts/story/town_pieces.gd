class_name TownPieces
extends RefCounted
## Which model each kind of town piece uses (made by scripts/story/blender/build_town_pieces.py, the
## bush by build_trees.py beside it) and where the bushes stand. Where the houses and trees stand is TownLayout's job.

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
## The bush model's reach from its middle and its height, at size 1 (build_trees.py).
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


## The file of a piece's model.
static func path(model: String) -> String:
	return FOLDER % model


## The tree kind for tree spot `index` in TownLayout.TREES (or OUTER_TREES when `outer`).
static func tree_kind(index: int, outer: bool) -> String:
	var kinds: Array[String] = OUTER_TREES if outer else INNER_TREES
	return kinds[index % kinds.size()]
