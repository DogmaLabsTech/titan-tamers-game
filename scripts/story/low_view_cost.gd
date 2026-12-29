extends Node
## Makes Story Mode cheaper to draw with the low camera (FollowCamera.rig) and on walks with a titan outdoors.
## Added by StoryScreen. It touches only what the world draws:
## - meshes switch to their coarser import LODs sooner (LOD_PIXELS or HIGH_PIXELS of error instead of the project's 1),
## - small things and ground clutter are not drawn far away (visibility_range; this renderer cannot fade them, so
##   the distances are long enough for them to be a few pixels, with a margin so they do not flicker),
## - the rooms, which stand out of town, are not drawn from the town,
## - the sun's shadows end a little nearer.
## Everything is put back with the high camera alone, or when the fight camera or another one takes over.

## A mesh may be this many pixels off its full shape.
const LOD_PIXELS: float = 3.0
## Looking down from farther away, keep the shadow at the tamer's feet in reach.
const HIGH_PIXELS: float = 8.0
const HIGH_SHADOW: float = 18.0
## How far (m) from the camera each kind is still drawn, measured to its middle (its own half size is added).
const SMALL_END: float = 38.0
const COVER_END: float = 30.0
const ROOM_END: float = 60.0
## A thing no bigger than this (m, any side) is small.
const SMALL_SIZE: float = 2.6
const MARGIN: float = 2.0
const SHADOW_DISTANCE: float = 16.0
## The nodes whose children are ground clutter: many small things, drawn a patch at a time.
const COVER: Array[String] = ["GroundCover", "WildCover", "TallGrass"]

var _screen: StoryScreen
var _on: bool = false
var _high: bool = false
var _lod_was: float = 1.0
var _shadow_was: float = 0.0
## The nodes given a range, to take it away again, and the ones that joined the world since the last frame.
var _ranged: Array[GeometryInstance3D] = []
var _joined: Array[Node] = []
## The shadow-only models, as [node, the lod_bias it had].
var _kept: Array[Array] = []


static func attach(screen: StoryScreen) -> void:
	var node: Node = (load("res://scripts/story/low_view_cost.gd") as GDScript).new()
	node.name = "LowViewCost"
	node.set(&"_screen", screen)
	screen.add_child(node)


func _ready() -> void:
	get_tree().node_added.connect(_note)


func _exit_tree() -> void:
	_switch(false)


func _process(_delta: float) -> void:
	var camera: FollowCamera = _screen.camera()
	var walker: Tamer = _screen.tamer()
	var together: bool = walker.buddy != null and not walker.indoors
	var needed: bool = (camera.rig != null or together) and get_viewport().get_camera_3d() == camera
	if _on and needed and _high != (camera.rig == null):
		_switch(false)
	if needed != _on:
		_high = camera.rig == null
		_switch(needed)
	elif _on:
		for node: Variant in _joined:
			if is_instance_valid(node):
				_range(node as GeometryInstance3D)
	_joined.clear()


func _note(node: Node) -> void:
	if _on and node is GeometryInstance3D and _screen.get_node("World").is_ancestor_of(node):
		_joined.append(node)


func _switch(on: bool) -> void:
	if on == _on:
		return
	_on = on
	var viewport: Viewport = _screen.get_viewport()
	var sun: DirectionalLight3D = _screen.get_node_or_null("World/Sun") as DirectionalLight3D
	# Keep more detail on the tamer, its full shape in the low camera.
	for part: Node in _screen.tamer().find_children("*", "GeometryInstance3D", true, false):
		var drawn := part as GeometryInstance3D
		drawn.lod_bias = drawn.lod_bias * LOD_PIXELS if on else drawn.lod_bias / LOD_PIXELS
	if on:
		_lod_was = viewport.mesh_lod_threshold
		viewport.mesh_lod_threshold = HIGH_PIXELS if _high else LOD_PIXELS
		if sun != null:
			_shadow_was = sun.directional_shadow_max_distance
			sun.directional_shadow_max_distance = HIGH_SHADOW if _high else SHADOW_DISTANCE
		for node: Node in _screen.get_node("World").find_children("*", "GeometryInstance3D", true, false):
			_range(node as GeometryInstance3D)
		return
	viewport.mesh_lod_threshold = _lod_was
	if sun != null:
		sun.directional_shadow_max_distance = _shadow_was
	for node: Variant in _ranged:
		if is_instance_valid(node):
			var ranged := node as GeometryInstance3D
			ranged.visibility_range_end = 0.0
			ranged.visibility_range_end_margin = 0.0
	_ranged.clear()
	for pair: Array in _kept:
		if is_instance_valid(pair[0]):
			(pair[0] as GeometryInstance3D).lod_bias = pair[1]
	_kept.clear()


## Gives `node` the distance it stops being drawn at, if it is of a kind that has one.
func _range(node: GeometryInstance3D) -> void:
	if _screen.tamer().is_ancestor_of(node):
		return
	# A shadow-only model is a coarse one already. Keep more detail so whole shadows do not go missing.
	if node.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
		_kept.append([node, node.lod_bias])
		node.lod_bias *= LOD_PIXELS
	# A thing with a range of its own keeps it; names and words (signposts) are never hidden here.
	if node.visibility_range_end > 0.0 or node is Label3D or node is SpriteBase3D:
		return
	# A board with words on it stays: the words would be left hanging in the air.
	if not node.find_children("*", "Label3D", false, false).is_empty() or not node.get_parent().find_children("*", "Label3D", false, false).is_empty():
		return
	# People and titans stay: at that distance a grown one is still easy to see, and would pop in and out.
	if node is MeshInstance3D and (node as MeshInstance3D).skin != null:
		return
	var size: Vector3 = node.get_aabb().size * node.global_basis.get_scale().abs()
	var widest: float = maxf(size.x, maxf(size.y, size.z))
	if widest <= 0.0:
		return
	var path: String = str(_screen.get_node("World").get_path_to(node))
	var end: float = 0.0
	if path.begins_with("Rooms/"):
		end = ROOM_END
	elif COVER.any(func(kind: String) -> bool: return path.contains(kind + "/")):
		end = COVER_END
	elif widest <= SMALL_SIZE and not node is MultiMeshInstance3D:
		end = SMALL_END
	if end <= 0.0:
		return
	node.visibility_range_end = end + size.length() / 2.0
	node.visibility_range_end_margin = MARGIN
	_ranged.append(node)
