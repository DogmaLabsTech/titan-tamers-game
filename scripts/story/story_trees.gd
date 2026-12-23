class_name StoryTrees
extends Node3D
## Every tree in Story Mode, drawn in the style (docs/art-style.md, "Trees, rocks and flowers"): the
## look test's cheap far tree (LookProps.trees without its near tree: a bent trunk with toon shading
## and a crown of 39 big leaf cards round a dark heart that sways), at every distance. Story Mode's camera looks down
## from 14 m up or more (FollowCamera.OFFSET), so it is never near enough a tree for the full tree's
## 224 small cards to show more, and they cost far more to draw over each other. The whole town, the
## wild area and the forest round it cost a few draw calls per patch of ground.
## The trees inside the town's hedge (TownLayout.TREES), outside it (TownLayout.OUTER_TREES), the
## big trees in the wild area (WildLayout.tree_feet()) and the forest round it
## (WildLayout.forest_spots()), in that order: index i in spots() is the same tree everywhere.
## What blocks the tamer is not here: the scene builder gives each tree that blocks a StaticBody3D
## with its trunk's shape (World/Trees/Tree<i>, World/WildTrees/Tree<i>).
## A tree between the camera and the tamer fades (SeeThrough calls set_faded): its copies leave out
## that share of their pixels in a fine pattern (look_lod.gdshaderinc), with no see-through copy.
## The scene builder adds this node under World as "TreeRows".

## The style tree is 6 m tall; each group is sized to fit where it stands (the town's between its
## houses and paths, the forest's bigger).
const TOWN_SIZE: float = 0.72
const OUTER_SIZE: float = 0.85
const WILD_SIZE: float = 0.85
const FOREST_SIZE: float = 0.95
## The groups, in the order of spots(): [name, how many].
const TOWN: String = "town"
const OUTER: String = "outer"
const WILD: String = "wild"
const FOREST: String = "forest"

## Where each tree is drawn in its patch rows: [patch, copy in the patch].
var _where: Array[Vector2i] = []
## How faded each tree is now (0 solid); kept here, since a hidden test screen reads no MultiMesh data back.
var _faded: PackedFloat32Array = []
var _rows: Node3D
## Hearthfield's coloured town trees (TownLayout.TREE_LOOKS): per kind whose leaves are not the style's
## green, one row of crowns in that kind's tint drawn in place of the tree's own crown, and which tree each
## copy is: {kind: [MultiMeshInstance3D, [tree index, ...]]}.
var _kind_crowns: Dictionary[String, Array] = {}
## The kinds drawn in the style's own leaf colour (no tinted crown over them).
const GREEN_KINDS: Array[String] = ["oak", "poplar"]
## A town tree's kind may make it at most this squat (its crown then still starts above the tamer's
## head, at the smallest of the per-tree size wobbles: test_hearth checks every tree).
const MIN_UP: float = 1.12
## How much bigger a tinted crown is than the green one it is drawn in place of.
const KIND_CROWN_GROW: float = 1.04
## The shade tone's strength on a tinted crown (look_leaves.gdshaderinc, shade_level; the green crowns have 0.7).
const KIND_SHADE: float = 1.0
## The green crown under a coloured one leaves out every pixel (over 1: past the last step of the fade's pattern).
const HIDDEN: float = 2.0


func _ready() -> void:
	var spots: Array[Transform3D] = spots()
	# No band: without its near tree the far tree blends with nothing.
	_rows = LookProps.trees("Rows", spots, true, true, Vector2.ZERO, false)
	add_child(_rows)
	_add_kind_crowns(spots)
	_where.resize(spots.size())
	_faded.resize(spots.size())
	var groups: Array[Array] = LookLod.cells(spots)
	for k: int in groups.size():
		for j: int in (groups[k] as Array).size():
			_where[groups[k][j]] = Vector2i(k, j)
	# Now that every copy is known: no green crown under the coloured ones.
	for i: int in TownLayout.TREES.size():
		set_faded(i, 0.0)


## Every tree: turned, sized and standing a little into the ground (LookProps.SINK), in group order.
static func spots() -> Array[Transform3D]:
	if not _spots.is_empty():
		return _spots
	var out: Array[Transform3D] = []
	for i: int in TownLayout.TREES.size():
		var shape: Vector3 = TownLayout.TREE_LOOKS[TownLayout.TREE_KINDS[i]][0]
		# Never so squat that the crown comes down past the tamer's head (a small kind is narrower).
		shape.y = maxf(shape.y, MIN_UP)
		out.append(_shaped(TownLayout.TREES[i], i * 67.0, shape * TOWN_SIZE * (1.0 + 0.08 * sin(i * 1.9))))
	for i: int in TownLayout.OUTER_TREES.size():
		out.append(_spot(TownLayout.OUTER_TREES[i], i * 83.0 + 20.0, OUTER_SIZE * (1.0 + 0.1 * sin(i * 2.7))))
	var wild: Array[Vector3] = WildLayout.tree_feet()
	for i: int in wild.size():
		out.append(_spot(wild[i], i * 53.0 + 40.0, WILD_SIZE * (1.0 + 0.1 * sin(i * 1.3))))
	for spot: Array in WildLayout.forest_spots():
		# forest_spots() feet are already 5 cm into the ground.
		out.append(_spot(spot[1] + Vector3(0.0, 0.05, 0.0), float(spot[2]), FOREST_SIZE * float(spot[3])))
	_spots = out
	return out


static var _spots: Array[Transform3D] = []


## A town tree's spot sized `size` across (x, z) and up (y): its kind's shape.
static func _shaped(foot: Vector3, turn: float, size: Vector3) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, deg_to_rad(turn)).scaled(size), foot - Vector3(0.0, LookProps.SINK * size.y, 0.0))


## The tinted crowns over the coloured town trees (one row per kind, the crowns' material with the
## kind's leaf tints; they fade with their tree, set_faded()).
func _add_kind_crowns(spots: Array[Transform3D]) -> void:
	var crowns: MultiMeshInstance3D = _rows.get_node_or_null("FarCrowns0") as MultiMeshInstance3D
	if crowns == null:
		push_error("StoryTrees: no FarCrowns0 row from LookProps.trees, so the town's trees draw without their kinds' colours")
		return
	var holder := Node3D.new()
	holder.name = "KindCrowns"
	add_child(holder)
	for i: int in TownLayout.TREES.size():
		var kind: String = TownLayout.TREE_KINDS[i]
		if kind in GREEN_KINDS:
			continue
		if not _kind_crowns.has(kind):
			_kind_crowns[kind] = [null, []]
		(_kind_crowns[kind][1] as Array).append(i)
	for kind: String in _kind_crowns:
		var trees: Array = _kind_crowns[kind][1]
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.use_custom_data = true
		# White instance colours: the Compatibility renderer (opengl3) reads the leaves' vertex COLOR
		# as black in a MultiMesh with custom data and no colours (as in TallGrass).
		multi.use_colors = true
		multi.mesh = crowns.multimesh.mesh
		multi.instance_count = trees.size()
		for k: int in trees.size():
			var at: Transform3D = spots[trees[k]]
			multi.set_instance_transform(k, Transform3D(at.basis.scaled(Vector3.ONE * KIND_CROWN_GROW), at.origin))
			multi.set_instance_custom_data(k, Color(0.0, 0.0, 0.0, 0.0))
			multi.set_instance_color(k, Color.WHITE)
		var row := MultiMeshInstance3D.new()
		row.name = "Crowns" + kind.capitalize()
		row.multimesh = multi
		var look: ShaderMaterial = crowns.material_override.duplicate() as ShaderMaterial
		var tints: Array = TownLayout.TREE_LOOKS[kind]
		look.set_shader_parameter(&"inner_tint", tints[1])
		look.set_shader_parameter(&"outer_tint", tints[2])
		# The tints take most of the green out, so their shade needs more light than the green leaves' to look as soft.
		look.set_shader_parameter(&"shade_level", KIND_SHADE)
		row.material_override = look
		row.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		row.extra_cull_margin = 0.5
		holder.add_child(row)
		_kind_crowns[kind][0] = row


## The tinted crown row drawn over town tree `index` and its copy in it, or [] for a green tree.
func kind_crown_of(index: int) -> Array:
	for kind: String in _kind_crowns:
		var at: int = (_kind_crowns[kind][1] as Array).find(index)
		if at >= 0:
			return [_kind_crowns[kind][0], at]
	return []


static func _spot(foot: Vector3, turn: float, size: float) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, deg_to_rad(turn)).scaled(Vector3.ONE * size),
		foot - Vector3(0.0, LookProps.SINK * size, 0.0))


## Where group `group` starts in spots() and how many trees it has: Vector2i(first, count).
static func group_range(group: String) -> Vector2i:
	var counts: Array[int] = [TownLayout.TREES.size(), TownLayout.OUTER_TREES.size(), WildLayout.TREES.size(),
		WildLayout.forest_spots().size()]
	var at: int = [TOWN, OUTER, WILD, FOREST].find(group)
	if at < 0:
		push_error("StoryTrees.group_range: no tree group '%s'" % group)
		return Vector2i.ZERO
	var first: int = 0
	for g: int in at:
		first += counts[g]
	return Vector2i(first, counts[at])


## The box round tree `index`'s drawn crown, in the world (what SeeThrough watches).
static func crown_box(index: int) -> AABB:
	return spots()[index] * (LookProps.meshes().Tree_FarCrown as Mesh).get_aabb()


## Draws tree `index` `amount` see-through (0 solid, 1 gone).
func set_faded(index: int, amount: float) -> void:
	_faded[index] = amount
	var at: Vector2i = _where[index]
	var tinted: Array = kind_crown_of(index)
	for kind: String in ["FarTrunks", "FarCrowns"]:
		var row: MultiMeshInstance3D = _rows.get_node_or_null("%s%d" % [kind, at.x]) as MultiMeshInstance3D
		if row != null:
			# The green crown under a coloured one stays hidden (it would show between its leaves).
			var hidden: bool = kind == "FarCrowns" and not tinted.is_empty()
			row.multimesh.set_instance_custom_data(at.y, Color(HIDDEN if hidden else amount, 0.0, 0.0, 0.0))
	if not tinted.is_empty() and tinted[0] != null:
		(tinted[0] as MultiMeshInstance3D).multimesh.set_instance_custom_data(int(tinted[1]), Color(amount, 0.0, 0.0, 0.0))


## How faded tree `index` is drawn now.
func faded(index: int) -> float:
	return _faded[index]


## The node holding the patch rows (tests read it).
func rows() -> Node3D:
	return _rows
