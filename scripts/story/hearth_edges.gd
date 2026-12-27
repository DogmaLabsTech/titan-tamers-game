class_name HearthEdges
extends Node3D
## Hides where Hearthfield ends, for the low camera (FollowCamera.rig), which sees over the hedges: overgrown shrubs of
## uneven height break the hedges' straight line, a belt of trees stands past the railway, and lines of treetops stand
## before the empty hills all round. The high camera never sees that far, so it draws none of it. Only to look at:
## nothing here blocks (the hedges do). A trip away hides it with the rest of the town (PlaceTravel), a room too.

const SHRUB_EVERY: float = 0.7
## The tree model's crown starts this high (m, at size 1): a shrub is a small crown let down to the ground.
const CROWN_FOOT: float = 3.15
const HEDGES: Dictionary[String, Array] = {
	"TownWest": [Vector2(-18.25, -16.0), Vector2(-18.25, 17.0)], "TownEast": [Vector2(18.25, -16.0), Vector2(18.25, 17.0)],
	"TownSouth": [Vector2(-17.0, 18.25), Vector2(17.0, 18.25)],
}
## Lines of trees in the distance: how far past the ground's edge (m), how tall (m) and their green.
const TREELINES: Array[Array] = [[4.0, 8.0, Color(0.25, 0.47, 0.22)], [18.0, 10.0, Color(0.27, 0.48, 0.28)], [38.0, 12.0, Color(0.31, 0.5, 0.36)]]


## The mural (HearthTown.TOWN's mural-wall) is painted on its east face, close before the west hedge: along it the shrubs
## stand this much further out (m), so none pokes through the paint. From and to are along z.
const MURAL: Vector2 = Vector2(-10.6, 4.6)
const MURAL_BACK: float = 2.2
## The shrubs lean out of the hedge's middle by this much at most (m), outwards only: the inside is for walking.
const LEAN_OUT: float = 0.35

var camera: FollowCamera
var _grown: Node3D
## Where each hedge's shrubs stand (tests read it: without a graphics card a MultiMesh forgets).
var spots: Dictionary[String, Array] = {}


static func attach(screen: StoryScreen) -> void:
	var edges := HearthEdges.new()
	edges.name = "HearthEdges"
	edges.camera = screen.camera()
	screen.get_node("World").add_child(edges)
	edges._switch()


func _process(_delta: float) -> void:
	_switch()


## Grown the first time the low camera is on, drawn only while it is.
func _switch() -> void:
	var low: bool = camera.rig != null
	if low and _grown == null:
		_grow()
	if _grown != null and _grown.visible != low:
		_grown.visible = low


func _grow() -> void:
	var trees: StoryTrees = get_parent().get_node_or_null("TreeRows") as StoryTrees
	_grown = Node3D.new()
	_grown.name = "Grown"
	add_child(_grown)
	var dice := RandomNumberGenerator.new()
	dice.seed = 1222
	_grown.add_child(_treelines(dice))
	var belt: Array[Transform3D] = []
	for i: int in 64:
		var at := Vector2(-64.0 + 4.0 * (i % 32) + dice.randf_range(-1.4, 1.4), 26.0 + 6.0 * (i / 32) + dice.randf_range(-2.0, 2.0))
		belt.append(Transform3D(Basis(Vector3.UP, dice.randf() * TAU).scaled(Vector3.ONE * dice.randf_range(0.8, 1.35)), Vector3(at.x, -0.2, at.y)))
	_grown.add_child(LookProps.trees("Belt", belt, true, true, Vector2.ZERO, false))
	# The town's own crowns: their mesh and their leaves.
	var crowns: MultiMeshInstance3D = trees.rows().get_node_or_null("FarCrowns0") as MultiMeshInstance3D if trees != null else null
	if crowns == null:
		push_error("HearthEdges: the town's tree crowns are not there; its hedges stay bare")
		return
	var lines: Dictionary[String, Array] = HEDGES.duplicate()
	var wild: float = WildLayout.SIDE + 0.25
	lines["WildWest"] = [Vector2(-wild, -51.0), Vector2(-wild, -19.0)]
	lines["WildEast"] = [Vector2(wild, -51.0), Vector2(wild, -19.0)]
	for side: String in lines:
		spots[side] = []
		_grown.add_child(_shrubs(side, lines[side][0], lines[side][1], crowns, dice, spots[side]))


static func _shrubs(side: String, from: Vector2, to: Vector2, crowns: MultiMeshInstance3D, dice: RandomNumberGenerator, kept: Array) -> MultiMeshInstance3D:
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_custom_data = crowns.multimesh.use_custom_data
	many.use_colors = crowns.multimesh.use_colors
	many.mesh = crowns.multimesh.mesh
	many.instance_count = int(from.distance_to(to) / SHRUB_EVERY)
	# Outwards: away from the middle of the town, or of the wild area north of it.
	var out: Vector2 = (to - from).normalized().orthogonal()
	if out.dot((from + to) / 2.0 * Vector2(1.0, 1.0 if side == "TownSouth" else 0.0)) < 0.0:
		out = -out
	for i: int in many.instance_count:
		var at: Vector2 = from.lerp(to, (i + dice.randf_range(0.25, 0.75)) / many.instance_count) + out * dice.randf_range(0.0, LEAN_OUT)
		if side == "TownWest" and at.y > MURAL.x and at.y < MURAL.y:
			at += out * MURAL_BACK
		# Uneven on purpose: mostly a little over the hedge, now and then a tall one.
		var up: float = dice.randf_range(0.5, 0.68) if dice.randf() < 0.8 else dice.randf_range(0.75, 1.0)
		var size := Vector3(dice.randf_range(0.55, 0.8), up, dice.randf_range(0.55, 0.8))
		var stand: Transform3D = Transform3D(Basis(Vector3.UP, dice.randf() * TAU).scaled(size), Vector3(at.x, WildLayout.floor_height(at.x, at.y) if at.y < -17.0 else 0.0, at.y) + Vector3.DOWN * CROWN_FOOT * up)
		kept.append(stand)
		many.set_instance_transform(i, stand)
		if many.use_custom_data:
			many.set_instance_custom_data(i, Color(0.0, 0.0, 0.0, 0.0))
		if many.use_colors:
			many.set_instance_color(i, Color(0.0, 0.0, 0.0, 0.0))
	var shown := MultiMeshInstance3D.new()
	shown.name = "Shrubs" + side
	shown.multimesh = many
	shown.material_override = crowns.material_override
	shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return shown


## Woods in the distance: lines of treetops standing one behind the other round the whole place, one draw call for all.
static func _treelines(dice: RandomNumberGenerator) -> MeshInstance3D:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var land := Rect2(-WildLayout.GROUND_HALF_WIDTH, WildLayout.GROUND_NORTH, 2.0 * WildLayout.GROUND_HALF_WIDTH, TownLayout.GROUND_SIZE / 2.0 - WildLayout.GROUND_NORTH)
	for line: Array in TREELINES:
		var round_it: Rect2 = land.grow(float(line[0]))
		var corners: Array[Vector2] = [round_it.position, Vector2(round_it.end.x, round_it.position.y), round_it.end, Vector2(round_it.position.x, round_it.end.y)]
		var tall: float = line[1]
		var leaf: Color = line[2]
		for side: int in 4:
			var from: Vector2 = corners[side]
			var to: Vector2 = corners[(side + 1) % 4]
			var along: float = 0.0
			while along < from.distance_to(to):
				var wide: float = dice.randf_range(4.0, 8.0)
				var up: float = tall * dice.randf_range(0.65, 1.15)
				_tree_shape(tool, from.move_toward(to, along) + Vector2(dice.randf_range(-2.0, 2.0), dice.randf_range(-2.0, 2.0)), (to - from).normalized(), wide, up, leaf.lerp(leaf.darkened(0.25), dice.randf()))
				along += wide * 0.55
	var shown := MeshInstance3D.new()
	shown.name = "Treelines"
	shown.mesh = tool.commit()
	var look := StandardMaterial3D.new()
	look.vertex_color_use_as_albedo = true
	look.roughness = 1.0
	look.cull_mode = BaseMaterial3D.CULL_DISABLED
	shown.material_override = look
	shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return shown


## One rounded treetop standing upright like a card, darker at its foot (5 triangles).
static func _tree_shape(tool: SurfaceTool, at: Vector2, along: Vector2, wide: float, up: float, leaf: Color) -> void:
	var foot := Vector3(at.x, HearthScenery.valley_height(at) - 0.5, at.y)
	var on := Vector3(along.x, 0.0, along.y) * wide / 2.0
	var ring: Array[Vector3] = [foot - on, foot - on * 0.95 + Vector3.UP * up * 0.55, foot - on * 0.55 + Vector3.UP * up * 0.88, foot + Vector3.UP * up, foot + on * 0.55 + Vector3.UP * up * 0.88, foot + on * 0.95 + Vector3.UP * up * 0.55, foot + on]
	for k: int in range(1, ring.size() - 1):
		for p: Vector3 in [ring[0], ring[k], ring[k + 1]]:
			tool.set_normal(Vector3.UP)
			tool.set_color(leaf.darkened(0.45 * (1.0 - clampf((p.y - foot.y) / up, 0.0, 1.0))).srgb_to_linear())
			tool.add_vertex(p)
