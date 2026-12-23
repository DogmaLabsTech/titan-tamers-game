class_name ItemModel
extends RefCounted
## The items' 3D models (assets/items/<id>.glb, made by scripts/items/blender/build_items.py; the ball by
## build_tamer_ball.py, drawn by BallLook's shader): the Tamer Ball, the four supplies, the coin and the first
## gym's badge. Anyone may show one:
##   var ball: Node3D = ItemModel.make("tamer-ball", 0.35)
## gives the model (its matte parts toon-shaded like the titans, toon_paint()), scaled so its tallest side is 0.35 m,
## standing with its origin at its bottom middle and its front towards +z. A missing model gives
## null and a warning, never a crash. What the items do and cost: GameItems (scripts/game/game_items.gd).

const PATH: String = "res://assets/items/%s.glb"
## Every item that has a model, in the order the item sheet shows them.
const IDS: Array[String] = ["tamer-ball", "potion", "big-potion", "wake-up-berry", "lucky-charm", "coin", "badge-1"]
## What each is, for sheets and tests.
const NAMES: Dictionary[String, String] = {
	"tamer-ball": "Tamer Ball", "potion": "Potion", "big-potion": "Big Potion",
	"wake-up-berry": "Wake-Up Berry", "lucky-charm": "Lucky Charm", "coin": "Coin", "badge-1": "First gym badge",
}
## The most triangles one item may have, so an iPad draws it with ease.
const MAX_TRIANGLES: int = 5000
## The model's name under the node make() returns.
const MODEL_NODE: String = "Model"
## The matte painted material (scripts/items/blender/item_kit.py): the only one toon-shaded.
const PAINT_MATERIAL: String = "M_Paint"

## One toon material per item's own paint material, shared by every copy of that item (as
## LookToon.apply shares within a model): fewer materials, and the headless renderer logs an error
## when two copies each bring their own.
static var _toon: Dictionary[BaseMaterial3D, ShaderMaterial] = {}


static func path_for(id: String) -> String:
	return PATH % id


static func has_model(id: String) -> bool:
	return IDS.has(id) and ResourceLoader.exists(path_for(id))


## The item's model under a fresh Node3D, scaled so its tallest side is `tall` metres (0: its own
## size). toon: toon-shade its matte parts like the titans (toon_paint). Null when there is no such model.
static func make(id: String, tall: float = 0.0, toon: bool = true) -> Node3D:
	if not has_model(id):
		push_warning("ItemModel: no model for item '%s'" % id)
		return null
	var scene := load(path_for(id)) as PackedScene
	if scene == null:
		push_error("ItemModel: %s did not load" % path_for(id))
		return null
	var holder := Node3D.new()
	holder.name = id.to_pascal_case()
	var model: Node3D = scene.instantiate() as Node3D
	model.name = MODEL_NODE
	holder.add_child(model)
	if id == BallLook.ID:
		BallLook.apply(model)
		BallLook.open(model, 0.0)
	elif toon:
		toon_paint(model)
	if tall > 0.0:
		var size: Vector3 = bounds(model).size
		var most: float = maxf(size.x, maxf(size.y, size.z))
		if most > 0.0:
			model.scale = Vector3.ONE * (tall / most)
	return holder


## Puts the toon shader (LookToon) on the matte painted parts (the "M_Paint" material: cream,
## cork, paper, berries, leaves). Shiny parts (M_Gem, M_Gold) and glass keep their own material:
## the toon light turns a cut crystal's flat facets white and sharpens its own shadow into jagged
## steps, and gold loses its shine. Returns how many surfaces changed.
static func toon_paint(model: Node) -> int:
	var count: int = 0
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := node as MeshInstance3D
		if mesh_node.mesh == null:
			continue
		for s: int in mesh_node.mesh.get_surface_count():
			var old := mesh_node.get_active_material(s) as BaseMaterial3D
			if old != null and old.resource_name == PAINT_MATERIAL:
				if not _toon.has(old):
					_toon[old] = LookToon.toon_of(old)
				mesh_node.set_surface_override_material(s, _toon[old])
				count += 1
	return count


## The box round every mesh under `node`, in `node`'s own space (before its own transform).
static func bounds(node: Node3D) -> AABB:
	var box := AABB()
	var first: bool = true
	for child: Node in node.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := child as MeshInstance3D
		if mesh_node.mesh == null:
			continue
		var to_node: Transform3D = Transform3D.IDENTITY
		var walk: Node = mesh_node
		while walk != node and walk is Node3D:
			to_node = (walk as Node3D).transform * to_node
			walk = walk.get_parent()
		var part: AABB = to_node * mesh_node.mesh.get_aabb()
		box = part if first else box.merge(part)
		first = false
	return box


## Triangles in every mesh under `node`.
static func triangles(node: Node) -> int:
	var count: int = 0
	for child: Node in node.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (child as MeshInstance3D).mesh
		if mesh == null:
			continue
		for s: int in mesh.get_surface_count():
			var arrays: Array = mesh.surface_get_arrays(s)
			# A surface without an index (Nil there) counts its points, three to a triangle.
			var index: Variant = arrays[Mesh.ARRAY_INDEX]
			var points: int = (index as PackedInt32Array).size() if index != null and not (index as PackedInt32Array).is_empty() \
				else (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
			@warning_ignore("integer_division")
			count += points / 3
	return count
